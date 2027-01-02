"""In-memory stand-in for Supabase, so a benchmark run never touches real chats."""
import itertools
from datetime import datetime, timezone
from types import SimpleNamespace


class Table:
    def __init__(self, rows, ids):
        self.rows, self.ids, self.filters, self.new, self.reverse, self.count = rows, ids, [], None, False, None
        self.changes = None

    def select(self, *_):
        return self

    def eq(self, key, value):
        self.filters.append((key, value))
        return self

    def is_(self, key, _):
        self.filters.append((key, None))
        return self

    def order(self, _, desc=False):
        self.reverse = desc
        return self

    def limit(self, count):
        self.count = count
        return self

    def insert(self, rows):
        self.new = rows if isinstance(rows, list) else [rows]
        return self

    def update(self, changes):
        self.changes = changes
        return self

    def execute(self):
        if self.changes is not None:
            for row in self.rows:
                if all(row.get(k) == v for k, v in self.filters):
                    row.update(self.changes)
            return SimpleNamespace(data=[])
        if self.new is not None:
            stamp = datetime.now(timezone.utc).isoformat()
            added = [{**row, "id": next(self.ids), "created_at": stamp} for row in self.new]
            self.rows.extend(added)
            return SimpleNamespace(data=added)
        hits = [r for r in self.rows if all(r.get(k) == v for k, v in self.filters)]
        return SimpleNamespace(data=sorted(hits, key=lambda r: r["id"], reverse=self.reverse)[:self.count])


class Store:
    def __init__(self):
        self.tables, self.ids = {"messages": [], "memories": [], "conversations": [], "bonds": []}, itertools.count(1)

    def table(self, name):
        return Table(self.tables[name], self.ids)
