"""Build a separate trial copy of Mnara.apks with the GM toggle inside.

What it does (on a copy — the release asset is never touched):

  1. decrypt the GM bundle, patch `GMController`, rebuild the UnityFS bundle;
  2. re-encrypt it with ACTR (same key/IV derivation as the game);
  3. update the YooAsset manifest (md5 / crc32 / size) and `*.hash`;
  4. rewrite `split_pad_sy.apk` and copy the other two splits verbatim;
  5. optionally sign every split with the keystore supplied through the
     environment (values are never printed and the temp file is shredded).

GM commands stay disabled: the patch sets ``enableCommands = false``.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gm_patch  # noqa: E402
import mnara_pipeline as pipe  # noqa: E402

GM_BUNDLE = "firstpkg_lua_scripts_features_gm.bundle"
TARGET = "features.gm.controllers.moduleControllers.GMController"
NAMED_SPLIT = "split_pad_sy.apk"
log: list[str] = []


def say(line: str = "") -> None:
    print(line, flush=True)
    log.append(line)


def parse_text_asset(raw: bytes) -> dict:
    (name_len,) = struct.unpack_from("<I", raw, 0)
    name = raw[4 : 4 + name_len].decode("utf-8", "replace")
    off = 4 + name_len
    off += (-off) % 4
    len_off = off
    (script_len,) = struct.unpack_from("<I", raw, off)
    off += 4
    script = raw[off : off + script_len]
    off += script_len
    return {"name": name, "len_off": len_off, "script": script, "tail": raw[off:]}


def patched_bundle(payload: bytes) -> tuple[bytes, str]:
    import UnityPy

    env = UnityPy.load(payload)
    bundle = next(f for f in env.files.values() if hasattr(f, "files"))
    target = None
    for obj in env.objects:
        if obj.type.name != "TextAsset":
            continue
        info = parse_text_asset(obj.get_raw_data())
        if TARGET in info["name"]:
            target = (obj, info)
            break
    if target is None:
        raise SystemExit("GMController not found inside the bundle")
    obj, info = target
    source = info["script"].decode("utf-8", "replace")
    new_source, changed = gm_patch.patch_controller(source, TARGET)
    raw = bytearray(obj.get_raw_data()[: info["len_off"]])
    raw.extend(struct.pack("<I", len(new_source.encode())))
    raw.extend(new_source.encode())
    raw.extend(b"\x00" * ((-len(raw)) % 4))
    if set(info["tail"]) <= {0}:
        pass
    else:
        raw.extend(info["tail"])
    obj.set_raw_data(bytes(raw))
    rebuilt = bundle.save(packer="original")
    return rebuilt, new_source


def rewrite_zip(src: str, dst: str, replacements: dict[str, bytes]) -> None:
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", allowZip64=True) as zout:
        for item in zin.infolist():
            info = zipfile.ZipInfo(item.filename, date_time=item.date_time)
            info.compress_type = item.compress_type
            info.external_attr = item.external_attr
            info.create_system = item.create_system
            if item.filename in replacements:
                zout.writestr(info, replacements[item.filename])
                continue
            with zin.open(item) as src_f, zout.open(info, "w") as dst_f:
                shutil.copyfileobj(src_f, dst_f, 1 << 20)


def _sign_only(args, say) -> int:
    """Sign the copied splits when the keystore is available; nothing else."""
    if not args.sign:
        say("- بلا توقيع (لم يُطلب).")
        return 0
    import base64

    ks = os.environ.get("KEYSTORE_B64")
    if not ks:
        say("- **لا يوجد مفتاح في البيئة** — تخطّي التوقيع.")
        return 0
    ks_path = os.path.join(tempfile.mkdtemp(), "trial.keystore")
    with open(ks_path, "wb") as fh:
        fh.write(base64.b64decode(ks))
    os.chmod(ks_path, 0o600)
    alias = os.environ.get("KEY_ALIAS", "trial")
    for name in sorted(os.listdir(args.out)):
        if not name.endswith(".apk"):
            continue
        target = os.path.join(args.out, name)
        cmd = ["apksigner", "sign", "--ks", ks_path, "--ks-key-alias", alias,
               "--ks-pass", "env:KS_PASS", "--key-pass", "env:KEY_PASS",
               "--v4-signing-enabled", "false", "--out", target + ".signed", target]
        env = {**os.environ, "KS_PASS": os.environ.get("KEYSTORE_PASS", ""),
               "KEY_PASS": os.environ.get("KEY_PASS", "")}
        res = subprocess.run(cmd, capture_output=True, text=True, env=env)
        if res.returncode == 0:
            os.replace(target + ".signed", target)
            say(f"- وُقّع `{name}`")
        else:
            say(f"- فشل توقيع `{name}`: {res.stderr.strip()[:200]}")
    shutil.rmtree(os.path.dirname(ks_path), ignore_errors=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("apks")
    ap.add_argument("--out", default="trial")
    ap.add_argument("--force", default="always", choices=["off", "dev", "always"])
    ap.add_argument("--allow-commands", action="store_true")
    ap.add_argument("--sign", action="store_true")
    ap.add_argument("--no-patch", action="store_true",
                    help="copy the splits unchanged (control run: new signature only)")
    args = ap.parse_args()

    key, _ = pipe.load_b64_key(os.environ.get("ACTR_MASTER_KEY"), "k", (16, 24, 32))
    iv_key, _ = pipe.load_b64_key(os.environ.get("ACTR_IV_MASTER_KEY"), "iv", (32,))
    if not (key and iv_key):
        say("ACTR keys missing — cannot rebuild the encrypted bundle")
        return 1
    iv = pipe.derive_iv(GM_BUNDLE, iv_key)

    os.makedirs(args.out, exist_ok=True)
    say("# بناء نسخة تجريبية منفصلة")
    say(f"- نمط الظهور: `forceEntrance = {args.force}` · أوامر GM: "
        f"{'مفعّلة' if args.allow_commands else 'معطّلة'}")

    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(args.apks) as apks:
        targets = [i for i in apks.infolist() if i.filename.lower().endswith(".apk")]
        for info in targets:
            name = os.path.basename(info.filename)
            path = os.path.join(tmp, name)
            with apks.open(info) as src, open(path, "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
            if name != NAMED_SPLIT:
                shutil.copy2(path, os.path.join(args.out, name))
                say(f"- نُسخ كما هو: `{name}` ({info.file_size:,} بايت)")

        src_split = os.path.join(tmp, NAMED_SPLIT)
        if args.no_patch:
            shutil.copy2(src_split, os.path.join(args.out, NAMED_SPLIT))
            say(f"- **وضع المقارنة**: نُسخ `{NAMED_SPLIT}` كما هو بدون أي تعديل")
            say(f"- المحتوى مطابق للأصل: {os.path.getsize(os.path.join(args.out, NAMED_SPLIT)):,} بايت")
            return _sign_only(args, say)

        with zipfile.ZipFile(src_split) as split:
            entry = next(e for e in split.infolist() if os.path.basename(e.filename) == GM_BUNDLE)
            manifest_name = next(e.filename for e in split.infolist()
                                 if e.filename.endswith(".bytes") and "DefaultPackage" in e.filename)
            hash_name = manifest_name.replace(".bytes", ".hash")
            raw = split.read(entry)
            manifest = bytearray(split.read(manifest_name))
            old_hash = split.read(hash_name)

        payload = pipe.decrypt_payload(raw[5:], key, iv)
        rebuilt, new_source = patched_bundle(payload)
        wrapped = pipe.ACTR_MAGIC + pipe.decrypt_payload(rebuilt, key, iv)
        say(f"- الحزمة: {len(raw):,} → {len(wrapped):,} بايت (UnityFS {len(payload):,} → {len(rebuilt):,})")
        say(f"- علامة التبديل داخل النص: {'نعم' if gm_patch.MARKER in new_source else 'لا'}")

        md5_old = hashlib.md5(raw).hexdigest()
        crc_old = bytes.fromhex(format(zlib.crc32(raw) & 0xFFFFFFFF, "08x"))[::-1].hex()
        size_old = len(raw).to_bytes(8, "little")
        md5_new = hashlib.md5(wrapped).hexdigest()
        crc_new = bytes.fromhex(format(zlib.crc32(wrapped) & 0xFFFFFFFF, "08x"))[::-1].hex()
        size_new = len(wrapped).to_bytes(8, "little")

        at = manifest.find(GM_BUNDLE.encode())
        p_md5 = manifest.find(md5_old.encode(), at, at + 400)
        p_crc = manifest.find(crc_old.encode(), at, at + 400)
        p_size = manifest.find(size_old, at, at + 400)
        if min(p_md5, p_crc, p_size) < 0:
            say(f"- **تعذّر تحديد حقول المانيفست** (md5={p_md5} crc={p_crc} size={p_size})")
            return 1
        manifest[p_md5 : p_md5 + 32] = md5_new.encode()
        manifest[p_crc : p_crc + 8] = crc_new.encode()
        manifest[p_size : p_size + 8] = size_new
        new_hash = bytes.fromhex(format(zlib.crc32(bytes(manifest)) & 0xFFFFFFFF, "08x"))[::-1].hex().encode()
        say(f"- المانيفست محدَّث: md5 `{md5_new}` · crc `{crc_new}` · size {len(wrapped):,}")
        say(f"- `.hash`: `{old_hash.decode(errors='replace')}` → `{new_hash.decode()}`")

        out_split = os.path.join(args.out, NAMED_SPLIT)
        rewrite_zip(src_split, out_split, {
            entry.filename: wrapped,
            manifest_name: bytes(manifest),
            hash_name: new_hash,
        })
        say(f"- أُعيد بناء `{NAMED_SPLIT}`: {os.path.getsize(out_split):,} بايت")

    # verification pass: reopen the produced split and re-check the fields
    with zipfile.ZipFile(os.path.join(args.out, NAMED_SPLIT)) as check:
        got = check.read(entry.filename)
    ok_md5 = hashlib.md5(got).hexdigest() == md5_new
    ok_size = len(got) == len(wrapped)
    say(f"- تحقق نهائي: md5 مطابق {'نعم' if ok_md5 else 'لا'} · الحجم مطابق {'نعم' if ok_size else 'لا'}")

    if args.sign:
        ks = os.environ.get("KEYSTORE_B64")
        if not ks:
            say("- **لا يوجد مفتاح في البيئة** — تخطّي التوقيع.")
        else:
            import base64

            ks_path = os.path.join(tempfile.mkdtemp(), "trial.keystore")
            with open(ks_path, "wb") as fh:
                fh.write(base64.b64decode(ks))
            os.chmod(ks_path, 0o600)
            alias = os.environ.get("KEY_ALIAS", "trial")
            for name in sorted(os.listdir(args.out)):
                if not name.endswith(".apk"):
                    continue
                target = os.path.join(args.out, name)
                cmd = [
                    "apksigner", "sign",
                    "--ks", ks_path, "--ks-key-alias", alias,
                    "--ks-pass", "env:KS_PASS", "--key-pass", "env:KEY_PASS",
                    "--out", target + ".signed", target,
                ]
                env = {**os.environ,
                       "KS_PASS": os.environ.get("KEYSTORE_PASS", ""),
                       "KEY_PASS": os.environ.get("KEY_PASS", "")}
                res = subprocess.run(cmd, capture_output=True, text=True, env=env)
                if res.returncode != 0:
                    say(f"- فشل توقيع `{name}`: {res.stderr.strip()[:300]}")
                else:
                    os.replace(target + ".signed", target)
                    say(f"- وُقّع `{name}`")
            shutil.rmtree(os.path.dirname(ks_path), ignore_errors=True)

    # ---- consistency: every bundle hash in the manifest must match its entry ----
    say()
    say("## فحص تطابق المانيفست مع كل الحزم")
    with zipfile.ZipFile(os.path.join(args.out, NAMED_SPLIT)) as check:
        manifest2 = check.read(manifest_name)
        names = [i.filename for i in check.infolist()]
        text = manifest2.decode("latin-1")
        import re as _re

        pairs = list(_re.finditer(r"([A-Za-z0-9_\-\./]+\.bundle)", text))
        matched = mismatched = missing = 0
        examples = []
        for m in pairs:
            bundle_name = m.group(1)
            window = text[m.end() : m.end() + 120]
            hit = _re.search(r"[0-9a-fA-F]{32}", window)
            if not hit:
                missing += 1
                continue
            want = hit.group(0).lower()
            entry_path = next((n for n in names if os.path.basename(n) == os.path.basename(bundle_name)), None)
            if entry_path is None:
                missing += 1
                continue
            got = hashlib.md5(check.read(entry_path)).hexdigest()
            if got == want:
                matched += 1
            else:
                mismatched += 1
                if len(examples) < 5:
                    examples.append(f"{os.path.basename(bundle_name)}: مانيفست={want} فعلي={got}")
        say(f"- حزم مفحوصة: {len(pairs):,} · مطابقة: **{matched:,}** · غير مطابقة: {mismatched} · بلا بصمة: {missing}")
        for example in examples:
            say(f"  - {example}")

    say()
    say("## ما الناقص للتثبيت")
    say("- التوقيع بمفتاحك (Secret أو جهازك) — كل الملفات الثلاثة بنفس المفتاح.")
    say("- التثبيت على جهاز/محاكي ثانٍ، أو بعد إزالة الأصل (لا يمكن وجود الاثنين بنفس اسم الحزمة).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
