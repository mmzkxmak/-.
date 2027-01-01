#!/usr/bin/env python3
"""Turn the measured study outputs into a real relational schema (SQLite).

The ERD in docs/erd.md describes the data layer; this tool makes it *queryable*:
it writes `engine/schema.sql` (the DDL) and loads `engine/data.sqlite` from the
study CSVs, then answers the questions that matter for the rebuild:

  * which message families are the busiest,
  * which config tables serve the most modules,
  * which events are listened to by the most files,
  * how message handlers are distributed.

Usage: python3 tools/engine_schema.py [--study DIR] [--sqlite PATH] [--docs PATH]
"""
from __future__ import annotations

import argparse
import csv
import os
import sqlite3

SCHEMA = """
PRAGMA foreign_keys = ON;

-- protocol surface (study/net_messages.csv)
CREATE TABLE IF NOT EXISTS message (
    name          TEXT PRIMARY KEY,
    direction     TEXT NOT NULL CHECK (direction IN ('C2SName', 'S2CName')),
    defined_in    TEXT,
    handler_count INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS message_handler (
    message TEXT NOT NULL REFERENCES message(name) ON DELETE CASCADE,
    asset   TEXT NOT NULL,
    PRIMARY KEY (message, asset)
);
CREATE INDEX IF NOT EXISTS idx_message_direction ON message(direction);
CREATE INDEX IF NOT EXISTS idx_message_handlers ON message(handler_count DESC);

-- event surface (study/events.csv)
CREATE TABLE IF NOT EXISTS event (
    name        TEXT PRIMARY KEY,
    dispatchers INTEGER NOT NULL DEFAULT 0,
    listeners   INTEGER NOT NULL DEFAULT 0,
    readers     INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS event_file (
    event TEXT NOT NULL REFERENCES event(name) ON DELETE CASCADE,
    role  TEXT NOT NULL CHECK (role IN ('dispatch', 'listen')),
    asset TEXT NOT NULL,
    PRIMARY KEY (event, role, asset)
);
CREATE INDEX IF NOT EXISTS idx_event_listeners ON event(listeners DESC);

-- config surface (study/config_map.csv)
CREATE TABLE IF NOT EXISTS config_table (
    name         TEXT PRIMARY KEY,
    manager      TEXT NOT NULL,
    module_count INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS config_module (
    config TEXT NOT NULL REFERENCES config_table(name) ON DELETE CASCADE,
    module TEXT NOT NULL,
    PRIMARY KEY (config, module)
);
CREATE INDEX IF NOT EXISTS idx_config_manager ON config_table(manager);

-- code surface
CREATE TABLE IF NOT EXISTS lua_class (
    name  TEXT PRIMARY KEY,
    base  TEXT,
    asset TEXT
);
CREATE TABLE IF NOT EXISTS csharp_type (
    namespace TEXT NOT NULL DEFAULT '',
    name      TEXT NOT NULL,
    methods   INTEGER NOT NULL DEFAULT 0,
    fields    INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (namespace, name)
);
CREATE TABLE IF NOT EXISTS image (
    name       TEXT PRIMARY KEY,
    type_start INTEGER,
    type_count INTEGER
);

-- views that answer the questions we actually asked while studying
CREATE VIEW IF NOT EXISTS v_message_family AS
SELECT substr(name, instr(name, '.') + 1,
              instr(substr(name, instr(name, '.') + 1), '_') - 1) AS family,
       direction,
       COUNT(*)           AS messages,
       SUM(handler_count) AS handlers
FROM message
GROUP BY family, direction;

CREATE VIEW IF NOT EXISTS v_config_reach AS
SELECT manager, COUNT(*) AS tables, SUM(module_count) AS module_links
FROM config_table
GROUP BY manager
ORDER BY module_links DESC;
"""

QUERIES = {
    "أكثر عائلات الرسائل": """
        SELECT family, direction, messages, handlers
        FROM v_message_family
        ORDER BY messages DESC LIMIT 8
    """,
    "رسائل بأكثر من 5 معالجات": """
        SELECT name, handler_count FROM message
        WHERE handler_count > 5 ORDER BY handler_count DESC, name LIMIT 8
    """,
    "مديرو الإعدادات ومدى وصولهم": """
        SELECT manager, tables, module_links FROM v_config_reach LIMIT 8
    """,
    "أكثر الأحداث استماعًا": """
        SELECT name, dispatchers, listeners FROM event
        ORDER BY listeners DESC, name LIMIT 8
    """,
    "أكثر الأسس وراثةً في Lua": """
        SELECT base, COUNT(*) AS children FROM lua_class
        WHERE base IS NOT NULL AND base != ''
        GROUP BY base ORDER BY children DESC LIMIT 8
    """,
    "أكبر أنواع C#": """
        SELECT namespace || '.' || name AS type, methods, fields FROM csharp_type
        ORDER BY methods DESC LIMIT 8
    """,
}


def read_csv(study: str, name: str) -> list[dict]:
    path = os.path.join(study, name)
    if not os.path.isfile(path):
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def build(study: str, sqlite_path: str) -> dict:
    if os.path.exists(sqlite_path):
        os.remove(sqlite_path)
    os.makedirs(os.path.dirname(os.path.abspath(sqlite_path)), exist_ok=True)
    conn = sqlite3.connect(sqlite_path)
    conn.executescript(SCHEMA)

    messages = read_csv(study, "net_messages.csv")
    conn.executemany(
        "INSERT OR REPLACE INTO message(name, direction, defined_in, handler_count) VALUES (?,?,?,?)",
        [
            (row["message"], row["direction"], row["defined_in"], int(row["handler_count"]))
            for row in messages
        ],
    )
    handlers = []
    for row in messages:
        for asset in filter(None, row["handlers"].split(";")):
            handlers.append((row["message"], asset))
    conn.executemany("INSERT OR IGNORE INTO message_handler(message, asset) VALUES (?,?)", handlers)

    events = read_csv(study, "events.csv")
    conn.executemany(
        "INSERT OR REPLACE INTO event(name, dispatchers, listeners, readers) VALUES (?,?,?,?)",
        [
            (row["event"], int(row["dispatchers"]), int(row["listeners"]), int(row["readers"]))
            for row in events
        ],
    )
    event_files = []
    for row in events:
        for asset in filter(None, row["dispatch_in"].split(";")):
            event_files.append((row["event"], "dispatch", asset))
        for asset in filter(None, row["listen_in"].split(";")):
            event_files.append((row["event"], "listen", asset))
    conn.executemany("INSERT OR IGNORE INTO event_file(event, role, asset) VALUES (?,?,?)", event_files)

    configs = read_csv(study, "config_map.csv")
    conn.executemany(
        "INSERT OR REPLACE INTO config_table(name, manager, module_count) VALUES (?,?,?)",
        [(row["config"], row["config_manager"], int(row["module_count"])) for row in configs],
    )
    modules = []
    for row in configs:
        for module in filter(None, row["modules"].split(";")):
            modules.append((row["config"], module))
    conn.executemany("INSERT OR IGNORE INTO config_module(config, module) VALUES (?,?)", modules)

    classes = read_csv(study, "class_hierarchy.csv")
    conn.executemany(
        "INSERT OR REPLACE INTO lua_class(name, base, asset) VALUES (?,?,?)",
        [(row["class"], row["base"], row["asset"]) for row in classes],
    )

    types_csv = os.path.join(os.path.dirname(study), "il2cpp", "types.csv")
    if os.path.isfile(types_csv):
        with open(types_csv, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        conn.executemany(
            "INSERT OR REPLACE INTO csharp_type(namespace, name, methods, fields) VALUES (?,?,?,?)",
            [
                (row["namespace"], row["type"], int(row["methods"] or 0), int(row["fields"] or 0))
                for row in rows
            ],
        )
    images_csv = os.path.join(os.path.dirname(study), "il2cpp", "images.csv")
    if os.path.isfile(images_csv):
        with open(images_csv, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        conn.executemany(
            "INSERT OR REPLACE INTO image(name, type_start, type_count) VALUES (?,?,?)",
            [(row["image"], int(row["type_start"]), int(row["type_count"])) for row in rows],
        )

    conn.commit()
    result = {"tables": {}}
    for (name,) in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ):
        count = conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        result["tables"][name] = count
    result["queries"] = {}
    for title, sql in QUERIES.items():
        cursor = conn.execute(sql)
        result["queries"][title] = [list(row) for row in cursor.fetchall()]
    result["version"] = conn.execute("SELECT sqlite_version()").fetchone()[0]
    conn.close()
    return result


def write_docs(result: dict, path: str) -> None:
    lines = [
        "# مخطّط البيانات (SQL) للطبقة المُعاد بناؤها",
        "",
        "> مولَّد بـ`tools/engine_schema.py` من مقاسات الدراسة: رسائل، أحداث، إعدادات، أصناف، أنواع C#.",
        f"> محرّك: SQLite {result['version']} · الملف: `engine/data.sqlite` (غير مُثبَّت في git) · المخطّط: `engine/schema.sql`.",
        "",
        "## الجداول والصفوف",
        "",
        "| الجدول | الصفوف |",
        "| --- | --- |",
    ]
    for name, count in sorted(result["tables"].items()):
        lines.append(f"| `{name}` | {count:,} |")
    lines += [
        "",
        "## استعلامات جاهزة (نتائج فعلية)",
        "",
    ]
    for title, rows in result["queries"].items():
        lines.append(f"### {title}")
        lines.append("")
        lines.append("```sql")
        lines.append(QUERIES[title].strip())
        lines.append("```")
        lines.append("")
        if rows:
            lines.append("| " + " | ".join(str(value) for value in rows[0]) + " |")
            lines.append("|" + " --- |" * len(rows[0]))
            for row in rows[1:]:
                lines.append("| " + " | ".join(str(value) for value in row) + " |")
        else:
            lines.append("_لا نتائج_")
        lines.append("")
    lines += [
        "## لماذا هذا مفيد",
        "",
        "1. `DatabaseConst` خريطة بايثون/Lua في الذاكرة؛ هنا صار **جدولًا** يمكن الاستعلام عنه وربطه بمفتاح أجنبي.",
        "2. `v_message_family` و`v_config_reach` يجيبان عن أسئلة كانت تحتاج كتابة سكربت في كل مرة.",
        "3. أي إعادة بناء للطبقة تحتاج مخطّطًا قبل الكود — هذا هو المخطّط، مسنودًا بأرقام مقيسة لا بتقدير.",
        "",
    ]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", default="mnara_extraction/study")
    parser.add_argument("--sqlite", default="engine/data.sqlite")
    parser.add_argument("--docs", default="docs/data-schema.md")
    parser.add_argument("--schema", default="engine/schema.sql")
    args = parser.parse_args()

    result = build(args.study, args.sqlite)
    with open(args.schema, "w", encoding="utf-8") as fh:
        fh.write(SCHEMA.strip() + "\n")
    write_docs(result, args.docs)
    for name, count in sorted(result["tables"].items()):
        print(f"{name}: {count:,}")
    print("sqlite:", args.sqlite)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
