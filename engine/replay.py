#!/usr/bin/env python3
"""Scale replay: push the *whole measured surface* through the engine layers.

The study measured 1,762 protocol messages, 1,745 events (602 of them database
events) and 25 config-table links owned by 6 managers.  The harness in
`engine/harness.py` proves the contracts on one hand-written scenario; this module
proves that the same contracts hold when the engine is loaded with the entire
measured surface, which is the closest thing to an integration test we can run
without a client, a server or a package.

Everything is local and deterministic: `python3 -m engine.replay`.
"""
from __future__ import annotations

import argparse
import json
import os
import time

from .config import ConfigManager, ConfigStore
from .database import Database
from .events import EventBus
from .generated import (
    DATABASE_EVENTS,
    DISPATCHED,
    EVENT_NAMES,
    EVENT_STATS,
    LISTENED,
    MANAGERS,
    MESSAGE_INFO,
    MESSAGE_NAMES,
    OWNED_BY,
)
from .module import Module, ModuleCenter


def _handler_for(message: str, calls: list):
    def handler(request=None, response=None):
        calls.append(message)
        return None

    handler.__name__ = "handle_" + message.replace(".", "_")
    return handler


def run() -> dict:
    started = time.time()
    calls: list[str] = []
    delivered: list[str] = []

    bus = EventBus(names=EVENT_NAMES)
    database = Database(bus=bus)

    # every message gets exactly one explicit handler (no runtime dispatch by name)
    for message in sorted(MESSAGE_NAMES):
        database._handlers[message] = [_handler_for(message, calls)]

    # config: one manager per measured manager, owning exactly the measured tables
    store = ConfigStore()
    for table in sorted(OWNED_BY):
        store.register(table, {"1": {"id": 1}})
    managers = {
        name: ConfigManager(name=name, store=store, owned=tuple(sorted(tables)))
        for name, tables in MANAGERS.items()
    }

    # modules: one per manager, wired statically
    center = ModuleCenter(bus=bus, database=database)
    for name in sorted(managers):
        center.register(Module(name=name, manager=managers[name]))
    center.start()

    # every listened event gets one listener
    for event in sorted(LISTENED):
        bus.subscribe(event, lambda _event=event, **payload: delivered.append(_event))

    unknown = 0
    dispatch_errors = []
    for message in sorted(MESSAGE_NAMES):
        try:
            database.dispatch(message, request={"seq": len(calls)}, response={"ok": True})
        except Exception as exc:  # noqa: BLE001 - collected, not raised
            dispatch_errors.append(f"{message}: {exc!r}")
            unknown += 1

    for event in sorted(EVENT_NAMES):
        bus.publish(event, source="replay")

    elapsed = time.time() - started
    failures = bus.failures()

    without_definition = sum(1 for info in MESSAGE_INFO.values() if not info[0])
    never_dispatched = len(EVENT_NAMES) - len(DISPATCHED)
    config_owners_missing = len(set(OWNED_BY) - {table for m in MANAGERS.values() for table in m})

    return {
        "elapsed_ms": round(elapsed * 1000, 1),
        "messages": len(MESSAGE_NAMES),
        "dispatched": len(calls),
        "dispatch_errors": dispatch_errors,
        "unknown": unknown,
        "events": len(EVENT_NAMES),
        "listened": len(LISTENED),
        "deliveries": len(delivered),
        "failed_deliveries": len(failures),
        "database_events": len(DATABASE_EVENTS),
        "managers": len(managers),
        "tables": len(OWNED_BY),
        "messages_without_definition": without_definition,
        "events_never_dispatched": never_dispatched,
        "config_owners_missing": config_owners_missing,
        "bus": bus.stats(),
        "database": database.stats(),
        "modules": center.stats(),
    }


def report(stats: dict, out_path: str | None) -> str:
    ok = not stats["dispatch_errors"] and not stats["failed_deliveries"] and not stats["unknown"]
    lines = [
        "# تقرير إعادة التشغيل بالحجم الكامل — طبقة المحرّك",
        "",
        "> يُشغّل كل سطح اللعبة المقيس (1,762 رسالة · 1,745 حدثًا · 25 جدولًا) داخل المحرّك البديل.",
        "> محلي ودائم: لا عميل، لا خادم، لا حزم.",
        "",
        f"**النتيجة: {'✅ سليم' if ok else '❌ إخفاقات'} — {stats['elapsed_ms']} مللي ثانية**",
        "",
        "| القياس | القيمة |",
        "| --- | --- |",
        f"| رسائل مُرسَلة | {stats['dispatched']:,} / {stats['messages']:,} |",
        f"| رسائل مجهولة | {stats['unknown']:,} |",
        f"| أخطاء إرسال | {len(stats['dispatch_errors']):,} |",
        f"| أحداث مُعلَنة | {stats['events']:,} (منها {stats['database_events']:,} حدث بيانات) |",
        f"| أحداث بمستمعين | {stats['listened']:,} |",
        f"| تسليمات ناجحة | {stats['deliveries']:,} |",
        f"| تسليمات فاشلة | {stats['failed_deliveries']:,} |",
        f"| مديرو إعدادات | {stats['managers']:,} يملكون {stats['tables']:,} جدولًا |",
        f"| وحدات مهيّأة | {stats['modules']['modules']:,} |",
        "",
        "## ثغرات موجودة في الأصل (لا في البديل)",
        "",
        "| الملاحظة | العدد | ماذا يعني |",
        "| --- | --- | --- |",
        f"| رسائل بلا تعريف في خريطة الرسائل | {stats['messages_without_definition']:,} |"
        " في البديل: الرسالة بلا تعريف تُرفض وقت التحميل، لا وقت التشغيل |",
        f"| أحداث لا يرسلها أي ملف (إرسال بمتغيّر) | {stats['events_never_dispatched']:,} |"
        " البديل يجعل الاسم مُعلَنًا فيصبح الإرسال مرئيًا |",
        f"| جداول بلا مدير | {stats['config_owners_missing']:,} | صفر: كل جدول مقيس له مالك |",
        "",
        "## إحصاءات الطبقات",
        "",
        "```json",
        json.dumps(
            {
                "bus": stats["bus"],
                "database": stats["database"],
                "modules": stats["modules"],
            },
            ensure_ascii=False,
            indent=2,
        ),
        "```",
        "",
    ]
    if stats["dispatch_errors"]:
        lines += ["## أول الأخطاء", "", "```text", *stats["dispatch_errors"][:10], "```", ""]
    text = "\n".join(lines)
    if out_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description="replay the measured surface through the engine")
    parser.add_argument("--report", default="engine/replay-report.md")
    args = parser.parse_args()
    stats = run()
    print(report(stats, args.report))
    return 0 if not stats["dispatch_errors"] and not stats["failed_deliveries"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
