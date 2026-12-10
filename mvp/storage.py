"""SQLite storage with schema versioning and immutable calculation snapshots."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from uuid import uuid4


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version > 1:
                raise RuntimeError("Database schema is newer than this application")
            db.execute("CREATE TABLE IF NOT EXISTS calculations (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, title TEXT NOT NULL, payload TEXT NOT NULL)")
            db.execute("PRAGMA user_version=1")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def save(self, result):
        record = {**result, "id": uuid4().hex,
                  "created_at": datetime.now().astimezone().isoformat(timespec="seconds")}
        with self.connect() as db:
            db.execute("INSERT INTO calculations VALUES(?,?,?,?)",
                       (record["id"], record["created_at"], result["input"]["title"],
                        json.dumps(record, ensure_ascii=False, allow_nan=False)))
        return record

    def list(self):
        with self.connect() as db:
            return [json.loads(row[0]) for row in db.execute("SELECT payload FROM calculations ORDER BY rowid DESC LIMIT 200")]

    def get(self, identity):
        with self.connect() as db:
            row = db.execute("SELECT payload FROM calculations WHERE id=?", (identity,)).fetchone()
            return json.loads(row[0]) if row else None

    def delete(self, identity):
        with self.connect() as db:
            return db.execute("DELETE FROM calculations WHERE id=?", (identity,)).rowcount == 1
