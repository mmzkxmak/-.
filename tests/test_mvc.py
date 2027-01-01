"""Tests for the MVC layer: explicit states instead of silent ordering bugs."""
from __future__ import annotations

import unittest

from engine.events import EventBus
from engine.mvc import (
    CLOSED,
    PanelController,
    TransitionError,
    WidgetController,
    WindowCenter,
)

EVENTS = ("PANEL.OPENED", "PANEL.CLOSE_SUCCESS")


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.bus = EventBus(names=EVENTS)
        self.windows = WindowCenter(bus=self.bus)

    def test_full_lifecycle_order(self):
        panel = PanelController(name="p", bus=self.bus)
        self.windows.open(panel, data={"id": 1}, game_object="go")
        self.assertEqual(panel.lifecycle(), ["ctor", "initEventHandle", "onLoad", "onLoaded", "onShow"])
        panel.hide()
        self.windows.close("p")
        self.assertEqual(panel.state, CLOSED)
        self.assertEqual(panel.lifecycle()[-3:], ["onShow", "onHide", "onClose"])

    def test_cannot_show_before_load(self):
        panel = PanelController(name="p", bus=self.bus)
        with self.assertRaises(TransitionError):
            panel.show()

    def test_cannot_close_twice(self):
        panel = PanelController(name="p", bus=self.bus)
        self.windows.open(panel)
        panel.close()
        with self.assertRaises(TransitionError):
            panel.close()

    def test_open_twice_is_rejected(self):
        panel = PanelController(name="p", bus=self.bus)
        self.windows.open(panel)
        with self.assertRaises(TransitionError):
            self.windows.open(panel)

    def test_close_removes_listeners(self):
        panel = PanelController(name="p", bus=self.bus)
        panel.listen("PANEL.OPENED", lambda **_: None)
        self.assertEqual(self.bus.listener_count("PANEL.OPENED"), 1)
        self.windows.open(panel)
        self.windows.close("p")
        self.assertEqual(self.bus.listener_count("PANEL.OPENED"), 0)

    def test_close_dispatches_success(self):
        seen = []
        panel = PanelController(name="p", bus=self.bus)
        self.bus.subscribe("PANEL.CLOSE_SUCCESS", lambda **kw: seen.append(kw["panel"]))
        self.windows.open(panel)
        self.windows.close("p", back_param={"reason": "back"})
        self.assertEqual(seen, ["p"])

    def test_stack_discipline(self):
        a = PanelController(name="a", bus=self.bus)
        b = PanelController(name="b", bus=self.bus)
        self.windows.open(a)
        self.windows.open(b)
        self.assertEqual(self.windows.stats()["stack"], ("a", "b"))
        self.windows.close("a")
        self.assertEqual(self.windows.stats()["stack"], ("b",))
        self.assertEqual(self.windows.close_all(), 1)


class WidgetTests(unittest.TestCase):
    def test_widget_lifecycle(self):
        widget = WidgetController(name="w")
        with self.assertRaises(TransitionError):
            widget.show()
        widget.create().show()
        widget.destroy()
        self.assertFalse(widget.alive)
        self.assertEqual(widget.lifecycle(), ["ctor", "onCreate", "onShow", "onDestroy"])

    def test_destroy_twice(self):
        widget = WidgetController(name="w").create()
        widget.destroy()
        with self.assertRaises(TransitionError):
            widget.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
