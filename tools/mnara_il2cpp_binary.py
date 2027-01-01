#!/usr/bin/env python3
"""Binary forensics for libil2cpp.so: is it packed, and where is the type table?

The metadata study showed that `parentIndex` is a `TypeIndex` into the runtime's
`Il2CppType` array, which lives in the binary. The previous attempt guessed the
array layout and failed, so this module collects evidence first:

  1. ELF section table (names, sizes, entropy) — a packed/encrypted binary shows
     near-random entropy in sections that should be code or strings.
  2. String probes — a normal IL2CPP binary still contains `mscorlib`,
     `global-metadata.dat`, `Assembly-CSharp`, …
  3. `Il2CppMetadataRegistration` candidates — a struct whose `typesCount` is
     plausible and whose `types` pointer lands inside a loadable segment on an
     array of records whose first int looks like a type-definition index.

It is read-only: nothing here writes to the binary.
"""
from __future__ import annotations

import math
import struct

STRING_PROBES = [
    b"global-metadata.dat",
    b"mscorlib",
    b"Assembly-CSharp",
    b"System.Object",
    b"Il2Cpp",
    b"libil2cpp",
    b"UnityEngine.CoreModule",
    b"BINDER",
]


def sections(binary: bytes) -> list[dict]:
    if len(binary) < 64 or binary[:4] != b"\x7fELF" or binary[4] != 2:
        return []
    e_shoff, = struct.unpack_from("<Q", binary, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<HHH", binary, 0x3A)
    if not e_shoff or not e_shnum:
        return []
    raw = []
    for index in range(e_shnum):
        base = e_shoff + index * e_shentsize
        if base + 64 > len(binary):
            break
        sh_name, sh_type = struct.unpack_from("<II", binary, base)
        sh_addr, sh_offset, sh_size = struct.unpack_from("<QQQ", binary, base + 16)
        raw.append(
            {
                "name_off": sh_name,
                "type": sh_type,
                "addr": sh_addr,
                "offset": sh_offset,
                "size": sh_size,
            }
        )
    if not raw or e_shstrndx >= len(raw):
        return raw
    table = raw[e_shstrndx]
    names_blob = binary[table["offset"] : table["offset"] + table["size"]]
    for item in raw:
        start = item["name_off"]
        end = names_blob.find(b"\x00", start)
        item["name"] = names_blob[start : end if end >= 0 else start].decode("latin-1")
    return raw


def entropy(chunk: bytes) -> float:
    if not chunk:
        return 0.0
    counts = [0] * 256
    for byte in chunk:
        counts[byte] += 1
    total = len(chunk)
    return -sum((c / total) * math.log2(c / total) for c in counts if c)


def vaddr_to_offset(segments: list[dict], vaddr: int) -> int:
    for segment in segments:
        start = segment["vaddr"]
        if start <= vaddr < start + segment["filesz"]:
            return segment["offset"] + (vaddr - start)
    return -1


def string_probes(binary: bytes) -> dict:
    return {probe.decode(): binary.count(probe) for probe in STRING_PROBES}


def registration_candidates(
    binary: bytes, segments: list[dict], type_count: int, limit: int = 8
) -> list[dict]:
    """Scan writable data for a struct that looks like Il2CppMetadataRegistration."""
    found = []
    for segment in segments:
        if segment["filesz"] > 64 << 20:
            continue
        start = segment["offset"]
        end = start + segment["filesz"] - 24
        for offset in range(start, max(start, end), 8):
            count, = struct.unpack_from("<i", binary, offset)
            if not (1000 <= count <= 400_000):
                continue
            pointer, = struct.unpack_from("<Q", binary, offset + 8)
            target = vaddr_to_offset(segments, pointer)
            if target < 0:
                continue
            score, model = _score_array(binary, target, count, type_count)
            if score >= 0.6:
                found.append(
                    {
                        "struct_offset": offset,
                        "count": count,
                        "pointer": pointer,
                        "target": target,
                        "model": model,
                        "score": score,
                    }
                )
        if len(found) >= limit:
            break
    found.sort(key=lambda item: -item["score"])
    return found[:limit]


def _score_array(binary: bytes, target: int, count: int, type_count: int) -> tuple[float, str]:
    """Check whether `target` looks like an Il2CppType array (flat) or pointer array."""
    samples = min(60, count)
    for model, stride in (("flat16", 16), ("flat24", 24), ("pointer", 8)):
        good = 0
        checked = 0
        for index in range(0, count, max(1, count // samples)):
            slot = target + index * stride
            if slot + stride > len(binary):
                break
            if model == "pointer":
                vaddr, = struct.unpack_from("<Q", binary, slot)
                record = vaddr_to_offset(_SEGMENTS_CACHE, vaddr)
                if record < 0 or record + 12 > len(binary):
                    continue
            else:
                record = slot
            klass, = struct.unpack_from("<i", binary, record)
            checked += 1
            if 0 <= klass < type_count:
                good += 1
        if checked and good / checked >= 0.6:
            return good / checked, model
    return 0.0, ""


_SEGMENTS_CACHE: list[dict] = []


def analyse_binary(binary: bytes, segments: list[dict], type_count: int) -> dict:
    _SEGMENTS_CACHE[:] = segments
    section_rows = []
    for item in sections(binary):
        if item["size"] == 0 or not item.get("name"):
            continue
        chunk = binary[item["offset"] : item["offset"] + min(item["size"], 1 << 20)]
        section_rows.append(
            {
                "name": item["name"],
                "addr": item["addr"],
                "size": item["size"],
                "entropy": round(entropy(chunk), 2),
            }
        )
    probes = string_probes(binary)
    registration = registration_candidates(binary, segments, type_count)
    return {
        "sections": section_rows,
        "strings": probes,
        "registration": registration,
        "segments": segments,
    }


def report_lines(info: dict) -> list[str]:
    lines = ["# libil2cpp.so — تشخيص ثنائي", ""]
    lines += ["## المقاطع", "", "| المقطع | الحجم | إنتروبيا |", "| --- | --- | --- |"]
    for item in sorted(info["sections"], key=lambda row: -row["size"])[:15]:
        lines.append(f"| `{item['name']}` | {item['size']:,} | {item['entropy']} |")
    lines += ["", "## مجسّات النصوص", "", "| النص | مرات الظهور |", "| --- | --- |"]
    for name, count in info["strings"].items():
        lines.append(f"| `{name}` | {count:,} |")
    lines += ["", "## مرشّحو `Il2CppMetadataRegistration`", ""]
    if info["registration"]:
        lines += ["| الإزاحة | العدد | المؤشر | النمط | النتيجة |", "| --- | --- | --- | --- | --- |"]
        for item in info["registration"]:
            lines.append(
                f"| {item['struct_offset']:,} | {item['count']:,} | 0x{item['pointer']:x}"
                f" | {item['model']} | {item['score']:.2f} |"
            )
    else:
        lines.append("لا مرشّح: البنية ليست في المقاطع القابلة للكتابة بهذه الصورة.")
    lines.append("")
    return lines
