#!/usr/bin/env python3
"""Inventory a bundletool .apks archive (e.g. Mnara.apks) without installing it.

Walks the outer .apks zip, extracts each split APK, then lists every entry of
every nested APK and classifies its first bytes (ACTR / UnityFS / zip / other).
Writes summary.md, summary.json and entries.csv into the output directory.

Usage: python mnara_inventory.py Mnara.apks mnara_analysis
"""
from __future__ import annotations

import collections
import csv
import hashlib
import json
import os
import sys
import tempfile
import zipfile

MAGICS = (
    (b"ACTR\x01", "ACTRv1"),
    (b"ACTR", "ACTR-other"),
    (b"UnityFS", "UnityFS"),
    (b"UnityWeb", "UnityWeb"),
    (b"UnityRaw", "UnityRaw"),
    (b"PK\x03\x04", "zip"),
    (b"\x00asm", "wasm"),
)


def classify(head: bytes) -> str:
    for magic, label in MAGICS:
        if head.startswith(magic):
            return label
    if not head:
        return "empty"
    return "other"


def sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    src = sys.argv[1]
    outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)

    size = os.path.getsize(src)
    digest = sha256_of(src)
    report = {
        "file": os.path.basename(src),
        "size_bytes": size,
        "sha256": digest,
        "splits": [],
        "magic_totals": {},
        "errors": [],
    }
    rows = []

    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(src) as apks:
        outer = []
        for info in apks.infolist():
            if info.is_dir():
                continue
            outer.append(
                {"name": info.filename, "size": info.file_size, "packed": info.compress_size}
            )
        report["outer_entries"] = outer

        for info in apks.infolist():
            if info.is_dir():
                continue
            name = info.filename
            lower = name.lower()
            if not (lower.endswith(".apk") or lower.endswith(".zip") or lower.endswith(".jar")):
                continue
            target = os.path.join(tmp, os.path.basename(name))
            try:
                with apks.open(info) as fh, open(target, "wb") as out:
                    while True:
                        chunk = fh.read(1 << 20)
                        if not chunk:
                            break
                        out.write(chunk)
                split = {
                    "name": name,
                    "size_bytes": info.file_size,
                    "entry_count": 0,
                    "magic": {},
                    "bytes_by_magic": {},
                    "largest": [],
                    "notes": [],
                }
                per_magic = collections.Counter()
                bytes_by_magic = collections.Counter()
                biggest = []
                with zipfile.ZipFile(target) as split_zip:
                    for entry in split_zip.infolist():
                        if entry.is_dir():
                            continue
                        head = b""
                        try:
                            with split_zip.open(entry) as efh:
                                head = efh.read(8)
                        except Exception as exc:  # unreadable entry
                            split["notes"].append(f"read-error {entry.filename}: {exc}")
                        kind = classify(head)
                        per_magic[kind] += 1
                        bytes_by_magic[kind] += entry.file_size
                        rows.append(
                            [name, entry.filename, entry.file_size, kind]
                        )
                        if entry.file_size >= (1 << 20):
                            biggest.append((entry.file_size, entry.filename, kind))
                biggest.sort(reverse=True)
                split["entry_count"] = sum(per_magic.values())
                split["magic"] = dict(per_magic)
                split["bytes_by_magic"] = dict(bytes_by_magic)
                split["largest"] = [
                    {"size": s, "name": n, "magic": k} for s, n, k in biggest[:15]
                ]
                report["splits"].append(split)
                for kind, count in per_magic.items():
                    report["magic_totals"][kind] = report["magic_totals"].get(kind, 0) + count
            except Exception as exc:
                report["errors"].append(f"{name}: {exc}")
            finally:
                if os.path.exists(target):
                    os.remove(target)

    with open(os.path.join(outdir, "entries.csv"), "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["split", "entry", "size_bytes", "kind"])
        writer.writerows(rows)

    with open(os.path.join(outdir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, ensure_ascii=False)

    lines = [
        "# Mnara.apks inventory",
        "",
        f"- file: `{report['file']}`",
        f"- size: {size:,} bytes ({size / (1 << 20):.1f} MiB)",
        f"- sha256: `{digest}`",
        f"- splits/apks found: {len(report['splits'])}",
        f"- entries scanned: {len(rows):,}",
        "",
        "## Entries by first-bytes kind",
        "",
        "| kind | entries |",
        "| --- | --- |",
    ]
    for kind, count in sorted(report["magic_totals"].items(), key=lambda kv: -kv[1]):
        lines.append(f"| {kind} | {count:,} |")
    lines += ["", "## Splits", "", "| split | size (MiB) | entries | kinds |", "| --- | --- | --- | --- |"]
    for split in sorted(report["splits"], key=lambda s: -s["size_bytes"]):
        kinds = ", ".join(f"{k}:{v}" for k, v in sorted(split["magic"].items(), key=lambda kv: -kv[1]))
        lines.append(
            f"| `{split['name']}` | {split['size_bytes'] / (1 << 20):.1f} | {split['entry_count']:,} | {kinds} |"
        )
    if report["outer_entries"]:
        lines += ["", "## Outer entries", "", "| name | size (MiB) |", "| --- | --- |"]
        for item in sorted(report["outer_entries"], key=lambda e: -e["size"]):
            lines.append(f"| `{item['name']}` | {item['size'] / (1 << 20):.2f} |")
    if report["errors"]:
        lines += ["", "## Errors", ""] + [f"- {e}" for e in report["errors"]]
    with open(os.path.join(outdir, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
