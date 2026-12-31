"""Local SQLite persistence. Imports are all-or-nothing and safe to repeat."""
import csv
import sqlite3
from pathlib import Path
from .model import Task, FIELDS

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL,
    kind TEXT NOT NULL CHECK(kind IN ('timed','date','unknown')),
    due TEXT NOT NULL, zone TEXT NOT NULL, minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 10080),
    priority INTEGER NOT NULL CHECK(priority BETWEEN 1 AND 3),
    done INTEGER NOT NULL DEFAULT 0 CHECK(done IN (0,1))
)
"""

class Store:
    def __init__(self, path):
        self.path = str(path)
    def connect(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute(SCHEMA)
        return conn
    def list(self):
        conn = self.connect()
        try:
            return [Task.parse(dict(r), r["done"]) for r in conn.execute("SELECT * FROM tasks ORDER BY id")]
        finally:
            conn.close()
    @staticmethod
    def _insert(conn, task):
        conn.execute("INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?)",
                     (*[getattr(task,k) for k in FIELDS], int(task.done)))
    def add(self, task):
        conn = self.connect()
        try:
            with conn:
                if conn.execute("SELECT 1 FROM tasks WHERE id=?", (task.id,)).fetchone():
                    raise ValueError(f"task already exists: {task.id}")
                self._insert(conn, task)
        finally:
            conn.close()
    def import_csv(self, path):
        pending = []
        ids = set()
        with Path(path).open(encoding="utf-8-sig", newline="") as f:
            rdr = csv.DictReader(f)
            if rdr.fieldnames != list(FIELDS):
                raise ValueError(f"expected columns: {','.join(FIELDS)}")
            for n, row in enumerate(rdr, 2):
                try:
                    if None in row or any(v is None for v in row.values()):
                        raise ValueError("incorrect number of columns")
                    task = Task.parse(row)
                    if task.id in ids:
                        raise ValueError(f"duplicate CSV id: {task.id}")
                    ids.add(task.id); pending.append(task)
                except ValueError as e:
                    raise ValueError(f"line {n}: {e}") from e
        added = unchanged = 0
        conn = self.connect()
        try:
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                for task in pending:
                    row = conn.execute("SELECT * FROM tasks WHERE id=?", (task.id,)).fetchone()
                    if row:
                        existing = Task.parse(dict(row), row["done"])
                        if existing.fields() != task.fields():
                            raise ValueError(f"conflicting task: {task.id}; use edit instead")
                        unchanged += 1
                    else:
                        self._insert(conn, task); added += 1
        finally:
            conn.close()
        return added, unchanged
    def update(self, id, **changes):
        conn = self.connect()
        try:
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute("SELECT * FROM tasks WHERE id=?", (id,)).fetchone()
                if row is None:
                    raise ValueError(f"unknown task: {id}")
                task = Task.parse(dict(row), row["done"])
                done = changes.pop("done", task.done)
                task = Task.parse({**task.fields(), **changes}, done)
                conn.execute("UPDATE tasks SET title=?,category=?,kind=?,due=?,zone=?,minutes=?,priority=?,done=? WHERE id=?",
                             (task.title,task.category,task.kind,task.due,task.zone,task.minutes,task.priority,int(task.done),id))
                return task
        finally:
            conn.close()
