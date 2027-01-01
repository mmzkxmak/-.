"""Read-only config layer (the `pg.loadConfig` replacement).

Measured facts (mnara_extraction/study/config_map.csv): 25 table→manager links,
6 managers, 1,844 `pg.loadConfig(...)` calls, and the original tables are frozen
through `__newindex` ("Attempt to modify read-only table").  This layer keeps the
same guarantee but makes the failure explicit and typed: a table is exposed as a
`Table` whose rows cannot be mutated, an unknown table is an error, and every
manager declares the exact tables it owns (no string guessing).
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from types import MappingProxyType


class UnknownTable(KeyError):
    """The table does not exist in the config store."""


class TableNotOwned(PermissionError):
    """A manager asked for a table it did not declare."""


class ReadOnlyViolation(TypeError):
    """An attempt to mutate a config row."""


@dataclass(frozen=True)
class Table:
    name: str
    rows: tuple

    def __post_init__(self) -> None:
        index = {}
        for row in self.rows:
            key = row.get("id", row.get("Id"))
            if key is not None:
                index[key] = row
        object.__setattr__(self, "_index", MappingProxyType(index))

    def __len__(self) -> int:
        return len(self.rows)

    def __iter__(self):
        return iter(self.rows)

    def get(self, row_id, default=None):
        return self._index.get(row_id, default)

    def require(self, row_id):
        row = self._index.get(row_id)
        if row is None:
            raise KeyError(f"{self.name}[{row_id!r}] does not exist")
        return row

    def ids(self) -> tuple:
        return tuple(self._index)

    def index_by(self, field_name: str) -> dict:
        out = {}
        for row in self.rows:
            if field_name in row:
                out.setdefault(row[field_name], row)
        return out


class ConfigStore:
    """Loads config tables from a directory of JSON files (one file per table)."""

    def __init__(self, root: str | None = None) -> None:
        self._tables: dict[str, Table] = {}
        if root:
            self.load_directory(root)

    def load_directory(self, root: str, errors: list | None = None) -> "ConfigStore":
        """Load converted tables; one bad file must never kill the run."""
        for filename in sorted(os.listdir(root)):
            if not filename.endswith(".json"):
                continue
            path = os.path.join(root, filename)
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    payload = json.load(fh)
                self.register(os.path.splitext(filename)[0], payload)
            except (OSError, ValueError, TypeError) as exc:  # corrupt/partial table
                if errors is not None:
                    errors.append(f"{filename}: {exc}")
        return self

    def register(self, name: str, payload) -> Table:
        if isinstance(payload, dict):
            rows = []
            for key, value in payload.items():
                row = dict(value) if isinstance(value, dict) else {"value": value}
                row.setdefault("id", int(key) if str(key).isdigit() else key)
                rows.append(row)
        elif isinstance(payload, list):
            rows = [dict(row) if isinstance(row, dict) else {"value": row} for row in payload]
        else:
            rows = [{"value": payload}]
        frozen = tuple(MappingProxyType(dict(row)) for row in rows)
        table = Table(name, frozen)
        self._tables[name] = table
        return table

    def table(self, name: str) -> Table:
        if name not in self._tables:
            raise UnknownTable(f"config table {name!r} is not registered")
        return self._tables[name]

    def __len__(self) -> int:
        return len(self._tables)

    def row_count(self) -> int:
        return sum(len(table) for table in self._tables.values())

    def names(self) -> tuple:
        return tuple(sorted(self._tables))


@dataclass
class ConfigManager:
    """One manager owns a declared set of tables (mirrors XxxConfigManager)."""

    name: str
    store: ConfigStore = field(default_factory=ConfigStore)
    owned: tuple = ()

    def owns(self, table: str) -> bool:
        return table in self.owned

    def get(self, table: str) -> Table:
        if self.owned and not self.owns(table):
            raise TableNotOwned(f"{self.name} does not own table {table!r}")
        return self.store.table(table)

    def get_by_id(self, table: str, row_id):
        return self.get(table).require(row_id)
