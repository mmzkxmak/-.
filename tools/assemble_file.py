#!/usr/bin/env python3
"""Assemble (or verify) a file that was split into fixed-size chunks.

The repo already carries `com.hnhs.endlesssea.gp.zip.t0.005`, i.e. part 5 of a
24 MiB split (`split -b 24M` / 25165824-byte chunks). This script concatenates
parts in numeric order, then verifies the result if it is a zip archive.

Usage:
  python3 tools/assemble_file.py --parts-dir . --pattern 'com.hnhs.endlesssea.gp.zip.t0.*' --out /tmp/out.zip
  python3 tools/assemble_file.py --parts-dir . --pattern '*.t0.*' --check-only   # only report what is present

Notes:
  * Parts are ordered by the number after the final dot, not by name.
  * A gap in the numbering is reported and treated as fatal unless --allow-gaps.
"""
from __future__ import annotations

import argparse
import hashlib
import glob
import os
import re
import sys
import zipfile


def part_number(path: str) -> int:
    match = re.search(r"(\d+)$", os.path.basename(path))
    if not match:
        raise SystemExit(f"cannot read a part number from {path!r}")
    return int(match.group(1))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts-dir", default=".")
    ap.add_argument("--pattern", required=True, help="glob, e.g. 'Mnara.apks.t0.*'")
    ap.add_argument("--out", help="output path (required unless --check-only)")
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--allow-gaps", action="store_true")
    args = ap.parse_args()

    paths = sorted(glob.glob(os.path.join(args.parts_dir, args.pattern)), key=part_number)
    if not paths:
        raise SystemExit(f"no parts matched {args.pattern!r} in {args.parts_dir!r}")

    numbers = [part_number(p) for p in paths]
    sizes = [os.path.getsize(p) for p in paths]
    print(f"found {len(paths)} part(s), numbers {min(numbers)}..{max(numbers)}")
    for path, size in zip(paths, sizes):
        print(f"  {os.path.basename(path):<48} {size:>12,} B")

    expected = set(range(min(numbers), max(numbers) + 1))
    missing = sorted(expected - set(numbers))
    if missing:
        print(f"WARNING: missing part numbers {missing}", file=sys.stderr)
        if not args.allow_gaps:
            return 2
    if args.check_only:
        return 0
    if not args.out:
        raise SystemExit("--out is required")

    digest = hashlib.sha256()
    total = 0
    with open(args.out, "wb") as out:
        for path in paths:
            with open(path, "rb") as fh:
                while True:
                    chunk = fh.read(1 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
                    digest.update(chunk)
                    total += len(chunk)

    print(f"\nwrote {args.out}: {total:,} bytes")
    print(f"sha256: {digest.hexdigest()}")

    if zipfile.is_zipfile(args.out):
        with zipfile.ZipFile(args.out) as zf:
            bad = zf.testzip()
            print(f"zip OK: {len(zf.infolist()):,} entries, testzip -> {bad or 'no CRC errors'}")
    else:
        print("not a zip (or truncated): no central directory found")
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
