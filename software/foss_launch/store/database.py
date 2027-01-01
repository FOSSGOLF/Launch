"""shots.db: every shot, every trigger, and the unit's settings. One SQLite file."""

from __future__ import annotations

import json
import sqlite3
import time
from collections.abc import Callable, Mapping
from dataclasses import asdict, fields
from datetime import datetime, timedelta
from pathlib import Path

from ..metrics import Value
from ..server.join import Attempt, Loose

NEW_SESSION_AFTER_S = 4 * 3600
SCHEMA_VERSION = 1

_TABLES = """
CREATE TABLE IF NOT EXISTS shots (
  uid TEXT PRIMARY KEY,
  timestamp TEXT UNIQUE NOT NULL,
  session INTEGER NOT NULL,
  saved_at REAL NOT NULL,
  of_timestamp TEXT, shot_number INTEGER, impact REAL,   -- OpenFlight's own names for it
  sent TEXT NOT NULL,          -- what was sent out, as JSON
  settings TEXT NOT NULL,      -- tags, hand, target line and tilt when it was hit
  final INTEGER NOT NULL,
  deleted INTEGER NOT NULL DEFAULT 0,
  math_version TEXT NOT NULL,
  calibration_version TEXT
);
CREATE INDEX IF NOT EXISTS shots_session ON shots(session, saved_at);
CREATE TABLE IF NOT EXISTS triggers (   -- every one, also early, missed and practice
  uid TEXT PRIMARY KEY,
  opened REAL NOT NULL,
  state TEXT NOT NULL,
  attempt TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS loose (at REAL, what TEXT, why TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


class Store:
    def __init__(self, path: Path | str, clock: Callable[[], float] = time.time):
        self._clock = clock
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")  # a finished shot survives the power going
        found = self.db.execute("PRAGMA user_version").fetchone()[0]
        if found > SCHEMA_VERSION:
            raise RuntimeError(f"{path} was written by newer software (version {found})")
        self.db.executescript(_TABLES)
        self.db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        self.session = self._session_now()

    def close(self) -> None:
        self.db.close()

    # Shots

    def save(
        self, attempt: Attempt, sent: Mapping, settings: Mapping, math_version: str,
        calibration_version: str | None = None,
    ) -> None:
        """The shot and its swing, both or neither. A swing left open would swallow the next shot."""
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self._save_shot(attempt, sent, settings, math_version, calibration_version)
            self.save_attempt(attempt)

    def _save_shot(
        self, attempt: Attempt, sent: Mapping, settings: Mapping, math_version: str, calibration_version: str | None
    ) -> None:
        self.db.execute(
            """INSERT INTO shots (uid,timestamp,session,saved_at,of_timestamp,shot_number,impact,
                 sent,settings,final,math_version,calibration_version) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(uid) DO UPDATE SET sent=excluded.sent, settings=excluded.settings,
                 final=excluded.final, math_version=excluded.math_version,
                 calibration_version=excluded.calibration_version,
                 of_timestamp=excluded.of_timestamp, shot_number=excluded.shot_number""",
            (
                attempt.uid, sent["timestamp"], self.session, self._clock(), attempt.of_timestamp,
                attempt.shot_number, attempt.impact, json.dumps(sent), json.dumps(settings),
                attempt.state == "final", math_version, calibration_version,
            ),
        )

    def free_timestamp(self, wanted: str | None) -> str:
        """A shot's id. OpenFlight's own time, moved on a microsecond at a time if it's taken."""
        try:
            at = datetime.fromisoformat(wanted or "")
        except ValueError:
            at = datetime.fromtimestamp(self._clock())
        text = wanted or at.isoformat()
        while self.db.execute("SELECT 1 FROM shots WHERE timestamp=?", (text,)).fetchone():
            at += timedelta(microseconds=1)
            text = at.isoformat()
        return text

    def shot(self, *, uid: str | None = None, timestamp: str | None = None) -> dict | None:
        key, value = ("uid", uid) if uid else ("timestamp", timestamp)
        row = self.db.execute(f"SELECT * FROM shots WHERE {key}=?", (value,)).fetchone()
        return _shot(row) if row else None

    def knows(self, of_shot: Mapping) -> bool:
        """Already saved, from before a dropped link or a restart. Or kept aside, because no camera saw a putt."""
        which = (of_shot.get("timestamp"), of_shot.get("shot_number"))
        return bool(self.db.execute(
            "SELECT 1 FROM shots WHERE of_timestamp=? AND shot_number IS ? UNION ALL "
            "SELECT 1 FROM triggers WHERE state IN ('no_shot','failed') AND json_extract(attempt,'$.of_timestamp')=? "
            "AND json_extract(attempt,'$.shot_number') IS ? UNION ALL "
            "SELECT 1 FROM loose WHERE what='radar shot' AND json_extract(data,'$.timestamp')=? "
            "AND json_extract(data,'$.shot_number') IS ?", which * 3,
        ).fetchone())

    def knows_capture(self, entry: Mapping) -> bool:
        return bool(self.db.execute(
            "SELECT 1 FROM shots WHERE shot_number IS ? AND impact=?",
            (entry.get("shot_number"), entry.get("shot_timestamp")),
        ).fetchone())

    def session_rows(self) -> list[dict]:
        return [_shot(r) for r in self.db.execute("SELECT * FROM shots WHERE session=?", (self.session,))]

    def new_session(self) -> None:
        self.session += 1

    def session_shots(self, deleted: bool = False) -> list[dict]:
        """Oldest first, as sent."""
        rows = self.db.execute(
            "SELECT * FROM shots WHERE session=? AND deleted=? ORDER BY saved_at, rowid",
            (self.session, deleted),
        )
        return [_shot(r)["sent"] for r in rows]

    def deleted_lately(self, count: int = 500) -> list[str]:
        """Their ids, from any session."""
        rows = self.db.execute(
            "SELECT timestamp FROM shots WHERE deleted=1 ORDER BY saved_at DESC, rowid DESC LIMIT ?", (count,)
        )
        return [r[0] for r in rows]

    def recent(self, count: int = 50, deleted: bool = False) -> list[dict]:
        rows = self.db.execute(
            "SELECT * FROM shots WHERE deleted=? ORDER BY saved_at DESC, rowid DESC LIMIT ?", (deleted, count)
        )
        return [_shot(r)["sent"] for r in rows]

    def mark_deleted(self, timestamp: str, deleted: bool) -> bool:
        """Never erased, only marked. False if there's no such shot or nothing changed."""
        done = self.db.execute(
            "UPDATE shots SET deleted=? WHERE timestamp=? AND deleted<>?", (deleted, timestamp, deleted)
        )
        return done.rowcount == 1

    def replace_sent(self, uid: str, sent: Mapping, settings: Mapping) -> None:
        self.db.execute(
            "UPDATE shots SET sent=?, settings=? WHERE uid=?", (json.dumps(sent), json.dumps(settings), uid)
        )

    # Triggers

    def save_attempt(self, a: Attempt) -> None:
        data = asdict(a)
        self.db.execute(
            "INSERT OR REPLACE INTO triggers VALUES (?,?,?,?)", (a.uid, a.opened, a.state, json.dumps(data))
        )

    def attempt(self, uid: str) -> Attempt | None:
        row = self.db.execute("SELECT attempt FROM triggers WHERE uid=?", (uid,)).fetchone()
        return _attempt(row[0]) if row else None

    def unfinished(self) -> list[Attempt]:
        rows = self.db.execute("SELECT attempt FROM triggers WHERE state IN ('open','shot') ORDER BY opened")
        return [_attempt(r[0]) for r in rows]

    def swings_near(self, impact: float) -> list[Attempt]:
        """All that began around then, also finished ones."""
        rows = self.db.execute("SELECT attempt FROM triggers WHERE opened BETWEEN ? AND ? ORDER BY opened", (impact - 2, impact + 2))
        return [_attempt(r[0]) for r in rows]

    def trigger_counts(self) -> dict[str, int]:
        return dict(self.db.execute("SELECT state, count(*) FROM triggers GROUP BY state").fetchall())

    def save_loose(self, item: Loose) -> None:
        self.db.execute(
            "INSERT INTO loose VALUES (?,?,?,?)", (self._clock(), item.what, item.why, json.dumps(dict(item.data)))
        )

    # Settings

    def setting(self, name: str, default=None):
        row = self.db.execute("SELECT value FROM settings WHERE name=?", (name,)).fetchone()
        return json.loads(row[0]) if row else default

    def set_setting(self, name: str, value) -> None:
        self.db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (name, json.dumps(value)))

    def _session_now(self) -> int:
        """Carries on through a restart, and starts over after four hours without a shot."""
        row = self.db.execute("SELECT session, max(saved_at) FROM shots GROUP BY session ORDER BY session DESC LIMIT 1").fetchone()
        if row is None:
            return 1
        return row[0] if self._clock() - row[1] < NEW_SESSION_AFTER_S else row[0] + 1


def _shot(row: sqlite3.Row) -> dict:
    out = dict(row)
    out["sent"], out["settings"] = json.loads(out["sent"]), json.loads(out["settings"])
    out["final"], out["deleted"] = bool(out["final"]), bool(out["deleted"])
    return out


def _attempt(text: str) -> Attempt:
    data = json.loads(text)
    data = {k: v for k, v in data.items() if k in {f.name for f in fields(Attempt)}}
    data["clips"] = {int(k): tuple(v) for k, v in data.get("clips", {}).items()}
    data["camera_values"] = {k: Value(**v) for k, v in data.get("camera_values", {}).items()}
    return Attempt(**data)
