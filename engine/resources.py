"""Frame-budgeted resource loader (the `core.framework.frameload` replacement).

Fact from study/lifecycle.md: the original splits heavy work across frames with a
time budget (`FrameSlice`, `FrameSliceBudget`, `FrameSliceRuntime`) instead of
blocking.  This module keeps the idea but makes it deterministic: cost is an
abstract unit, a tick never exceeds the budget, and the harness can assert it.
"""
from __future__ import annotations

import collections
from dataclasses import dataclass, field


@dataclass
class LoadRequest:
    asset: str
    cost: int
    priority: int = 0
    done: bool = False


@dataclass
class FrameBudget:
    per_tick: int = 4
    _queue: object = field(default_factory=lambda: collections.deque())
    _deferred: list = field(default_factory=list)
    completed: list = field(default_factory=list)
    ticks: int = 0
    peak_cost: int = 0

    def __post_init__(self) -> None:
        if self.per_tick <= 0:
            raise ValueError("per_tick must be positive")

    def enqueue(self, asset: str, cost: int = 1, priority: int = 0) -> LoadRequest:
        if cost <= 0 or cost > self.per_tick:
            raise ValueError(f"cost {cost} cannot fit the per-tick budget {self.per_tick}")
        request = LoadRequest(asset, cost, priority)
        # higher priority first, FIFO inside the same priority
        self._deferred.append(request)
        self._deferred.sort(key=lambda item: -item.priority)
        self._queue = collections.deque(self._deferred)
        return request

    def pending(self) -> int:
        return len(self._deferred)

    def tick(self) -> list:
        """Run one frame: complete as many requests as the budget allows."""
        self.ticks += 1
        spent = 0
        done = []
        while self._deferred and spent + self._deferred[0].cost <= self.per_tick:
            request = self._deferred.pop(0)
            request.done = True
            spent += request.cost
            done.append(request.asset)
            self.completed.append(request.asset)
        self.peak_cost = max(self.peak_cost, spent)
        return done

    def drain(self, max_ticks: int = 1000) -> int:
        used = 0
        while self._deferred and used < max_ticks:
            self.tick()
            used += 1
        return used

    def stats(self) -> dict:
        return {
            "completed": len(self.completed),
            "pending": self.pending(),
            "ticks": self.ticks,
            "peak_cost": self.peak_cost,
            "budget": self.per_tick,
        }
