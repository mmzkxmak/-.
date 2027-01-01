"""The GM toggle: patched on a copy, verified by markers, originals untouched."""
from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import gm_patch  # noqa: E402
import gm_verify  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "gm", "export")


def digest_tree(root: str) -> str:
    sha = hashlib.sha256()
    for base, _dirs, files in sorted(os.walk(root)):
        for name in sorted(files):
            path = os.path.join(base, name)
            sha.update(os.path.relpath(path, root).encode())
            with open(path, "rb") as fh:
                sha.update(fh.read())
    return sha.hexdigest()


class PatchTests(unittest.TestCase):
    def test_source_tree_is_never_touched(self):
        before = digest_tree(FIXTURE)
        with tempfile.TemporaryDirectory() as out:
            gm_patch.apply(FIXTURE, out)
        self.assertEqual(before, digest_tree(FIXTURE))

    def test_patch_is_additive_and_idempotent(self):
        with tempfile.TemporaryDirectory() as out:
            first = gm_patch.apply(FIXTURE, out)
            self.assertGreater(first["added"], 0)
            self.assertEqual(first["removed"], 0)
            digest = digest_tree(os.path.join(out, "patched"))
            gm_patch.apply(FIXTURE, out)
            self.assertEqual(digest, digest_tree(os.path.join(out, "patched")))

        # feeding an already patched file back in must not double-apply
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as again:
            gm_patch.apply(FIXTURE, out)
            bundle = os.path.join(out, "as_export", "features_gm", "text")
            os.makedirs(bundle)
            for name in os.listdir(os.path.join(out, "patched")):
                source = os.path.join(out, "patched", name)
                with open(source, encoding="utf-8") as fh:
                    body = fh.read()
                module = name[:-4]
                with open(os.path.join(bundle, f"{module}__1.txt"), "w", encoding="utf-8") as fh:
                    fh.write(body)
            result = gm_patch.apply(os.path.join(out, "as_export"), again)
            self.assertFalse(any(row["changed"] for row in result["modules"]))
            self.assertEqual(result["added"], 0)

    def test_unknown_anchor_is_refused(self):
        with tempfile.TemporaryDirectory() as export:
            bundle = os.path.join(export, "features_gm", "text")
            os.makedirs(bundle)
            with open(os.path.join(bundle, "features.gm.controllers.moduleControllers.GMController__1.txt"), "w") as fh:
                fh.write("local GMController = class('GMController')\nreturn GMController\n")
            with open(os.path.join(bundle, "features.gm.configs.GMConfig__2.txt"), "w") as fh:
                fh.write("local GMConfig = {}\nreturn GMConfig\n")
            with tempfile.TemporaryDirectory() as out:
                with self.assertRaises(gm_patch.PatchError):
                    gm_patch.apply(export, out)

    def test_out_dir_must_differ(self):
        with self.assertRaises(gm_patch.PatchError):
            gm_patch.apply(FIXTURE, FIXTURE)

    def test_verification_passes(self):
        with tempfile.TemporaryDirectory() as out:
            gm_patch.apply(FIXTURE, out)
            data = gm_verify.run(os.path.join(out, "patched"))
            self.assertEqual(data["passed"], data["total"], data["results"])


if __name__ == "__main__":
    unittest.main(verbosity=2)


class ApplyToProjectTests(unittest.TestCase):
    """The one-command path a non-technical owner will actually run."""

    def test_find_apply_check_cycle(self):
        import gm_apply_to_project as apply_tool

        with tempfile.TemporaryDirectory() as project:
            folder = os.path.join(project, "Assets", "Lua", "features", "gm")
            os.makedirs(folder)
            source = os.path.join(FIXTURE, "features_gm", "text",
                                  "features.gm.controllers.moduleControllers.GMController__12.txt")
            target = os.path.join(folder, "GMController.lua")
            with open(source, encoding="utf-8") as fh:
                body = fh.read()
            with open(target, "w", encoding="utf-8") as fh:
                fh.write(body)

            self.assertEqual(len(apply_tool.find_modules(project)), 1)
            apply_tool.apply(target, "always", False)
            self.assertTrue(os.path.isfile(target + ".bak"))
            state = apply_tool.check(target)
            self.assertIn('forceEntrance = "always"', state)
            self.assertIn("enableCommands = false", state)

            # running it again must not duplicate the block
            with open(target, encoding="utf-8") as fh:
                after_first = fh.read()
            apply_tool.apply(target, "always", False)
            with open(target, encoding="utf-8") as fh:
                after_second = fh.read()
            self.assertEqual(after_first.count("GMController:showGmEntrance"), 1)
            self.assertEqual(after_first, after_second)
