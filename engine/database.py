"""Message layer (the `DatabaseConst` + `Database:handleNetMsg` replacement).

Measured facts (study/net_messages.csv, docs/erd.md): 1,762 messages, 1,570 of
them defined in one map, 74 `Database` subclasses, and a central `handleNetMsg`
that dispatches a *computed* event name.  Here the message → handler binding is
explicit (a decorator), an unknown message is an error, and each exchange is kept
in an ordered log that can be replayed by the integration harness.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field


class UnknownMessage(KeyError):
    """No handler is registered for this message name."""


class DuplicateHandler(RuntimeError):
    """Two handlers tried to claim the same message."""


@dataclass
class Exchange:
    seq: int
    message: str
    request: dict
    response: dict
    handlers: tuple
    error: str = ""


class Database:
    def __init__(self, bus=None) -> None:
        self._handlers: dict[str, list] = {}
        self._seq = itertools.count(1)
        self.log: list[Exchange] = []
        self.bus = bus

    def handler(self, message: str, exclusive: bool = True):
        """Decorator: bind a function to a protocol message name."""

        def decorator(func):
            current = self._handlers.setdefault(message, [])
            if exclusive and current:
                raise DuplicateHandler(f"{message} already handled by {current[0].__qualname__}")
            current.append(func)
            return func

        return decorator

    def handles(self, message: str) -> bool:
        return bool(self._handlers.get(message))

    def messages(self) -> tuple:
        return tuple(sorted(self._handlers))

    def dispatch(self, message: str, request: dict | None = None, response: dict | None = None) -> dict:
        """Send a message through the registered handler(s) and record the exchange."""
        request = request or {}
        response = response or {}
        handlers = self._handlers.get(message)
        seq = next(self._seq)
        if not handlers:
            self.log.append(Exchange(seq, message, request, response, (), "unknown message"))
            raise UnknownMessage(f"no handler for {message!r}")
        result = {"message": message, "request": request, "response": response, "effects": []}
        for func in handlers:
            out = func(request=request, response=response)
            if out:
                result["effects"].append(out)
        self.log.append(
            Exchange(seq, message, request, response, tuple(f.__qualname__ for f in handlers))
        )
        if self.bus is not None and result["effects"]:
            for effect in result["effects"]:
                if isinstance(effect, tuple) and len(effect) == 2:
                    name, payload = effect
                    self.bus.publish(name, **payload)
        return result

    def replay(self) -> list:
        return [
            {
                "seq": item.seq,
                "message": item.message,
                "handlers": item.handlers,
                "error": item.error,
            }
            for item in self.log
        ]

    def stats(self) -> dict:
        return {
            "messages_registered": len(self._handlers),
            "exchanges": len(self.log),
            "errors": sum(1 for item in self.log if item.error),
        }
