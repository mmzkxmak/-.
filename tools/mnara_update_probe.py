"""Read-only probe: why the forced-update prompt appears.

Searches the shipped localization for the update dialog, then looks in the Lua
sources for the version/signature check that raises it.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mnara_pipeline as pipe  # noqa: E402

L10N_BUNDLE = "firstpkg_localization.bundle"
LUA_NEEDLES = [
    "VersionProcedure", "checkVersion", "CheckVersion", "needUpdate", "NeedUpdate",
    "forceUpdate", "ForceUpdate", "onUpdate", "UpdatePanel", "signature", "Signature",
    "versionCode", "VersionCode", "appVersion", "AppVersion", "EVerifyResult",
]
OPENING = ["تحديث", "أحدث", "متجر", "إصدار"]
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
        blob = getattr(data, "m_Script", None) or getattr(data, "script", b"")
        if isinstance(blob, str):
            blob = blob.encode("utf-8", "replace")
        yield str(getattr(data, "m_Name", "") or ""), blob


def scan_entry(apk_path: str, entry: str) -> dict:
    out = {"entry": entry, "hits": []}
    key, _ = pipe.load_b64_key(os.environ.get("ACTR_MASTER_KEY"), "k", (16, 24, 32))
    iv_key, _ = pipe.load_b64_key(os.environ.get("ACTR_IV_MASTER_KEY"), "iv", (32,))
    needles = json.loads(os.environ.get("NEEDLES", "[]"))
    try:
        with zipfile.ZipFile(apk_path) as split:
            raw = split.read(entry)
        base = os.path.basename(entry)
        payload = raw
        if payload[:5] == pipe.ACTR_MAGIC and key and iv_key:
            payload = pipe.decrypt_payload(payload[5:], key, pipe.derive_iv(base, iv_key))
        if not payload.startswith(b"UnityFS"):
            return out
        for name, blob in text_assets(payload):
            text = blob.decode("utf-8", "replace")
            for needle in needles:
                if needle in text:
                    idx = text.find(needle)
                    line = text[max(0, idx - 120) : idx + 160].replace("\n", " ")
                    out["hits"].append({"asset": name, "needle": needle, "line": line})
                    if len(out["hits"]) > 6:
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
    _out = open(os.path.join(args.out, "update.md"), "w", encoding="utf-8")
    key, _ = pipe.load_b64_key(os.environ.get("ACTR_MASTER_KEY"), "k", (16, 24, 32))
    iv_key, _ = pipe.load_b64_key(os.environ.get("ACTR_IV_MASTER_KEY"), "iv", (32,))

    say("# تحليل رسالة التحديث الإجباري")
    say()
    say("- قراءة فقط · لا تعديل · لا تغيير إعدادات")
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
            entry = next(e for e in split.infolist() if os.path.basename(e.filename) == L10N_BUNDLE)
            raw = split.read(entry)
        payload = raw
        if payload[:5] == pipe.ACTR_MAGIC and key and iv_key:
            payload = pipe.decrypt_payload(payload[5:], key, pipe.derive_iv(L10N_BUNDLE, iv_key))

        ar_entries, en_entries = {}, {}
        for name, blob in text_assets(payload):
            if name not in ("L10N_ar", "L10N_en"):
                continue
            try:
                data = json.loads(blob.decode("utf-8", "replace"))
            except BaseException:
                continue
            table = {e.get("key"): str(e.get("value", "")) for e in data.get("localizationCfgs", [])}
            if name == "L10N_ar":
                ar_entries = table
            else:
                en_entries = table

        say("## ١) نصوص التحديث في التعريب")
        candidates = []
        for k, v in ar_entries.items():
            if all(tok in v for tok in ("تحديث",)) and ("متجر" in v or "أحدث" in v or "إصدار" in v):
                candidates.append((k, v))
        say(f"- نصوص تطابق «تحديث» + (متجر/أحدث/إصدار): {len(candidates)}")
        for k, v in candidates[:12]:
            say(f"  - key `{k}`: `{v[:200]}`")
            if k in en_entries:
                say(f"    - en: `{en_entries[k][:180]}`")

        say()
        say("## ٢) من يفتحها؟ بحث في وحدات Lua")
        numbers = [str(k) for k, _ in candidates[:8]]
        needles = LUA_NEEDLES + numbers
        os.environ["NEEDLES"] = json.dumps(needles, ensure_ascii=False)
        with zipfile.ZipFile(pad) as split:
            entries = [e.filename for e in split.infolist()
                       if e.filename.lower().endswith(".bundle")
                       and os.path.basename(e.filename).startswith("firstpkg_lua_scripts")]
        total = 0
        for name in entries:
            proc = subprocess.run([sys.executable, os.path.abspath(__file__),
                                   "--scan-entry", pad, name],
                                  capture_output=True, text=True, timeout=180, env={**os.environ})
            line = next((l for l in proc.stdout.splitlines() if l.startswith("{")), "")
            if not line:
                continue
            for hit in json.loads(line).get("hits", []):
                total += 1
                say(f"  - `{hit['asset']}` · `{hit['needle']}`: …{hit['line'][:220]}…")
        if not total:
            say("  - لا إشارة إلى منطق التحديث في Lua ⇒ يقع في طبقة C#.")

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
        say(traceback.format_exc()[-1500:])
        say("```")
        raise SystemExit(0)
