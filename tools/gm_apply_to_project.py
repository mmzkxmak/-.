#!/usr/bin/env python3
"""Apply the GM toggle to *your* project copy with one command — no manual editing.

Typical use (on the machine that has the Unity project):

    # 1. see what would change, nothing is written
    python3 tools/gm_apply_to_project.py --project /path/to/project --find

    # 2. apply it (a .bak copy is kept next to every file)
    python3 tools/gm_apply_to_project.py --project /path/to/project --apply --force always

    # 3. check the result
    python3 tools/gm_apply_to_project.py --project /path/to/project --check

It only touches the GM controller module; `enableCommands` stays `false` unless you
pass `--allow-commands`, so nothing is ever sent to a server by accident.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gm_patch  # noqa: E402

TARGET = "GMController.lua"
TOGGLE_RE = re.compile(
    r'GMController\.__gmToggle\s*=\s*GMController\.__gmToggle\s*or\s*\{[^}]*\}'
)


def find_modules(project: str, name: str = TARGET) -> list[str]:
    found = []
    for base, dirs, files in os.walk(project):
        dirs[:] = [d for d in dirs if d not in {".git", "Library", "Temp", "obj", "Build"}]
        for entry in files:
            if entry == name or entry.rsplit("__", 1)[0].endswith("GMController"):
                found.append(os.path.join(base, entry))
    return sorted(found)


def read(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def describe(path: str) -> str:
    text = read(path)
    if gm_patch.MARKER in text:
        state = "معدّلة مسبقًا"
    elif "function GMController:showGmEntrance" in text or "GMController.showGmEntrance" in text:
        state = "قابلة للتعديل (المرساة موجودة)"
    else:
        state = "غير مطابقة — لن نلمسها"
    return f"{path}: {state} ({len(text.splitlines())} سطرًا)"


def apply(path: str, force: str, allow_commands: bool) -> str:
    text = read(path)
    patched, changed = gm_patch.patch_controller(text, os.path.basename(path))
    if changed:
        shutil.copyfile(path, path + ".bak")
    toggle = (
        'GMController.__gmToggle = GMController.__gmToggle or '
        f'{{ forceEntrance = "{force}", enableCommands = {"true" if allow_commands else "false"} }}'
    )
    patched = TOGGLE_RE.sub(toggle, patched)
    if patched != text:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(patched)
        return f"تم التعديل (forceEntrance={force}, enableCommands={allow_commands})"
    return "لا تغيير"


def check(path: str) -> str:
    text = read(path)
    if gm_patch.MARKER not in text:
        return "لم يُطبَّق التعديل بعد"
    match = TOGGLE_RE.search(text)
    state = match.group(0) if match else "الكتلة موجودة لكن الإعداد غير واضح"
    return f"مطبَّق — {state}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, help="path to the Unity project")
    parser.add_argument("--find", action="store_true", help="only list the candidate files")
    parser.add_argument("--apply", action="store_true", help="write the change (keeps a .bak)")
    parser.add_argument("--check", action="store_true", help="report the current state")
    parser.add_argument("--force", default="always", choices=["off", "dev", "always"])
    parser.add_argument("--allow-commands", action="store_true", help="leave GM commands enabled (off by default)")
    args = parser.parse_args()

    if not os.path.isdir(args.project):
        print(f"مسار غير موجود: {args.project}")
        return 2

    modules = find_modules(args.project)
    if not modules:
        print("لم أجد GMController.lua في هذا المشروع.")
        print("تأكد أن المسار هو مجلد Unity، وأن وحدات Lua موجودة داخله (لا داخل حزمة).")
        return 1

    for path in modules:
        print(describe(path))
    if args.find:
        return 0
    if args.check:
        for path in modules:
            print(f"  {path}: {check(path)}")
        return 0
    if not args.apply:
        print("\nلم يُكتب أي شيء. أضف --apply للتنفيذ، أو --check للتحقق.")
        return 0

    for path in modules:
        print(f"  {path}: {apply(path, args.force, args.allow_commands)}")
    print("\nتم. الخطوة التالية: بناء YooAsset ثم بناء اللعبة كالمعتاد.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
