"""Repack feasibility lab — everything happens in memory.

Proves (or disproves) that the GM bundle can be rebuilt with a modified Lua
module using the tooling we already have:

  1. decrypt the ACTR wrapper and confirm re-encryption is byte exact;
  2. patch the GMController text with the real gm_patch addition;
  3. rebuild the UnityFS bundle with UnityPy's own writer (original flags);
  4. reload the rebuilt bundle and read the text back;
  5. compile the patched Lua to prove it is still valid;
  6. compute the new manifest fields (md5 / crc32 / size).

Nothing is written into the APK, nothing is re-signed, no secret is printed.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import tempfile
import struct
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gm_patch  # noqa: E402
import mnara_pipeline as pipe  # noqa: E402

GM_BUNDLE = "firstpkg_lua_scripts_features_gm.bundle"
TARGET = "features.gm.controllers.moduleControllers.GMController"
MANIFEST_SUFFIX = ".bytes"

report: list[str] = []
_out = None


def say(line: str = "") -> None:
    print(line, flush=True)
    report.append(line)
    if _out is not None:
        _out.write(line + "\n")
        _out.flush()


def load_env(payload: bytes):
    import UnityPy

    env = UnityPy.load(payload)
    bundle = None
    for _name, f in env.files.items():
        if hasattr(f, "files"):
            bundle = f
            break
    if bundle is None:
        raise RuntimeError("no UnityFS container in the payload")
    return env, bundle


def _read_string(raw: bytes, off: int) -> tuple[str, int]:
    (size,) = struct.unpack_from("<I", raw, off)
    off += 4
    value = raw[off : off + size]
    off += size
    off += (-off) % 4
    return value.decode("utf-8", "replace"), off


def parse_text_asset(raw: bytes) -> dict:
    name, off = _read_string(raw, 0)
    script_len_off = off                      # where the script length field starts
    (script_size,) = struct.unpack_from("<I", raw, off)
    off += 4
    script = raw[off : off + script_size]
    off += script_size
    tail = raw[off:]
    return {
        "name": name,
        "head_end": script_len_off,
        "script": script,
        "script_size": script_size,
        "tail": tail,
        "tail_empty": set(tail) <= {0},
    }


def build_text_asset(raw: bytes, info: dict, new_script: bytes) -> bytes:
    out = bytearray(raw[: info["head_end"]])   # name field + its length prefix, untouched
    out.extend(struct.pack("<I", len(new_script)))
    out.extend(new_script)
    out.extend(b"\x00" * ((-len(out)) % 4))
    if not info["tail_empty"]:
        out.extend(info["tail"])               # keep any trailing field verbatim
    return bytes(out)


def find_text_asset(env, needle: str):
    for obj in env.objects:
        if obj.type.name != "TextAsset":
            continue
        try:
            raw = obj.get_raw_data()
        except BaseException:
            continue
        info = parse_text_asset(raw)
        if needle in info["name"]:
            return obj, info
    return None, None


def main() -> int:
    global _out
    ap = argparse.ArgumentParser()
    ap.add_argument("apks")
    ap.add_argument("--out", default="experiments/feasibility")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    _out = open(os.path.join(args.out, "repack-lab.md"), "w", encoding="utf-8")

    key, key_err = pipe.load_b64_key(os.environ.get("ACTR_MASTER_KEY"), "ACTR_MASTER_KEY", (16, 24, 32))
    iv_key, iv_err = pipe.load_b64_key(os.environ.get("ACTR_IV_MASTER_KEY"), "ACTR_IV_MASTER_KEY", (32,))

    say("# مختبر إعادة التغليف — في الذاكرة فقط")
    say()
    say("- لا كتابة داخل APK · لا تشفير نهائي · لا توقيع · لا مفاتيح مطبوعة")
    say(f"- مفاتيح ACTR متاحة: {'نعم' if key and iv_key else 'لا'}")
    if key_err or iv_err:
        say(f"- تحذير: {key_err or iv_err}")

    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(args.apks) as apks:
        pad = None
        for info in apks.infolist():
            if info.filename.lower().endswith(".apk") and os.path.basename(info.filename) == "split_pad_sy.apk":
                pad = os.path.join(tmp, "split_pad_sy.apk")
                with apks.open(info) as src, open(pad, "wb") as dst:
                    while True:
                        chunk = src.read(1 << 20)
                        if not chunk:
                            break
                        dst.write(chunk)
        if not pad:
            say("- **لم يُعثر على `split_pad_sy.apk`**")
            return 0

        with zipfile.ZipFile(pad) as split:
            entry = next((e for e in split.infolist()
                          if os.path.basename(e.filename) == GM_BUNDLE), None)
            manifest_entry = next((e for e in split.infolist()
                                   if e.filename.endswith(MANIFEST_SUFFIX)), None)
            if not entry:
                say("- **لم تُعثر حزمة GM**")
                return 0
            raw = split.read(entry)
            say()
            say(f"## ١) الحزمة الأصلية\n\n- `{entry.filename}` · {len(raw):,} بايت (كما هي في الأرشيف)")

        # ---- 1. re-encryption round-trip --------------------------------
        say()
        say("## ٢) هل إعادة التشفير مطابقة بايت-ببايت؟")
        if key and iv_key and raw.startswith(pipe.ACTR_MAGIC):
            payload = pipe.decrypt_payload(raw[5:], key, pipe.derive_iv(GM_BUNDLE, iv_key))
            again = pipe.decrypt_payload(payload, key, pipe.derive_iv(GM_BUNDLE, iv_key))
            say(f"- طول بعد الفك: {len(payload):,} · يبدأ بـUnityFS: {payload[:7] == b'UnityFS'}")
            say(f"- إعادة التطبيق تعيد الأصل: **{'نعم' if again == raw[5:] else 'لا'}**")
        else:
            payload = raw
            say("- لا مفاتيح — نتابع بالحمولة كما هي (لن تنجح مع الحزمة المشفّرة).")

        # ---- 2. patch the text ------------------------------------------
        say()
        say("## ٣) تعديل وحدة GMController داخل الحزمة")
        try:
            env, bundle = load_env(payload)
            obj, info = find_text_asset(env, TARGET)
            if obj is None:
                say("- **لم تُعثر الوحدة داخل الحزمة**")
                return 0
            original = info["script"].decode("utf-8", "replace")
            say(f"- الوحدة: `{info['name']}` · الطول الأصلي: {len(original):,} حرفًا")
            try:
                patched, changed = gm_patch.patch_controller(original, TARGET)
            except gm_patch.PatchError as exc:
                say(f"- **رفض التعديل**: {exc}")
                return 0
            say(f"- التعديل طُبِّق: {'نعم' if changed else 'مسبقًا موجود'}")
            say(f"- بعد إضافة التبديل: {len(patched):,} حرفًا (+{len(patched) - len(original)})")
            new_raw = build_text_asset(obj.get_raw_data(), info, patched.encode("utf-8"))
            say(f"- البيانات الخام للوحدة: {info['script_size']:,} بايت → {len(new_raw):,} بايت")
            obj.set_raw_data(new_raw)
        except BaseException as exc:
            say(f"- **فشل التعديل**: `{exc!r}`")
            return 0

        # ---- 3. rebuild the bundle --------------------------------------
        say()
        say("## ٤) إعادة بناء حزمة UnityFS")
        try:
            rebuilt = bundle.save(packer="original")
        except BaseException as exc:
            say(f"- **فشل الحفظ بـUnityPy**: `{exc!r}`")
            try:
                rebuilt = bundle.save()
                say("- نجح الحفظ بدون تعليمات الضغط (packer=None)")
            except BaseException as exc2:
                say(f"- **فشل أيضًا الحفظ الافتراضي**: `{exc2!r}`")
                return 0
        say(f"- الحجم الجديد: {len(rebuilt):,} بايت (الأصل {len(payload):,})")
        say(f"- البايتات الأولى: `{rebuilt[:16]!r}`")

        # ---- 4. reload and verify ---------------------------------------
        say()
        say("## ٥) التحقق: إعادة تحميل الحزمة الجديدة وقراءة النص")
        try:
            env2, _bundle2 = load_env(rebuilt)
            obj2, info2 = find_text_asset(env2, TARGET)
            text2 = info2["script"].decode("utf-8", "replace") if info2 else ""
            say(f"- عدد النصوص في الحزمة الجديدة: "
                f"{sum(1 for o in env2.objects if o.type.name == 'TextAsset')}")
            say(f"- النص يطابق المعدَّل: **{'نعم' if text2 == patched else 'لا'}**")
            say(f"- يحتوي علامة `[gm-toggle]`: {'نعم' if gm_patch.MARKER in text2 else 'لا'}")
        except BaseException as exc:
            say(f"- **فشل إعادة التحميل**: `{exc!r}`")
            return 0

        # ---- 5. Lua compile check ---------------------------------------
        say()
        say("## ٦) هل الكود الجديد صالح لغويًا؟")
        try:
            import lupa

            lua = lupa.LuaRuntime()
            chunk = lua.eval("function(src) local f, err = load(src); return (f ~= nil) and 'ok' or err end")
            say(f"- نتيجة `load`: **{chunk(text2)}**")
        except BaseException as exc:
            say(f"- تعذّر فحص Lua: `{exc!r}`")

        # ---- 6. encryption + manifest fields -----------------------------
        say()
        say("## ٧) ما الذي يحتاج تحديثًا بعد التعديل")
        new_wrapped = pipe.ACTR_MAGIC + pipe.decrypt_payload(rebuilt, key, pipe.derive_iv(GM_BUNDLE, iv_key)) if (key and iv_key) else rebuilt
        say(f"- الحزمة بعد إعادة التغليف والتشفير: {len(new_wrapped):,} بايت")
        say(f"- md5 الجديد (على البايتات المعبّأة): `{hashlib.md5(new_wrapped).hexdigest()}`")
        say(f"- crc32 الجديد: `{format(zlib.crc32(new_wrapped) & 0xFFFFFFFF, '08x')}`")
        say(f"- الحجم الجديد الذي يجب أن يُكتب في المانيفست: {len(new_wrapped):,}")

        if manifest_entry:
            with zipfile.ZipFile(pad) as split:
                manifest = split.read(manifest_entry)
            say(f"- المانيفست: `{manifest_entry.filename}` · {len(manifest):,} بايت")
            at = manifest.find(GM_BUNDLE.encode())
            say(f"- موضع اسم حزمة GM داخل المانيفست: {at}")
            if at >= 0:
                window = manifest[at : at + 160]
                say(f"- نافذة: `{window!r}`")
                old_md5 = hashlib.md5(raw).hexdigest()
                say(f"- md5 الحالي للبايتات المعبّأة: `{old_md5}` · موجود في المانيفست: "
                    f"{'نعم' if old_md5.encode() in manifest else 'لا'}")
                say(f"- الحجم الحالي {len(raw):,} = 0x{len(raw):x} · موجود في النافذة: "
                    f"{'نعم' if len(raw).to_bytes(8, 'little') in window else 'لا'}")

    say()
    say("## ٨) الخلاصة")
    say("- كل ما سبق جرى في الذاكرة؛ لم يُكتب أي ملف داخل اللعبة ولم يُوقَّع شيء.")
    _out.close() if _out else None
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
        say(traceback.format_exc()[-2500:])
        say("```")
        raise SystemExit(0)
