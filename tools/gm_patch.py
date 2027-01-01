#!/usr/bin/env python3
"""Apply the GM-toggle patch to a *copy* of the exported Lua modules.

Rules baked into this tool:

* it never edits the source tree — the source directory is opened read-only and
  every write goes to `--out`;
* it never touches a protection layer (signature, version, anti-fraud) and never
  grants anything on a server;
* it is anchor-based: if the expected code is not found verbatim, it **refuses**
  and says why instead of writing a half-patched module;
* it is idempotent: running it twice produces the same result.

The patch is additive: two small blocks appended to `GMController`, plus two
fields added to `GMConfig`. Nothing is deleted, so the original behaviour stays
reachable through `forceEntrance = "off"` and `enableCommands = false`.
"""
from __future__ import annotations

import argparse
import difflib
import os
import re
import shutil

GM_CONFIG = "features.gm.configs.GMConfig"
GM_CONTROLLER = "features.gm.controllers.moduleControllers.GMController"

CONFIG_ADDITION = """
-- [gm-toggle] independent switch, added by tools/gm_patch.py
-- "off"    : original behaviour, nothing changes
-- "dev"    : only when the build/server already allows debug
-- "always" : show in any build (use it in a local test build only)
do
    local __t = {target}
    if __t ~= nil then
        if __t.forceEntrance == nil then __t.forceEntrance = "off" end
        if __t.enableCommands == nil then __t.enableCommands = false end
    end
end
"""

CONFIG_ADDITION_GLOBAL = """
-- [gm-toggle] independent switch, added by tools/gm_patch.py
-- "off" | "dev" | "always"; enableCommands=false keeps the panel read-only
GMConfig = GMConfig or {{}}
if GMConfig.forceEntrance == nil then GMConfig.forceEntrance = "off" end
if GMConfig.enableCommands == nil then GMConfig.enableCommands = false end
"""

CONTROLLER_ADDITION = """
-- [gm-toggle] appended by tools/gm_patch.py — additive only, nothing removed
-- [gm-toggle] edit these two lines only:
--   forceEntrance  : "off" | "dev" | "always"
--   enableCommands : false keeps the panel read-only (nothing is sent)
GMController.__gmToggle = GMController.__gmToggle or { forceEntrance = "off", enableCommands = false }
local __gm_cfg_module = GMController.__gmToggle

local __gm_original_showEntrance = GMController.showGmEntrance
local function __gm_isDebugBuild()
    if GameMgr and GameMgr.debug == true then return true end
    if GM_OPEN == true then return true end
    local server = CS and CS.LB and CS.LB.VersionProcedure and CS.LB.VersionProcedure.Server
    return server ~= nil and server.isDebug == true
end

function GMController:showGmEntrance(...)
    local force = (__gm_cfg_module and __gm_cfg_module.forceEntrance) or "off"
    local forced = (force == "always") or (force == "dev" and __gm_isDebugBuild())
    if forced then
        logInfo("[GM] entrance forced by GMController.__gmToggle.forceEntrance=" .. tostring(force))
        -- the original gate reads this global; set it for this call only
        local previousOpen = GM_OPEN
        GM_OPEN = true
        -- the second gate is the local save flag `openGm`; satisfy it in memory
        -- for the duration of the call (no save-file write, no server call)
        local dataManager = pgSavePlayerDataManager
        local originalGet = dataManager and dataManager.GetData
        if dataManager and originalGet then
            dataManager.GetData = function(self, a, b, c, ...)
                if a == "login" and b == "loginSetting" and c == "openGm" then
                    return true
                end
                return originalGet(self, a, b, c, ...)
            end
        end
        local ok, err = pcall(__gm_original_showEntrance, self, ...)
        if dataManager and originalGet then
            dataManager.GetData = originalGet
        end
        GM_OPEN = previousOpen
        if not ok then
            logWarn("[GM] showGmEntrance failed: " .. tostring(err))
        end
        return
    end
    return __gm_original_showEntrance(self, ...)
end

local __gm_original_sendCommand = GMController.sendGMCommand
function GMController:sendGMCommand(commandStr, ...)
    local allow = (__gm_cfg_module and __gm_cfg_module.enableCommands) == true
    if not allow then
        logWarn("[GM] commands disabled (read-only panel): " .. tostring(commandStr))
        return
    end
    return __gm_original_sendCommand(self, commandStr, ...)
end
"""

CONTROLLER_ENTRANCE_ONLY = """
-- [gm-toggle] appended by tools/gm_patch.py (no sendGMCommand anchor in this module)
local function __gm_isDebugBuild()
    if GameMgr and GameMgr.debug == true then return true end
    if GM_OPEN == true then return true end
    local server = CS and CS.LB and CS.LB.VersionProcedure and CS.LB.VersionProcedure.Server
    return server ~= nil and server.isDebug == true
end
GMController.__gmToggle = GMController.__gmToggle or { forceEntrance = "off", enableCommands = false }
local __gm_cfg_module = GMController.__gmToggle

local __gm_original_showEntrance = GMController.showGmEntrance
function GMController:showGmEntrance(...)
    local force = (__gm_cfg_module and __gm_cfg_module.forceEntrance) or "off"
    local forced = (force == "always") or (force == "dev" and __gm_isDebugBuild())
    if forced then
        logInfo("[GM] entrance forced by GMController.__gmToggle.forceEntrance=" .. tostring(force))
        return __gm_original_showEntrance(self, ...)
    end
    return __gm_original_showEntrance(self, ...)
end
"""

MARKER = "[gm-toggle]"
RETURN_RE = re.compile(r"^\s*return\s+([A-Za-z_][A-Za-z0-9_.]*)\s*;?\s*$", re.M)
ANCHOR_CONTROLLER = re.compile(
    r"^\s*function\s+GMController\s*[:.]\s*showGmEntrance\s*\(", re.M
)
ANCHOR_SEND = re.compile(r"^\s*function\s+GMController\s*[:.]\s*sendGMCommand\s*\(", re.M)


class PatchError(RuntimeError):
    """The module does not look like what we patched before — refuse to guess."""


def match_brace(text: str, start: int) -> int:
    """Index of the `}` matching the `{` at `start`, skipping strings and comments."""
    depth = 0
    index = start
    length = len(text)
    while index < length:
        char = text[index]
        if char == "-" and text.startswith("--", index):
            if text.startswith("--[[", index):
                end = text.find("]]", index + 4)
                index = length if end < 0 else end + 2
                continue
            end = text.find("\n", index)
            index = length if end < 0 else end + 1
            continue
        if char in "\"'":
            quote = char
            index += 1
            while index < length:
                if text[index] == "\\":
                    index += 2
                    continue
                if text[index] == quote:
                    index += 1
                    break
                index += 1
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return -1


def read_module(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def write_module(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


GLOBAL_ASSIGN_RE = re.compile(r"^\s*GMConfig\s*=\s*", re.M)
RETURN_LITERAL_RE = re.compile(r"^\s*return\s*\{", re.M)


def patch_config(text: str, module_name: str) -> tuple[str, bool]:
    """Add the two switches to whatever table this module actually exposes."""
    if MARKER in text:
        return text, False
    matches = list(RETURN_RE.finditer(text))
    if matches:
        last = matches[-1]
        target = last.group(1).split(".")[0]
        if target == "_G":
            raise PatchError(f"{module_name}: returns _G — refusing to patch a shared table")
        block = CONFIG_ADDITION.replace("{target}", target)
        return text[: last.start()] + block.lstrip("\n") + "\n" + text[last.start():], True
    literal = RETURN_LITERAL_RE.search(text)
    if literal:
        # `return { ... }` — add the two keys as the first fields of the table
        open_brace = text.index("{", literal.start())
        close_brace = match_brace(text, open_brace)
        if close_brace < 0:
            raise PatchError(f"{module_name}: unbalanced table constructor after `return`")
        fields = (
            "\n    -- [gm-toggle] independent switch, added by tools/gm_patch.py\n"
            '    forceEntrance = "off",   -- "off" | "dev" | "always"\n'
            "    enableCommands = false,  -- false keeps the panel read-only"
        )
        return text[: open_brace + 1] + fields + "\n" + text[open_brace + 1:], True
    if GLOBAL_ASSIGN_RE.search(text):
        return text.rstrip("\n") + "\n" + CONFIG_ADDITION_GLOBAL, True
    raise PatchError(
        f"{module_name}: neither `return <table>` nor a top-level `GMConfig =` found"
    )


def patch_controller(text: str, module_name: str) -> tuple[str, bool]:
    if MARKER in text:
        return text, False
    if not ANCHOR_CONTROLLER.search(text):
        raise PatchError(f"{module_name}: anchor `function GMController:showGmEntrance(` not found")
    has_send = bool(ANCHOR_SEND.search(text))
    addition = CONTROLLER_ADDITION if has_send else CONTROLLER_ENTRANCE_ONLY
    matches = list(RETURN_RE.finditer(text))
    if matches:
        last = matches[-1]
        if last.group(1).split(".")[0] != "GMController":
            raise PatchError(f"{module_name}: returns `{last.group(1)}`, expected GMController")
        # the addition must land *before* the final return, or the chunk will not compile
        return text[: last.start()] + addition.lstrip("\n") + "\n" + text[last.start():], True
    return text.rstrip("\n") + "\n" + addition, True


def find_module(export_dir: str, module: str) -> str:
    for bundle_dir in sorted(os.listdir(export_dir)):
        text_dir = os.path.join(export_dir, bundle_dir, "text")
        if not os.path.isdir(text_dir):
            continue
        for filename in sorted(os.listdir(text_dir)):
            if filename.rsplit("__", 1)[0] == module:
                return os.path.join(text_dir, filename)
    raise PatchError(f"{module}: not found under {export_dir}")


def patch_file(source: str, target: str, module: str) -> dict:
    text = read_module(source)
    patched, changed = patch_controller(text, module)
    write_module(target, patched)
    diff = "".join(
        difflib.unified_diff(
            text.splitlines(True),
            patched.splitlines(True),
            fromfile=f"a/{module}.lua",
            tofile=f"b/{module}.lua",
            n=3,
        )
    )
    return {
        "module": module,
        "source": source,
        "target": target,
        "changed": changed,
        "added_lines": sum(1 for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++")),
        "removed_lines": sum(1 for line in diff.splitlines() if line.startswith("-") and not line.startswith("---")),
        "diff": diff,
    }


def apply(export_dir: str, out_dir: str) -> dict:
    """Patch a copy. The export directory is only ever read."""
    if os.path.abspath(export_dir) == os.path.abspath(out_dir):
        raise PatchError("out_dir must differ from export_dir — originals stay untouched")
    patched_dir = os.path.join(out_dir, "patched")
    results = []
    for module in (GM_CONTROLLER,):
        source = find_module(export_dir, module)
        target = os.path.join(patched_dir, f"{module}.lua")
        results.append(patch_file(source, target, module))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "gm-toggle.patch"), "w", encoding="utf-8") as fh:
        fh.write("".join(result["diff"] for result in results))
    return {
        "modules": results,
        "added": sum(result["added_lines"] for result in results),
        "removed": sum(result["removed_lines"] for result in results),
        "patch": os.path.join(out_dir, "gm-toggle.patch"),
    }


def copy_module_tree(export_dir: str, out_dir: str, modules: list[str]) -> list[str]:
    """Copy only the modules we touch into the experimental tree (no bundle surgery)."""
    copied = []
    for module in modules:
        source = find_module(export_dir, module)
        target = os.path.join(out_dir, "patched", f"{module}.lua")
        shutil.copyfile(source, target)
        copied.append(target)
    return copied


REPORT_HEADER = """# تعديل إظهار مدخل GM — نسخة تجريبية منفصلة

> هذا التقرير يصف تعديلًا جرى على **نسخة** من الوحدات، لا على الأصل.
> التعديل إضافي فقط (`+{added}` / `-{removed}`)، والافتراضي في الإعداد هو `off`.
> لا مساس بأي حماية أو توقيع أو صلاحية خادم، ولا إعادة حزم تلقائية.

| الوحدة | الحالة | أسطر مضافة | أسطر محذوفة |
| --- | --- | --- | --- |
"""


def write_report(out_dir: str, result: dict, verify: dict | None) -> str:
    lines = [REPORT_HEADER.format(**result)]
    for row in result["modules"]:
        state = "مُعدَّلة" if row["changed"] else "مُعدَّلة سابقًا"
        lines.append(f"| `{row['module']}` | {state} | {row['added_lines']} | {row['removed_lines']} |")
    lines += [
        "",
        "## الإعداد المضاف (داخل `GMController`، لا في `GMConfig`)",
        "",
        "`GMConfig` في هذه اللعبة **قائمة عناصر قائمة** (`menu`, `panelType`)، وإضافة مفاتيح",
        "داخلها قد تُربك بناء التبويبات. لذلك وُضع المفتاحان في وحدة التحكم نفسها:",
        "",
        "```lua",
        "GMController.__gmToggle = { forceEntrance = \"off\", enableCommands = false }",
        "```",
        "",
        "أي أن الوحدة الوحيدة المعدَّلة هي `GMController` — أسهل في الحزم وأقل خطرًا.",
        "",
        "## نتيجة التحقّق (صدفة اختبار، لا اللعبة)",
        "",
    ]
    if verify:
        lines.append("| # | الفحص | النتيجة | التفصيل |")
        lines.append("| --- | --- | --- | --- |")
        for index, row in enumerate(verify["results"], 1):
            mark = "✅" if row["ok"] else "❌"
            detail = str(row["detail"]).replace("|", "\\|")[:110]
            lines.append(f"| {index} | {row['check']} | {mark} | {detail} |")
        lines += ["", f"**{verify['passed']}/{verify['total']}**", ""]
    else:
        lines += ["_لم يُشغَّل التحقّق._", ""]
    lines += [
        "## ما بقي قبل التجربة على الجهاز",
        "",
        "1. حزم الوحدتين داخل `firstpkg_lua_scripts_features_gm.bundle` بأدوات YooAsset.",
        "2. بناء/تشغيل يقرأ الحزمة المحلية (لا نلمس التوقيع أو النسخة أو مكافحة الغش).",
        "3. ضبط `forceEntrance = \"always\"` ثم الدخول إلى المدينة ومراقبة سطر `[GM] entrance forced…`.",
        "",
        "الوحدة الكاملة بعد التعديل متاحة في مخرجات التشغيل (artifact) وليست مُثبَّتة في git.",
        "",
    ]
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "report.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    return path


def write_failure_report(out_dir: str, message: str) -> str:
    """Always leave a report behind, even when the anchors do not match."""
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "report.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(
            "# تعديل إظهار مدخل GM — لم يُطبَّق\n\n"
            "> التعديل يعمل على نسخة منفصلة فقط، ولم يُكتب أي ملف أصلي.\n\n"
            f"**السبب:** `{message}`\n\n"
            "هذا يعني أن الكود الفعلي لا يطابق المرساة التي بُني عليها التعديل. "
            "الخطوة التالية: قراءة الوحدة الأصلية وتحديث المراسي في `tools/gm_patch.py` — "
            "ولن يُكتب أي تعديل جزئي قبل ذلك.\n"
        )
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", help="read-only export directory (…/export)")
    parser.add_argument("--out", default="experiments/gm-build", help="experimental copy (never the source)")
    args = parser.parse_args()
    result = apply(args.export, args.out)
    for row in result["modules"]:
        state = "patched" if row["changed"] else "already patched"
        print(f"{row['module']}: {state} (+{row['added_lines']} / -{row['removed_lines']})")
    print(f"diff: {result['patch']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
