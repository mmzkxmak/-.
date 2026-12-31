"""Module layer (the `ModuleControllerCenter` replacement).

Fact from the study: modules are reached only through `ModuleControllerCenter`
(15,387 references in 2,839 files) and obtain their config manager through
`self:getConfigMgr()`, which is resolved at run time — that is why
study/config_map.csv has to fall back to package boundaries.  Here a module
declares its manager explicitly, so the link is static and checkable.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .config import ConfigManager
from .database import Database
from .events import EventBus


class DuplicateModule(RuntimeError):
    """Two modules registered under the same name."""


class UnknownModule(KeyError):
    """The module is not registered."""


class LifecycleError(RuntimeError):
    """A module was used outside its lifecycle state."""


@dataclass
class Module:
    name: str
    manager: ConfigManager | None = None
    database: Database | None = None
    bus: EventBus | None = None
    state: str = "new"
    entered: int = 0
    left: int = 0

    def on_init(self) -> None:  # pragma: no cover - overridden by subclasses
        pass

    def on_enter(self) -> None:  # pragma: no cover
        pass

    def on_leave(self) -> None:  # pragma: no cover
        pass

    def require_manager(self) -> ConfigManager:
        if self.manager is None:
            raise LifecycleError(f"module {self.name!r} has no config manager")
        return self.manager

    def require_database(self) -> Database:
        if self.database is None:
            raise LifecycleError(f"module {self.name!r} has no database")
        return self.database

    def config(self, table: str):
        return self.require_manager().get(table)


@dataclass
class ModuleCenter:
    bus: EventBus
    database: Database | None = None
    _modules: dict = field(default_factory=dict)
    order: list = field(default_factory=list)

    def register(self, module: Module) -> Module:
        if module.name in self._modules:
            raise DuplicateModule(module.name)
        if module.bus is None:
            module.bus = self.bus
        if module.database is None:
            module.database = self.database
        self._modules[module.name] = module
        self.order.append(f"register:{module.name}")
        return module

    def get(self, name: str) -> Module:
        if name not in self._modules:
            raise UnknownModule(name)
        return self._modules[name]

    def start(self) -> list:
        started = []
        for name, module in self._modules.items():
            if module.state != "new":
                continue
            module.on_init()
            module.state = "ready"
            self.order.append(f"init:{name}")
            started.append(name)
        return started

    def enter(self, name: str, **payload) -> Module:
        module = self.get(name)
        if module.state != "ready":
            raise LifecycleError(f"module {name!r} is {module.state}, not ready")
        module.on_enter()
        module.state = "entered"
        module.entered += 1
        self.order.append(f"enter:{name}")
        if "MODULE.ENTERED" in self.bus.names:
            self.bus.publish("MODULE.ENTERED", module=name, **payload)
        return module

    def leave(self, name: str) -> Module:
        module = self.get(name)
        if module.state != "entered":
            raise LifecycleError(f"module {name!r} is {module.state}, not entered")
        module.on_leave()
        module.state = "ready"
        module.left += 1
        self.order.append(f"leave:{name}")
        if "MODULE.LEFT" in self.bus.names:
            self.bus.publish("MODULE.LEFT", module=name)
        return module

    def names(self) -> tuple:
        return tuple(self._modules)

    def stats(self) -> dict:
        return {
            "modules": len(self._modules),
            "entered": sum(module.entered for module in self._modules.values()),
            "lifecycle_steps": len(self.order),
        }
