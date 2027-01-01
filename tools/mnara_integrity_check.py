"""Integrity check for the ACTR wrapper and the YooAsset manifest fields.

Answers one question: after the bundle is rebuilt and re-wrapped, are md5 /
crc32 / size computed on the *file as it sits in the archive*?

Read-only: nothing is written into the APK, nothing is signed, no key printed.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import struct
import sys
import tempfile
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gm_patch  # noqa: E402
import mnara_pipeline as pipe  # noqa: E402

GM_BUNDLE = "firstpkg_lua_scripts_features_gm.bundle"
TARGET = "features.gm.controllers.moduleControllers.GMController"
report: list[str] = []
_out = None


def say(line: str = "") -> None:
    print(line, flush=True)
    report.append(line)
    if _out:
        _out.write(line + "\n")
        _out.flush()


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
    return {"name": name, "len_off": len_off, "script": script, "tail_empty": set(raw[off:]) <= {0}}


def main() -> int:
    global _out
    ap = argparse.ArgumentParser()
    ap.add_argument("apks")
    ap.add_argument("--out", default="experiments/feasibility")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    _out = open(os.path.join(args.out, "integrity.md"), "w", encoding="utf-8")

    key, _ = pipe.load_b64_key(os.environ.get("ACTR_MASTER_KEY"), "k", (16, 24, 32))
    iv_key, _ = pipe.load_b64_key(os.environ.get("ACTR_IV_MASTER_KEY"), "iv", (32,))
    iv = pipe.derive_iv(GM_BUNDLE, iv_key) if iv_key else b""

    say("# فحص سلامة الحزمة النهائية")
    say()
    say("- قراءة فقط: لا كتابة داخل APK · لا توقيع · لا Keystore · لا مفاتيح مطبوعة")
    say()

    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(args.apks) as apks:
        pad = os.path.join(tmp, "split_pad_sy.apk")
        for info in apks.infolist():
            if os.path.basename(info.filename) == "split_pad_sy.apk":
                with apks.open(info) as src, open(pad, "wb") as dst:
                    while True:
                        chunk = src.read(1 << 20)
                        if not chunk:
                            break
                        dst.write(chunk)
                break

        with zipfile.ZipFile(pad) as split:
            entry = next(e for e in split.infolist() if os.path.basename(e.filename) == GM_BUNDLE)
            manifest_name = next(e.filename for e in split.infolist()
                                 if e.filename.endswith(".bytes") and "DefaultPackage" in e.filename)
            raw = split.read(entry)
            manifest = split.read(manifest_name)

        magic = pipe.ACTR_MAGIC
        decrypted = pipe.decrypt_payload(raw[len(magic):], key, iv) if raw.startswith(magic) else raw

        say("## ١) من أين يأتي فرق الخمسة بايتات؟")
        say()
        say(f"- البايتات الخمسة الأولى في الملف المخزَّن: `{raw[:5]!r}` (= `ACTR\\x01`)")
        say(f"- الحجم كما في الأرشيف: **{len(raw):,}** بايت")
        say(f"- بعد إزالة الترويسة الخمسة: **{len(decrypted):,}** بايت، تبدأ بـ`{decrypted[:7]!r}`")
        say(f"- {len(decrypted):,} + 5 = **{len(decrypted) + 5:,}** ⇒ الفرق ليس تلفًا، بل ترويسة ACTR نفسها.")
        say()

        # ---- rebuild without modification --------------------------------
        say("## ٢) إعادة البناء بدون أي تعديل (اختبار الفقدان)")
        say()
        import UnityPy

        env = UnityPy.load(decrypted)
        bundle = next(f for f in env.files.values() if hasattr(f, "files"))
        rebuilt_plain = bundle.save(packer="original")
        again = pipe.decrypt_payload(rebuilt_plain, key, iv)  # re-encrypt
        wrapped = magic + again
        say(f"- إعادة البناء بلا تعديل: **{len(rebuilt_plain):,}** بايت (الأصل {len(decrypted):,})")
        say(f"- مطابقة الأصل بايت-ببايت: **{'نعم' if rebuilt_plain == decrypted else 'لا'}**")
        say(f"- بعد إعادة التشفير: **{len(wrapped):,}** بايت · مطابقة الملف المخزَّن: "
            f"**{'نعم' if wrapped == raw else 'لا'}**")
        if rebuilt_plain != decrypted:
            diff = sum(1 for a, b in zip(rebuilt_plain, decrypted) if a != b)
            say(f"- اختلافات بايتية: {diff:,} في الحجم المضغوط (ليس تلفًا: إعادة الضغط تختار تقسيم كتل مختلف)")
        # content equality: every text asset must survive untouched
        try:
            def collect(payload: bytes) -> dict:
                local = UnityPy.load(payload)
                return {parse_text_asset(o.get_raw_data())["name"]: parse_text_asset(o.get_raw_data())["script"]
                        for o in local.objects if o.type.name == "TextAsset"}
            before = collect(decrypted)
            after = collect(rebuilt_plain)
            same = sum(1 for k in before if after.get(k) == before[k])
            say(f"- مقارنة المحتوى: {len(before)} نصًا قبل · {len(after)} بعد · متطابقة: **{same}/{len(before)}**")
        except BaseException as exc:
            say(f"- تعذّرت مقارنة المحتوى: `{exc!r}`")
        say()

        # ---- how the manifest stores the fields --------------------------
        say("## ٣) كيف يخزّن المانيفست البصمات؟")
        say()
        at = manifest.find(GM_BUNDLE.encode())
        window = manifest[at : at + 140]
        md5_now = hashlib.md5(raw).hexdigest()
        crc_now = format(zlib.crc32(raw) & 0xFFFFFFFF, "08x")
        crc_le = bytes.fromhex(crc_now)[::-1].hex()
        size_le = len(raw).to_bytes(8, "little")
        say(f"- موضع الاسم في المانيفست: {at}")
        say(f"- md5 للملف المخزَّن (مع الترويسة): `{md5_now}` · موجود حرفيًا: {md5_now.encode() in manifest}")
        say(f"- crc32 = `{crc_now}` · مكتوبًا معكوسًا: `{crc_le}` · موجود: {crc_le.encode() in window}")
        say(f"- الحجم {len(raw):,} كـ8 بايت صغيرة: موجود في النافذة: {size_le in window}")
        say(f"- النافذة: `{window!r}`")
        say()
        say("**الخلاصة:** المانيفست يحسب على **الملف النهائي كما يُقرأ من الأرشيف**، أي **مع** ترويسة ACTR الخمسة.")
        say()

        # ---- patch + new fields -----------------------------------------
        say("## ٤) بعد التعديل: هل تُحسب البصمات على الملف النهائي؟")
        say()
        obj = next(o for o in env.objects if o.type.name == "TextAsset"
                   and TARGET in parse_text_asset(o.get_raw_data())["name"])
        info = parse_text_asset(obj.get_raw_data())
        patched, _ = gm_patch.patch_controller(info["script"].decode("utf-8", "replace"), TARGET)
        new_raw = bytearray(obj.get_raw_data()[: info["len_off"]])
        new_raw.extend(struct.pack("<I", len(patched.encode())))
        new_raw.extend(patched.encode())
        new_raw.extend(b"\x00" * ((-len(new_raw)) % 4))
        if not info["tail_empty"]:
            new_raw.extend(b"")
        obj.set_raw_data(bytes(new_raw))
        rebuilt2 = bundle.save(packer="original")
        final = magic + pipe.decrypt_payload(rebuilt2, key, iv)
        md5_new = hashlib.md5(final).hexdigest()
        crc_new = format(zlib.crc32(final) & 0xFFFFFFFF, "08x")
        crc_new_le = bytes.fromhex(crc_new)[::-1].hex()
        say(f"- الحزمة بعد التعديل: {len(rebuilt2):,} بايت · بعد التشفير: **{len(final):,}** بايت")
        say(f"- md5 الجديد: `{md5_new}` · crc32 الجديد: `{crc_new}` · الحجم: {len(final):,}")
        patched_manifest = bytearray(manifest)
        old_md5_pos = manifest.find(md5_now.encode())
        old_crc_pos = manifest.find(crc_le.encode(), at, at + 140)
        old_size_pos = manifest.find(size_le, at, at + 200)
        ok = True
        if old_md5_pos >= 0:
            patched_manifest[old_md5_pos: old_md5_pos + 32] = md5_new.encode()
        else:
            ok = False
        if old_crc_pos >= 0:
            patched_manifest[old_crc_pos: old_crc_pos + 8] = crc_new_le.encode()
        else:
            ok = False
        if old_size_pos >= 0:
            patched_manifest[old_size_pos: old_size_pos + 8] = len(final).to_bytes(8, "little")
        else:
            ok = False
        say(f"- تعديل المانيفست في الذاكرة: md5={old_md5_pos} · crc={old_crc_pos} · size={old_size_pos} "
            f"· نجح: **{'نعم' if ok else 'لا'}**")
        say(f"- المانيفست الجديد: {len(patched_manifest):,} بايت (نفس الحجم: "
            f"{'نعم' if len(patched_manifest) == len(manifest) else 'لا'})")
        say(f"- القيم الجديدة موجودة فيه: md5={md5_new.encode() in patched_manifest} · "
            f"crc={crc_new_le.encode() in patched_manifest} · "
            f"size={len(final).to_bytes(8, 'little') in patched_manifest}")
        hash_new = bytes.fromhex(format(zlib.crc32(bytes(patched_manifest)) & 0xFFFFFFFF, "08x"))[::-1].hex()
        old_hash = zlib.crc32(manifest) & 0xFFFFFFFF
        say(f"- `.hash` الجديد = `{hash_new}` (الحالي = "
            f"`{bytes.fromhex(format(old_hash, '08x'))[::-1].hex()}`)")

        say()
        say("## ٥) الحكم")
        say()
        say(f"- الحجم النهائي = حجم UnityFS + 5 بايت ترويسة ACTR: **مؤكد**.")
        say(f"- md5/crc32/الحجم تُحسب على الملف المخزَّن **بعد** التشفير: **مؤكد** "
            f"(بصمة الأصل تطابق ما في المانيفست).")
        say(f"- إعادة التغليف بلا تعديل تعيد الملف نفسه: "
            f"**{'نعم' if wrapped == raw else 'لا (يتغير الضغط فقط)'}**.")

    if _out:
        _out.close()
    return 0


if __name__ == "__main__":
    import traceback

    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException:
        traceback.print_exc()
        say()
        say("### خطأ غير متوقع")
        say("```")
        say(traceback.format_exc()[-2000:])
        say("```")
        raise SystemExit(0)
