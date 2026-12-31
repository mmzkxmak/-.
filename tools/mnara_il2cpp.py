#!/usr/bin/env python3
"""First-pass analysis of an IL2CPP build: global-metadata.dat + libil2cpp.so.

Unity's `global-metadata.dat` starts with the magic 0xFAB11BAF followed by a
version word and a table-of-contents of (offset, size) pairs.  The string table
holds every namespace, type, method and field name used by the C# side, which is
what we actually need for the code study, so this module:

  1. validates the header and reports the metadata version
  2. locates the string table defensively (layout differs between versions)
  3. classifies the identifiers (namespace / type / method / other)
  4. reports the native libraries found next to it

Outputs: il2cpp/summary.md, il2cpp/identifiers.csv, il2cpp/types_sample.csv
"""
from __future__ import annotations

import collections
import csv
import hashlib
import os
import re
import struct

METADATA_MAGIC = 0xFAB11BAF

TYPE_RE = re.compile(r"^[A-Z][A-Za-z0-9_]{2,64}$")
METHOD_RE = re.compile(r"^[a-z_][A-Za-z0-9_]{2,64}$")
NAMESPACE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)+$")


def sha256_of(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def find_files(export_dir: str, name: str) -> list[str]:
    matches = []
    for root, _dirs, files in os.walk(export_dir):
        for filename in files:
            if filename == name:
                matches.append(os.path.join(root, filename))
    return matches


def find_native_libs(export_dir: str) -> list[dict]:
    found = []
    for root, _dirs, files in os.walk(export_dir):
        for filename in files:
            if filename.endswith(".so"):
                path = os.path.join(root, filename)
                found.append(
                    {"path": os.path.relpath(path, export_dir), "bytes": os.path.getsize(path)}
                )
    return sorted(found, key=lambda item: -item["bytes"])


def parse_header(data: bytes) -> tuple[int, list[int]]:
    if len(data) < 64:
        raise ValueError("file too small to be global-metadata.dat")
    magic, version = struct.unpack_from("<II", data, 0)
    if magic != METADATA_MAGIC:
        raise ValueError(f"bad magic 0x{magic:08X} (expected 0x{METADATA_MAGIC:08X})")
    count = min(400, (len(data) - 8) // 4)
    header = list(struct.unpack_from(f"<{count}I", data, 8))
    return version, header


def find_string_table(data: bytes, header: list[int]) -> tuple[int, int, str]:
    """Pick the (offset, size) pair whose region looks like a NUL-separated string blob."""
    best = (0, 0, "not found")
    best_score = 0.0
    header_bound = 8 + 4 * 66  # the v27+ metadata header is ~66 uint32 fields
    for index in range(0, len(header) - 1, 2):
        offset, size = header[index], header[index + 1]
        if size < 1024 or offset < header_bound or offset + size > len(data):
            continue
        region = data[offset : offset + size]
        sample = region[:16384]
        if not sample:
            continue
        allowed = sum(
            1 for byte in sample if byte == 0 or 32 <= byte < 127 or byte >= 128
        ) / len(sample)
        if allowed < 0.99:
            continue
        if not region.endswith(b"\x00"):
            continue
        nuls = region.count(0)
        if nuls < 64:
            continue
        longest_run = max((len(run) for run in region.split(b"\x01") if False), default=0)
        if b"\x00\x00\x00\x00\x00\x00\x00\x00" in region:
            continue
        score = allowed + (nuls / size)
        if score > best_score:
            best_score = score
            best = (offset, size, f"header pair #{index // 2}")
    return best


def analyse(export_dir: str, outdir: str, sample: int = 3000) -> dict:
    il2cpp_dir = os.path.join(outdir, "il2cpp")
    os.makedirs(il2cpp_dir, exist_ok=True)

    metadata_files = find_files(export_dir, "global-metadata.dat")
    native_libs = find_native_libs(export_dir)
    result = {
        "metadata_files": [],
        "native_libs": native_libs[:10],
        "strings": 0,
        "namespaces": 0,
        "types": 0,
        "methods": 0,
        "other": 0,
        "error": "",
    }

    if not metadata_files:
        result["error"] = "global-metadata.dat not found in the export"
        with open(os.path.join(il2cpp_dir, "summary.md"), "w", encoding="utf-8") as fh:
            fh.write("# IL2CPP\n\n" + result["error"] + "\n")
        return result

    path = max(metadata_files, key=os.path.getsize)
    data = open(path, "rb").read()
    result["metadata_files"] = [
        {"path": os.path.relpath(item, export_dir), "bytes": os.path.getsize(item)}
        for item in metadata_files
    ]
    try:
        version, header = parse_header(data)
    except ValueError as exc:
        result["error"] = str(exc)
        return result

    offset, size, note = find_string_table(data, header)
    identifiers: list[str] = []
    if size:
        raw = data[offset : offset + size]
        identifiers = [
            chunk.decode("utf-8", "replace")
            for chunk in raw.split(b"\x00")
            if 2 <= len(chunk) <= 128
        ]

    kinds = collections.Counter()
    namespaces: dict[str, int] = collections.Counter()
    for identifier in identifiers:
        if NAMESPACE_RE.match(identifier):
            kind = "namespace"
            namespaces[identifier]+=1
        elif TYPE_RE.match(identifier):
            kind = "type"
        elif METHOD_RE.match(identifier):
            kind = "method"
        else:
            kind = "other"
        kinds[kind] += 1

    with open(os.path.join(il2cpp_dir, "identifiers.csv"), "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["identifier"])
        writer.writerows([[item] for item in identifiers])

    type_like = sorted({item for item in identifiers if TYPE_RE.match(item)})
    with open(os.path.join(il2cpp_dir, "types_sample.csv"), "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["identifier"])
        writer.writerows([[item] for item in type_like[:sample]])

    result.update(
        {
            "path": os.path.relpath(path, export_dir),
            "bytes": len(data),
            "sha256": sha256_of(path),
            "version": f"0x{version:08X}",
            "string_table": {"offset": offset, "bytes": size, "locator": note},
            "strings": len(identifiers),
            "namespaces": kinds["namespace"],
            "types": kinds["type"],
            "methods": kinds["method"],
            "other": kinds["other"],
            "top_namespaces": namespaces.most_common(15),
        }
    )

    lines = [
        "# IL2CPP — أول تحليل",
        "",
        f"- الملف: `{result['path']}` ({len(data):,} بايت)",
        f"- SHA-256: `{result['sha256']}`",
        f"- إصدار الميتاداتا: `{result['version']}`",
        f"- جدول النصوص: إزاحة {offset:,} · حجم {size:,} ({note})",
        f"- المعرّفات: {len(identifiers):,} — نطاقات: {kinds['namespace']:,} ·"
        f" أنواع: {kinds['type']:,} · دوال/حقول: {kinds['method']:,} · أخرى: {kinds['other']:,}",
        "",
        "## المكتبات الأصلية",
        "",
        "| الملف | MiB |",
        "| --- | --- |",
    ]
    for lib in native_libs[:10]:
        lines.append(f"| `{lib['path']}` | {lib['bytes'] / (1 << 20):.1f} |")
    lines += ["", "## أكثر النطاقات تكرارًا", "", "| النطاق | مرات |", "| --- | --- |"]
    for name, count in namespaces.most_common(15):
        lines.append(f"| `{name}` | {count} |")
    lines += [
        "",
        "## الحدود",
        "",
        "هذه المرحلة تستخرج **جدول النصوص** فقط (أسماء)، لا جداول التعريفات (أصناف/دوال/حقول"
        " مرتبطة بفهارس). الخطوة التالية هي تحليل `Il2CppTypeDefinition` و`Il2CppMethodDefinition`"
        " لبناء شجرة أصناف C# كاملة، ثم ربطها بـ`MonoScript` في حزم Unity.",
    ]
    with open(os.path.join(il2cpp_dir, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    return result
