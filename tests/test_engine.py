"""Unit tests for the sandbox engine layer (stdlib unittest, no dependencies)."""
from __future__ import annotations

import operator
import unittest

from engine.config import ConfigManager, ConfigStore, TableNotOwned, UnknownTable
from engine.database import Database, DuplicateHandler, UnknownMessage
from engine.events import EventBus, UnknownEvent
from engine.module import DuplicateModule, LifecycleError, Module, ModuleCenter
from engine.resources import FrameBudget

EVENTS = ("A", "B", "C")
TABLE = {"1": {"id": 1, "v": 10}, "2": {"id": 2, "v": 20}}


class EventBusTests(unittest.TestCase):
    def test_undeclared_event_is_rejected(self):
        bus = EventBus(names=EVENTS)
        with self.assertRaises(UnknownEvent):
            bus.publish("D")
        with self.assertRaises(UnknownEvent):
            bus.subscribe("D", lambda: None)

    def test_delivery_is_ordered_and_traced(self):
        bus = EventBus(names=EVENTS)
        seen = []
        bus.subscribe("A", lambda value: seen.append(("first", value)))
        bus.subscribe("A", lambda value: seen.append(("second", value)))
        deliveries = bus.publish("A", value=7)
        self.assertEqual(seen, [("first", 7), ("second", 7)])
        self.assertTrue(all(item.ok for item in deliveries))
        self.assertEqual(bus.stats()["publishes"], 1)

    def test_a_failing_listener_does_not_block_the_rest(self):
        bus = EventBus(names=EVENTS)
        seen = []

        def boom(value):
            raise RuntimeError("listener exploded")

        bus.subscribe("A", boom)
        bus.subscribe("A", lambda value: seen.append(value))
        deliveries = bus.publish("A", value=1)
        self.assertEqual(seen, [1])
        self.assertFalse(deliveries[0].ok)
        self.assertEqual(len(bus.failures()), 1)

    def test_unsubscribe(self):
        bus = EventBus(names=EVENTS)
        token = bus.subscribe("A", lambda: None)
        self.assertEqual(bus.listener_count("A"), 1)
        self.assertTrue(bus.unsubscribe(token))
        self.assertEqual(bus.listener_count("A"), 0)


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.store = ConfigStore()
        self.store.register("BuildingConfig", TABLE)
        self.manager = ConfigManager(
            name="BuildingConfigManager", store=self.store, owned=("BuildingConfig",)
        )

    def test_tables_are_frozen(self):
        table = self.manager.get("BuildingConfig")
        row = table.require(1)
        self.assertEqual(row["v"], 10)
        with self.assertRaises(TypeError):
            operator.setitem(row, "v", 99)

    def test_unknown_table(self):
        with self.assertRaises(UnknownTable):
            self.store.table("Nope")

    def test_manager_ownership(self):
        with self.assertRaises(TableNotOwned):
            self.manager.get("OtherConfig")

    def test_index_by(self):
        table = self.manager.get("BuildingConfig")
        self.assertEqual(table.index_by("v")[20]["id"], 2)
        self.assertEqual(set(table.ids()), {1, 2})

    def test_load_directory(self):
        import json
        import os
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "MailConfig.json"), "w", encoding="utf-8") as fh:
                json.dump([{"id": 5, "title": "hello"}], fh)
            store = ConfigStore(tmp)
            self.assertEqual(store.table("MailConfig").require(5)["title"], "hello")


class DatabaseTests(unittest.TestCase):
    def test_unknown_message_is_an_error_and_is_logged(self):
        db = Database()
        with self.assertRaises(UnknownMessage):
            db.dispatch("S2CName.Nope")
        self.assertEqual(db.log[-1].error, "unknown message")

    def test_duplicate_handler_rejected(self):
        db = Database()

        @db.handler("S2CName.X")
        def first(request, response):
            return None

        with self.assertRaises(DuplicateHandler):

            @db.handler("S2CName.X")
            def second(request, response):
                return None

    def test_effects_are_published_on_the_bus(self):
        bus = EventBus(names=("BUILDING.UPGRADED",))
        db = Database(bus=bus)
        received = []

        @db.handler("S2CName.Building_UpgradeAck")
        def on_ack(request, response):
            return ("BUILDING.UPGRADED", {"level": response["level"]})

        bus.subscribe("BUILDING.UPGRADED", lambda level: received.append(level))
        db.dispatch("S2CName.Building_UpgradeAck", {}, {"level": 3})
        self.assertEqual(received, [3])
        self.assertEqual(db.stats()["exchanges"], 1)


class ResourceTests(unittest.TestCase):
    def test_budget_is_never_exceeded(self):
        budget = FrameBudget(per_tick=3)
        for cost in (1, 2, 1, 2, 1):
            budget.enqueue(f"asset{cost}", cost)
        budget.drain()
        self.assertLessEqual(budget.stats()["peak_cost"], 3)
        self.assertEqual(budget.stats()["pending"], 0)
        self.assertEqual(budget.stats()["completed"], 5)

    def test_priority_order(self):
        budget = FrameBudget(per_tick=1)
        budget.enqueue("low", 1, priority=0)
        budget.enqueue("high", 1, priority=9)
        budget.tick()
        self.assertEqual(budget.completed, ["high"])

    def test_oversized_request_rejected(self):
        budget = FrameBudget(per_tick=1)
        with self.assertRaises(ValueError):
            budget.enqueue("huge", 5)


class ModuleTests(unittest.TestCase):
    def test_lifecycle_order(self):
        bus = EventBus(names=("MODULE.ENTERED", "MODULE.LEFT"))
        center = ModuleCenter(bus=bus)
        module = center.register(Module(name="m"))
        self.assertEqual(module.state, "new")
        center.start()
        self.assertEqual(module.state, "ready")
        center.enter("m")
        self.assertEqual(module.state, "entered")
        center.leave("m")
        self.assertEqual(module.state, "ready")
        self.assertEqual(
            center.order, ["register:m", "init:m", "enter:m", "leave:m"]
        )

    def test_enter_before_start_is_an_error(self):
        center = ModuleCenter(bus=EventBus(names=()))
        center.register(Module(name="m"))
        with self.assertRaises(LifecycleError):
            center.enter("m")

    def test_duplicate_module(self):
        center = ModuleCenter(bus=EventBus(names=()))
        center.register(Module(name="m"))
        with self.assertRaises(DuplicateModule):
            center.register(Module(name="m"))

    def test_module_without_manager_is_explicit(self):
        module = Module(name="m")
        with self.assertRaises(LifecycleError):
            module.config("AnyTable")


class HarnessTests(unittest.TestCase):
    def test_every_harness_check_passes(self):
        from engine.harness import build, verify

        check = verify(build())
        failures = check.failed()
        self.assertEqual(failures, [], f"failing checks: {failures}")
        self.assertEqual(check.passed, len(check.rows))


if __name__ == "__main__":
    unittest.main(verbosity=2)
