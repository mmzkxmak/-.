"""Read-only feasibility probe for Mnara.apks.

Nothing is rebuilt, re-encrypted, re-signed or written back into the game.
Every step only *reads* the shipped archive and writes a Markdown report.

It answers six questions:

  1. How is ``firstpkg_lua_scripts_features_gm.bundle`` stored?
     (UnityFS header, compression flags, where the Lua text physically sits.)
  2. Could that Lua text be replaced by a *same length* byte splice?
     (tested in memory: splice -> reload with UnityPy -> read the text back.)
  3. Which YooAsset play mode / verify level does the client initialise with?
     (searched in the shipped Lua sources.)
  4. Which signature schemes do the APK splits carry, and which certificate?
  5. Does the client compare its own signature, and against what value?
  6. Are there YooAsset hot-update artefacts (remote manifest, .version, CDN)
     that would allow content to be delivered without touching the APK?

Usage (keys come from the environment, exactly like the pipeline):

    ACTR_MASTER_KEY=... ACTR_IV_MASTER_KEY=... \\
        python3 tools/mnara_feasibility.py dl/Mnara.apks --out experiments/feasibility
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import os
import re
import json
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mnara_pipeline as pipe  # noqa: E402  (reuse the verified ACTR decryption)

GM_BUNDLE = "firstpkg_lua_scripts_features_gm.bundle"
CORE_BUNDLE = "firstpkg_lua_scripts_core.bundle"
SCAN_BUNDLES = {GM_BUNDLE, CORE_BUNDLE, "firstpkg_lua_scripts.bundle"}

COMPRESSION = {0: "none (stored)", 1: "LZMA", 2: "LZ4", 3: "LZ4HC"}

KEYWORDS = [
    "InitOfflinePlayMode",
    "InitHostPlayMode",
    "InitEditorSimulateMode",
    "VerifyLevel",
    "EFileVerifyLevel",
    "PackageManifest",
    "packageVersion",
    "SignatureVerifier",
    "AntiFraud",
    "isDebug",
    "signature",
    "getPackageVersion",
    # YooAsset file systems / play modes / sandbox paths
    "HostPlayMode",
    "OfflinePlayMode",
    "EditorSimulateMode",
    "DefaultBuildinFileSystem",
    "CacheFileSystem",
    "SandboxFileSystem",
    "WebServerFileSystem",
    "BuildinQueryServices",
    "RemoteServices",
    "DecryptionServices",
    "persistentDataPath",
    "StreamingAssets",
    "YooAssetSettings",
    "AssetBundleCollectorSetting",
    "InitializeParameters",
    "AddPackage",
    "GetHostSandboxRoot",
    "EFileSystem",
]

report: list[str] = []
_report_file = None


def say(line: str = "") -> None:
    print(line, flush=True)
    report.append(line)
    if _report_file is not None:
        _report_file.write(line + "\n")
        _report_file.flush()


def head(title: str) -> None:
    say()
    say(f"## {title}")
    say()



LUA_TERMS = [
    "persistentDataPath", "StreamingAssets", "yoo", "PackageName", "AddPackage",
    "Initialize", "Offline", "Host", "Sandbox", "Cache", "Override", "override",
    "io.open", "System.IO", "LoadBytes", "LoadFile", "SetRemoteServices",
    "Path.Combine", "Application.", "BuildinQuery",
]


def scan_entry(apk_path: str, entry_name: str) -> dict:
    """Read one Lua bundle in an isolated process and report keyword hits."""
    out = {"entry": entry_name, "assets": 0, "hits": {}, "error": ""}
    key, _ = pipe.load_b64_key(os.environ.get("ACTR_MASTER_KEY"), "k", (16, 24, 32))
    iv_key, _ = pipe.load_b64_key(os.environ.get("ACTR_IV_MASTER_KEY"), "iv", (32,))
    try:
        with zipfile.ZipFile(apk_path) as split:
            raw = split.read(entry_name)
        base = os.path.basename(entry_name)
        payload, _ = decrypt_if_needed(base, raw, key, iv_key)
        if not payload.startswith(b"UnityFS"):
            out["error"] = "not UnityFS"
            return out
        assets = text_assets(payload)
        out["assets"] = len(assets)
        for asset_name, blob in assets:
            text = blob.decode("utf-8", "replace")
            for term in LUA_TERMS:
                if term in text:
                    bucket = out["hits"].setdefault(term, [])
                    if len(bucket) < 2:
                        line = next((l.strip() for l in text.splitlines() if term in l), "")
                        bucket.append(f"{base} · {asset_name}: {line[:160]}")
    except BaseException as exc:  # pragma: no cover
        out["error"] = repr(exc)
    return out

# --------------------------------------------------------------------------- #
# 1. APK signing block (pure Python, read-only)
# --------------------------------------------------------------------------- #
def _read_lp(buf: bytes, off: int) -> tuple[bytes, int]:
    """Read one little-endian uint32 length-prefixed slice."""
    (size,) = struct.unpack_from("<I", buf, off)
    start = off + 4
    return buf[start : start + size], start + size


def apk_signing_info(path: str) -> dict:
    """Return which APK signature schemes exist and the signing certificate."""
    info: dict = {"v1_entries": [], "schemes": [], "certs": [], "ders": []}
    with zipfile.ZipFile(path) as apk:
        names = apk.namelist()
        info["v1_entries"] = [n for n in names if n.upper().startswith("META-INF/")
                              and n.upper().endswith((".RSA", ".DSA", ".EC"))]
        info["v2_in_zip"] = any(n == "META-INF/MANIFEST.MF" for n in names)

    with open(path, "rb") as fh:
        fh.seek(0, os.SEEK_END)
        size = fh.tell()
        window = min(size, 1 << 17)
        fh.seek(size - window)
        tail = fh.read()
    eocd = tail.rfind(b"PK\x05\x06")
    if eocd < 0:
        info["error"] = "no EOCD"
        return info
    (cd_offset,) = struct.unpack_from("<I", tail, eocd + 16)
    del tail

    with open(path, "rb") as fh:
        fh.seek(max(0, cd_offset - 128))
        footer = fh.read(cd_offset - max(0, cd_offset - 128))
        if len(footer) < 24 or footer[-16:] != b"APK Sig Block 42":
            info["error"] = "no APK Signing Block (v1-only or unsigned)"
            return info
        (block_size,) = struct.unpack_from("<Q", footer, len(footer) - 24)
        start = cd_offset - block_size - 8
        fh.seek(start)
        block = fh.read(block_size + 8)

    off = 8
    limit = len(block) - 24
    while off < limit:
        (pair_len,) = struct.unpack_from("<Q", block, off)
        off += 8
        if pair_len < 4 or off + pair_len > len(block):
            break
        pair_id = struct.unpack_from("<I", block, off)[0]
        value = block[off + 4 : off + pair_len]
        off += pair_len
        if pair_id == 0x7109871A:
            info["schemes"].append("v2")
        elif pair_id == 0xF05368C0:
            info["schemes"].append("v3")
        elif pair_id == 0x1B93AD61:
            info["schemes"].append("v3.1")
        elif pair_id == 0x42726577:
            info["schemes"].append("source-stamp")
        else:
            continue
        try:
            if pair_id == 0x42726577:
                continue
            signers, _ = _read_lp(value, 0)
            signer, _ = _read_lp(signers, 0)
            signed_data, _ = _read_lp(signer, 0)
            _digests, pos = _read_lp(signed_data, 0)
            certs, _ = _read_lp(signed_data, pos)
            cpos = 0
            while cpos < len(certs):
                der, cpos = _read_lp(certs, cpos)
                digest = hashlib.sha256(der).hexdigest()
                if digest not in info["certs"]:
                    info["certs"].append(digest)
                    info["ders"].append(der)
        except Exception as exc:  # pragma: no cover
            info.setdefault("errors", []).append(f"scheme parse {exc!r}")
    return info



# --------------------------------------------------------------------------- #
# 5. YooAsset package layout + manifest hashes
# --------------------------------------------------------------------------- #
def read_entry(split_path: str, name: str) -> bytes:
    with zipfile.ZipFile(split_path) as split:
        return split.read(name)


def manifest_blob(split_path: str, entry_name: str, key, iv_key) -> tuple[bytes, str]:
    """Return the raw manifest bytes whatever container they live in."""
    base = os.path.basename(entry_name)
    payload, encrypted = decrypt_if_needed(base, read_entry(split_path, entry_name), key, iv_key)
    note = "ACTR مشفّر" if encrypted else "غير مشفّر"
    if payload.startswith(b"UnityFS"):
        # Loading a multi-megabyte bundle here has crashed the interpreter before,
        # so the probe only reports the container instead of parsing it.
        return b"", note + " · داخل UnityFS (لم يُحمَّل)"
    return payload, note


# --------------------------------------------------------------------------- #
# 2. UnityFS header
# --------------------------------------------------------------------------- #
def cstr(buf: bytes, off: int) -> tuple[str, int]:
    end = buf.index(b"\x00", off)
    return buf[off:end].decode("utf-8", "replace"), end + 1


def unityfs_header(payload: bytes) -> dict:
    if not payload.startswith(b"UnityFS\x00"):
        return {"magic": payload[:8].hex(), "is_unityfs": False}
    off = 8
    (version,) = struct.unpack_from(">I", payload, off)
    off += 4
    unity_version, off = cstr(payload, off)
    unity_revision, off = cstr(payload, off)
    (total_size,) = struct.unpack_from(">q", payload, off)
    off += 8
    blocks_info_compressed, blocks_info_uncompressed, flags = struct.unpack_from(">III", payload, off)
    off += 12
    data_offset = off
    return {
        "magic": "UnityFS",
        "is_unityfs": True,
        "format_version": version,
        "unity_version": unity_version,
        "unity_revision": unity_revision,
        "total_size": total_size,
        "blocks_info_compressed": blocks_info_compressed,
        "blocks_info_uncompressed": blocks_info_uncompressed,
        "flags": flags,
        "compression": COMPRESSION.get(flags & 0x3F, f"unknown({flags & 0x3F})"),
        "data_start": data_offset,
        "payload_bytes": len(payload),
    }


# --------------------------------------------------------------------------- #
# 3. bundle helpers
# --------------------------------------------------------------------------- #
def decrypt_if_needed(name: str, payload: bytes, key: bytes | None, iv_key: bytes | None) -> tuple[bytes, bool]:
    if not payload.startswith(pipe.ACTR_MAGIC):
        return payload, False
    if not (key and iv_key):
        return payload, True
    return pipe.decrypt_payload(payload[5:], key, pipe.derive_iv(name, iv_key)), True


def text_assets(payload: bytes) -> list[tuple[str, bytes]]:
    """Return [(name, raw text bytes), ...] for every TextAsset in the bundle."""
    import UnityPy

    out: list[tuple[str, bytes]] = []
    env = UnityPy.load(payload)
    for obj in env.objects:
        if obj.type.name != "TextAsset":
            continue
        data = obj.read()
        script = getattr(data, "m_Script", None)
        if script is None:
            script = getattr(data, "script", b"")
        if isinstance(script, str):
            script = script.encode("utf-8", "replace")
        out.append((str(getattr(data, "m_Name", "") or ""), script))
    return out


def splice_test(payload: bytes, raw: bytes) -> dict:
    """Can the raw text be replaced with a same-length blob and still load?"""
    result: dict = {"found_at": payload.find(raw), "same_length_ok": False}
    if result["found_at"] < 0 or not raw:
        return result
    needle = b"showGmEntrance"
    at = raw.find(needle)
    if at < 0:
        return result
    patched = raw[:at] + b"showGmEntrancE" + raw[at + len(needle) :]
    if len(patched) != len(raw):
        return result
    candidate = payload[: result["found_at"]] + patched + payload[result["found_at"] + len(raw) :]
    try:
        import UnityPy

        env = UnityPy.load(candidate)
        again = b""
        for obj in env.objects:
            if obj.type.name != "TextAsset":
                continue
            data = obj.read()
            script = getattr(data, "m_Script", None) or getattr(data, "script", b"")
            if isinstance(script, str):
                script = script.encode("utf-8", "replace")
            if script == patched:
                again = script
                break
        result["same_length_ok"] = again == patched
        result["reload_equal"] = again == patched
    except Exception as exc:  # pragma: no cover
        result["reload_error"] = repr(exc)
    return result


# --------------------------------------------------------------------------- #
# 4. metadata strings
# --------------------------------------------------------------------------- #
def metadata_strings(apk_path: str) -> list[str]:
    target = "assets/bin/Data/Managed/Metadata/global-metadata.dat"
    with zipfile.ZipFile(apk_path) as apk:
        if target not in apk.namelist():
            return []
        blob = apk.read(target)
    return [m.decode("ascii") for m in re.findall(rb"[\x20-\x7e]{6,}", blob)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("apks", nargs="?")
    ap.add_argument("--out", default="experiments/feasibility")
    ap.add_argument("--scan-entry", nargs=2, metavar=("APK", "ENTRY"))
    args = ap.parse_args()

    if args.scan_entry:
        print(json.dumps(scan_entry(*args.scan_entry), ensure_ascii=False))
        return 0

    key, key_error = pipe.load_b64_key(os.environ.get("ACTR_MASTER_KEY"), "ACTR_MASTER_KEY", (16, 24, 32))
    iv_key, iv_error = pipe.load_b64_key(os.environ.get("ACTR_IV_MASTER_KEY"), "ACTR_IV_MASTER_KEY", (32,))
    can_decrypt = bool(key and iv_key)

    global _report_file
    os.makedirs(args.out, exist_ok=True)
    _report_file = open(os.path.join(args.out, "report.md"), "w", encoding="utf-8")

    say("# تقرير فحص الجدوى — MNARA (قراءة فقط)")
    say()
    say(f"- الملف: `{os.path.basename(args.apks)}` ({os.path.getsize(args.apks):,} بايت)")
    say(f"- المفاتيح متاحة: {'نعم' if can_decrypt else 'لا'}")
    if key_error:
        say(f"- تحذير: {key_error}")
    if iv_error:
        say(f"- تحذير: {iv_error}")

    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(args.apks) as apks:
        splits = {}
        for info in apks.infolist():
            if info.is_dir() or not info.filename.lower().endswith(".apk"):
                continue
            name = os.path.basename(info.filename)
            path = os.path.join(tmp, name)
            say(f"- استخراج `{name}` ({info.file_size:,} بايت) …")
            with apks.open(info) as src, open(path, "wb") as dst:
                while True:
                    chunk = src.read(1 << 20)
                    if not chunk:
                        break
                    dst.write(chunk)
            splits[name] = path

        # ---------------- signature ----------------
        head("١) التوقيع")
        all_certs: set[str] = set()
        for name, path in splits.items():
            info = apk_signing_info(path)
            certs = info.get("certs", [])
            all_certs.update(certs)
            schemes = ", ".join(info.get("schemes", [])) or "لا يوجد v2/v3"
            v1 = ", ".join(info.get("v1_entries", [])) or "لا يوجد"
            say(f"- `{name}`: مخططات v2/v3 = {schemes} · ملفات v1 = {v1}")
            for cert in certs:
                say(f"  - شهادة sha256: `{cert}`")
            if info.get("error"):
                say(f"  - ملاحظة: {info['error']}")
        say()
        say(f"- عدد الشهادات المختلفة بين الملفات: **{len(all_certs)}**"
            + (" (أي أن الملفات موقّعة بنفس المفتاح)" if len(all_certs) == 1 else " (تحذير: مفاتيح مختلفة)"))

        base_path = next((p for n, p in splits.items() if n == "base.apk"), None)
        strings: list[str] = metadata_strings(base_path) if base_path else []
        say()
        say("### تفاصيل الشهادة")
        for name, path in splits.items():
            info = apk_signing_info(path)
            for der in info.get("ders", [])[:1]:
                say(f"- `{name}`:")
                try:
                    from cryptography import x509
                    from cryptography.hazmat.primitives import hashes

                    cert = x509.load_der_x509_certificate(der)
                    subject = cert.subject.rfc4514_string()
                    issuer = cert.issuer.rfc4514_string()
                    say(f"  - الموضوع: `{subject[:160]}`")
                    say(f"  - المُصدِر: `{issuer[:160]}`")
                    say(f"  - ذاتي التوقيع: {'نعم' if subject == issuer else 'لا'}")
                    try:
                        start = cert.not_valid_before_utc
                        end = cert.not_valid_after_utc
                    except AttributeError:
                        start = cert.not_valid_before
                        end = cert.not_valid_after
                    say(f"  - صلاحية: {start:%Y-%m-%d} → {end:%Y-%m-%d}")
                    say(f"  - md5: `{cert.fingerprint(hashes.MD5()).hex()}`")
                    say(f"  - sha1: `{cert.fingerprint(hashes.SHA1()).hex()}`")
                except Exception as exc:  # pragma: no cover
                    say(f"  - تعذّرت قراءة الشهادة: {exc!r}")
                digest = hashlib.sha256(der).hexdigest()
                variants = {digest, digest.upper()}
                b64 = base64.b64encode(der).decode()
                del b64
                hits = [s_ for s_ in strings if any(v in s_ for v in variants)]
                say(f"  - هل بصمة الشهادة مكتوبة داخل الشيفرة؟ "
                    f"{'نعم، ' + str(len(hits)) + ' إشارة' if hits else 'لا يوجد تطابق حرفي'}")
                for hit in hits[:3]:
                    say(f"    - `{hit[:120]}`")
                break

        # ---------------- YooAsset artefacts ----------------
        head("٢) آثار التحديث عن بُعد (YooAsset)")
        for name, path in splits.items():
            with zipfile.ZipFile(path) as split:
                names = split.namelist()
            hints = [n for n in names if re.search(r"(\.version$|packageversion|packagemanifest|/aa/|^aa/|yoo)", n, re.I)]
            say(f"- `{name}`: {len(names):,} مُدخلًا · مؤشرات تحديث: {len(hints)}")
            for hint in hints[:8]:
                say(f"  - `{hint}`")

        # ---------------- Lua scan ----------------
        head("٣) وضع التشغيل ومستوى التحقق (من نصوص Lua المشحونة)")
        mode_hits: dict[str, int] = {}
        verify_lines: list[str] = []
        sig_lines: list[str] = []
        gm_payload = b""
        gm_name = ""
        scanned = 0
        for name, path in splits.items():
            with zipfile.ZipFile(path) as split:
                entries = [e for e in split.infolist()
                           if os.path.basename(e.filename) in SCAN_BUNDLES]
                for entry in entries:
                    base = os.path.basename(entry.filename)
                    with split.open(entry) as fh:
                        payload = fh.read()
                    payload, _ = decrypt_if_needed(base, payload, key, iv_key)
                    if base == GM_BUNDLE:
                        gm_payload, gm_name = payload, base
                    if not payload.startswith(b"UnityFS"):
                        continue
                    try:
                        assets = text_assets(payload)
                    except Exception as exc:  # pragma: no cover
                        say(f"- تحذير: تعذّر تحميل `{base}`: {exc!r}")
                        continue
                    scanned += 1
                    for asset_name, blob in assets:
                        text = blob.decode("utf-8", "replace")
                        for kw in ("InitOfflinePlayMode", "InitHostPlayMode", "InitEditorSimulateMode"):
                            count = text.count(kw)
                            if count:
                                mode_hits[kw] = mode_hits.get(kw, 0) + count
                        for line in text.splitlines():
                            low = line.lower()
                            if ("verifylevel" in low or "verify_level" in low) and len(verify_lines) < 12:
                                verify_lines.append(f"{base} · {asset_name}: {line.strip()[:160]}")
                            if ("signatureverifier" in low or "getsignature" in low) and len(sig_lines) < 12:
                                sig_lines.append(f"{base} · {asset_name}: {line.strip()[:160]}")
        say(f"- حزم Lua المفحوصة: {scanned}")
        if mode_hits:
            for kw, count in sorted(mode_hits.items()):
                say(f"  - `{kw}`: {count} ذكرًا")
        else:
            say("  - لم يُعثر على استدعاء وضع تشغيل YooAsset في نصوص Lua (قد يكون في C#).")
        if verify_lines:
            say("- أسطر تخصّ مستوى التحقق:")
            for line in verify_lines:
                say(f"  - `{line}`")
        if sig_lines:
            say("- أسطر تخصّ التحقق من التوقيع:")
            for line in sig_lines:
                say(f"  - `{line}`")
        else:
            say("- لا ذكر لـ`SignatureVerifier` في نصوص Lua → الفحص (إن وُجد) في طبقة C#.")

        # ---------------- GM bundle storage ----------------
        head("٤) تخزين حزمة GM")
        if not gm_payload:
            say("- **لم يتم العثور على حزمة GM** — لا يمكن تقييم التخزين.")
        else:
            info = unityfs_header(gm_payload)
            say(f"- الحزمة: `{gm_name}` · {len(gm_payload):,} بايت بعد فك ACTR")
            if info.get("is_unityfs"):
                say(f"- إصدار UnityFS: {info['format_version']} · Unity: {info['unity_version']}")
                say(f"- نوع الضغط على مستوى الملف: **{info['compression']}** (flags=0x{info['flags']:x})")
                say(f"- بلوكات المعلومات: مضغوطة {info['blocks_info_compressed']:,} / أصلية "
                    f"{info['blocks_info_uncompressed']:,} · بداية البيانات: {info['data_start']}")
            else:
                say(f"- ليست UnityFS: `{info['magic']}`")
            try:
                assets = text_assets(gm_payload)
                say(f"- نصوص داخل الحزمة: {len(assets)}")
                names = [n for n, _ in assets]
                target = next((n for n in names if "GMController" in n), "")
                say(f"- هل توجد وحدة `GMController`؟ {'نعم: ' + target if target else 'لا'}")
                raw = next((blob for n, blob in assets if n == target), b"")
                if raw:
                    say(f"- حجم نص `GMController`: {len(raw):,} بايت")
                    result = splice_test(gm_payload, raw)
                    say(f"- بحث البايتات الخام داخل الحزمة: العثور عند الإزاحة "
                        f"{result['found_at']}" + (" (نص غير مضغوط ⇒ اللصق ممكن نظريًا)" if result["found_at"] >= 0
                                                   else " (غير موجود خامًا ⇒ مضغوط أو مُعاد ترميزه)"))
                    if result["found_at"] >= 0:
                        ok = result.get("same_length_ok")
                        say(f"- اختبار اللصق بنفس الطول (في الذاكرة فقط): "
                            f"{'**نجح** — الحزمة تُحمّل بعد الاستبدال' if ok else 'فشل'}")
            except Exception as exc:  # pragma: no cover
                say(f"- تعذّر تحليل نصوص الحزمة: {exc!r}")

        # ---------------- metadata strings ----------------
        head("٥) آثار التحقق من التوقيع داخل الشيفرة (C#/il2cpp)")
        if base_path:
            say(f"- عدد السلاسل في global-metadata: {len(strings):,}")
            for term in ("[SignatureVerifier]", "actual sha256", "expected sha256", "FileVerifyLevel", "PackageHash"):
                relevant = [s_ for s_ in strings if term.lower() in s_.lower()]
                say(f"- سلاسل تحتوي `{term}`: {len(relevant)}")
                for hit in relevant[:6]:
                    say(f"  - `{hit[:200]}`")
            seen = set()
            for term in KEYWORDS:
                hits = [s for s in strings if term.lower() in s.lower()]
                if hits:
                    uniq = []
                    for s in hits:
                        if s not in uniq:
                            uniq.append(s)
                        if len(uniq) >= 4:
                            break
                    say(f"- `{term}`: {len(hits)} إشارة · أمثلة: " + " · ".join(f"`{s[:90]}`" for s in uniq))
                    seen.add(term)
            hex64 = sorted({s for s in strings if re.fullmatch(r"[0-9a-fA-F]{64}", s)})
            if hex64:
                say(f"- بصمات sha256 ثابتة داخل الشيفرة: {len(hex64)}")
                for value in hex64[:6]:
                    matched = value.lower() in {c.lower() for c in all_certs}
                    say(f"  - `{value}`" + (" ← **يطابق شهادة التوقيع**" if matched else ""))
        else:
            say("- لم يُعثر على `base.apk`.")

        # ---------------- package layout + manifest ----------------
        head("٦) حزمة YooAsset: الملفات الإدارية وبصمات الحزم")
        pad_path = next((p for n, p in splits.items() if n == "split_pad_sy.apk"), None)
        if pad_path:
            with zipfile.ZipFile(pad_path) as split:
                infos = [e for e in split.infolist() if not e.is_dir()]
            yoo = [e for e in infos if e.filename.startswith("assets/yoo/")]
            meta = [e for e in yoo if not e.filename.lower().endswith(".bundle")]
            say(f"- ملفات تحت `assets/yoo/`: {len(yoo):,} (منها {len(meta)} غير حزمة)")
            for info in meta[:20]:
                say(f"  - `{info.filename}` ({info.file_size:,} بايت)")
            versions = [e for e in infos if e.filename.lower().endswith(".version")]
            for info in versions:
                try:
                    text = read_entry(pad_path, info.filename).decode("utf-8", "replace")[:200]
                    say(f"  - محتوى `{os.path.basename(info.filename)}`: `{text}`")
                except Exception as exc:  # pragma: no cover
                    say(f"  - تعذّر قراءة `{info.filename}`: {exc!r}")

            for info in infos:
                if info.filename.lower().endswith(".hash"):
                    try:
                        say(f"  - محتوى `{os.path.basename(info.filename)}`: "
                            f"`{read_entry(pad_path, info.filename)[:64]!r}`")
                    except Exception:  # pragma: no cover
                        pass

            candidates = [e for e in infos
                          if re.search(r"(manifest|\.bytes$)", e.filename, re.I)
                          and not e.filename.lower().endswith((".bundle", ".assets"))]
            say(f"- مرشّحات المانيفست: {len(candidates)}")
            gm_entry = next((e for e in infos if os.path.basename(e.filename) == GM_BUNDLE), None)
            gm_raw = read_entry(pad_path, gm_entry.filename) if gm_entry else b""
            say(f"- حزمة GM داخل الأرشيف: {len(gm_raw):,} بايت (مشفّرة: "
                f"{'نعم' if gm_raw.startswith(pipe.ACTR_MAGIC) else 'لا'})")

            for cand in candidates[:4]:
                say(f"- بدء فحص المرشّح `{cand.filename}` ({cand.file_size:,} بايت)")
                try:
                    blob, note = manifest_blob(pad_path, cand.filename, key, iv_key)
                except BaseException as exc:  # pragma: no cover
                    say(f"- `{cand.filename}`: تعذّرت القراءة ({exc!r})")
                    continue
                raw_cand = read_entry(pad_path, cand.filename)
                say(f"- `{cand.filename}` ({note}) · خام {len(raw_cand):,} بايت · أول 24 بايت: "
                    f"`{raw_cand[:24].hex()}`")
                say(f"  - محتوى المانيفست بعد المعالجة: {len(blob):,} بايت")
                say(f"  - يحتوي اسم حزمة GM؟ {'نعم' if b'features_gm' in blob else 'لا'}")
                if not gm_raw or b"features_gm" not in blob:
                    continue
                md5_enc = hashlib.md5(gm_raw).hexdigest()
                gm_dec, _ = decrypt_if_needed(GM_BUNDLE, gm_raw, key, iv_key)
                md5_dec = hashlib.md5(gm_dec).hexdigest()
                crc_enc = format(zlib.crc32(gm_raw) & 0xFFFFFFFF, "08x")
                crc_dec = format(zlib.crc32(gm_dec) & 0xFFFFFFFF, "08x")
                at = blob.find(b"features_gm")
                window = blob[max(0, at - 96) : at + 160]
                say(f"  - md5 (المشفّر): `{md5_enc}` · md5 (المفكوك): `{md5_dec}`")
                say(f"  - crc32 (المشفّر): `{crc_enc}` · crc32 (المفكوك): `{crc_dec}`")
                for label, value in (("md5 المشفّر", md5_enc), ("md5 المفكوك", md5_dec),
                                     ("crc32 المشفّر", crc_enc), ("crc32 المفكوك", crc_dec)):
                    seen_upper = value.upper().encode() in blob
                    seen_lower = value.lower().encode() in blob
                    say(f"  - هل يظهر {label} في المانيفست؟ {'نعم' if (seen_upper or seen_lower) else 'لا'}")
                say(f"  - نافذة حول اسم الحزمة داخل المانيفست: `{window[:220]!r}`")

        # ---------------- where does the expected signature come from? ----------------
        head("٧) من أين يأتي التوقيع المتوقَّع؟ وهل يُفرَض فحص الحزمة؟")
        if base_path and all_certs:
            digests = {c.lower() for c in all_certs}
            b64s = set()
            for name, path in splits.items():
                info = apk_signing_info(path)
                for der in info.get("ders", [])[:1]:
                    b64s.add(base64.b64encode(der).decode())
            hits = []
            for name, path in splits.items():
                with zipfile.ZipFile(path) as split:
                    infos = [e for e in split.infolist() if not e.is_dir()]
                for entry in infos:
                    if entry.file_size > (3 << 20) or entry.filename.lower().endswith((".bundle", ".assets", ".unity3d")):
                        continue
                    try:
                        with zipfile.ZipFile(path) as split:
                            blob = split.read(entry)
                    except Exception:
                        continue
                    low = blob.lower()
                    if any(d.encode() in low for d in digests):
                        hits.append((name, entry.filename, "sha256 hex"))
                    elif any(b.encode() in blob for b in b64s):
                        hits.append((name, entry.filename, "base64 DER"))
            say(f"- ملفات تحتوي بصمة الشهادة (بحث في كل الملفات الصغيرة غير الحزم): "
                f"{'لا شيء' if not hits else str(len(hits)) + ' ملف'}")
            for hit in hits[:10]:
                say(f"  - `{hit[0]}` / `{hit[1]}` ({hit[2]})")

            interesting = [s_ for s_ in strings if "ignature" in s_ and len(s_) > 40]
            uniq = []
            for item in interesting:
                if item not in uniq:
                    uniq.append(item)
            say(f"- سلاسل مطوّلة تخصّ التوقيع: {len(uniq)}")
            for item in uniq[:6]:
                say(f"  - `{item[:400]}`")
            for term in ("PackageHash", "EVerifyResult", "GetBuildinPackageHashFilePath", "debuggable"):
                picked = [s_ for s_ in strings if term in s_]
                say(f"- `{term}`: {len(picked)} سلسلة")
                for item in picked[:5]:
                    say(f"  - `{item[:300]}`")

        # ---------------- manifest hash file semantics ----------------
        head("٨) هل ملف `.hash` قابل لإعادة الحساب؟")
        pad_path2 = next((p for n, p in splits.items() if n == "split_pad_sy.apk"), None)
        if pad_path2:
            names = []
            with zipfile.ZipFile(pad_path2) as split:
                names = [e.filename for e in split.infolist() if e.filename.endswith(".hash")]
            for name in names:
                stored = read_entry(pad_path2, name).strip()
                manifest_name = name.replace(".hash", ".bytes")
                try:
                    blob = read_entry(pad_path2, manifest_name)
                except Exception:
                    say(f"- `{name}`: لا يوجد `{manifest_name}`")
                    continue
                crc = format(zlib.crc32(blob) & 0xFFFFFFFF, "08x")
                say(f"- `{os.path.basename(name)}` = `{stored.decode('ascii', 'replace')}` · "
                    f"crc32 للمانيفست = `{crc}` · متطابق: {'نعم' if stored.decode('ascii', 'replace').strip().lower() == crc else 'لا'}")

        # ---------------- data.unity3d + YooAsset settings ----------------
        head("٩) محتوى `data.unity3d` وإعدادات YooAsset")
        if base_path:
            try:
                with zipfile.ZipFile(base_path) as split:
                    names = [n for n in split.namelist() if n.endswith((".unity3d", ".bundle", ".assets"))]
                    entry = next((n for n in names if n.endswith("data.unity3d")), names[0] if names else None)
                    payload = split.read(entry) if entry else b""
                payload, enc = decrypt_if_needed(os.path.basename(entry or "data.unity3d"), payload, key, iv_key)
                say(f"- المُدخل: `{entry}` · {len(payload):,} بايت · مشفّر: {'نعم' if enc else 'لا'}")
                hit_urls = sorted({m.decode("ascii", "replace") for m in re.findall(rb"https?://[\x21-\x7e]{6,90}", payload)})
                say(f"- روابط http داخل الحزمة: {len(hit_urls)}")
                for url in hit_urls[:8]:
                    say(f"  - `{url[:110]}`")
                if payload.startswith(b"UnityFS"):
                    info = unityfs_header(payload)
                    say(f"- UnityFS {info['format_version']} · ضغط {info['compression']}")
                    assets = text_assets(payload)
                    say(f"- نصوص: {len(assets)}")
                    for asset_name, blob in assets[:20]:
                        text = blob[:400].decode("utf-8", "replace").replace("\n", " ")
                        say(f"  - `{asset_name}` ({len(blob)} بايت): `{text[:180]}`")
                    joined = b"\n".join(blob for _n, blob in assets)
                    for term in (b"OfflinePlayMode", b"HostPlayMode", b"StreamingAssets",
                                 b"persistentDataPath", b"yoo", b"DefaultPackage"):
                        say(f"  - ذكر `{term.decode()}` في نصوص الحزمة: {joined.count(term)}")
            except BaseException as exc:  # pragma: no cover
                say(f"- تعذّر تحليل `data.unity3d`: {exc!r}")

        # ---------------- full Lua scan (risky, so it runs last) ----------------
        head("١٠) مسح نصوص Lua: أي مسار تحميل خارجي؟")
        counts = {t: 0 for t in LUA_TERMS}
        samples: dict[str, list[str]] = {t: [] for t in LUA_TERMS}
        lua_total = 0
        lua_files = 0
        crashed = 0
        for name, path in splits.items():
            with zipfile.ZipFile(path) as split:
                entries = [e.filename for e in split.infolist()
                           if e.filename.lower().endswith(".bundle")
                           and os.path.basename(e.filename).startswith("firstpkg_lua_scripts")]
            say(f"- في `{name}`: {len(entries)} حزمة Lua")
            for entry_name in entries:
                try:
                    proc = subprocess.run(
                        [sys.executable, os.path.abspath(__file__), "--scan-entry", path, entry_name],
                        capture_output=True, text=True, timeout=180,
                        env={**os.environ, "PYTHONUNBUFFERED": "1"},
                    )
                except BaseException:
                    crashed += 1
                    continue
                payload_line = next((l for l in proc.stdout.splitlines() if l.startswith("{")), "")
                if proc.returncode != 0 or not payload_line:
                    crashed += 1
                    continue
                try:
                    data = json.loads(payload_line)
                except BaseException:
                    crashed += 1
                    continue
                if data.get("error"):
                    continue
                lua_total += 1
                lua_files += int(data.get("assets", 0))
                for term, lines in (data.get("hits") or {}).items():
                    counts[term] = counts.get(term, 0) + 1
                    for line in lines:
                        if len(samples.setdefault(term, [])) < 3:
                            samples[term].append(line)
        say(f"- حزم Lua المقروءة: {lua_total} · وحدات نصية: {lua_files} · حزم متعذّرة: {crashed}")
        for term in LUA_TERMS:
            if counts.get(term):
                say(f"  - `{term}`: {counts[term]} حزمة")
                for sample in samples.get(term, []):
                    say(f"    - {sample}")

    # ---------------- verdict ----------------
    head("١١) الخلاصة")
    say("- هذا الفحص لم يعدّل أي ملف من اللعبة، ولم يفكّ تغليفًا، ولم يوقّع شيئًا.")
    say("- النتائج أعلاه هي الحدّ الأقصى لما يمكن قوله من الملفات نفسها.")

    out_path = os.path.join(args.out, "report.md")
    if _report_file is not None:
        _report_file.close()
    print(f"\n[feasibility] report written to {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    import traceback

    try:
        code = main()
    except BaseException:
        traceback.print_exc()
        say()
        say("### توقف الفحص بسبب خطأ")
        say("```")
        say(traceback.format_exc()[-3000:])
        say("```")
        if _report_file is not None:
            _report_file.close()
        code = 0
    raise SystemExit(code)
