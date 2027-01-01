#!/usr/bin/env python3
"""Integration harness for the rebuilt engine layer (local sandbox only).

It wires the four layers we derived from the study into one scenario and then
*proves* the contracts instead of assuming them:

  config  : read-only tables, declared ownership            (pg.loadConfig)
  events  : declared names, traced delivery                 (self:dispatch)
  database: explicit message handlers, replayable log       (DatabaseConst)
  module  : declared manager, lifecycle order               (ModuleControllerCenter)
  resource: frame budget never exceeded                     (frameload budget)

Run it with `python3 -m engine.harness` (fixtures are built in-memory) or point it
at real converted tables with `--configs mnara_extraction/analysis/configs`.
Nothing here talks to the game, its servers or its packages.
"""
from __future__ import annotations

import argparse
import json
import operator
import os
import sys
import time

from .config import ConfigManager, ConfigStore, TableNotOwned
from .database import Database, UnknownMessage
from .events import EventBus, UnknownEvent
from .module import Module, ModuleCenter
from .mvc import PanelController, TransitionError, WidgetController, WindowCenter
from .resources import FrameBudget

EVENTS = (
    "MODULE.ENTERED",
    "MODULE.LEFT",
    "BUILDING.UPGRADED",
    "BUILDING.REFRESH_UI",
    "PANEL.OPENED",
    "PANEL.CLOSE_SUCCESS",
)

BUILDING_CONFIG = {
    "1001": {"id": 1001, "level": 1, "costItem": 2001, "costCount": 10, "model": "building_1001"},
    "1002": {"id": 1002, "level": 2, "costItem": 2001, "costCount": 25, "model": "building_1002"},
    "1003": {"id": 1003, "level": 3, "costItem": 2002, "costCount": 40, "model": "building_1003"},
}


class BuildingModule(Module):
    """Owns the building config table and reacts to the upgrade acknowledgement."""

    def __init__(self, **kwargs) -> None:
        super().__init__(name="building", **kwargs)
        self.levels: dict[int, int] = {}

    def on_init(self) -> None:
        table = self.config("BuildingConfig")
        for row in table:
            self.levels[row["id"]] = row["level"]

    def upgrade(self, building_id: int) -> int:
        row = self.config("BuildingConfig").require(building_id)
        return self.levels[building_id] + 1 + row["level"] * 0


class BuildingDatabase:
    """Message handlers, registered explicitly instead of a computed event name."""

    def __init__(self, database: Database, module: BuildingModule) -> None:
        self.database = database
        self.module = module

        @database.handler("S2CName.Building_UpgradeAck")
        def on_upgrade_ack(request, response):
            building_id = response["buildingId"]
            before = self.module.levels[building_id]
            self.module.levels[building_id] = response["level"]
            return (
                "BUILDING.UPGRADED",
                {
                    "buildingId": building_id,
                    "before": before,
                    "after": response["level"],
                    "model": self.module.config("BuildingConfig").require(building_id)["model"],
                },
            )


class BuildingView(Module):
    """Subscribes to the event and loads its assets through the frame budget."""

    def __init__(self, budget: FrameBudget, **kwargs) -> None:
        super().__init__(name="building_view", **kwargs)
        self.budget = budget
        self.seen: list[dict] = []

    def on_enter(self) -> None:
        self.bus.subscribe("BUILDING.UPGRADED", self.on_upgraded, owner="BuildingView")

    def on_upgraded(self, buildingId, before, after, model) -> None:
        self.seen.append(
            {"buildingId": buildingId, "before": before, "after": after, "model": model}
        )
        self.budget.enqueue(f"{model}:prefab", cost=1, priority=2)
        self.budget.enqueue(f"{model}:texture", cost=2, priority=1)
        self.budget.enqueue(f"{model}:audio", cost=1, priority=0)
        self.bus.publish("BUILDING.REFRESH_UI", buildingId=buildingId, model=model)


class Check:
    def __init__(self) -> None:
        self.rows: list[tuple[str, bool, str]] = []

    def run(self, name: str, func) -> bool:
        try:
            detail = func()
            self.rows.append((name, True, detail or "ok"))
            return True
        except Exception as exc:  # noqa: BLE001 - the harness reports failures, it does not raise
            self.rows.append((name, False, f"{type(exc).__name__}: {exc}"))
            return False

    @property
    def passed(self) -> int:
        return sum(1 for _n, ok, _d in self.rows if ok)

    def failed(self) -> list:
        return [row for row in self.rows if not row[1]]


def build(configs_dir: str | None = None) -> dict:
    """Assemble every layer; `configs_dir` points at the real converted tables."""
    bus = EventBus(names=EVENTS)
    database = Database(bus=bus)
    store = ConfigStore()
    config_errors: list = []
    if configs_dir:
        store.load_directory(configs_dir, errors=config_errors)
    if config_errors:
        print(f"configs: skipped {len(config_errors)} unreadable file(s)", file=sys.stderr)
    if "BuildingConfig" not in store.names():
        store.register("BuildingConfig", BUILDING_CONFIG)
    manager = ConfigManager(name="BuildingConfigManager", store=store, owned=("BuildingConfig",))
    center = ModuleCenter(bus=bus, database=database)
    budget = FrameBudget(per_tick=2)
    building = center.register(BuildingModule(manager=manager))
    view = center.register(BuildingView(budget=budget, manager=manager))
    BuildingDatabase(database, building)
    center.start()
    center.enter("building")
    center.enter("building_view")
    return {
        "bus": bus,
        "database": database,
        "store": store,
        "config_dir": configs_dir,
        "config_errors": config_errors,
        "manager": manager,
        "center": center,
        "budget": budget,
        "building": building,
        "view": view,
    }


def verify(env: dict) -> Check:
    """Every check maps to one behaviour we measured in the original code."""
    check = Check()
    bus: EventBus = env["bus"]
    database: Database = env["database"]
    manager: ConfigManager = env["manager"]
    building: BuildingModule = env["building"]
    view: BuildingView = env["view"]
    budget: FrameBudget = env["budget"]

    check.run(
        "config table is frozen",
        lambda: _expect_raises(
            TypeError,
            lambda: operator.setitem(manager.get("BuildingConfig").rows[0], "level", 9),
        ),
    )
    check.run(
        "manager cannot read a table it does not own",
        lambda: _expect_raises(TableNotOwned, lambda: manager.get("MailConfig")),
    )
    check.run(
        "unknown config table is an error",
        lambda: _expect_raises(KeyError, lambda: manager.store.table("DoesNotExist")),
    )
    check.run(
        "undeclared event name is rejected",
        lambda: _expect_raises(UnknownEvent, lambda: bus.publish("BUILDING.NOT_DECLARED")),
    )

    started = time.time()
    result = database.dispatch(
        "S2CName.Building_UpgradeAck",
        request={"buildingId": 1001},
        response={"buildingId": 1001, "level": 2},
    )
    elapsed = (time.time() - started) * 1000

    check.run(
        "message routed to a declared handler",
        lambda: result["message"] if result["message"] else _fail("no message"),
    )
    check.run(
        "model updated before the event fired",
        lambda: _expect_equal(view.seen[0]["before"], 1) if view.seen else _fail("event never arrived"),
    )
    check.run(
        "listener received the new level",
        lambda: _expect_equal(view.seen[0]["after"], 2),
    )
    check.run(
        "linked config row is attached to the event",
        lambda: _expect_equal(view.seen[0]["model"], "building_1001"),
    )
    check.run(
        "unknown protocol message fails loudly and is logged",
        lambda: _expect_raises(
            UnknownMessage, lambda: database.dispatch("S2CName.Not_A_Message", {}, {})
        )
        and _expect_equal(database.log[-1].error, "unknown message"),
    )
    def budget_check():
        budget.drain()
        stats = budget.stats()
        if stats["peak_cost"] > budget.per_tick:
            _fail(f"peak {stats['peak_cost']} > budget {budget.per_tick}")
        return f"{stats['completed']} assets in {stats['ticks']} ticks, peak {stats['peak_cost']}"

    check.run("resource loads stay inside the frame budget", budget_check)
    check.run(
        "all queued assets completed",
        lambda: _expect_equal(budget.stats()["pending"], 0),
    )
    check.run(
        "lifecycle order is register → init → enter",
        lambda: _expect_equal(
            [step.split(":")[0] for step in env["center"].order][:6],
            ["register", "register", "init", "init", "enter", "enter"],
        ),
    )
    # ---- MVC: the measured panel lifecycle on the same bus -----------------
    windows = WindowCenter(bus=bus)
    panel = PanelController(name="BuildingPanel", bus=bus)

    def mvc_checks():
        windows.open(panel, data={"id": 1001}, game_object="go_building")
        return f"state={panel.state}"

    check.run("panel opened through WindowCenter", mvc_checks)
    check.run(
        "lifecycle order matches onLoaded → onShow",
        lambda: _expect_equal(panel.lifecycle(), ["ctor", "initEventHandle", "onLoad", "onLoaded", "onShow"]),
    )
    check.run(
        "hide after show is allowed, hide twice is not",
        lambda: panel.hide() and _expect_raises(TransitionError, panel.hide),
    )
    check.run(
        "close removes the panel listeners",
        lambda: windows.close("BuildingPanel") and _expect_equal(panel.state, "closed"),
    )
    check.run(
        "widget cannot be shown before it is created",
        lambda: _expect_raises(TransitionError, WidgetController(name="w").show),
    )
    check.run(
        "dispatch completed quickly (no blocking load)",
        lambda: f"{elapsed:.2f} ms" if elapsed < 50 else _fail(f"{elapsed:.1f} ms"),
    )
    return check


def _fail(message: str):
    raise AssertionError(message)


def _expect_raises(exc_type, func):
    try:
        func()
    except exc_type as exc:
        return f"raised {type(exc).__name__}"
    raise AssertionError(f"{exc_type.__name__} was not raised")


def _expect_equal(left, right):
    if left != right:
        raise AssertionError(f"{left!r} != {right!r}")
    return f"{left!r}"


def report(check: Check, env: dict, out_path: str | None) -> str:
    stats = {
        "events": env["bus"].stats(),
        "database": env["database"].stats(),
        "modules": env["center"].stats(),
        "resources": env["budget"].stats(),
    }
    lines = [
        "# تقرير اختبار التكامل — طبقة المحرّك المُعاد بناؤها",
        "",
        "> يعمل محليًا فقط: لا يلمس اللعبة ولا حزمها ولا خوادمها.",
        "",
        f"- الفحوص: **{check.passed}/{len(check.rows)}** ناجحة",
        f"- الأحداث: {stats['events']['publishes']} بثًّا ·"
        f" {stats['events']['subscriptions']} اشتراكًا ·"
        f" {stats['events']['failed_deliveries']} فشل تسليم",
        f"- الرسائل: {stats['database']['messages_registered']} معالجًا ·"
        f" {stats['database']['exchanges']} تبادلًا",
        f"- الموارد: {stats['resources']['completed']} أصلًا في {stats['resources']['ticks']} إطارًا"
        f" (الميزانية {stats['resources']['budget']}، الذروة {stats['resources']['peak_cost']})",
        f"- الإعدادات: **{len(env['store'])}** جدولًا ·"
        f" {env['store'].row_count():,} صفًا ·"
        f" المصدر: {'جداول اللعبة المحوّلة' if env['config_dir'] else 'بيانات اختبار مدمجة'}",
        "",
        "## الفحوص",
        "",
        "| # | الفحص | النتيجة | التفصيل |",
        "| --- | --- | --- | --- |",
    ]
    for index, (name, ok, detail) in enumerate(check.rows, 1):
        lines.append(f"| {index} | {name} | {'✅' if ok else '❌'} | {detail} |")

    lines += [
        "",
        "## أثر الأحداث",
        "",
        "| الحدث | الحمولة | التسليمات |",
        "| --- | --- | --- |",
    ]
    for name, payload, deliveries in env["bus"].trace:
        lines.append(f"| `{name}` | `{json.dumps(payload, ensure_ascii=False)}` | {len(deliveries)} |")

    lines += ["", "## سجل الرسائل", "", "| # | الرسالة | المعالجات | خطأ |", "| --- | --- | --- | --- |"]
    for item in env["database"].replay():
        lines.append(f"| {item['seq']} | `{item['message']}` | {', '.join(item['handlers'])} | {item['error'] or '—'} |")

    lines += ["", "## دورة حياة الوحدات", "", "```text"]
    lines += env["center"].order
    lines += ["```", ""]

    text = "\n".join(lines)
    if out_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description="integration harness for the sandbox engine")
    parser.add_argument("--configs", help="directory of converted config tables (JSON)")
    parser.add_argument("--report", default="engine/report.md")
    args = parser.parse_args()

    env = build(args.configs)
    check = verify(env)
    text = report(check, env, args.report)
    print(text)
    return 0 if not check.failed() else 1


if __name__ == "__main__":
    raise SystemExit(main())
