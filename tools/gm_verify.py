#!/usr/bin/env python3
"""Verify the GM-toggle patch by running the patched modules in a stand-in shell.

This is not the game: it is a small Lua state with stubs for the framework
(`class`, `logInfo`, `pgSavePlayerDataManager`, `GameMgr`, `CS`, `PanelConst` …)
so we can prove three things without touching a device, a server or a bundle:

  1. `forceEntrance = "off"`  → the original path runs, no forced marker;
  2. `forceEntrance = "always"` → the entrance path runs, marker present;
  3. `enableCommands = false` → `sendGMCommand` never reaches the sender.

The markers are written by the patch itself, so their presence/absence is direct
evidence that the patched branch did or did not execute.
"""
from __future__ import annotations

import os

STUB_LUA = r"""
local calls = { forced = 0, blocked = 0, sent = 0, opened = 0 }
__calls = calls

function __record(kind, detail)
    calls[kind] = (calls[kind] or 0) + 1
    calls[kind .. "_last"] = detail
end

function logInfo(message) __record("info", tostring(message)) end
function logWarn(message) __record("warn", tostring(message)) end
function logError(message) __record("error", tostring(message)) end
function logDebug(message) end

local universal
universal = setmetatable({}, {
    __index = function() return universal end,
    __call = function() return universal end,
    __tostring = function() return "stub" end,
    __add = function() return 0 end,
    __sub = function() return 0 end,
    __mul = function() return 0 end,
    __div = function() return 0 end,
    __eq = function() return false end,
    __lt = function() return false end,
    __le = function() return false end,
})
__stub = universal
setmetatable(_G, { __index = function() return universal end })

function class(name, base)
    local t = setmetatable({}, { __index = universal })
    t.__cname = name
    t.__base = base
    return t
end
inherit = function(child, base) return child end
singleton = function(name) return class(name) end
tostring = tostring

GM_OPEN = false
GameMgr = { debug = false }
CS = { LB = { VersionProcedure = { Server = nil } } }

__save = {}
pgSavePlayerDataManager = {
    GetData = function(self, a, b, c, dtype, default)
        local key = tostring(a) .. "." .. tostring(b) .. "." .. tostring(c)
        if __save[key] ~= nil then return __save[key] end
        return default
    end,
    SaveData = function(self, a, b, c, value)
        __save[tostring(a) .. "." .. tostring(b) .. "." .. tostring(c)] = value
    end,
}

PanelConst = {
    GMEntrance = { panelname = "GMEntrance", script = "features.gm.controllers.viewControllers.panels.GMEntrance" },
    GMPanel = { panelname = "GMPanel", script = "features.gm.controllers.viewControllers.panels.GMPanel" },
}

ModuleControllerCenter = setmetatable({}, { __index = function() return universal end })
"""


class Shell:
    """A throwaway Lua state that knows just enough about the framework."""

    def __init__(self, config_path: str, controller_path: str):
        import lupa

        self.lua = lupa.LuaRuntime(unpack_returned_tuples=True, register_eval=False)
        self.lua.execute(STUB_LUA)
        self.calls = self.lua.globals()["__calls"]
        self.lua.execute("__modules = {}")
        self.lua.execute(
            """
            require = function(name)
                if __modules[name] ~= nil then return __modules[name] end
                return __stub
            end
            """
        )
        self.config_name = os.path.splitext(os.path.basename(config_path))[0]
        self.controller_name = os.path.splitext(os.path.basename(controller_path))[0]
        self._load(self.config_name, config_path)
        self._load(self.controller_name, controller_path)
        self.lua.execute(
            f"""
            __cfg = __modules[{self.config_name!r}]
            local controller = __modules[{self.controller_name!r}]
            __inst = setmetatable({{}}, {{ __index = controller }})
            controller.rawSendGMCommond = function(self, cmd)
                __record("sent", tostring(cmd))
            end
            """
        )
        self.config = self.lua.globals()["__cfg"]

    def _load(self, name: str, path: str) -> None:
        with open(path, "r", encoding="utf-8") as fh:
            source = fh.read()
        loader = self.lua.eval(
            "function(code) local f, err = load(code, 'module'); if f == nil then return nil, err end; return f end"
        )
        result = loader(source)
        chunk, error = (result if isinstance(result, tuple) else (result, None))
        if chunk is None:
            raise RuntimeError(f"{name}: does not compile — {error}")
        value = chunk()
        self.lua.globals()["__ret_value"] = value
        self.lua.execute(f"__modules[{name!r}] = __ret_value")

    def set_debug(self, flag: bool) -> None:
        self.lua.execute(f"GameMgr.debug = {'true' if flag else 'false'}")

    def set_server_debug(self, flag: bool) -> None:
        self.lua.execute("CS.LB.VersionProcedure.Server = " + ("{ isDebug = true }" if flag else "nil"))

    def set_config(self, force: str, commands: bool) -> None:
        self.config["forceEntrance"] = force
        self.config["enableCommands"] = bool(commands)

    def show_entrance(self) -> None:
        self.lua.execute("__inst:showGmEntrance()")

    def send_command(self, command: str) -> None:
        self.lua.globals()["__cmd"] = command
        self.lua.execute("__inst:sendGMCommand(__cmd)")

    def counter(self, name: str) -> int:
        value = self.calls[name]
        return int(value) if value is not None else 0

    def last(self, name: str) -> str:
        value = self.calls[name + "_last"]
        return str(value) if value is not None else ""


def run(patched_dir: str) -> dict:
    config = os.path.join(patched_dir, "features.gm.configs.GMConfig.lua")
    controller = os.path.join(patched_dir, "features.gm.controllers.moduleControllers.GMController.lua")
    results = []

    def check(name: str, fn, expectation: str):
        try:
            detail = fn()
            results.append({"check": name, "ok": True, "detail": detail, "expectation": expectation})
        except AssertionError as exc:
            results.append({"check": name, "ok": False, "detail": str(exc), "expectation": expectation})
        except Exception as exc:  # a stub gap must be visible, not silent
            results.append({"check": name, "ok": False, "detail": f"{type(exc).__name__}: {exc}", "expectation": expectation})

    def scenario(force: str, commands: bool, debug: bool, server_debug: bool = False):
        shell = Shell(config, controller)
        shell.set_debug(debug)
        shell.set_server_debug(server_debug)
        shell.set_config(force, commands)
        return shell

    def off_case():
        shell = scenario("off", False, debug=False)
        shell.show_entrance()
        assert shell.counter("forced") == 0, f"forced marker appeared with off: {shell.last('info')}"
        return "no forced marker"

    def always_case():
        shell = scenario("always", False, debug=False)
        shell.show_entrance()
        assert shell.counter("forced") == 1 or "[GM] entrance forced" in shell.last("info"), (
            f"forced marker missing: info={shell.last('info')!r} warn={shell.last('warn')!r}"
        )
        return f"marker: {shell.last('info')}"

    def dev_case():
        shell = scenario("dev", False, debug=False)
        shell.show_entrance()
        assert "[GM] entrance forced" not in shell.last("info"), "dev forced without debug build"
        shell2 = scenario("dev", False, debug=True)
        shell2.show_entrance()
        assert "[GM] entrance forced" in shell2.last("info"), "dev did not force in a debug build"
        return "off in release, on in debug"

    def commands_blocked():
        shell = scenario("always", False, debug=False)
        shell.send_command("additem 1001 5")
        assert "[GM] commands disabled" in shell.last("warn"), f"guard missing: {shell.last('warn')!r}"
        assert shell.counter("sent") == 0, "a command escaped to the sender"
        return "blocked, nothing sent"

    def commands_allowed():
        shell = scenario("always", True, debug=False)
        shell.send_command("additem 1001 5")
        assert shell.counter("sent") == 1, "command did not reach the sender when enabled"
        return f"sent: {shell.last('sent')}"

    check("forceEntrance=off keeps the original path", off_case, "no marker")
    check("forceEntrance=always shows the entrance", always_case, "marker present")
    check("forceEntrance=dev follows the build flag", dev_case, "off/hidden split")
    check("enableCommands=false blocks the sender", commands_blocked, "0 sends")
    check("enableCommands=true reaches the sender", commands_allowed, "1 send")
    return {"results": results, "passed": sum(1 for row in results if row["ok"]), "total": len(results)}


def report_lines(data: dict) -> list[str]:
    lines = [
        "# تحقّق من تعديل زر GM (داخل صدفة اختبار، لا اللعبة)",
        "",
        "| # | الفحص | النتيجة | التفصيل |",
        "| --- | --- | --- | --- |",
    ]
    for index, row in enumerate(data["results"], 1):
        mark = "✅" if row["ok"] else "❌"
        detail = str(row["detail"]).replace("|", "\\|")[:120]
        lines.append(f"| {index} | {row['check']} | {mark} | {detail} |")
    lines += ["", f"**النتيجة: {data['passed']}/{data['total']}**", ""]
    return lines


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patched_dir", help="directory with the patched .lua modules")
    parser.add_argument("--report", default="")
    args = parser.parse_args()
    data = run(args.patched_dir)
    text = "\n".join(report_lines(data))
    print(text)
    if args.report:
        os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
        with open(args.report, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return 0 if data["passed"] == data["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
