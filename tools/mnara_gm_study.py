#!/usr/bin/env python3
"""Evidence-only study of the GM feature: where it lives, what calls it, what gates it.

This tool **reads and reports**. It never enables, unlocks or calls anything: it opens
the exported text assets, counts references between modules, and quotes the exact lines
that mention a gate (`isGm`, `gmOpen`, `debug`, permissions, version checks ...).

Outputs (small, safe to commit):
  analysis/gm_assets.csv   one row per GM module (bundle, bytes, lines, functions, requires)
  analysis/gm_refs.csv     who mentions which GM class, with line number and excerpt
  analysis/gm_study.md     the readable report with the same evidence
"""
from __future__ import annotations

import collections
import csv
import os
import re

GM_CLASSES = (
    "GMEntrance",
    "GMPanel",
    "GMController",
    "GMCustomController",
    "GMButton",
    "GMCommandView",
    "DatabaseGM",
    "GMModuleController",
)

GATE_PATTERNS = (
    r"is_?[Gg][Mm]\b",
    r"[Gg][Mm]_?open\b",
    r"open_?[Gg][Mm]\b",
    r"show_?[Gg][Mm]\b",
    r"[Gg][Mm]Open",
    r"isDebug",
    r"is_debug",
    r"[Dd]ebugMode",
    r"debug_mode",
    r"checkVersion",
    r"[Ss]ignature",
    r"permission",
    r"isWhite",
    r"whiteList",
    r"whitelist",
    r"auth(orize|orised)?",
    r"isTest",
    r"is_test",
    r"gmSwitch",
    r"switch",
)

KEY_PATTERNS = (
    "openGm",
    "showGmEntrance",
    "cs_server.isDebug",
    "isOpenDebug",
    "sendGMCommand",
    "GmService",
    "SetGm",
    "gmOpenByTime",
)

KEY_RE = re.compile("|".join(re.escape(pattern) for pattern in KEY_PATTERNS))

GATE_RE = re.compile("|".join(f"(?:{pattern})" for pattern in GATE_PATTERNS))
CLASS_RE = re.compile(rb"\b(" + b"|".join(name.encode() for name in GM_CLASSES) + rb")\b")


def iter_text_assets(export_dir: str):
    if not os.path.isdir(export_dir):
        return
    for bundle_dir in sorted(os.listdir(export_dir)):
        text_dir = os.path.join(export_dir, bundle_dir, "text")
        if not os.path.isdir(text_dir):
            continue
        for filename in sorted(os.listdir(text_dir)):
            path = os.path.join(text_dir, filename)
            if os.path.isfile(path):
                yield bundle_dir, filename.rsplit("__", 1)[0], path


def is_gm_asset(asset: str, bundle: str) -> bool:
    return asset.startswith("features.gm.") or "features_gm" in bundle or asset.startswith("gm.")


def scan(export_dir: str) -> dict:
    gm_assets = []
    refs = []
    gate_hits = []
    context = []
    scanned = 0
    for bundle, asset, path in iter_text_assets(export_dir):
        scanned += 1
        with open(path, "rb") as fh:
            payload = fh.read()
        gm_self = is_gm_asset(asset, bundle)
        if gm_self:
            text = payload.decode("utf-8", "replace")
            gm_assets.append(
                {
                    "asset": asset,
                    "bundle": bundle,
                    "bytes": len(payload),
                    "lines": text.count("\n") + 1,
                    "functions": len(re.findall(r"\bfunction\b", text)),
                    "requires": len(re.findall(r"\brequire\s*\(?\s*[\"']", text)),
                }
            )
        for match in CLASS_RE.finditer(payload):
            target = match.group(1).decode()
            start = payload.rfind(b"\n", 0, match.start()) + 1
            stop = payload.find(b"\n", match.end())
            line_no = payload.count(b"\n", 0, match.start()) + 1
            excerpt = payload[start : stop if stop > 0 else match.end() + 120][:200]
            refs.append(
                {
                    "mentioner": asset,
                    "bundle": bundle,
                    "target": target,
                    "line": line_no,
                    "excerpt": excerpt.decode("utf-8", "replace").strip(),
                }
            )
        if gm_self or CLASS_RE.search(payload) or KEY_RE.search(payload):
            text = payload.decode("utf-8", "replace")
            source_lines = text.splitlines()
            last_key_line = {}
            for line_no, line in enumerate(source_lines, start=1):
                if KEY_RE.search(line) and len(context) < 400 and line_no > last_key_line.get(asset, 0) + 8:
                    low = max(0, line_no - 4)
                    high = min(len(source_lines), line_no + 4)
                    last_key_line[asset] = high
                    context.append(
                        {
                            "asset": asset,
                            "bundle": bundle,
                            "line": line_no,
                            "block": "\n".join(source_lines[low:high]),
                        }
                    )
                if GATE_RE.search(line):
                    gate_hits.append(
                        {
                            "asset": asset,
                            "line": line_no,
                            "excerpt": line.strip()[:200],
                            "in_gm": gm_self,
                        }
                    )
    return {
        "scanned": scanned,
        "gm_assets": gm_assets,
        "refs": refs,
        "gates": gate_hits,
        "context": context,
    }


def write_csv(path: str, header: list[str], rows) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def report(analysis_dir: str, data: dict) -> dict:
    gm_assets = sorted(data["gm_assets"], key=lambda row: -row["bytes"])
    by_target = collections.Counter(ref["target"] for ref in data["refs"])
    external = [ref for ref in data["refs"] if not is_gm_asset(ref["mentioner"], ref["bundle"])]
    external_by_target = collections.Counter(ref["target"] for ref in external)
    gm_gates = [hit for hit in data["gates"] if hit["in_gm"]]
    caller_gates = [hit for hit in data["gates"] if not hit["in_gm"]]

    write_csv(
        os.path.join(analysis_dir, "gm_assets.csv"),
        ["asset", "bundle", "bytes", "lines", "functions", "requires"],
        [[row["asset"], row["bundle"], row["bytes"], row["lines"], row["functions"], row["requires"]] for row in gm_assets],
    )
    write_csv(
        os.path.join(analysis_dir, "gm_refs.csv"),
        ["mentioner", "bundle", "target", "line", "excerpt"],
        [[ref["mentioner"], ref["bundle"], ref["target"], ref["line"], ref["excerpt"]] for ref in data["refs"]],
    )

    lines = [
        "# دراسة لوحة GM — أدلة من الكود فقط",
        "",
        "> هذا التقرير مولَّد بـ`tools/mnara_gm_study.py`. قراءة وعدّ **فقط**: لا تفعيل ولا تجاوز.",
        f"> الملفات النصية الممسوحة: **{data['scanned']:,}** · وحدات GM: **{len(gm_assets)}** · "
        f"إشارات إلى أصناف GM: **{len(data['refs']):,}**.",
        "",
        "## ١. ملفات GM وموقعها",
        "",
        "لا توجد ملفات `.lua` على القرص: كل وحدة هي TextAsset داخل حزمة YooAsset، "
        "وتظهر في التصدير كـ`<bundle>/text/<module>__<pathId>.txt`.",
        "",
        "| الوحدة | الحزمة | الحجم | الأسطر | دوال | require |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in gm_assets:
        lines.append(
            f"| `{row['asset']}` | `{row['bundle']}` | {row['bytes']:,} | {row['lines']:,}"
            f" | {row['functions']} | {row['requires']} |"
        )
    lines += [
        "",
        "## ٢. من يستدعي من (داخل GM وخارجها)",
        "",
        "| الصنف | إشارات كلية | من خارج GM |",
        "| --- | --- | --- |",
    ]
    for target, count in by_target.most_common():
        lines.append(f"| `{target}` | {count} | {external_by_target.get(target, 0)} |")
    if not by_target:
        lines.append("| — | 0 | 0 |")

    lines += ["", "### إشارات من خارج GM", ""]
    if external:
        lines.append("| المُستدعي | الهدف | السطر | المقتطف |")
        lines.append("| --- | --- | --- | --- |")
        for ref in external[:40]:
            excerpt = ref["excerpt"].replace("|", "\\|")[:120]
            lines.append(f"| `{ref['mentioner']}` | `{ref['target']}` | {ref['line']} | `{excerpt}` |")
    else:
        lines.append("**لا توجد أي إشارة إلى أصناف GM من وحدة خارج `features.gm`.**")

    lines += ["", "## ٣. سطور تحقّق (بوابات) داخل وحدات GM", ""]
    if gm_gates:
        lines.append("| الوحدة | السطر | المقتطف |")
        lines.append("| --- | --- | --- |")
        for hit in gm_gates[:60]:
            excerpt = hit["excerpt"].replace("|", "\\|")[:150]
            lines.append(f"| `{hit['asset']}` | {hit['line']} | `{excerpt}` |")
    else:
        lines.append("_لا سطر تحقّق مطابق داخل وحدات GM._")

    lines += ["", "## ٤. بوابات في وحدات تستدعي GM", ""]
    if caller_gates:
        lines.append("| الوحدة | السطر | المقتطف |")
        lines.append("| --- | --- | --- |")
        for hit in caller_gates[:60]:
            excerpt = hit["excerpt"].replace("|", "\\|")[:150]
            lines.append(f"| `{hit['asset']}` | {hit['line']} | `{excerpt}` |")
    else:
        lines.append("_لا شيء._")

    lines += ["", "## ٥. مواضع القرار مع سياقها (كود حقيقي)", ""]
    seen = set()
    for block in data["context"]:
        key = (block["asset"], block["line"])
        if key in seen:
            continue
        seen.add(key)
        lines.append(f"**`{block['asset']}` — السطر {block['line']}**")
        lines.append("")
        lines.append("```lua")
        lines.append(block["block"])
        lines.append("```")
        lines.append("")
    if not data["context"]:
        lines.append("_لا مواضع._")

    lines += [
        "",
        "## ٦. كيف تُقرأ هذه الأدلة",
        "",
        "1. إن ظهرت إشارات إلى `GMEntrance` من وحدات أخرى ⇒ هناك نقطة دخول معروفة في اللعبة.",
        "2. إن كانت كل الإشارات داخل `features.gm` ⇒ اللوحة لا تُفتح من مسار عادي، "
        "وأقوى الاحتمالات بوابة تنشيط أو أمر من الخادم.",
        "3. سطور البوابات أعلاه هي المكان الذي يجب قراءته قبل أي قرار — لا قبل ذلك.",
        "",
    ]
    path = os.path.join(analysis_dir, "gm_study.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return {
        "gm_assets": len(gm_assets),
        "refs": len(data["refs"]),
        "external_refs": len(external),
        "gm_gates": len(gm_gates),
        "caller_gates": len(caller_gates),
        "report": path,
    }


def analyse(export_dir: str, analysis_dir: str) -> dict:
    os.makedirs(analysis_dir, exist_ok=True)
    return report(analysis_dir, scan(export_dir))


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", help="directory of exported bundles (…/raw)")
    parser.add_argument("--out", default="mnara_extraction/analysis")
    args = parser.parse_args()
    stats = analyse(args.export, args.out)
    for key, value in stats.items():
        print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
