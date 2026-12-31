#!/usr/bin/env python3
"""IL2CPP metadata analysis: sections, string table, images, C# types, methods.

`global-metadata.dat` starts with the magic 0xFAB11BAF, a version word and then a
long run of (offset, size) pairs -- one pair per table, in the canonical header
order.  The tables themselves are version dependent, so nothing here trusts a
hard coded struct size: every candidate is validated against the data
(name indices must resolve inside the string table, and the per-type counters
must add up to the row counts of the methods/fields tables).

Outputs under `<outdir>/il2cpp/`:
  summary.md       what was found, with the numbers behind every choice
  diagnostics.txt  every candidate that was rejected and why
  images.csv       assembly/image -> type range
  types.csv        every C# type: namespace, name, methods, fields
  game_types.csv   only the game's own namespaces (no System/Unity/...)
  type_tree.md     namespaces, biggest types, samples
  identifiers.csv  the identifier string table
"""
from __future__ import annotations

import collections
import csv
import hashlib
import os
import re
import struct

METADATA_MAGIC = 0xFAB11BAF

SECTION_NAMES = [
    "stringLiteral",
    "stringLiteralData",
    "string",
    "events",
    "properties",
    "methods",
    "parameterDefaultValues",
    "fieldDefaultValues",
    "fieldAndParameterDefaultValueData",
    "fieldMarshaledSizes",
    "parameters",
    "fields",
    "genericParameters",
    "genericParameterConstraints",
    "genericContainers",
    "nestedTypes",
    "interfaces",
    "vtableMethods",
    "interfaceOffsets",
    "typeDefinitions",
    "images",
    "assemblies",
    "fieldRefs",
    "referencedAssemblies",
    "attributeData",
    "attributeDataRange",
    "unresolvedVirtualCallParameterTypes",
    "unresolvedVirtualCallParameterRanges",
    "windowsRuntimeTypeNames",
    "windowsRuntimeStrings",
    "exportedTypeDefinitions",
]

# namespaces that come from Unity / the runtime / 3rd party SDKs
FRAMEWORK_PREFIXES = (
    "System",
    "Microsoft",
    "MS.",
    "Mono",
    "UnityEngine",
    "Unity.",
    "Unity",
    "TMPro",
    "Newtonsoft",
    "Spine",
    "DG.",
    "Firebase",
    "Google",
    "Facebook",
    "Best",
    "ZenFulcrum",
    "JetBrains",
    "nunit",
    "Internal",
    "AOT",
    "ICSharpCode",
    "SevenZip",
    "SharpZipLib",
    "Org.",
    "WebSocketSharp",
    "LitJson",
    "MessagePack",
    "ProtoBuf",
    "Sirenix",
    "Coffee",
    "UITweener",
    "ObjectPool",
    "Demo",
    "Test",
    "<",
)

IDENT_RE = re.compile(rb"^[A-Za-z_][A-Za-z0-9_<>.\[\]`,$|@ +:\-]{1,150}$")
PLAIN_RE = re.compile(r"^[A-Za-z_<`][A-Za-z0-9_.`<>\[\], ]{0,150}$")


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
                found.append({"path": os.path.relpath(path, export_dir), "bytes": os.path.getsize(path)})
    return sorted(found, key=lambda item: -item["bytes"])


def parse_header(data: bytes) -> tuple[int, list[int]]:
    if len(data) < 64:
        raise ValueError("file too small to be global-metadata.dat")
    magic, version = struct.unpack_from("<II", data, 0)
    if magic != METADATA_MAGIC:
        raise ValueError(f"bad magic 0x{magic:08X} (expected 0x{METADATA_MAGIC:08X})")
    count = min(400, (len(data) - 8) // 4)
    header = list(struct.unpack_from(f"<{count}I", data, 8))
    # The first section starts right after the header, so header[0] is its length.
    first = header[0] if header else 0
    if 64 <= first <= 8192 and (first - 8) % 4 == 0 and (first - 8) // 4 <= len(header):
        header = header[: (first - 8) // 4]
    return version, header


def build_sections(data: bytes, header: list[int]) -> list[dict]:
    sections = []
    limit = 8 + 4 * len(header)
    for index in range(len(header) // 2):
        offset, size = header[index * 2], header[index * 2 + 1]
        if offset + size > len(data) or offset < limit:
            continue
        if size <= 0:
            continue
        sections.append(
            {
                "index": index,
                "name": SECTION_NAMES[index] if index < len(SECTION_NAMES) else f"section_{index}",
                "offset": offset,
                "size": size,
            }
        )
    return sections


def section_by_name(sections: list[dict], name: str) -> dict | None:
    for section in sections:
        if section["name"] == name:
            return section
    return None


def string_lookup(data: bytes, section: dict) -> tuple[dict[int, str], int]:
    raw = data[section["offset"] : section["offset"] + section["size"]]
    offsets: dict[int, str] = {}
    position = 0
    total = 0
    for chunk in raw.split(b"\x00"):
        if chunk:
            try:
                offsets[position] = chunk.decode("utf-8")
                total += 1
            except UnicodeDecodeError:
                pass
        position += len(chunk) + 1
    return offsets, total


def _name_at(data: bytes, table_offset: int, index: int, offsets: dict[int, str]) -> str:
    if not (0 <= index < len(data) - table_offset):
        return ""
    return offsets.get(index, "")


def parse_images(data: bytes, section: dict, offsets: dict[int, str]) -> tuple[list[dict], int]:
    """Image definitions: name, assembly index, typeStart, typeCount."""
    best: list[dict] = []
    best_size = 0
    for size in (40, 36, 44, 48):
        count, remainder = divmod(section["size"], size)
        if remainder > 16 or count <= 0:
            continue
        images = []
        good = 0
        for index in range(count):
            base = section["offset"] + index * size
            name_index, assembly_index, type_start, type_count = struct.unpack_from("<iiii", data, base)
            name = offsets.get(name_index, "")
            if name and name.lower().endswith((".dll", ".exe")):
                good += 1
            images.append(
                {
                    "name": name,
                    "assembly": assembly_index,
                    "type_start": type_start,
                    "type_count": type_count,
                }
            )
        if good > count // 2 and count:
            if len(images) > len(best):
                best, best_size = images, size
    return best, best_size


def discover_parent_offset(
    data: bytes, section: dict, size: int, count: int, names: list[str]
) -> tuple[int, dict]:
    """Find which int32 in a type row is the parent index.

    A real .NET/C# hierarchy almost always walks up to `System.Object` in a few
    hops, so that is the test: take the offset whose chains reach `Object` most
    often, not the offset that merely points inside the table.
    """
    scores = {}
    best_offset, best_score = -1, -1.0
    sample = min(2000, count)
    for offset in (16, 20, 12, 24, 8, 28, 32, 36):
        if offset + 4 > size:
            continue
        parents = [
            struct.unpack_from("<i", data, section["offset"] + index * size + offset)[0]
            for index in range(count)
        ]
        resolved = sum(1 for parent in parents if 0 <= parent < count)
        reach = 0
        for index in range(sample):
            current, hops = parents[index], 0
            while 0 <= current < count and hops < 10:
                short = (names[current] or "").rsplit(".", 1)[-1]
                if short == "Object":
                    reach += 1
                    break
                current = parents[current]
                hops += 1
        score = reach / sample + 0.2 * (resolved / count if count else 0)
        scores[offset] = f"reach_object={reach}/{sample} resolved={resolved}/{count} score={score:.3f}"
        if score > best_score:
            best_offset, best_score = offset, score
    return best_offset, scores


def parse_types(
    data: bytes,
    section: dict,
    offsets: dict[int, str],
    methods_rows: int,
    fields_rows: int,
) -> tuple[list[dict], int, dict]:
    """Type definitions.  Struct size and counter offset are discovered, not assumed."""
    best: list[dict] = []
    best_size = 0
    best_score = -1.0
    diagnostics: dict[str, str] = {}

    for size in (92, 88, 96, 84, 100, 104, 108):
        count, remainder = divmod(section["size"], size)
        if remainder > 32 or count <= 0:
            diagnostics[str(size)] = f"size % {size} = {remainder} (not usable)"
            continue
        for tail in (24, 20, 28, 32):
            types = []
            resolved = 0
            method_sum = 0
            field_sum = 0
            for index in range(count):
                base = section["offset"] + index * size
                name_index, namespace_index = struct.unpack_from("<ii", data, base)
                name = offsets.get(name_index, "")
                namespace = offsets.get(namespace_index, "")
                if name and PLAIN_RE.match(name):
                    resolved += 1
                counter_base = base + size - tail
                if counter_base + 6 > len(data):
                    break
                method_count, _property_count, field_count = struct.unpack_from(
                    "<HHH", data, counter_base
                )
                method_sum += method_count
                field_sum += field_count
                types.append(
                    {
                        "namespace": namespace,
                        "name": name,
                        "methods": method_count,
                        "fields": field_count,
                    }
                )
            if len(types) != count:
                continue
            rate = resolved / count
            score = rate * 2
            if methods_rows and method_sum == methods_rows:
                score += 2
            if fields_rows and field_sum == fields_rows:
                score += 2
            diagnostics[f"{size}/{tail}"] = (
                f"count={count} resolved={rate:.3f} methods={method_sum}/{methods_rows}"
                f" fields={field_sum}/{fields_rows} score={score:.2f}"
            )
            if score > best_score:
                best, best_size, best_score = types, size, score
    return best, best_size, diagnostics


def parse_methods(
    data: bytes,
    section: dict,
    offsets: dict[int, str],
    type_count: int,
    expected_rows: int = 0,
) -> tuple[list[dict], int, int]:
    """Method definitions.  Row count must agree with the per-type counters."""
    best: list[dict] = []
    best_size = 0
    best_rows = 0
    best_score = -1.0
    for size in (32, 36, 28, 40, 44):
        rows, remainder = divmod(section["size"], size)
        if rows <= 0 or remainder > size:
            continue
        parsed = 0
        methods = []
        for index in range(rows):
            base = section["offset"] + index * size
            name_index, declaring = struct.unpack_from("<ii", data, base)
            name = offsets.get(name_index, "")
            if not name or not (0 <= declaring < type_count):
                continue
            parsed += 1
            methods.append({"name": name, "type": declaring})
        rate = parsed / rows if rows else 0.0
        score = rate
        if expected_rows and rows == expected_rows:
            score += 3
        if score > best_score:
            best, best_size, best_rows, best_score = methods, size, rows, score
    return best, best_size, best_rows


def is_framework(namespace: str) -> bool:
    if not namespace:
        return False
    return namespace.startswith(FRAMEWORK_PREFIXES)


def write_csv(path: str, header, rows) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def analyse(export_dir: str, outdir: str, sample: int = 3000) -> dict:
    il2cpp_dir = os.path.join(outdir, "il2cpp")
    os.makedirs(il2cpp_dir, exist_ok=True)

    metadata_files = find_files(export_dir, "global-metadata.dat")
    native_libs = find_native_libs(export_dir)
    result = {
        "metadata_files": [],
        "native_libs": native_libs[:10],
        "strings": 0,
        "types": 0,
        "methods": 0,
        "fields": 0,
        "images": 0,
        "game_types": 0,
        "error": "",
    }

    diagnostics_lines = []
    if not metadata_files:
        result["error"] = "global-metadata.dat not found in the export"
        with open(os.path.join(il2cpp_dir, "summary.md"), "w", encoding="utf-8") as fh:
            fh.write("# IL2CPP\n\n" + result["error"] + "\n")
        return result

    path = max(metadata_files, key=os.path.getsize)
    data = open(path, "rb").read()
    version, header = parse_header(data)
    sections = build_sections(data, header)
    diagnostics_lines.append(f"file={os.path.basename(path)} bytes={len(data):,} version=0x{version:08X}")
    for section in sections:
        diagnostics_lines.append(
            f"section[{section['index']:>2}] {section['name']:<40}"
            f" offset={section['offset']:>10,} size={section['size']:>10,}"
        )

    string_section = section_by_name(sections, "string")
    if string_section is None:
        # version drift: pick the blobby section with the best identifier density
        best_score = 0.0
        for section in sections:
            sample_bytes = data[section["offset"] : section["offset"] + 65536]
            tokens = [token for token in sample_bytes.split(b"\x00") if token]
            if len(tokens) < 32:
                continue
            ratio = sum(1 for token in tokens[:2000] if IDENT_RE.match(token)) / min(2000, len(tokens))
            if ratio > best_score:
                best_score, string_section = ratio, section
    if string_section is None:
        result["error"] = "string table not found"
        return result

    identifiers, _count = string_lookup(data, string_section)
    diagnostics_lines.append(
        f"string table: section {string_section['index']} ({string_section['name']})"
        f" offset={string_section['offset']:,} size={string_section['size']:,}"
        f" identifiers={len(identifiers):,}"
    )

    methods_section = section_by_name(sections, "methods")
    fields_section = section_by_name(sections, "fields")
    methods_rows = (methods_section["size"] // 32) if methods_section else 0
    fields_rows = (fields_section["size"] // 12) if fields_section else 0

    type_section = section_by_name(sections, "typeDefinitions")
    types: list[dict] = []
    type_size = 0
    if type_section is not None:
        types, type_size, candidates = parse_types(
            data, type_section, identifiers, methods_rows, fields_rows
        )
        for size, note in candidates.items():
            diagnostics_lines.append(f"typedef size {size}: {note}")

    images_section = section_by_name(sections, "images")
    images, image_size = ([], 0)
    if images_section is not None:
        images, image_size = parse_images(data, images_section, identifiers)
        diagnostics_lines.append(
            f"images: {len(images)} entries (struct {image_size} B) sample="
            + ", ".join(image["name"] for image in images[:6])
        )

    expected_methods = sum(item["methods"] for item in types)
    expected_fields = sum(item["fields"] for item in types)
    methods: list[dict] = []
    method_size = 0
    method_rows = 0
    if methods_section is not None and types:
        methods, method_size, method_rows = parse_methods(
            data, methods_section, identifiers, len(types), expected_methods
        )
        diagnostics_lines.append(
            f"methods: struct {method_size} B rows={method_rows:,}"
            f" parsed={len(methods):,} (type counters expect {expected_methods:,})"
        )
        diagnostics_lines.append(
            f"fields: struct {fields_section['size'] // expected_fields if expected_fields else 0}"
            f" B rows={fields_rows:,} (type counters expect {expected_fields:,})"
            if fields_section and expected_fields
            else f"fields: rows={fields_rows:,}"
        )
    image_type_sum = sum(image["type_count"] for image in images)
    diagnostics_lines.append(
        f"types: {len(types):,} from typeDefinitions (images declare {image_type_sum:,})"
    )
    method_names = collections.Counter(method["name"] for method in methods)
    methods_per_type = collections.Counter(method["type"] for method in methods)

    for index, item in enumerate(types):
        item["index"] = index
        item["full"] = f"{item['namespace']}.{item['name']}" if item["namespace"] else item["name"]
        item["parsed_methods"] = methods_per_type.get(index, 0)

    parent_offset, parent_scores = discover_parent_offset(
        data, type_section, type_size, len(types), [item["full"] for item in types]
    ) if type_section is not None and types else (0, {})
    for offset, note in parent_scores.items():
        diagnostics_lines.append(f"parent candidate int{offset}: {note}")

    parents = []
    if types:
        parents = [
            struct.unpack_from(
                "<i", data, type_section["offset"] + index * type_size + max(parent_offset, 0)
            )[0]
            for index in range(len(types))
        ]
    children = collections.Counter(parents)
    parent_named = 0
    for index, item in enumerate(types):
        parent = parents[index] if index < len(parents) else -1
        parent = parent if 0 <= parent < len(types) and parent != index else -1
        item["parent"] = parent
        item["parent_name"] = types[parent]["full"] if parent >= 0 else ""
        if parent >= 0:
            parent_named += 1
        base_name = (item["parent_name"] or "").rsplit(".", 1)[-1]
        if base_name == "Enum":
            kind = "enum"
        elif base_name in ("MulticastDelegate", "Delegate"):
            kind = "delegate"
        elif base_name == "ValueType":
            kind = "struct"
        elif parent < 0:
            # Object, a static class or an interface: the metadata alone cannot
            # tell them apart, so we report the honest bucket instead of guessing.
            kind = "root"
        else:
            kind = "class"
        item["kind"] = kind
    diagnostics_lines.append(
        f"parents: offset int{parent_offset}, resolved {parent_named:,}/{len(types):,}"
    )
    kind_counts = collections.Counter(item["kind"] for item in types)
    base_counts = collections.Counter(
        item["parent_name"] for item in types if item["parent_name"]
    )

    game_types = [item for item in types if item["name"] and not is_framework(item["namespace"])]
    namespace_counts = collections.Counter(item["namespace"] for item in types if item["namespace"])
    game_namespace_counts = collections.Counter(item["namespace"] for item in game_types)

    write_csv(
        os.path.join(il2cpp_dir, "identifiers.csv"),
        ["identifier"],
        [[value] for value in list(identifiers.values())[:2_000_000]],
    )
    write_csv(
        os.path.join(il2cpp_dir, "images.csv"),
        ["image", "assembly_index", "type_start", "type_count"],
        [[image["name"], image["assembly"], image["type_start"], image["type_count"]] for image in images],
    )
    write_csv(
        os.path.join(il2cpp_dir, "types.csv"),
        ["namespace", "type", "kind", "parent", "methods", "fields"],
        [
            [item["namespace"], item["name"], item["kind"], item["parent_name"], item["methods"], item["fields"]]
            for item in types[:200000]
        ],
    )
    write_csv(
        os.path.join(il2cpp_dir, "game_types.csv"),
        ["namespace", "type", "methods", "fields"],
        [
            [item["namespace"], item["name"], item["methods"], item["fields"]]
            for item in sorted(game_types, key=lambda item: (-item["methods"], item["full"]))[:20000]
        ],
    )
    write_csv(
        os.path.join(il2cpp_dir, "types_sample.csv"),
        ["identifier"],
        [[item["full"]] for item in sorted(game_types, key=lambda item: -item["methods"])[:sample]],
    )

    biggest = sorted(types, key=lambda item: (-item["methods"], -item["fields"]))[:25]
    top_namespaces = namespace_counts.most_common(20)
    top_game_namespaces = game_namespace_counts.most_common(25)

    result.update(
        {
            "path": os.path.relpath(path, export_dir),
            "bytes": len(data),
            "sha256": sha256_of(path),
            "version": f"0x{version:08X}",
            "string_table": {
                "offset": string_section["offset"],
                "bytes": string_section["size"],
                "locator": f"section {string_section['index']} ({string_section['name']})",
            },
            "strings": len(identifiers),
            "sections": len(sections),
            "images": len(images),
            "types": len(types),
            "methods": method_rows,
            "methods_parsed": len(methods),
            "method_struct_bytes": method_size,
            "fields": expected_fields,
            "game_types": len(game_types),
            "kinds": dict(kind_counts),
            "parents_resolved": parent_named,
            "type_struct_bytes": type_size,
        }
    )

    lines = [
        "# IL2CPP — الميتاداتا والأنواع",
        "",
        f"- الملف: `{result['path']}` ({len(data):,} بايت)",
        f"- SHA-256: `{result['sha256']}`",
        f"- إصدار الميتاداتا: `{result['version']}` · الجداول: {len(sections)}",
        f"- جدول النصوص: إزاحة {string_section['offset']:,} · حجم {string_section['size']:,}"
        f" ({len(identifiers):,} معرّفًا)",
        f"- الصور/التجميعات: {len(images):,} · الأنواع: {len(types):,}"
        f" (بنية {type_size} بايت) · الدوال: {method_rows:,} (بنية {method_size} بايت)"
        f" · الحقول: {expected_fields:,}",
        f"- أنواع اللعبة (خارج `System`/`Unity`/…) : {len(game_types):,}",
        "",
        "## الجداول (ترتيب الترويسة)",
        "",
        "| # | الجدول | الإزاحة | الحجم |",
        "| --- | --- | --- | --- |",
    ]
    for section in sections:
        lines.append(
            f"| {section['index']} | `{section['name']}` | {section['offset']:,} | {section['size']:,} |"
        )

    lines += ["", "## الصور (Images)", "", "| الصورة | الأنواع |", "| --- | --- |"]
    for image in images[:15]:
        lines.append(f"| `{image['name']}` | {image['type_count']:,} |")

    lines += ["", "## أكبر الأنواع (دوال)", "", "| النوع | دوال | حقول |", "| --- | --- | --- |"]
    for item in biggest:
        lines.append(f"| `{item['full']}` | {item['methods']:,} | {item['fields']:,} |")

    lines += ["", "## نطاقات اللعبة الأكثر أنواعًا", "", "| النطاق | أنواع |", "| --- | --- |"]
    for namespace, count in top_game_namespaces:
        lines.append(f"| `{namespace}` | {count:,} |")

    lines += ["", "## كل النطاقات (أعلى ٢٠)", "", "| النطاق | أنواع |", "| --- | --- |"]
    for namespace, count in top_namespaces:
        lines.append(f"| `{namespace}` | {count:,} |")

    lines += ["", "## توزيع الأنواع", "", "| النوع | العدد |", "| --- | --- |"]
    for kind, count in kind_counts.most_common():
        lines.append(f"| {kind} | {count:,} |")

    lines += ["", "## أكثر الأصناف أساسًا (base)", "", "| الصف | عدد الأبناء |", "| --- | --- |"]
    for name, count in base_counts.most_common(15):
        lines.append(f"| `{name}` | {count:,} |")

    game_by_parent = collections.Counter(
        item["parent_name"].split(".")[-1]
        for item in game_types
        if item["parent_name"]
    )
    lines += ["", "## أسس اللعبة الأكثر توريثًا", "", "| الصف | أبناء |", "| --- | --- |"]
    for name, count in game_by_parent.most_common(12):
        lines.append(f"| `{name}` | {count:,} |")

    lines += ["", "## دوال شائعة الأسماء", "", "| الاسم | مرات |", "| --- | --- |"]
    for name, count in method_names.most_common(20):
        lines.append(f"| `{name}` | {count:,} |")

    lines += [
        "",
        "## المكتبات الأصلية",
        "",
        "| الملف | MiB |",
        "| --- | --- |",
    ]
    for lib in native_libs[:12]:
        lines.append(f"| `{lib['path']}` | {lib['bytes'] / (1 << 20):.1f} |")

    with open(os.path.join(il2cpp_dir, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    with open(os.path.join(il2cpp_dir, "diagnostics.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(diagnostics_lines) + "\n")

    return result
