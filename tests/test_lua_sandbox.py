"""The config sandbox: real Lua execution with no reach outside the chunk."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import mnara_analysis  # noqa: E402
import mnara_lua_sandbox as sandbox  # noqa: E402

HAS_LUA = sandbox.available()


@unittest.skipUnless(HAS_LUA, "lupa is not installed")
class SandboxTests(unittest.TestCase):
    def test_plain_table(self):
        value = sandbox.run_config('return { { id = 1 }, { id = 2 } }')
        self.assertEqual(value, [{"id": 1}, {"id": 2}])

    def test_require_and_enums_do_not_break_the_chunk(self):
        code = (
            'local MapUtils = require "features.map.MapUtils"\n'
            "local Kind = Enums.Troop.Kind\n"
            "return { { id = 1, kind = Kind.Infantry, speed = MapUtils.DEFAULT, name = 'بارجة' } }\n"
        )
        value = sandbox.run_config(code)
        self.assertEqual(value[0]["id"], 1)
        self.assertEqual(value[0]["name"], "بارجة")
        self.assertIsNone(value[0]["kind"])  # a runtime value, not data

    def test_commented_builder_style(self):
        code = """local timer
-- تعليق
return
{
    { height = 40, content = { { label = ">>背包<<" } } },
    { height = 60, content = {} },
}
"""
        value = sandbox.run_config(code)
        self.assertEqual(len(value), 2)
        self.assertEqual(value[0]["content"][0]["label"], ">>背包<<")

    def test_assignment_only_file(self):
        value = sandbox.run_config("local data = { { id = 1 }, { id = 2 }, { id = 3 } }\nreturn data\n")
        self.assertEqual(sandbox.rows_of(value), 3)

    def test_exported_table_is_recovered(self):
        code = (
            "pg = pg or {}\nlocal M = {}\n"
            "M[1] = { id = 1 }\nM[2] = { id = 2 }\nM[3] = { id = 3 }\n"
            "pg.exports.BuildingUpgradeConfig = M\n"
        )
        value = sandbox.run_config(code)
        self.assertEqual(sandbox.rows_of(value), 3)

    def test_comment_with_the_word_return_still_returns(self):
        code = "-- return the table at the end\nlocal t = {}\nt[1] = { id = 1 }\nt[2] = { id = 2 }\nreturn t\n"
        self.assertEqual(sandbox.rows_of(sandbox.run_config(code)), 2)

    def test_a_class_module_is_not_data(self):
        with self.assertRaises(sandbox.LuaSandboxError):
            sandbox.run_config("local M = class('M')\nfunction M:a() end\n")

    def test_syntax_error_is_reported(self):
        with self.assertRaises(sandbox.LuaSandboxError):
            sandbox.run_config("return { { id = 1 ,, }")

    def test_runaway_loop_is_stopped(self):
        with self.assertRaises(sandbox.LuaSandboxError):
            sandbox.run_config("local i = 0 while true do i = i + 1 end return { { id = 1 } }", seconds=0.3)

    def test_no_access_to_files(self):
        # `io` is nil, so `io.open` can only reach the inert stub — never the disk
        value = sandbox.run_config('return { { handle = io.open("/etc/passwd"), read = io.open("/etc/passwd"):read("*a") } }')
        self.assertIsNone(value[0]["handle"])
        self.assertIsNone(value[0]["read"])

    def test_dangerous_globals_are_gone(self):
        value = sandbox.run_config(
            "return { { os = type(os.execute), pb = type(package.loadlib), lf = type(dofile) } }"
        )
        # real os.execute/package.loadlib/dofile are functions; here they are the stub table
        self.assertEqual(value[0]["os"], "table")
        self.assertEqual(value[0]["pb"], "table")
        self.assertEqual(value[0]["lf"], "table")


class ConversionTests(unittest.TestCase):
    def test_lua_files_become_tables_and_failures_are_logged(self):
        with tempfile.TemporaryDirectory() as root:
            bundle = os.path.join(root, "firstpkg_lua_configs", "text")
            os.makedirs(bundle)
            files = {
                "TroopConfig__a.txt": 'local M = require "x"\nreturn { { id = 1, kind = M.K }, { id = 2 } }\n',
                "PlainConfig__b.txt": "return { { id = 1 } }\n",
                "Broken__c.txt": "return { { id = 1 ,, }\n",
            }
            for name, body in files.items():
                with open(os.path.join(bundle, name), "w", encoding="utf-8") as fh:
                    fh.write(body)
            out = os.path.join(root, "out")
            result = mnara_analysis.convert_configs(root, out)
            self.assertEqual(result["tables"], 2)
            self.assertEqual(result["failures"], 1)
            self.assertTrue(os.path.isfile(os.path.join(out, "configs", "TroopConfig.json")))
            self.assertTrue(os.path.isfile(os.path.join(out, "configs_lua_report.md")))
            with open(os.path.join(out, "configs_catalog.csv"), encoding="utf-8") as fh:
                header = fh.readline().strip().split(",")
            self.assertIn("method", header)
            with open(os.path.join(out, "configs", "PlainConfig.json"), encoding="utf-8") as fh:
                self.assertEqual(json.load(fh), [{"id": 1}])


class DiscoveryTests(unittest.TestCase):
    """Files that start with a BOM, comments or GB18030 must not be silently skipped."""

    def test_bom_and_comments_are_data(self):
        self.assertTrue(mnara_analysis.looks_like_data("\ufeff-- 注释\nlocal t = {}\nreturn t".encode("utf-8")))
        self.assertTrue(mnara_analysis.looks_like_data(b"-- only a comment\nreturn { { id = 1 } }"))
        self.assertFalse(mnara_analysis.looks_like_data(b"plain text without any table\n"))
        # a module that starts with `local` passes the cheap filter and is skipped later
        self.assertTrue(mnara_analysis.looks_like_data(b"local M = class('M')\nfunction M:a() end"))

    def test_block_comment_header_is_data(self):
        body = "--[[\n مولّد آليًا\n]]\nreturn { { id = 1 } }"
        self.assertTrue(mnara_analysis.looks_like_data(body.encode("utf-8")))

    def test_config_named_files_are_never_dropped(self):
        with tempfile.TemporaryDirectory() as root:
            bundle = os.path.join(root, "firstpkg_lua_configs_data", "text")
            os.makedirs(bundle)
            with open(os.path.join(bundle, "configs.data.T__1.txt"), "w", encoding="utf-8") as fh:
                fh.write("--[[ header ]]\nreturn { { id = 1 }, { id = 2 } }\n")
            out = os.path.join(root, "out")
            self.assertEqual(mnara_analysis.convert_configs(root, out)["tables"], 1)

    def test_gb18030_is_decoded(self):
        text, encoding = mnara_analysis.decode_text('return { { id = 1 } } -- 中文'.encode("gb18030"))
        self.assertEqual(encoding, "gb18030")
        self.assertIn("中文", text)

    def test_code_modules_are_skipped_not_counted_as_failures(self):
        with tempfile.TemporaryDirectory() as root:
            bundle = os.path.join(root, "lua_scripts", "text")
            os.makedirs(bundle)
            with open(os.path.join(bundle, "SomeModule__a.txt"), "w", encoding="utf-8") as fh:
                fh.write("local M = class('M')\nfunction M:onLoaded() end\nreturn M\n")
            out = os.path.join(root, "out")
            result = mnara_analysis.convert_configs(root, out)
            self.assertEqual(result["tables"], 0)
            self.assertEqual(result["failures"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
