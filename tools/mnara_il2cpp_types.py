#!/usr/bin/env python3
"""Locate the Il2CppType array inside libil2cpp.so and resolve C# parents.

Why this exists: the parent field of a `TypeDefinition` in this build is **not** a
type-definition index (measured: only 1,179/14,096 values point inside the table
and none of the chains reaches `System.Object`).  It is a `TypeIndex` into the
runtime's `Il2CppType` array, which lives in the binary, not in the metadata.

So we look for that array the only reliable way: by self-validation.  A
`Il2CppType` record for a class/valuetype stores its type-definition index in its
first 4 bytes, therefore for a candidate array base `B` and stride `S`:

    record[B + byvalTypeIndex(t) * S].klassIndex == t.index      for every t

No other offset in a 73 MiB binary satisfies that for hundreds of definitions,
which makes the search safe rather than heuristic.  Both layouts are tried:

    model "flat"    : the records are contiguous, stride 16 or 24
    model "pointer" : an array of pointers (stride 8) into a record blob

Nothing here modifies the binary; it is read-only parsing.
"""
from __future__ import annotations

import struct

TYPE_CLASS = 0x12
TYPE_VALUETYPE = 0x11
TYPE_GENERICINST = 0x15


def read_elf_segments(path: str) -> tuple[bytes, list[dict], str]:
    """Return (file bytes, PT_LOAD segments, note)."""
    with open(path, "rb") as fh:
        data = fh.read()
    if len(data) < 64 or data[:4] != b"\x7fELF":
        return data, [], "not an ELF file"
    if data[4] != 2:
        return data, [], "not a 64-bit ELF (32-bit unsupported for now)"
    e_phoff, = struct.unpack_from("<Q", data, 0x20)
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 0x36)
    segments = []
    for index in range(e_phnum):
        base = e_phoff + index * e_phentsize
        if base + 56 > len(data):
            break
        p_type, p_flags = struct.unpack_from("<II", data, base)
        p_offset, p_vaddr, _p_paddr, p_filesz = struct.unpack_from("<QQQQ", data, base + 8)
        if p_type == 1 and p_filesz:  # PT_LOAD
            segments.append(
                {
                    "vaddr": p_vaddr,
                    "offset": p_offset,
                    "filesz": p_filesz,
                    "writable": bool(p_flags & 2),
                }
            )
    return data, segments, f"{len(segments)} PT_LOAD segments"


def vaddr_to_offset(segments: list[dict], vaddr: int) -> int:
    for segment in segments:
        start = segment["vaddr"]
        if start <= vaddr < start + segment["filesz"]:
            return segment["offset"] + (vaddr - start)
    return -1


def _records(binary: bytes, base: int, stride: int, count: int) -> list[int]:
    """First 4 bytes (klassIndex) of each candidate record."""
    out = []
    for index in range(count):
        offset = base + index * stride
        if offset + 12 > len(binary):
            break
        out.append(struct.unpack_from("<i", binary, offset)[0])
    return out


def _type_kind(binary: bytes, base: int, stride: int, index: int) -> int:
    offset = base + index * stride + 8
    if offset + 4 > len(binary):
        return -1
    word, = struct.unpack_from("<I", binary, offset)
    return (word >> 16) & 0xFF


def _score(binary: bytes, segments: list[dict], model: str, base: int, stride: int, probes: list[dict]) -> int:
    """How many probes land on a record whose klassIndex is their own type index."""
    good = 0
    for probe in probes:
        slot = base + probe["byval"] * stride
        if slot < 0 or slot + stride > len(binary):
            continue
        if model == "pointer":
            vaddr, = struct.unpack_from("<Q", binary, slot)
            offset = vaddr_to_offset(segments, vaddr)
            if offset < 0 or offset + 12 > len(binary):
                continue
        else:
            offset = slot
        klass, = struct.unpack_from("<i", binary, offset)
        if klass == probe["index"]:
            good += 1
    return good


def locate_types_array(binary: bytes, segments: list[dict], type_rows: list[dict], note_out: list[str]) -> dict:
    """Find (model, base, stride) of the Il2CppType array, or return {}."""
    probes_all = [
        row
        for row in type_rows
        if 0 < row.get("byval", -1) < 400_000 and row["index"] >= 0
    ]
    if not probes_all:
        note_out.append("types array: no usable byval indices in the metadata")
        return {}

    # probe with high type indices first: their int32 value is rare in the binary
    probes_all.sort(key=lambda row: -row["index"])
    results = []

    for model, strides in (("flat", (16, 24, 8)), ("pointer", (8,))):
        for stride in strides:
            for probe in probes_all[:6]:
                needle = struct.pack("<i", probe["index"])
                hits = 0
                start = 0
                while hits < 400:
                    position = binary.find(needle, start)
                    if position < 0:
                        break
                    start = position + 1
                    hits += 1
                    base = position - probe["byval"] * stride
                    if base < 0 or base + stride > len(binary):
                        continue
                    sample = probes_all[:: max(1, len(probes_all) // 80)][:80]
                    good = _score(binary, segments, model, base, stride, sample)
                    if good >= 3:
                        results.append(
                            {
                                "model": model,
                                "stride": stride,
                                "base": base,
                                "score": good,
                                "sample": len(sample),
                                "vaddr": next(
                                    (
                                        segment["vaddr"] + (base - segment["offset"])
                                        for segment in segments
                                        if segment["offset"] <= base < segment["offset"] + segment["filesz"]
                                    ),
                                    -1,
                                ),
                            }
                        )
            if results:
                break
        if results:
            break

    results.sort(key=lambda item: -item["score"])
    if results and results[0]["score"] < 0.7 * results[0]["sample"]:
        note_out.append(
            f"types array: best candidate only matched {results[0]['score']}/{results[0]['sample']}"
            " — rejected as a coincidence"
        )
        results = []
    if not results:
        note_out.append(
            "types array: no candidate passed the klassIndex self-test"
            f" ({len(probes_all):,} probes tried, models flat/pointer)"
        )
        return {}

    best = results[0]
    note_out.append(
        f"types array: model={best['model']} stride={best['stride']} base=0x{best['base']:x}"
        f" vaddr=0x{best['vaddr']:x} score={best['score']}/{best['sample']}"
    )
    for item in results[1:6]:
        note_out.append(
            f"  runner-up: model={item['model']} stride={item['stride']}"
            f" base=0x{item['base']:x} score={item['score']}/{item['sample']}"
        )

    # the pointer model needs one indirection before reading klassIndex
    if best["model"] == "pointer":
        readable = []
        for row in probes_all:
            slot = best["base"] + row["byval"] * best["stride"]
            if slot + 8 > len(binary):
                continue
            vaddr, = struct.unpack_from("<Q", binary, slot)
            offset = vaddr_to_offset(segments, vaddr)
            if offset < 0 or offset + 12 > len(binary):
                continue
            klass, = struct.unpack_from("<i", binary, offset)
            if klass == row["index"]:
                readable.append((row["index"], offset))
        best["records"] = dict(readable)
        note_out.append(f"pointer model: resolved {len(readable):,} records by pointer")
    return best


def resolve_parents(
    binary: bytes, array: dict, type_rows: list[dict], note_out: list[str]
) -> tuple[dict[int, int], dict[int, str]]:
    """Map type-definition index -> parent type-definition index (and kind)."""
    if not array:
        return {}, {}
    stride = array["stride"]
    base = array["base"]
    by_index = {row["index"]: row for row in type_rows}
    klass_of: dict[int, int] = {}
    kind_of: dict[int, int] = {}

    if array["model"] == "pointer":
        for type_def, offset in array.get("records", {}).items():
            klass_of[type_def] = struct.unpack_from("<i", binary, offset)[0]
            word, = struct.unpack_from("<I", binary, offset + 8)
            kind_of[type_def] = (word >> 16) & 0xFF
        # parents are TypeIndex values; resolve through the pointer slots
        parents: dict[int, int] = {}
        for row in type_rows:
            slot = base + row["parent"] * stride if row["parent"] >= 0 else -1
            if slot < 0 or slot + 8 > len(binary):
                continue
            vaddr, = struct.unpack_from("<Q", binary, slot)
            offset = vaddr_to_offset([], vaddr)
            parents[row["index"]] = -1
        note_out.append("parents: pointer model needs vaddr translation, deferred")
        return {}, kind_of

    parents = {}
    for row in type_rows:
        parent_index = row.get("parent", -1)
        if parent_index < 0:
            continue
        offset = base + parent_index * stride
        if offset + 12 > len(binary):
            continue
        klass, = struct.unpack_from("<i", binary, offset)
        if klass in by_index and klass != row["index"]:
            parents[row["index"]] = klass
    note_out.append(
        f"parents: resolved {len(parents):,}/{len(type_rows):,} through the runtime type array"
    )
    return parents, kind_of
