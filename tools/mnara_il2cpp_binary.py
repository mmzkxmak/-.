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


def resolve_via_anchor(
    binary: bytes,
    segments: list[dict],
    type_rows: list[dict],
    anchor: int,
    notes: list[str],
) -> dict:
    """Treat the registration struct as an anchor and test its neighbours.

    Every field is a (count, pointer) pair, but neither the struct order nor the
    record layout can be assumed: we try the pairs around the anchor and, for each,
    three record layouts (`klassIndex` at +0/+4/+8) and two array shapes.  The judge
    is the only test that cannot be faked: does a real type's parent chain reach
    `System.Object`?
    """
    by_index = {row["index"]: row for row in type_rows}
    names = {
        row["index"]: (f"{row['namespace']}.{row['name']}" if row["namespace"] else row["name"])
        for row in type_rows
    }
    sample = [row for row in type_rows if row["parent"] >= 0][:: max(1, len(type_rows) // 120)][:120]

    best: dict = {}
    best_score = 0.0
    for step in range(-24, 25, 2):
        slot = anchor + step * 8
        if slot < 0 or slot + 16 > len(binary):
            continue
        count, = struct.unpack_from("<i", binary, slot)
        pointer, = struct.unpack_from("<Q", binary, slot + 8)
        if not (5000 <= count <= 400_000):
            continue
        base = vaddr_to_offset(segments, pointer)
        if base < 0:
            continue
        notes.append(f"anchor slot {step * 8:+5d} B: count={count:,} ptr=0x{pointer:x}")
        for model, stride in (("pointer", 8), ("flat16", 16), ("flat24", 24)):
            raw: dict[int, int] = {}
            for index in range(min(count, 60_000)):
                position = base + index * stride
                if position + stride > len(binary):
                    break
                if model == "pointer":
                    vaddr, = struct.unpack_from("<Q", binary, position)
                    record = vaddr_to_offset(segments, vaddr)
                else:
                    record = position
                if record < 0 or record + 12 > len(binary):
                    continue
                raw[index] = record
            if len(raw) < 1000:
                continue
            for record_offset in (0, 4, 8):
                klass = {
                    index: struct.unpack_from("<i", binary, record + record_offset)[0]
                    for index, record in raw.items()
                }
                reached = checked = 0
                for row in sample:
                    parent = row["parent"]
                    if parent < 0:
                        continue
                    checked += 1
                    current, hops = parent, 0
                    while 0 <= current < count and hops < 12:
                        typedef = klass.get(current, -1)
                        if typedef < 0:
                            break
                        if names.get(typedef, "").rsplit(".", 1)[-1] == "Object":
                            reached += 1
                            break
                        target = by_index.get(typedef)
                        current = target["parent"] if target else -1
                        hops += 1
                score = reached / checked if checked else 0.0
                if score > 0.2 or (model == "pointer" and record_offset == 0):
                    notes.append(
                        f"anchor {step * 8:+5d}B {model}/{stride} rec+{record_offset}:"
                        f" chain={reached}/{checked} score={score:.3f}"
                    )
                if score > best_score:
                    best_score = score
                    best = {"model": model, "stride": stride, "count": count, "klass": klass,
                            "record_offset": record_offset, "step": step}
    if best_score < 0.5:
        notes.append(f"anchor: best chain score {best_score:.3f} — rejected, hierarchy stays unresolved")
        return {}
    parents = {}
    for row in type_rows:
        parent = row["parent"]
        if parent < 0:
            continue
        typedef = best["klass"].get(parent, -1)
        if 0 <= typedef < len(type_rows) and typedef != row["index"]:
            parents[row["index"]] = typedef
    notes.append(
        f"anchor: accepted {best['model']}/{best['stride']} count={best['count']:,}"
        f" rec+{best['record_offset']} chain={best_score:.3f} → {len(parents):,} parents"
    )
    return parents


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
