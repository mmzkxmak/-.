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


CONST_REF_RE = re.compile(r"\b(C2SName|S2CName)\.(\w+)")
CONST_DEF_RE = re.compile(r"\[\s*(C2SName|S2CName)\.(\w+)\s*\]\s*=\s*\{")
EVENT_REF_RE = re.compile(r"\b(EventConstants|NetEventConstants)\.(\w+)")
DISPATCH_RE = re.compile(r"\b(dispatch|Dispatch|fire|Fire|notify|Notify|emit|Emit|trigger|Trigger)\w*\s*\(")
LISTEN_RE = re.compile(r"\b(add|on|listen|Listen|register|Register|subscribe|Subscribe)[A-Z]?\w*\s*\(")
CALL_RE = re.compile(r"\bself[:.](\w+)\s*\(")
LOADCONFIG_RE = re.compile(r"""pg\.loadConfig\s*\(\s*["']([A-Za-z0-9_.]+)["']\s*\)""")
DISPATCH_CALL_RE = re.compile(
    r"[.:]\s*dispatch\s*\(\s*(?:EventConstants|NetEventConstants)\.(\w+)"
)
LISTEN_CALL_RE = re.compile(
    r"[.:]\s*(?:addListener|addEventListener|on)\s*\(\s*(?:EventConstants|NetEventConstants)\.(\w+)"
)
MANAGER_RE = re.compile(r"^[\w.]*(ConfigManager|ConfigMgr)$")


def _body(text: str, signature: str, limit: int = 4000) -> str:
    position = text.find(signature)
    if position < 0:
        return ""
    start = position + len(signature)
    following = text.find("\nfunction ", start)
    end = min(len(text), start + limit) if following < 0 else min(following, start + limit)
    return text[start:end]


IDIOM_PATTERNS = [
    ("pg.loadConfig('<Table>')", r"""pg\.loadConfig\s*\(\s*["'][A-Za-z0-9_.]+["']"""),
    ("getConfigMgr", r"getConfigMgr\s*\("),
    ("pg.load('configs')", r"""pg\.load\s*\(\s*["']configs["']\s*\)"""),
    ("configs.<Table>", r"""\bconfigs\.[A-Z][A-Za-z0-9_]*"""),
    ("Cfg.<Table>", r"\bCfg\.[A-Z][A-Za-z0-9_]*"),
    ("require('configs.x')", r"""require\s*\(?\s*["']configs\."""),
    ("ConfigManager name", r"[A-Za-z]*Config(Manager|Mgr)"),
    ("DatabaseCenter.<x>", r"\bDatabaseCenter\.[a-zA-Z_]+"),
    ("ModuleControllerCenter", r"\bModuleControllerCenter\."),
    ("EventsCenter dispatch", r"\bEvents?(Center|Mgr|Manager)\s*[.:]\s*\w+"),
    (":dispatch(", r"[.:]\s*dispatch\s*\("),
    ("dispatchEvent", r"[.:]\s*dispatchEvent\s*\("),
    ("self:addListener(Const)", r"[.:]\s*addListener\s*\(\s*(EventConstants|NetEventConstants)\."),
    ("DatabaseConst[", r"\bDatabaseConst\s*\["),
    ("addEventListener", r"[.:]\s*addEventListener\s*\("),
    ("handleNetMsg", r"\bhandleNetMsg\b"),
    ("C2SName.<X>", r"\bC2SName\.\w+"),
]


def evidence(export_dir: str, outdir: str, sample_files: int = 8, sample_bytes: int = 6000) -> dict:
    """Count the real access idioms and keep a few representative source files.

    The point is to stop guessing: the counters tell us which pattern the codebase
    actually uses for config access / event dispatch, and the samples are small
    enough to commit as evidence for the next regex fix.
    """
    study_dir = os.path.join(outdir, "study")
    samples_dir = os.path.join(study_dir, "samples")
    os.makedirs(samples_dir, exist_ok=True)

    compiled = [(name, re.compile(pattern)) for name, pattern in IDIOM_PATTERNS]
    counts = {name: 0 for name, _pattern in compiled}
    files = {name: set() for name, _pattern in compiled}

    sample_targets = [
        re.compile(r"[A-Za-z]*Config(Manager|Mgr)"),
        re.compile(r"getConfigMgr\s*\("),
        re.compile(r"[.:]\s*dispatch\s*\("),
    ]
    taken: dict[int, int] = {}

    for _bundle, asset, text in text_assets(export_dir):
        for name, pattern in compiled:
            found = len(pattern.findall(text))
            if found:
                counts[name] += found
                files[name].add(asset)
        for index, pattern in enumerate(sample_targets):
            if taken.get(index, 0) >= sample_files:
                continue
            if not pattern.search(text):
                continue
            taken[index] = taken.get(index, 0) + 1
            safe = re.sub(r"[^A-Za-z0-9_.-]", "_", asset)
            path = os.path.join(samples_dir, f"{index}_{safe}.lua.txt")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(f"-- asset: {asset}\n")
                fh.write(text[:sample_bytes])

    rows = [
        [name, counts[name], len(files[name])]
        for name in counts
    ]
    rows.sort(key=lambda row: -row[1])
    write_csv(
        os.path.join(study_dir, "idiom_counts.csv"),
        ["idiom", "matches", "files"],
        rows,
    )
    return {"idioms": {name: counts[name] for name in counts}}


def _type_kind(namespace: str) -> str:
    framework = (
        "System",
        "Microsoft",
        "MS.",
        "Mono",
        "UnityEngine",
        "Unity.",
        "Unity",
        "TMPro",
        "Newtonsoft",
        "Spine",
        "DG.",
        "Firebase",
        "Google",
        "Facebook",
        "Best",
        "ZenFulcrum",
        "JetBrains",
        "nunit",
        "Internal",
        "AOT",
        "ICSharpCode",
        "SevenZip",
        "SharpZipLib",
        "Org.",
        "WebSocketSharp",
        "LitJson",
        "MessagePack",
        "ProtoBuf",
        "Sirenix",
        "Coffee",
        "UITweener",
        "Demo",
        "Test",
    )
    if not namespace:
        return "game"
    return "framework" if namespace.startswith(framework) else "game"


CS_REF_RE = re.compile(r"\bCS\.([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+)")


def csharp_binding(export_dir: str, outdir: str) -> dict:
    """Which C# types the Lua side touches (`CS.LB.UISystem.UIView`, `typeof(CS.X)`).

    The Lua code never names a C# type without the `CS.` prefix, so this is a clean
    bridge: every reference can be resolved against il2cpp/game_types.csv when that
    stage has already run.
    """
    study_dir = os.path.join(outdir, "study")
    os.makedirs(study_dir, exist_ok=True)

    usage: dict[str, int] = collections.Counter()
    files: dict[str, set[str]] = collections.defaultdict(set)
    for _bundle, asset, text in text_assets(export_dir):
        for match in CS_REF_RE.finditer(text):
            reference = match.group(1)
            usage[reference] += 1
            files[reference].add(asset)

    # longest reference first, so LB.A.B wins over LB.A
    known_full: dict[str, str] = {}
    known_kind: dict[str, str] = {}
    known_short: dict[str, list[str]] = collections.defaultdict(list)
    for name in ("types.csv", "game_types.csv"):
        types_csv = os.path.join(outdir, "il2cpp", name)
        if not os.path.isfile(types_csv):
            continue
        with open(types_csv, newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                full = f"{row['namespace']}.{row['type']}" if row["namespace"] else row["type"]
                known_full[full] = full
                known_kind[full] = _type_kind(row["namespace"])
                known_short[row["type"]].append(full)

    rows = []
    matched = 0
    for reference, count in usage.most_common():
        resolution = "unmatched"
        target = ""
        parts = reference.split(".")
        for cut in range(len(parts), 1, -1):
            candidate = ".".join(parts[:cut])
            if candidate in known_full:
                resolution = "full" if cut == len(parts) else "prefix"
                target = candidate
                break
        if not target:
            short = known_short.get(parts[-1]) or known_short.get(parts[0])
            if short:
                resolution = "name"
                target = short[0]
        if target:
            matched += 1
        rows.append(
            [
                reference,
                resolution,
                target,
                known_kind.get(target, ""),
                count,
                len(files[reference]),
            ]
        )

    write_csv(
        os.path.join(study_dir, "csharp_binding.csv"),
        ["lua_reference", "resolution", "csharp_type", "kind", "occurrences", "files"],
        rows,
    )
    return {"references": len(usage), "resolved": matched}


def wiring(export_dir: str, outdir: str) -> dict:
    """Two-hop config linkage, net message map, event inventory, lifecycle chains."""
    study_dir = os.path.join(outdir, "study")
    os.makedirs(study_dir, exist_ok=True)

    assets: dict[str, str] = {}
    for bundle, asset, text in text_assets(export_dir):
        assets[asset] = text

    # ---- hop 1: manager -> config table ---------------------------------
    # Real idiom (from study/samples):  XxxConfigManager:getAllX() -> pg.loadConfig("Table")
    manager_configs: dict[str, set[str]] = {}
    for asset, text in assets.items():
        if not MANAGER_RE.match(asset):
            continue
        configs = {match.group(1) for match in LOADCONFIG_RE.finditer(text)}
        configs |= {match.group(1) for match in CONFIG_REQUIRE_RE.finditer(text)}
        if configs:
            manager_configs[asset] = configs

    # ---- hop 2: feature package -> manager -------------------------------
    # Modules do not name their manager; they call self:getConfigMgr(), which the
    # module's own package wires up.  So the honest link is the package boundary.
    config_rows = []
    for manager, configs in sorted(manager_configs.items()):
        package = manager.rsplit(".", 1)[0]
        users = sorted(
            asset
            for asset in assets
            if asset != manager and asset.startswith(package + ".")
        )
        for config in sorted(configs):
            config_rows.append([config, manager, len(users), ";".join(users[:10])])
    config_rows.sort(key=lambda row: (row[0], -row[2]))
    write_csv(
        os.path.join(study_dir, "config_map.csv"),
        ["config", "config_manager", "module_count", "modules"],
        config_rows,
    )

    # ---- net messages ---------------------------------------------------
    defined: dict[tuple[str, str], str] = {}
    for asset, text in assets.items():
        for match in CONST_DEF_RE.finditer(text):
            defined[(match.group(1), match.group(2))] = asset
    handlers: dict[tuple[str, str], set[str]] = collections.defaultdict(set)
    for asset, text in assets.items():
        for match in CONST_REF_RE.finditer(text):
            key = (match.group(1), match.group(2))
            if defined.get(key) == asset:
                continue
            handlers[key].add(asset)
    message_rows = []
    for key in sorted(set(defined) | set(handlers)):
        direction, name = key
        users = sorted(handlers.get(key, set()))
        message_rows.append(
            [f"{direction}.{name}", direction, defined.get(key, ""), len(users), ";".join(users[:8])]
        )
    write_csv(
        os.path.join(study_dir, "net_messages.csv"),
        ["message", "direction", "defined_in", "handler_count", "handlers"],
        message_rows,
    )

    # ---- events ---------------------------------------------------------
    # Real idiom: self:dispatch(EventConstants.X, ...) / self:addListener(EventConstants.X, f)
    event_roles: dict[str, dict[str, set[str]]] = collections.defaultdict(
        lambda: {"dispatch": set(), "listen": set(), "read": set()}
    )
    for asset, text in assets.items():
        dispatched = set(DISPATCH_CALL_RE.findall(text))
        listened = set(LISTEN_CALL_RE.findall(text))
        referenced = {f"{m.group(1)}.{m.group(2)}" for m in EVENT_REF_RE.finditer(text)}
        for name in referenced:
            event_roles[name]["read"].add(asset)
            short = name.split(".", 1)[1]
            if short in dispatched:
                event_roles[name]["dispatch"].add(asset)
            if short in listened:
                event_roles[name]["listen"].add(asset)
    event_rows = []
    for name, roles in sorted(event_roles.items()):
        event_rows.append(
            [
                name,
                len(roles["dispatch"]),
                len(roles["listen"]),
                len(roles["read"]),
                ";".join(sorted(roles["dispatch"])[:4]),
                ";".join(sorted(roles["listen"])[:4]),
            ]
        )
    event_rows.sort(key=lambda row: -(row[1] + row[2]))
    write_csv(
        os.path.join(study_dir, "events.csv"),
        ["event", "dispatchers", "listeners", "readers", "dispatch_in", "listen_in"],
        event_rows,
    )

    # ---- lifecycle chains ----------------------------------------------
    FUNC_RE = re.compile(r"function\s+([\w.]+)[:.]{1,2}(\w+)\s*\(([^)]*)\)")
    lifecycle_lines = [
        "# تسلسل دورة الحياة (مُستخرج من النواة)",
        "",
        "لكل دالة في طبقة الإطار: المهام التي تناديها `self:...` بالترتيب داخل جسم الدالة.",
        "",
    ]
    framework_assets = [
        asset
        for asset in sorted(assets)
        if asset.startswith(("core.framework.mvc.", "core.framework.loop.", "core.framework.frameload."))
    ]
    for asset in framework_assets:
        text = assets[asset]
        blocks = []
        for match in FUNC_RE.finditer(text):
            calls = []
            body = _body(text, match.group(0), 3000)
            for call in CALL_RE.finditer(body):
                name = call.group(1)
                if name not in calls:
                    calls.append(name)
            if not calls:
                continue
            signature = f"{match.group(2)}({match.group(3).strip()[:40]})"
            blocks.append(f"**`{signature}`** → " + " → ".join(f"`{c}`" for c in calls[:10]))
        if blocks:
            lifecycle_lines.append(f"## `{asset}`")
            lifecycle_lines.append("")
            lifecycle_lines.extend(blocks[:18])
            lifecycle_lines.append("")
    with open(os.path.join(study_dir, "lifecycle.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lifecycle_lines) + "\n")

    return {
        "config_links": len(config_rows),
        "config_managers": len(manager_configs),
        "messages": len(message_rows),
        "messages_defined": len(defined),
        "events": len(event_rows),
        "lifecycle_assets": len(framework_assets),
    }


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
        "wiring": wiring(export_dir, outdir),
        "evidence": evidence(export_dir, outdir),
        "csharp": csharp_binding(export_dir, outdir),
    }
    with open(os.path.join(study_dir, "study.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    return payload
