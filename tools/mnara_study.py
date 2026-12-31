#!/usr/bin/env python3
"""Fact extraction over the exported Lua sources.

Produces machine-checked facts (no guessing) that drive the code study:

  study/class_hierarchy.csv   class -> base class -> defining asset
  study/methods.csv           owner -> method -> arity (sampled per class)
  study/config_usage.csv      config asset -> module that references it
  study/commands.csv          command/protocol identifiers found in proto.* assets
  study/events.csv            event/message names passed to dispatch/listener calls
  study/entrypoints.csv       lifecycle methods per module controller
  study/study.json            aggregates for the report
"""
from __future__ import annotations

import collections
import csv
import json
import os
import re

CLASS_RE = re.compile(
    r"""(\w+)\s*=\s*Class\s*\(\s*["']([^"']+)["']\s*(?:,\s*["']?([A-Za-z_][\w.]*)["']?)?"""
)
CLASS_NONAME_RE = re.compile(r"""(\w+)\s*=\s*Class\s*\(\s*([A-Za-z_][\w.]*)\s*\)""")
METHOD_RE = re.compile(
    r"""function\s+([A-Za-z_][\w.]*)\s*([:.])\s*(\w+)\s*\(([^)]*)\)"""
)
CONFIG_REF_RE = re.compile(r"""configs\.([A-Za-z0-9_]+)\.([A-Za-z0-9_]+)""")
CONFIG_ASSET_RE = re.compile(r"""["'](configs\.[A-Za-z0-9_.]+)["']""")
EVENT_CALL_RE = re.compile(
    r"""(?:AddEventListener|RemoveEventListener|Dispatch|DispatchEvent|SendMessage|SendEvent)\s*\(\s*["']([^"']{2,80})["']"""
)
PROTO_ASSIGN_RE = re.compile(r"""(\w+)\s*=\s*(\d{2,6})\b""")
PROTO_NAME_RE = re.compile(
    r"""["']([A-Z][A-Za-z0-9_]{2,40})["']\s*\]?\s*=\s*(\d{2,6})\b"""
)
SETMETATABLE_RE = re.compile(r"""setmetatable\s*\(\s*([A-Za-z_][\w.]*)\s*,\s*([A-Za-z_][\w.]*)\s*\)""")
LOWER_CLASS_RE = re.compile(r"""(\w+)\s*=\s*(?:class|Class|cls|extend)\s*\(\s*["']?([\w.]+)["']?\s*(?:,\s*["']?([\w.]+)["']?)?""")

CONFIG_REQUIRE_RE = re.compile(r"""require\s*\(?\s*["'](configs\.[A-Za-z0-9_.]+)["']""")

MARKERS = (
    "Class(",
    "class(",
    "setmetatable",
    "__index",
    ":New(",
    "RegisterModule",
    "ModuleController",
    "ConfigMgr",
    "ConfigManager",
    "GetConfig",
    "Cfg.",
    "configs.",
    'require("configs',
    "require('configs",
    "EventMgr",
    "EventManager",
    "EventConst",
    "AddEventListener",
    "Dispatch",
    "SendMessage",
    "NetMgr",
    "NetManager",
    "proto.",
    "Protocol",
    "Proto",
    "Cmd",
    "opcode",
    "msgId",
)

LIFECYCLE = (
    "Init",
    "OnInit",
    "Awake",
    "Start",
    "OnStart",
    "OnCreate",
    "OnShow",
    "OnHide",
    "OnOpen",
    "OnClose",
    "Update",
    "OnUpdate",
    "OnDestroy",
    "OnRelease",
)


def text_assets(export_dir: str):
    if not os.path.isdir(export_dir):
        return
    for bundle in sorted(os.listdir(export_dir)):
        folder = os.path.join(export_dir, bundle, "text")
        if not os.path.isdir(folder):
            continue
        for filename in sorted(os.listdir(folder)):
            path = os.path.join(folder, filename)
            if not os.path.isfile(path):
                continue
            with open(path, "rb") as fh:
                payload = fh.read()
            try:
                yield bundle, filename.rsplit("__", 1)[0], payload.decode("utf-8")
            except UnicodeDecodeError:
                continue


def write_csv(path: str, header, rows) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def study(export_dir: str, outdir: str) -> dict:
    study_dir = os.path.join(outdir, "study")
    os.makedirs(study_dir, exist_ok=True)

    classes: dict[str, dict] = {}
    methods = []
    config_usage: dict[tuple[str, str], set[str]] = collections.defaultdict(set)
    events: collections.Counter = collections.Counter()
    commands = []
    entrypoints = []
    proto_assets = []

    for bundle, asset, text in text_assets(export_dir):
        short = asset.split(".")[-1]

        for match in CLASS_RE.finditer(text):
            variable, name, base = match.group(1), match.group(2), match.group(3)
            classes.setdefault(
                name,
                {"name": name, "base": base or "", "variable": variable, "asset": asset},
            )
        for match in SETMETATABLE_RE.finditer(text):
            variable, base = match.group(1), match.group(2)
            if base not in ("self", variable):
                classes.setdefault(
                    variable,
                    {"name": variable, "base": base, "variable": variable, "asset": asset},
                )
        for match in LOWER_CLASS_RE.finditer(text):
            variable = match.group(1)
            base = match.group(3) or match.group(2)
            if base != variable:
                classes.setdefault(
                    variable,
                    {"name": variable, "base": base, "variable": variable, "asset": asset},
                )
        for match in CONFIG_REQUIRE_RE.finditer(text):
            config_usage[(match.group(1), bundle)].add(asset)
        for match in CLASS_NONAME_RE.finditer(text):
            variable, base = match.group(1), match.group(2)
            classes.setdefault(
                variable,
                {"name": variable, "base": base, "variable": variable, "asset": asset},
            )

        for match in METHOD_RE.finditer(text):
            owner, kind, method, args = match.groups()
            arity = len([a for a in args.split(",") if a.strip()])
            methods.append([owner, method, "static" if kind == "." else "instance", arity, asset])
            if method in LIFECYCLE:
                entrypoints.append([asset, owner, method, bundle])

        for match in CONFIG_REF_RE.finditer(text):
            config_usage[(f"configs.{match.group(1)}.{match.group(2)}", bundle)].add(asset)
        for match in CONFIG_ASSET_RE.finditer(text):
            config_usage[(match.group(1), bundle)].add(asset)

        for match in EVENT_CALL_RE.finditer(text):
            events[match.group(1)] += 1

        if asset.startswith("proto") or ".proto." in asset or "proto" in bundle.lower():
            proto_assets.append(asset)
            for match in PROTO_ASSIGN_RE.finditer(text):
                commands.append([asset, match.group(1), int(match.group(2)), "assign"])
            for match in PROTO_NAME_RE.finditer(text):
                commands.append([asset, match.group(1), int(match.group(2)), "named"])

    class_rows = sorted(
        ([info["name"], info["base"], info["asset"]] for info in classes.values()),
        key=lambda row: (row[1] or "~", row[0]),
    )
    write_csv(os.path.join(study_dir, "class_hierarchy.csv"), ["class", "base", "asset"], class_rows)

    write_csv(
        os.path.join(study_dir, "methods.csv"),
        ["owner", "method", "kind", "arity", "asset"],
        methods,
    )

    config_rows = []
    for (config, bundle), users in sorted(config_usage.items()):
        config_rows.append([config, bundle, len(users), ";".join(sorted(users)[:12])])
    config_rows.sort(key=lambda row: -row[2])
    write_csv(
        os.path.join(study_dir, "config_usage.csv"),
        ["config", "bundle", "module_count", "modules"],
        config_rows,
    )

    write_csv(
        os.path.join(study_dir, "commands.csv"),
        ["asset", "name", "value", "source"],
        sorted(commands, key=lambda row: (row[0], row[2])),
    )

    write_csv(
        os.path.join(study_dir, "events.csv"),
        ["event", "references"],
        [[name, count] for name, count in events.most_common()],
    )

    write_csv(
        os.path.join(study_dir, "entrypoints.csv"),
        ["asset", "owner", "method", "bundle"],
        entrypoints,
    )

    base_counter = collections.Counter(info["base"] for info in classes.values() if info["base"])
    owner_counter = collections.Counter(row[0] for row in methods)
    idiom_lines: dict[str, list[str]] = collections.defaultdict(list)
    core_api: dict[str, list[str]] = collections.defaultdict(list)
    for bundle, asset, text in text_assets(export_dir):
        for marker in MARKERS:
            if len(idiom_lines[marker]) >= 5:
                continue
            position = text.find(marker)
            if position < 0:
                continue
            start = text.rfind("\n", 0, position) + 1
            end = text.find("\n", position)
            snippet = text[start : end if end > 0 else position + 160].strip()[:180]
            idiom_lines[marker].append(f"[{asset}] {snippet}")
        if asset.startswith("core.") or "core.framework" in asset:
            for match in METHOD_RE.finditer(text):
                signature = (
                    f"{match.group(1)}{match.group(2)}{match.group(3)}"
                    f"({match.group(4).strip()[:90]})"
                )
                core_api[asset].append(signature)

    with open(os.path.join(study_dir, "idioms.txt"), "w", encoding="utf-8") as fh:
        for marker in MARKERS:
            fh.write(f"## {marker}\n")
            for line in idiom_lines.get(marker, ["(not found)"]):
                fh.write(f"  {line}\n")
            fh.write("\n")

    with open(os.path.join(study_dir, "core_api.md"), "w", encoding="utf-8") as fh:
        fh.write("# واجهة نواة المحرّك (core.*)\n\n")
        for asset in sorted(core_api):
            fh.write(f"## `{asset}`\n\n")
            seen = []
            for signature in core_api[asset][:80]:
                if signature not in seen:
                    seen.append(signature)
            for signature in seen:
                fh.write(f"- `{signature}`\n")
            fh.write("\n")

    payload = {
        "classes": len(classes),
        "classes_with_base": sum(1 for info in classes.values() if info["base"]),
        "top_bases": base_counter.most_common(25),
        "methods": len(methods),
        "top_method_owners": owner_counter.most_common(25),
        "lifecycle_entries": len(entrypoints),
        "configs_referenced": len({row[0] for row in config_rows}),
        "config_links": sum(row[2] for row in config_rows),
        "events": len(events),
        "commands": len(commands),
        "proto_assets": sorted(set(proto_assets)),
        "core_assets": sorted(core_api),
    }
    with open(os.path.join(study_dir, "study.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    return payload
