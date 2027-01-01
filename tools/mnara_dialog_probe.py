"""Read-only probe: find the on-screen dialog text and who shows it.

The screenshot shows a dialog whose Arabic is rendered word-reversed (a classic
LTR rendering of RTL text), so the probe searches the shipped localization asset
`L10N_ar` for the original strings, then finds which Lua module / C# string
references the same key or text.
"""

from __future__ import annotations

import argparse
import json
import os
import struct
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mnara_pipeline as pipe  # noqa: E402

L10N_BUNDLE = "firstpkg_localization.bundle"
L10N_ASSET = "L10N_ar"
TOKENS = ["السابقة", "إعادة", "تشغيل", "يرجى", "الحالي"]
report: list[str] = []
_out = None


def say(line: str = "") -> None:
    print(line, flush=True)
    report.append(line)
    if _out:
        _out.write(line + "\n")
        _out.flush()


def text_assets(payload: bytes):
    import UnityPy

    env = UnityPy.load(payload)
    for obj in env.objects:
        if obj.type.name != "TextAsset":
            continue
        data = obj.read()
        script = getattr(data, "m_Script", None) or getattr(data, "script", b"")
        if isinstance(script, str):
            script = script.encode("utf-8", "replace")
        yield str(getattr(data, "m_Name", "") or ""), script


def scan_entry(apk_path: str, entry: str) -> dict:
    """Child process: does this Lua bundle mention any of the keys?"""
    out = {"entry": entry, "hits": []}
    key, _ = pipe.load_b64_key(os.environ.get("ACTR_MASTER_KEY"), "k", (16, 24, 32))
    iv_key, _ = pipe.load_b64_key(os.environ.get("ACTR_IV_MASTER_KEY"), "iv", (32,))
    needles = json.loads(os.environ.get("NEEDLES", "[]"))
    try:
        with zipfile.ZipFile(apk_path) as split:
            raw = split.read(entry)
        base = os.path.basename(entry)
        payload, _ = pipe.decrypt_if_needed(base, raw, key, iv_key) if hasattr(pipe, "decrypt_if_needed") else (raw, False)
        if payload[:5] == pipe.ACTR_MAGIC and key and iv_key:
            payload = pipe.decrypt_payload(payload[5:], key, pipe.derive_iv(base, iv_key))
        if not payload.startswith(b"UnityFS"):
            return out
        for name, blob in text_assets(payload):
            text = blob.decode("utf-8", "replace")
            for needle in needles:
                if needle in text:
                    line = next((l.strip() for l in text.splitlines() if needle in l), "")
                    out["hits"].append({"asset": name, "needle": needle, "line": line[:220]})
                    if len(out["hits"]) > 8:
                        return out
    except BaseException as exc:
        out["error"] = repr(exc)
    return out


def main() -> int:
    global _out
    ap = argparse.ArgumentParser()
    ap.add_argument("apks")
    ap.add_argument("--out", default="experiments/feasibility")
    ap.add_argument("--scan-entry", nargs=2, metavar=("APK", "ENTRY"))
    args = ap.parse_args()

    if args.scan_entry:
        print(json.dumps(scan_entry(*args.scan_entry), ensure_ascii=False))
        return 0

    os.makedirs(args.out, exist_ok=True)
    _out = open(os.path.join(args.out, "dialog.md"), "w", encoding="utf-8")
    key, _ = pipe.load_b64_key(os.environ.get("ACTR_MASTER_KEY"), "k", (16, 24, 32))
    iv_key, _ = pipe.load_b64_key(os.environ.get("ACTR_IV_MASTER_KEY"), "iv", (32,))

    say("# تحليل نافذة التنبيه")
    say()
    say("- قراءة فقط · لا تعديل · لا توقيع")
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
            entry = next((e for e in split.infolist()
                          if os.path.basename(e.filename) == L10N_BUNDLE), None)
            if not entry:
                say("- **لم تُعثر حزمة التعريب**")
                return 0
            raw = split.read(entry)
        base = os.path.basename(entry.filename)
        payload = raw
        if payload[:5] == pipe.ACTR_MAGIC and key and iv_key:
            payload = pipe.decrypt_payload(payload[5:], key, pipe.derive_iv(base, iv_key))
        say(f"## ١) حزمة التعريب\n\n- `{entry.filename}` · {len(raw):,} بايت مشفّرة → {len(payload):,} بعد الفك")

        target = None
        names = []
        for name, blob in text_assets(payload):
            names.append(f"`{name}` ({len(blob):,})")
            if L10N_ASSET in name:
                target = blob
        say(f"- محتوى الحزمة: {' · '.join(names[:8])}")
        if not target:
            say("- **لم يُعثر على `L10N_ar`**")
            return 0
        text = target.decode("utf-8", "replace")
        say(f"- `{L10N_ASSET}`: {len(text):,} حرفًا · صيغة JSON: {text.lstrip()[:1] == '{'}")
        try:
            data = json.loads(text)
            entries = [(e.get("key"), str(e.get("value", ""))) for e in data.get("localizationCfgs", [])]
            say(f"- عدد مفاتيح التعريب: {len(entries):,}")
        except BaseException as exc:
            say(f"- تعذّر تحليل JSON: {exc!r}")
            entries = []
        say(f"- أول ثلاثة: `{entries[:3]}`")

        say()
        say("## ٢) النصوص المرشّحة (بالعربية الصحيحة وبالمقلوبة كما في الصورة)")
        both = ["الحالة السابقة", "ةقباسلا ةلاحلا", "تشغيل اللعبة", "ةبعلا ليغشت",
                "إعادة الحالة", "ةلاحلا ةداعإ", "التوقيع", "عيقوتلا", "المتجر", "رجتملا"]
        matches = []
        for k, v in entries:
            if any(tok in v for tok in both):
                matches.append((k, v))
        english = {}
        for nm, blob in text_assets(payload):
            if nm == "L10N_en":
                try:
                    jd = json.loads(blob.decode("utf-8", "replace"))
                    english = {e.get("key"): str(e.get("value", "")) for e in jd.get("localizationCfgs", [])}
                except BaseException:
                    pass
        say(f"- قيم تحتوي عبارات النافذة: {len(matches)}")
        for k, v in matches[:40]:
            say(f"  - key `{k}`: `{v[:220]}`")
            say(f"    - مقلوبًا: `{v[::-1][:220]}`")
            if k in english:
                say(f"    - الإنجليزية: `{english[k][:200]}`")
        # needle set for the lua scan
        needles = [str(k) for k, _v in matches[:10]]

        say()
        say("## ١ب) Simple_Localize — نصوص الواجهات المبكرة")
        for nm, blob in text_assets(payload):
            if "Simple_Localize" not in nm:
                continue
            try:
                jd = json.loads(blob.decode("utf-8", "replace"))
            except BaseException as exc:
                say(f"  - `{nm}`: تعذّر التحليل ({exc!r})")
                continue
            say(f"  - `{nm}`: {len(jd)} مفتاحًا")
            for key, rows in list(jd.items())[:200]:
                ar = next((r.get("Content", "") for r in rows if str(r.get("Code")) == "ar"), "")
                ch = next((r.get("Content", "") for r in rows if str(r.get("Code")) in ("ch", "cn")), "")
                en = next((r.get("Content", "") for r in rows if str(r.get("Code")) in ("en", "us")), "")
                if ar:
                    say(f"    - key `{key}`: ar=`{ar[:200]}`")
                    say(f"      · ch=`{ch[:120]}` · en=`{en[:160]}`")

        say()
        say("## ١ج) من يطلب الإصلاح؟ (بحث في Lua و C#)")
        needles2 = ["Simple_Localize", "33652", "33653", "修复游戏", "资源初始化", "repair", "Repair"]
        os.environ["NEEDLES"] = json.dumps(needles2, ensure_ascii=False)
        lua_hits = 0
        with zipfile.ZipFile(pad) as split:
            entries = [e.filename for e in split.infolist()
                       if e.filename.lower().endswith(".bundle")
                       and os.path.basename(e.filename).startswith("firstpkg_lua_scripts")]
        for name in entries:
            proc = subprocess.run([sys.executable, os.path.abspath(__file__),
                                   "--scan-entry", pad, name],
                                  capture_output=True, text=True, timeout=180, env={**os.environ})
            line = next((l for l in proc.stdout.splitlines() if l.startswith("{")), "")
            if not line:
                continue
            for hit in json.loads(line).get("hits", []):
                lua_hits += 1
                say(f"  - `{hit['asset']}` · `{hit['needle']}`: {hit['line'][:170]}")
        if not lua_hits:
            say("  - لا إشارة في Lua.")

        say()
        say("## ٢ب) هل النص موجود في طبقة C#؟")
        base_path = os.path.join(tmp, "base.apk")
        with zipfile.ZipFile(args.apks) as apks:
            for info in apks.infolist():
                if os.path.basename(info.filename) == "base.apk":
                    with apks.open(info) as src, open(base_path, "wb") as dst:
                        while True:
                            chunk = src.read(1 << 20)
                            if not chunk:
                                break
                            dst.write(chunk)
                    break
        try:
            with zipfile.ZipFile(base_path) as base_apk:
                meta = base_apk.read("assets/bin/Data/Managed/Metadata/global-metadata.dat")
            meta_text = meta.decode("utf-8", "replace")
            found = 0
            for k, v in matches[:12]:
                probe = v[:24]
                if probe and probe in meta_text:
                    found += 1
                    say(f"  - يوجد في C#: key `{k}` → `{v[:80]}`")
            if not found:
                say("  - لا يوجد أي من النصوص في global-metadata ⇒ النافذة من طبقة Lua/التعريب.")
        except BaseException as exc:
            say(f"  - تعذّر فحص الميتاداتا: `{exc!r}`")

        say()
        say("## ٣) من يعرض النافذة؟ (بحث في وحدات Lua)")
        os.environ["NEEDLES"] = json.dumps(needles, ensure_ascii=False)
        with zipfile.ZipFile(pad) as split:
            entries = [e.filename for e in split.infolist()
                       if e.filename.lower().endswith(".bundle")
                       and os.path.basename(e.filename).startswith("firstpkg_lua_scripts")]
        hits = 0
        for name in entries:
            proc = subprocess.run([sys.executable, os.path.abspath(__file__),
                                   "--scan-entry", pad, name],
                                  capture_output=True, text=True, timeout=180,
                                  env={**os.environ})
            line = next((l for l in proc.stdout.splitlines() if l.startswith("{")), "")
            if not line:
                continue
            data = json.loads(line)
            for hit in data.get("hits", []):
                hits += 1
                say(f"  - `{hit['asset']}` في `{hit['needle']}`: {hit['line'][:180]}")
        if not hits:
            say("  - لا توجد إشارة في Lua ⇒ النافذة تُعرض من طبقة C#.")

        say()
        say("## ٤) الخلاصة")
        say("- سيُكتب الحكم النهائي في التقرير النهائي بعد مراجعة الأسطر أعلاه.")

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
