#!/usr/bin/env python3
"""Post-processing of the exported Mnara assets.

Runs after the export stage and produces, inside <outdir>:

  analysis/configs/<name>.json     Lua config tables converted to JSON
  analysis/configs_catalog.csv     per-table row/column counts and size
  analysis/l10n/<LANG>.csv         localization tables as key,value CSV
  analysis/l10n_catalog.csv        per-language key counts
  analysis/lua_graph.json          module -> required modules graph
  analysis/lua_graph.dot           same graph for Graphviz
  analysis/lua_graph_summary.md    hubs, cycles, orphans
  analysis/lua_fts.db              SQLite FTS5 index over every Lua source
  dist/<kind>.zip                  per-category archives for downloading

Every stage is defensive: a file that cannot be parsed is recorded and skipped.
"""
from __future__ import annotations

import collections
import csv
import json
import os
import sys
import re
import sqlite3
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mnara_lua_sandbox  # noqa: E402  (executes config Lua in a sandbox)

REQUIRE_RE = re.compile(r"""require\s*\(?\s*["']([^"']+)["']""")
FUNCTION_RE = re.compile(r"\bfunction\b")


# --------------------------------------------------------------------------- #
# A tolerant Lua table parser: enough for `return { ... }` data files.
# --------------------------------------------------------------------------- #
class LuaTableError(ValueError):
    pass


_STRING_RE = re.compile(r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|\[\[.*?\]\]""", re.S)
_NUMBER_RE = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")
_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_.]*")


def _skip_ws(text: str, index: int) -> int:
    length = len(text)
    while index < length:
        char = text[index]
        if char in " \t\r\n":
            index += 1
        elif text.startswith("--[[", index):
            end = text.find("]]", index)
            index = length if end < 0 else end + 2
        elif text.startswith("--", index):
            end = text.find("\n", index)
            index = length if end < 0 else end + 1
        else:
            break
    return index


def _read_string(token: str) -> str:
    if token.startswith("[["):
        return token[2:-2]
    body = token[1:-1]
    return (
        body.replace("\\n", "\n")
        .replace("\\t", "\t")
        .replace("\\r", "\r")
        .replace('\\"', '"')
        .replace("\\'", "'")
        .replace("\\\\", "\\")
    )


_BLOCK_OPEN = ("function", "if", "for", "while")
_BLOCK_WORDS = re.compile(r"\b(function|if|for|while|do|then|else|elseif|end)\b")


def _skip_function(text: str, index: int) -> int:
    """Return the index just past the `end` that closes this function body."""
    depth = 0
    for match in _BLOCK_WORDS.finditer(text, index):
        word = match.group(1)
        if word in _BLOCK_OPEN:
            depth += 1
        elif word == "end":
            depth -= 1
            if depth <= 0:
                return match.end()
    return len(text)


def _parse_value(text: str, index: int):
    index = _skip_ws(text, index)
    if index >= len(text):
        raise LuaTableError("unexpected end of input")
    char = text[index]
    if text.startswith("function", index) and not _NAME_RE.match(text, index).group(0)[8:9]:
        return "function(...)", _skip_function(text, index)
    if char == "{":
        return _parse_table(text, index)
    if char == "[":
        index += 1
        items = []
        while True:
            index = _skip_ws(text, index)
            if index >= len(text):
                raise LuaTableError("unterminated array")
            if text[index] == "]":
                return items, index + 1
            value, index = _parse_value(text, index)
            items.append(value)
            index = _skip_ws(text, index)
            if index < len(text) and text[index] in ",;":
                index += 1
    match = _STRING_RE.match(text, index)
    if match:
        return _read_string(match.group(0)), match.end()
    match = _NUMBER_RE.match(text, index)
    if match:
        raw = match.group(0)
        value = float(raw) if ("." in raw or "e" in raw.lower()) else int(raw)
        return value, match.end()
    match = _NAME_RE.match(text, index)
    if match:
        name = match.group(0)
        if name == "true":
            return True, match.end()
        if name == "false":
            return False, match.end()
        if name == "nil":
            return None, match.end()
        after = _skip_ws(text, match.end())
        if after < len(text) and text[after] == "(":
            depth = 0
            cursor = after
            while cursor < len(text):
                if text[cursor] == "(":
                    depth += 1
                elif text[cursor] == ")":
                    depth -= 1
                    if depth == 0:
                        cursor += 1
                        break
                cursor += 1
            return f"{name}(...)", cursor
        return name, match.end()
    raise LuaTableError(f"unexpected character {char!r} at {index}")


def _parse_table(text: str, index: int):
    if text[index] != "{":
        raise LuaTableError("expected '{'")
    index += 1
    items: dict = {}
    array: list = []
    while True:
        index = _skip_ws(text, index)
        if index >= len(text):
            raise LuaTableError("unterminated table")
        if text[index] == "}":
            index += 1
            break
        if text[index] == "[":
            saved = index
            try:
                index = _skip_ws(text, index + 1)
                key, index = _parse_value(text, index)
                index = _skip_ws(text, index)
                if index >= len(text) or text[index] != "]":
                    raise LuaTableError("expected ']'")
                index = _skip_ws(text, index + 1)
                if index >= len(text) or text[index] != "=":
                    raise LuaTableError("expected '='")
                value, index = _parse_value(text, index + 1)
                items[str(key)] = value
            except LuaTableError:
                index = saved
                value, index = _parse_value(text, index)
                after = _skip_ws(text, index)
                if after < len(text) and text[after] == ":":
                    keyed, index = _parse_value(text, after + 1)
                    items[str(value)] = keyed
                else:
                    array.append(value)
        else:
            saved = index
            match = _NAME_RE.match(text, saved)
            if match:
                after = _skip_ws(text, match.end())
                if after < len(text) and text[after] == "=":
                    value, index = _parse_value(text, after + 1)
                    items[match.group(0)] = value
                else:
                    index = saved
                    value, index = _parse_value(text, index)
                    array.append(value)
            else:
                value, index = _parse_value(text, index)
                after = _skip_ws(text, index)
                if after < len(text) and text[after] == ":":
                    keyed, index = _parse_value(text, after + 1)
                    items[str(value)] = keyed
                else:
                    array.append(value)
        index = _skip_ws(text, index)
        if index < len(text) and text[index] in ",;":
            index += 1
    if items and array:
        for position, value in enumerate(array, start=1):
            items.setdefault(str(position), value)
        return items, index
    if items:
        return items, index
    return array, index


def parse_lua_table(text: str):
    """Parse the data table out of a Lua file.

    Handles `return {...}`, `return\n{...}`, a bare `{...}` file, and
    `local X = {...} ... return X`.
    """
    candidates: list[int] = []
    index = _skip_ws(text, 0)
    if index < len(text) and text[index] == "{":
        candidates.append(index)
    for match in re.finditer(r"\breturn\s*(\{)", text):
        candidates.append(match.start(1))
    for match in re.finditer(r"\breturn\s+([A-Za-z_][A-Za-z0-9_]*)", text):
        name = match.group(1)
        assigned = re.search(r"\b" + re.escape(name) + r"\s*=\s*(\{)", text)
        if assigned:
            candidates.append(assigned.start(1))
    if not candidates:
        raise LuaTableError("no table constructor found")

    errors: list[str] = []
    for start in candidates:
        try:
            value, index = _parse_table(text, start)
        except Exception as exc:
            errors.append(str(exc)[:60])
            continue
        tail = text[_skip_ws(text, index) :].strip()
        if tail and not re.match(r"^(return\b|end\b|;|--)", tail):
            errors.append(f"trailing {tail[:30]!r}")
            continue
        return value
    raise LuaTableError(errors[0] if errors else "unparsable table")


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def iter_text_assets(export_dir: str):
    """Yield (bundle, asset_name, path, payload) for every exported TextAsset."""
    if not os.path.isdir(export_dir):
        return
    for bundle_dir in sorted(os.listdir(export_dir)):
        text_dir = os.path.join(export_dir, bundle_dir, "text")
        if not os.path.isdir(text_dir):
            continue
        for filename in sorted(os.listdir(text_dir)):
            path = os.path.join(text_dir, filename)
            if not os.path.isfile(path):
                continue
            with open(path, "rb") as fh:
                payload = fh.read()
            yield bundle_dir, filename.rsplit("__", 1)[0], path, payload


def write_csv(path: str, header: list[str], rows) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


# --------------------------------------------------------------------------- #
# Stages
# --------------------------------------------------------------------------- #
def write_lua_report(analysis_dir: str, catalog: list, failures: list, use_lua: bool, stats: dict | None = None) -> None:
    """Small committed report: how many tables came from Lua execution vs literal parsing."""
    by_method = collections.Counter(row[6] for row in catalog)
    by_kind = collections.Counter(row[7] if len(row) > 7 else "config" for row in catalog)
    stats = stats or {}
    rows_total = sum(row[2] for row in catalog)
    reasons = collections.Counter(row[1].split("|")[0].strip()[:60] for row in failures)
    lines = [
        "# تحويل جداول الإعدادات: تنفيذ Lua مقابل التحليل النصّي",
        "",
        f"> المحرّك: {'lupa — تنفيذ Lua حقيقي في صندوق رملي' if use_lua else 'التحليل النصّي فقط (lupa غير متاح)'}.",
        "",
        "| البند | العدد |",
        "| --- | --- |",
        f"| ملفات نصية ممسوحة | {stats.get('scanned', 0):,} |",
        f"| ملفات باسم configs | {stats.get('named', 0)} |",
        f"| جداول محوّلة | **{len(catalog)}** |",
        f"| منها ملفات configs | {by_kind.get('config', 0)} |",
        f"| منها ملفات بيانات أخرى | {by_kind.get('data', 0)} |",
        f"| منها بتنفيذ Lua | {by_method.get('lua', 0)} |",
        f"| منها بتحليل نصّي | {by_method.get('literal', 0)} |",
        f"| إجمالي الصفوف | {rows_total:,} |",
        f"| ملفات فشلت (configs) | {len(failures)} |",
        f"| ملفات كود متجاهلة | {stats.get('skipped_modules', 0):,} |",
        f"| ملفات configs ببداية غير معتادة (حاولناها رغم ذلك) | {stats.get('odd_head', 0)} |",
        "",
        "## أهم أسباب الفشل",
        "",
        "| السبب | الملفات |",
        "| --- | --- |",
    ]
    for reason, count in reasons.most_common(10):
        lines.append(f"| `{reason}` | {count} |")
    if not reasons:
        lines.append("| — | 0 |")
    lines += [
        "",
        "## لماذا",
        "",
        "ملفات `configs` في اللعبة ليست جداول بيانات، بل كود Lua (`require`، تعليقات، دوال، "
        "`Enums.*`). لذلك يُنفَّذ الملف في صندوق رملي ويُؤخذ الجدول المُرجَع: بلا `io`/`os`/`package`، "
        "و`require` تعيد جدولًا خاملًا، وميزانية تعليمات وزمن محدودة.",
        "",
    ]
    with open(os.path.join(analysis_dir, "configs_lua_report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


BLOCK_COMMENT = re.compile(r"\A\s*--\[(=*)\[.*?\]\1\]", re.S)


def looks_like_data(head: bytes) -> bool:
    """True when the file body starts with data, ignoring BOM and leading comments."""
    if head.startswith(b"\xef\xbb\xbf"):
        head = head[3:]
    text = BLOCK_COMMENT.sub("", head.decode("utf-8", "replace"), count=3)
    lines = []
    for line in text.splitlines():
        if line.lstrip().startswith("--"):
            continue  # comment / annotation, not data
        lines.append(line)
    body = "\n".join(lines).lstrip()
    return body.startswith(("{", "return", "local"))


def decode_text(payload: bytes) -> tuple[str, str]:
    """Config files are UTF-8, but a few big ones carry Chinese comments in GB18030."""
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            return payload.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("utf-8", payload, 0, 1, "neither utf-8 nor gb18030")


def convert_configs(export_dir: str, analysis_dir: str) -> dict:
    configs_dir = os.path.join(analysis_dir, "configs")
    use_lua = mnara_lua_sandbox.available()
    os.makedirs(configs_dir, exist_ok=True)
    catalog = []
    failures = []
    diagnostics = []
    scanned = 0
    named = 0
    skipped_modules = 0
    ever_attempted = 0
    DATA_HEAD = re.compile(rb"\A\s*(return\s*[\{\(]|return\s+[A-Za-z_]|\{|local\s+[A-Za-z_])")
    for bundle, asset, _path, payload in iter_text_assets(export_dir):
        scanned += 1
        is_config_asset = "configs" in asset.lower() or "configs" in bundle.lower()
        if is_config_asset:
            named += 1
        if not is_config_asset and not looks_like_data(payload[:2000]):
            continue  # a Lua module or a plain text asset, not a data file
        if is_config_asset and not looks_like_data(payload[:2000]):
            ever_attempted += 1  # config-named files are always attempted, never dropped
        try:
            text, encoding = decode_text(payload)
        except UnicodeDecodeError:
            failures.append((asset, "not utf-8 and not gb18030", "encoding"))
            continue
        data, method, errors = None, "", []
        if use_lua:
            try:
                candidate = mnara_lua_sandbox.run_config(text)
                if mnara_lua_sandbox.rows_of(candidate) > 0:
                    data, method = candidate, "lua"
                else:
                    errors.append("lua: empty table")
            except Exception as exc:
                errors.append(f"lua: {str(exc)[:60]}")
        if data is None:
            try:
                data, method = parse_lua_table(text), "literal"
            except Exception as exc:
                errors.append(f"literal: {str(exc)[:60]}")
        if data is None:
            if not is_config_asset:
                skipped_modules += 1  # a Lua module, not a data file
                continue
            failures.append((asset, " | ".join(errors)[:160], "no table"))
            if len(diagnostics) < 12:
                diagnostics.append(f"{asset} :: {' | '.join(errors)} :: {text[:160]!r}")
            continue
        target = os.path.join(configs_dir, f"{asset}.json")
        with open(target, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        rows = len(data) if isinstance(data, (list, dict)) else 0
        columns = 0
        if isinstance(data, dict):
            for value in data.values():
                if isinstance(value, dict):
                    columns = max(columns, len(value))
        elif isinstance(data, list):
            for value in data:
                if isinstance(value, dict):
                    columns = max(columns, len(value))
        kind = "config" if is_config_asset else "data"
        if not is_config_asset and rows < 20:
            os.remove(target)  # a code file that happened to return a small table
            continue
        catalog.append([asset, bundle, rows, columns, len(payload), os.path.basename(target), method, kind])
    catalog.sort(key=lambda row: -row[4])
    write_csv(
        os.path.join(analysis_dir, "configs_catalog.csv"),
        ["asset", "bundle", "rows", "max_columns", "source_bytes", "json_file", "method", "kind"],
        catalog,
    )
    if failures:
        write_csv(os.path.join(analysis_dir, "configs_failures.csv"), ["asset", "error", "kind"], failures)
    write_lua_report(
        analysis_dir,
        catalog,
        failures,
        use_lua,
        stats={
            "scanned": scanned,
            "named": named,
            "skipped_modules": skipped_modules,
            "odd_head": ever_attempted,
        },
    )
    with open(os.path.join(analysis_dir, "diagnostics.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n\n".join(diagnostics) if diagnostics else "no parse failures")
    return {
        "tables": len(catalog),
        "source_bytes": sum(row[4] for row in catalog),
        "failures": len(failures),
        "largest": [[row[0], row[2], row[4]] for row in catalog[:10]],
    }


def _flatten(value, prefix: str = "", depth: int = 0):
    out: list[tuple[str, object]] = []
    if depth > 8:
        out.append((prefix or "value", value))
        return out
    if isinstance(value, dict):
        for key, item in value.items():
            out.extend(_flatten(item, f"{prefix}.{key}" if prefix else str(key), depth + 1))
    elif isinstance(value, list):
        for position, item in enumerate(value, start=1):
            out.extend(_flatten(item, f"{prefix}[{position}]", depth + 1))
    else:
        out.append((prefix or "value", value))
    return out


def _l10n_rows(data) -> list[tuple[str, object]]:
    """Localization files wrap the payload as {name=..., localizationCfgs=[{key,value}]}."""
    if isinstance(data, dict):
        cfgs = data.get("localizationCfgs")
        if isinstance(cfgs, list):
            rows = []
            for item in cfgs:
                if isinstance(item, dict) and "key" in item:
                    rows.append((str(item.get("key")), item.get("value", "")))
            if rows:
                return rows
    return _flatten(data)


def export_localization(export_dir: str, analysis_dir: str) -> dict:
    l10n_dir = os.path.join(analysis_dir, "l10n")
    os.makedirs(l10n_dir, exist_ok=True)
    catalog = []
    l10n_errors = []
    l10n_preview: list[str] = []
    for bundle, asset, _path, payload in iter_text_assets(export_dir):
        if "l10n" not in asset.lower() and "localization" not in asset.lower():
            continue
        try:
            data = parse_lua_table(payload.decode("utf-8"))
        except Exception as exc:
            l10n_errors.append(f"{asset} :: {exc}")
            continue
        if not isinstance(data, dict):
            continue
        language = asset.split(".")[-1].replace("L10N_", "").replace("L10N", "main") or "main"
        flat = _l10n_rows(data)
        target = os.path.join(l10n_dir, f"{language}.csv")
        with open(target, "w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.writer(fh)
            writer.writerow(["key", "text"])
            for key, value in flat:
                writer.writerow(
                    [key, value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)]
                )
        catalog.append([language, asset, len(flat), os.path.basename(target)])
        if len(catalog) <= 3:
            l10n_preview.append(
                f"{asset}: top-level keys={len(data)} flattened={len(flat)} :: "
                f"{payload[:180]!r}"
            )
    catalog.sort(key=lambda row: -row[2])
    write_csv(
        os.path.join(analysis_dir, "l10n_catalog.csv"),
        ["language", "asset", "keys", "csv_file"],
        catalog,
    )
    with open(os.path.join(analysis_dir, "l10n_errors.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(l10n_errors[:200] + ["", "--- preview ---"] + l10n_preview))
    return {"languages": len(catalog), "keys": sum(row[2] for row in catalog), "catalog": catalog}


def build_graph(export_dir: str, analysis_dir: str) -> dict:
    edges: dict[str, set[str]] = collections.defaultdict(set)
    available = set()
    lua_files = 0
    for bundle, asset, _path, payload in iter_text_assets(export_dir):
        try:
            text = payload.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if "function" not in text and "require" not in text:
            continue
        lua_files += 1
        available.add(asset)
        for target in REQUIRE_RE.findall(text):
            if target != asset:
                edges[asset].add(target)

    nodes = sorted(set(edges) | {target for targets in edges.values() for target in targets})
    out_degree = {node: len(edges.get(node, ())) for node in nodes}
    in_degree: collections.Counter = collections.Counter()
    for targets in edges.values():
        for target in targets:
            in_degree[target] += 1

    # Tarjan SCC, iterative, to report dependency cycles.
    index_counter = 0
    stack: list[str] = []
    low: dict[str, int] = {}
    index_of: dict[str, int] = {}
    on_stack: set[str] = set()
    cycles: list[list[str]] = []

    for start in nodes:
        if start in index_of:
            continue
        work = [(start, 0)]
        while work:
            node, child_index = work.pop()
            if child_index == 0:
                index_of[node] = low[node] = index_counter
                index_counter += 1
                stack.append(node)
                on_stack.add(node)
            children = sorted(edges.get(node, ()))
            recursed = False
            for position in range(child_index, len(children)):
                child = children[position]
                if child not in index_of:
                    work.append((node, position + 1))
                    work.append((child, 0))
                    recursed = True
                    break
                if child in on_stack:
                    low[node] = min(low[node], index_of[child])
            if recursed:
                continue
            if low[node] == index_of[node]:
                component = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    component.append(member)
                    if member == node:
                        break
                if len(component) > 1:
                    cycles.append(sorted(component))
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])

    graph = {
        "nodes": [
            {"id": node, "out": out_degree[node], "in": in_degree[node], "present": node in available}
            for node in nodes
        ],
        "edges": {source: sorted(targets) for source, targets in sorted(edges.items())},
        "stats": {
            "lua_files": lua_files,
            "nodes": len(nodes),
            "edges": sum(len(targets) for targets in edges.values()),
            "missing_targets": sum(1 for node in nodes if node not in available),
            "cycles": len(cycles),
        },
    }
    with open(os.path.join(analysis_dir, "lua_graph.json"), "w", encoding="utf-8") as fh:
        json.dump(graph, fh, ensure_ascii=False)

    with open(os.path.join(analysis_dir, "lua_graph.dot"), "w", encoding="utf-8") as fh:
        fh.write("digraph lua {\n  rankdir=LR;\n  node [shape=box, fontsize=8];\n")
        for source, targets in sorted(edges.items()):
            for target in sorted(targets):
                fh.write(f'  "{source}" -> "{target}";\n')
        fh.write("}\n")

    hubs = sorted(nodes, key=lambda node: (-in_degree[node], node))[:20]
    leaves = sorted(nodes, key=lambda node: (-out_degree[node], node))[:20]
    lines = [
        "# Lua dependency graph",
        "",
        f"- lua files: {lua_files:,}",
        f"- nodes: {len(nodes):,} · edges: {graph['stats']['edges']:,}",
        f"- required-but-absent modules: {graph['stats']['missing_targets']:,}",
        f"- dependency cycles (SCC > 1): {len(cycles):,}",
        "",
        "## Most required (in-degree)",
        "",
        "| module | refs |",
        "| --- | --- |",
    ]
    for node in hubs:
        lines.append(f"| `{node}` | {in_degree[node]} |")
    lines += ["", "## Widest fan-out (out-degree)", "", "| module | requires |", "| --- | --- |"]
    for node in leaves:
        lines.append(f"| `{node}` | {out_degree[node]} |")
    if cycles:
        lines += ["", "## First cycles", ""]
        for component in sorted(cycles, key=len, reverse=True)[:10]:
            lines.append(f"- {len(component)} modules: " + ", ".join(f"`{m}`" for m in component[:6]))
    with open(os.path.join(analysis_dir, "lua_graph_summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    return {"nodes": len(nodes), "edges": graph["stats"]["edges"], "cycles": len(cycles)}


def build_fts(export_dir: str, analysis_dir: str) -> dict:
    db_path = os.path.join(analysis_dir, "lua_fts.db")
    if os.path.exists(db_path):
        os.remove(db_path)
    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA journal_mode=OFF")
    connection.execute("PRAGMA synchronous=OFF")
    connection.execute(
        "CREATE VIRTUAL TABLE lua USING fts5(bundle UNINDEXED, asset UNINDEXED, line UNINDEXED, body)"
    )
    rows = 0
    chunk = 40
    pending = []
    for bundle, asset, _path, payload in iter_text_assets(export_dir):
        try:
            text = payload.decode("utf-8")
        except UnicodeDecodeError:
            continue
        lines = text.splitlines() or [""]
        for start in range(0, len(lines), chunk):
            block = "\n".join(lines[start : start + chunk])
            pending.append((bundle, asset, start + 1, block))
            rows += 1
            if len(pending) >= 500:
                connection.executemany("INSERT INTO lua VALUES (?,?,?,?)", pending)
                pending.clear()
    if pending:
        connection.executemany("INSERT INTO lua VALUES (?,?,?,?)", pending)
    connection.commit()
    connection.execute("INSERT INTO lua(lua) VALUES ('optimize')")
    connection.commit()
    connection.close()
    return {"chunks": rows, "db_bytes": os.path.getsize(db_path)}


def split_bundles(export_dir: str, outdir: str) -> dict:
    dist_dir = os.path.join(outdir, "dist")
    os.makedirs(dist_dir, exist_ok=True)
    groups: dict[str, list[tuple[str, str]]] = collections.defaultdict(list)

    def add(kind: str, file_path: str, arcname: str) -> None:
        groups[kind].append((file_path, arcname))

    for root, _dirs, files in os.walk(export_dir):
        for filename in files:
            file_path = os.path.join(root, filename)
            arcname = os.path.relpath(file_path, export_dir)
            parts = arcname.split(os.sep)
            if parts[0] == "raw":
                kind = "raw"
            elif len(parts) >= 3:
                kind = parts[1]
            else:
                kind = os.path.splitext(filename)[1].lstrip(".") or "misc"
            add(kind, file_path, arcname)

    written = {}
    for kind, files in sorted(groups.items()):
        if not files:
            continue
        target = os.path.join(dist_dir, f"{kind}.zip")
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
            for file_path, arcname in files:
                archive.write(file_path, arcname)
        written[kind] = {"files": len(files), "bytes": os.path.getsize(target)}
    return written
