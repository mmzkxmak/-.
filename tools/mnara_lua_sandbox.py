#!/usr/bin/env python3
"""Execute a config file as real Lua in a sandbox, then take the table it returns.

The literal parser in `mnara_analysis.parse_lua_table` only understands data, while
the game's config files are *code*:

    local zoneDebugTimerId
    return { { height = 40, content = { { label = ">>背包<<" } } } }

or

    local MapUtils = require "features.map.MapUtils"
    return { ... MapLandEntityConfigs.CompType ... }

So we run the chunk with a stub environment: no io, no os, no package loading, an
instruction/时间 budget, and a `require` that returns an inert self-returning table.
Anything the file asks for that does not exist (UE, UnLua, ...) resolves to the same
inert stub instead of nil, which is exactly what a data-only config needs.

Safety: the chunk never touches the filesystem, the network or the game; the state is
throwaway and the whole call is bounded.
"""
from __future__ import annotations

import time

BUDGET_INSTRUCTIONS = 400_000
BUDGET_SECONDS = 2.0

_STUB_LUA = """
local stub
stub = setmetatable({ __stub = true }, {
    __index = function() return stub end,
    __call = function() return stub end,
    __tostring = function() return "stub" end,
    __concat = function(a, b) return tostring(a) .. tostring(b) end,
    __len = function() return 0 end,
    __add = function() return 0 end,
    __sub = function() return 0 end,
    __mul = function() return 0 end,
    __div = function() return 0 end,
    __mod = function() return 0 end,
    __pow = function() return 0 end,
    __unm = function() return 0 end,
    __lt = function() return false end,
    __le = function() return false end,
    __eq = function() return false end,
    __pairs = function() return function() return nil end, stub, nil end,
    __ipairs = function() return function() return nil end, stub, 0 end,
})
return stub
"""


class LuaSandboxError(RuntimeError):
    """The chunk could not be run in the sandbox, or it produced no table."""


def available() -> bool:
    try:
        import lupa  # noqa: F401
    except Exception:
        return False
    return True


def _is_table(value) -> bool:
    return type(value).__name__.endswith("LuaTable")


def to_python(value, depth: int = 0):
    """Convert the returned Lua value into plain JSON-friendly Python."""
    if depth > 32:
        return None
    if _is_table(value):
        try:
            if value["__stub"] is True:
                return None  # a runtime value the config only referenced
        except Exception:
            pass
        items = list(value.items())
        keys = [key for key, _ in items]
        numeric = [key for key in keys if isinstance(key, int)]
        if numeric and len(numeric) == len(keys) and sorted(numeric) == list(range(1, len(numeric) + 1)):
            return [to_python(value[index], depth + 1) for index in range(1, len(numeric) + 1)]
        return {str(key): to_python(item, depth + 1) for key, item in items}
    if isinstance(value, (bool, int, float, str)) or value is None:
        return value
    return None


def limits_for(text: str, budget: int | None = None, seconds: float | None = None) -> tuple[int, float]:
    """Big tables need room: the budget grows with the source, but stays bounded."""
    size = len(text)
    if budget is None:
        budget = min(20_000_000, max(BUDGET_INSTRUCTIONS, size * 8))
    if seconds is None:
        seconds = BUDGET_SECONDS + size / 400_000
    return budget, min(seconds, 30.0)


def run_config(text: str, budget: int | None = None, seconds: float | None = None):
    """Run one config file and return the table it produces."""
    budget, seconds = limits_for(text, budget, seconds)
    if not available():
        raise LuaSandboxError("lupa is not installed")
    import lupa

    deadline = time.monotonic() + seconds
    state = lupa.LuaRuntime(unpack_returned_tuples=True, register_eval=False)
    globals_ = state.globals()
    stub = state.execute(_STUB_LUA)
    globals_["__stub"] = stub
    # unknown globals resolve to the inert stub instead of nil
    state.execute("setmetatable(_G, { __index = function() return __stub end })")
    state.execute(
        """
        local stub = __stub
        io, os, package, dofile, loadfile, load, loadstring = nil, nil, nil, nil, nil, nil, nil
        require = function() return stub end
        print = function() end
        warn = function() end
        collectgarbage = function() end
        """
    )

    def bounce():
        raise LuaSandboxError("instruction budget exceeded")

    def tick():
        if time.monotonic() > deadline:
            raise LuaSandboxError("time budget exceeded")

    globals_["__bounce"] = bounce
    globals_["__tick"] = tick
    state.execute(
        f"debug.sethook(function() __tick() end, '', {max(1000, budget // 8)})"
    )

    chunk = text
    if "return" not in text:
        chunk = "return (function()\n" + text + "\nend)()"
    try:
        value = state.execute(chunk)
    except LuaSandboxError:
        raise
    except Exception as exc:  # lupa wraps Lua errors
        raise LuaSandboxError(f"{type(exc).__name__}: {exc}") from exc
    finally:
        try:
            state.execute("debug.sethook()")
        except Exception:
            pass

    converted = to_python(value)
    if converted is None or converted == "":
        raise LuaSandboxError("chunk returned no table")
    if isinstance(converted, list) and not converted:
        raise LuaSandboxError("chunk returned an empty table")
    return converted


def rows_of(value) -> int:
    if isinstance(value, list):
        return len(value)
    if isinstance(value, dict):
        return len(value)
    return 0
