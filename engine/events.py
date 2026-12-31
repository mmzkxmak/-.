"""Event bus for the rebuilt engine layer.

Design decision taken from the study (docs/erd.md): the original Lua dispatches
computed event names (`self:dispatch(event, …)`), which makes the 602 `DATABASE_*`
events invisible to static analysis. Here every event name must be declared up
front, publishing an unknown name is an error, and every publish is traced.
"""
from __future__ import annotations

import collections
from dataclasses import dataclass, field


class UnknownEvent(KeyError):
    """Raised when an undeclared event name is published or subscribed."""


@dataclass
class Delivery:
    token: int
    owner: str
    ok: bool
    error: str = ""


@dataclass
class EventBus:
    names: object = frozenset()
    _subs: dict = field(default_factory=lambda: collections.defaultdict(list))
    _next_token: int = 1
    trace: list = field(default_factory=list)

    def __post_init__(self) -> None:
        self.names = frozenset(self.names)

    def _check(self, name: str) -> str:
        if name not in self.names:
            raise UnknownEvent(f"event {name!r} is not declared")
        return name

    def subscribe(self, name: str, handler, owner: str = "") -> int:
        self._check(name)
        token = self._next_token
        self._next_token += 1
        self._subs[name].append((token, handler, owner or getattr(handler, "__name__", "?")))
        return token

    def unsubscribe(self, token: int) -> bool:
        for handlers in self._subs.values():
            for item in list(handlers):
                if item[0] == token:
                    handlers.remove(item)
                    return True
        return False

    def publish(self, name: str, **payload) -> list:
        """Deliver to every listener; one failing listener never blocks the rest."""
        self._check(name)
        deliveries = []
        for token, handler, owner in list(self._subs.get(name, ())):
            try:
                handler(**payload)
                deliveries.append(Delivery(token, owner, True))
            except Exception as exc:  # noqa: BLE001 - mirrors the game's xpcall guard
                deliveries.append(Delivery(token, owner, False, repr(exc)))
        self.trace.append((name, payload, deliveries))
        return deliveries

    def listener_count(self, name: str) -> int:
        return len(self._subs.get(self._check(name), ()))

    def failures(self) -> list:
        return [item for _name, _payload, deliveries in self.trace for item in deliveries if not item.ok]

    def stats(self) -> dict:
        return {
            "events_declared": len(self.names),
            "events_published": len({name for name, _payload, _d in self.trace}),
            "publishes": len(self.trace),
            "subscriptions": sum(len(items) for items in self._subs.values()),
            "failed_deliveries": len(self.failures()),
        }
