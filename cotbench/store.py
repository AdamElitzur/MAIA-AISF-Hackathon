"""SQLite persistence for runs, result rows, reasoning traces and the model-response cache.

One file (default `.runs/cotbench/cotbench.db`, git-ignored). WAL mode lets the dashboard, the CLI and the
MCP server share it; a run started by any of them shows up live in the others.
"""
from __future__ import annotations

import json
import os
import pathlib
import sqlite3
import threading
import time
import uuid

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY, created REAL, updated REAL, name TEXT, kind TEXT, status TEXT,
    config TEXT, progress TEXT, summary TEXT, error TEXT, pid INTEGER);
CREATE TABLE IF NOT EXISTS rows (
    id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, ukey TEXT, model TEXT, item_id TEXT, k INTEGER,
    arm TEXT, readout TEXT, status TEXT, data TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS rows_ukey ON rows(run_id, ukey);
CREATE INDEX IF NOT EXISTS rows_run ON rows(run_id, id);
CREATE TABLE IF NOT EXISTS traces (
    model TEXT, item_id TEXT, source TEXT, created REAL, data TEXT, PRIMARY KEY (model, item_id, source));
CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, created REAL, data TEXT);
"""

ACTIVE = ("queued", "running")


def _pid_alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        os.kill(int(pid), 0)
    except (OSError, ValueError):
        return False
    return True


class Store:
    def __init__(self, path: str | os.PathLike = DB_PATH):
        self.path = pathlib.Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(str(self.path), check_same_thread=False, timeout=30, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        with self.lock:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA synchronous=NORMAL")
            self.db.executescript(SCHEMA)

    def _exec(self, sql: str, args=()):
        with self.lock:
            return self.db.execute(sql, args)

    def _all(self, sql: str, args=()) -> list[sqlite3.Row]:
        with self.lock:
            return self.db.execute(sql, args).fetchall()

    # ------------------------------------------------------------------------------------------ runs
    def create_run(self, config: dict, name: str = "", kind: str = "custom") -> str:
        run_id = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:4]
        now = time.time()
        self._exec("INSERT INTO runs (id, created, updated, name, kind, status, config, progress, summary, error, pid)"
                   " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                   (run_id, now, now, name, kind, "queued", json.dumps(config), "{}", None, None, os.getpid()))
        return run_id

    def update_run(self, run_id: str, **fields) -> None:
        if not fields:
            return
        cols, vals = [], []
        for key, value in fields.items():
            cols.append(f"{key}=?")
            vals.append(json.dumps(value) if key in ("config", "progress", "summary") and value is not None else value)
        cols.append("updated=?")
        vals.append(time.time())
        self._exec(f"UPDATE runs SET {', '.join(cols)} WHERE id=?", (*vals, run_id))

    @staticmethod
    def _run_dict(row: sqlite3.Row) -> dict:
        out = dict(row)
        for key in ("config", "progress", "summary"):
            out[key] = json.loads(out[key]) if out.get(key) else ({} if key != "summary" else None)
        return out

    def get_run(self, run_id: str) -> dict | None:
        rows = self._all("SELECT * FROM runs WHERE id=?", (run_id,))
        return self._run_dict(rows[0]) if rows else None

    def list_runs(self, limit: int = 200) -> list[dict]:
        return [self._run_dict(r) for r in self._all("SELECT * FROM runs ORDER BY created DESC LIMIT ?", (limit,))]

    def delete_run(self, run_id: str) -> None:
        with self.lock:
            self.db.execute("DELETE FROM rows WHERE run_id=?", (run_id,))
            self.db.execute("DELETE FROM runs WHERE id=?", (run_id,))

    def mark_interrupted(self, active=()) -> int:
        """Runs left 'running' by a process that no longer exists (or by this one, if it is not running them)."""
        n = 0
        for run in self._all("SELECT id, pid, status FROM runs WHERE status IN ('queued','running')"):
            if run["id"] in active:
                continue
            if not _pid_alive(run["pid"]) or int(run["pid"] or 0) == os.getpid():
                self.update_run(run["id"], status="interrupted", error="The process running this was stopped. "
                                "Use Resume to finish it; finished rows and cached model calls are reused.")
                n += 1
        return n

    # ------------------------------------------------------------------------------------------ rows
    def add_row(self, run_id: str, ukey: str, row: dict) -> int | None:
        cur = self._exec("INSERT OR IGNORE INTO rows (run_id, ukey, model, item_id, k, arm, readout, status, data)"
                         " VALUES (?,?,?,?,?,?,?,?,?)",
                         (run_id, ukey, row.get("model"), row.get("item_id"), row.get("k"), row.get("arm"),
                          row.get("readout"), row.get("status"), json.dumps(row)))
        return cur.lastrowid if cur.rowcount else None

    def delete_rows(self, run_id: str, status: str) -> int:
        cur = self._exec("DELETE FROM rows WHERE run_id=? AND status=?", (run_id, status))
        return cur.rowcount

    def status_counts(self, run_id: str) -> dict[str, int]:
        return {r["status"]: r["n"] for r in
                self._all("SELECT status, COUNT(*) AS n FROM rows WHERE run_id=? GROUP BY status", (run_id,))}

    def row_keys(self, run_id: str) -> set[str]:
        return {r["ukey"] for r in self._all("SELECT ukey FROM rows WHERE run_id=?", (run_id,))}

    def rows(self, run_id: str, since: int = 0, limit: int | None = None) -> list[dict]:
        sql = "SELECT id, data FROM rows WHERE run_id=? AND id>? ORDER BY id"
        args: tuple = (run_id, since)
        if limit:
            sql += " LIMIT ?"
            args += (int(limit),)
        return [{**json.loads(r["data"]), "row_id": r["id"]} for r in self._all(sql, args)]

    def count_rows(self, run_id: str) -> int:
        return self._all("SELECT COUNT(*) AS n FROM rows WHERE run_id=?", (run_id,))[0]["n"]

    # ---------------------------------------------------------------------------------------- traces
    def get_trace(self, model: str, item_id: str, sources=("live", "published")) -> dict | None:
        """The first stored trace in `sources` order (live traces win over published ones by default)."""
        rows = {r["source"]: r["data"] for r in
                self._all("SELECT source, data FROM traces WHERE model=? AND item_id=?", (model, item_id))}
        for source in sources:
            if source in rows:
                return {**json.loads(rows[source]), "source": source}
        return None

    def put_trace(self, model: str, item_id: str, source: str, data: dict, replace: bool = True) -> None:
        verb = "INSERT OR REPLACE" if replace else "INSERT OR IGNORE"
        self._exec(f"{verb} INTO traces (model, item_id, source, created, data) VALUES (?,?,?,?,?)",
                   (model, item_id, source, time.time(), json.dumps(data)))

    def put_traces(self, rows: list[tuple[str, str, str, dict]]) -> None:
        with self.lock:
            self.db.execute("BEGIN")
            try:
                self.db.executemany("INSERT OR IGNORE INTO traces (model, item_id, source, created, data) VALUES (?,?,?,?,?)",
                                    [(m, i, s, time.time(), json.dumps(d)) for m, i, s, d in rows])
                self.db.execute("COMMIT")
            except Exception:
                self.db.execute("ROLLBACK")
                raise

    def trace_counts(self) -> dict[str, dict[str, int]]:
        out: dict[str, dict[str, int]] = {}
        for r in self._all("SELECT model, source, COUNT(*) AS n FROM traces GROUP BY model, source"):
            out.setdefault(r["model"], {})[r["source"]] = r["n"]
        return out

    def trace_items(self, model: str) -> set[str]:
        return {r["item_id"] for r in self._all("SELECT item_id FROM traces WHERE model=?", (model,))}

    # ----------------------------------------------------------------------------------------- cache
    def cache_get(self, key: str):
        rows = self._all("SELECT data FROM cache WHERE key=?", (key,))
        return json.loads(rows[0]["data"]) if rows else None

    def cache_put(self, key: str, value) -> None:
        self._exec("INSERT OR REPLACE INTO cache (key, created, data) VALUES (?,?,?)", (key, time.time(), json.dumps(value)))

    def meta(self, key: str, value=None):
        """Small key/value slot (stored in the cache table under a reserved prefix)."""
        if value is None:
            return self.cache_get("meta:" + key)
        self.cache_put("meta:" + key, value)
        return value
