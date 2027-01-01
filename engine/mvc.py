"""MVC layer (the `BasePanelController` / `BaseWidgetController` replacement).

The measured lifecycle (docs/code-study.md §١١/٤, from study/lifecycle.md) is:

    ctor            -> initEventHandle
    onLoaded        -> (view created) ; close -> removeAllListeners -> dispatch(PANEL_CLOSE)
    BaseAssetController:load -> _cancelCurrentLoad -> _handlePackageNotReady -> _doLoad
    _doLoad         -> _resetLoadState -> onLoadCompleted -> onLoadFailed

The original has no state machine: a panel can be `onHide`d before it is loaded and
nothing complains.  Here the states are explicit and an illegal transition raises,
so the harness can prove the order instead of hoping for it.
"""
from __future__ import annotations

import collections
from dataclasses import dataclass, field

from .events import EventBus

LOADING = "loading"
LOADED = "loaded"
SHOWN = "shown"
HIDDEN = "hidden"
CLOSED = "closed"

PANEL_EVENTS = ("PANEL.CLOSE_SUCCESS", "PANEL.OPENED", "PANEL.CLOSED")


class TransitionError(RuntimeError):
    """The panel was asked to do something its state does not allow."""


@dataclass
class Controller:
    """Shared behaviour: guarded listeners and a trace of every call."""

    name: str = "controller"
    bus: EventBus | None = None
    trace: list = field(default_factory=list)
    _tokens: list = field(default_factory=list)

    def __post_init__(self) -> None:
        self._step("ctor")
        self.on_construct()

    def on_construct(self) -> None:
        """Hook for work that happens in the constructor (served like a ctor)."""

    def listen(self, event: str, handler) -> int:
        if self.bus is None:
            raise TransitionError("controller has no event bus")
        token = self.bus.subscribe(event, handler, owner=self.name)
        self._tokens.append(token)
        return token

    def remove_all_listeners(self) -> int:
        if self.bus is None:
            return 0
        removed = sum(1 for token in self._tokens if self.bus.unsubscribe(token))
        self._tokens.clear()
        return removed

    def dispatch(self, event: str, **payload):
        if self.bus is None:
            raise TransitionError("controller has no event bus")
        self.trace.append(("dispatch", event))
        return self.bus.publish(event, **payload)

    def _step(self, name: str) -> None:
        self.trace.append(("call", name))

    def lifecycle(self) -> list:
        return [name for kind, name in self.trace if kind == "call"]


class PanelController(Controller):
    """A screen: loading -> loaded -> shown -> hidden -> closed."""

    state: str = LOADING
    data: dict = field(default_factory=dict)

    def on_construct(self) -> None:
        self.init_event_handle()

    def init_event_handle(self) -> None:
        self._step("initEventHandle")

    # --- contract hooks (subclasses override) -------------------------------
    def on_load(self, data: dict) -> None:
        self._step("onLoad")

    def on_loaded(self, game_object: str = "", data: dict | None = None) -> None:
        self._step("onLoaded")

    def on_show(self) -> None:
        self._step("onShow")

    def on_hide(self) -> None:
        self._step("onHide")

    def on_close(self) -> None:
        self._step("onClose")

    # --- lifecycle ---------------------------------------------------------
    def load(self, data: dict | None = None) -> "PanelController":
        if self.state != LOADING:
            raise TransitionError(f"{self.name}: load() while {self.state}")
        self.data = data or {}
        self.on_load(self.data)
        return self

    def loaded(self, game_object: str = "") -> "PanelController":
        if self.state != LOADING:
            raise TransitionError(f"{self.name}: loaded() while {self.state}")
        self.on_loaded(game_object, self.data)
        self.state = LOADED
        self.dispatch("PANEL.OPENED", panel=self.name) if self.bus and "PANEL.OPENED" in self.bus.names else None
        return self

    def show(self) -> "PanelController":
        if self.state not in (LOADED, HIDDEN):
            raise TransitionError(f"{self.name}: show() while {self.state}")
        self.on_show()
        self.state = SHOWN
        return self

    def hide(self) -> "PanelController":
        if self.state != SHOWN:
            raise TransitionError(f"{self.name}: hide() while {self.state}")
        self.on_hide()
        self.state = HIDDEN
        return self

    def close(self, back_param: dict | None = None) -> "PanelController":
        if self.state == CLOSED:
            raise TransitionError(f"{self.name}: close() twice")
        if self.state == SHOWN:
            self.hide()
        self.on_close()
        removed = self.remove_all_listeners()
        self.state = CLOSED
        if self.bus is not None and "PANEL.CLOSE_SUCCESS" in self.bus.names:
            self.dispatch("PANEL.CLOSE_SUCCESS", panel=self.name, backParam=back_param or {}, removed=removed)
        return self

class WidgetController(Controller):
    """A piece of a screen: created -> shown -> hidden -> destroyed."""

    alive: bool = False

    def on_create(self) -> None:
        self._step("onCreate")

    def on_show(self) -> None:
        self._step("onShow")

    def on_hide(self) -> None:
        self._step("onHide")

    def on_destroy(self) -> None:
        self._step("onDestroy")

    def create(self) -> "WidgetController":
        if self.alive:
            raise TransitionError(f"{self.name}: create() twice")
        self.on_create()
        self.alive = True
        return self

    def show(self) -> "WidgetController":
        if not self.alive:
            raise TransitionError(f"{self.name}: show() before create()")
        self.on_show()
        return self

    def destroy(self) -> "WidgetController":
        if not self.alive:
            raise TransitionError(f"{self.name}: destroy() before create()")
        self.on_destroy()
        self.remove_all_listeners()
        self.alive = False
        return self


@dataclass
class WindowCenter:
    """Opens/closes panels and keeps the measured stack discipline."""

    bus: EventBus
    stack: list = field(default_factory=list)
    opened: dict = field(default_factory=dict)

    def open(self, panel: PanelController, data: dict | None = None, game_object: str = "") -> PanelController:
        if panel.name in self.opened:
            raise TransitionError(f"{panel.name}: already open")
        panel.bus = self.bus
        panel.load(data).loaded(game_object).show()
        self.opened[panel.name] = panel
        self.stack.append(panel.name)
        return panel

    def close(self, name: str, back_param: dict | None = None) -> PanelController:
        if name not in self.opened:
            raise TransitionError(f"{name}: not open")
        panel = self.opened.pop(name)
        panel.close(back_param)
        if name in self.stack:
            self.stack.remove(name)
        return panel

    def close_all(self) -> int:
        closed = 0
        for name in list(reversed(self.stack)):
            if name in self.opened:
                self.close(name)
                closed += 1
        return closed

    def stats(self) -> dict:
        return {"open": len(self.opened), "stack": tuple(self.stack)}

    def order(self) -> str:
        return " → ".join(panel.lifecycle() for panel in self.opened.values()) if self.opened else ""
