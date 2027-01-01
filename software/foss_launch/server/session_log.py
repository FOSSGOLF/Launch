"""Follows OpenFlight's session log, which has the Pi's slower launch result."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Iterator
from pathlib import Path

log = logging.getLogger(__name__)
LOOK_BACK_S = 4 * 3600
WANTED = {"iwr6843_capture", "shot_detected"}


class SessionLog:
    """Reads whole new lines on each `poll`. Moves to a newer file when OpenFlight starts one."""

    def __init__(self, folder: Path):
        self.folder = folder
        self.path: Path | None = None
        self._at = 0
        self._part = b""

    @property
    def name(self) -> str | None:
        return self.path.name if self.path else None

    def poll(self) -> Iterator[tuple[str, dict]]:
        """(file name, entry), oldest first."""
        while True:
            yield from self._rest()
            later = self._later()
            if later is None:
                return
            self.path, self._at, self._part = later, 0, b""

    def _later(self) -> Path | None:
        # The names hold the date and time, so they sort in order.
        found = sorted(self.folder.glob("session_*.jsonl")) if self.folder.is_dir() else []
        if not found:
            return None
        if self.path is None:
            # Also logs from earlier today, in case OpenFlight restarted while we were down.
            recent = [p for p in found if time.time() - p.stat().st_mtime < LOOK_BACK_S]
            return recent[0] if recent else found[-1]
        return next((p for p in found if p.name > self.path.name), None)

    def _rest(self) -> Iterator[tuple[str, dict]]:
        if self.path is None:
            return
        try:
            with self.path.open("rb") as f:
                f.seek(self._at)
                new = f.read()
        except OSError as error:
            log.warning("Can't read %s: %s", self.path, error)
            return
        self._at += len(new)
        *lines, self._part = (self._part + new).split(b"\n")
        for line in lines:
            # Most lines are large radar records. Only the two we need are decoded.
            if not any(w.encode() in line[:200] for w in WANTED):
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                log.warning("Skipped a damaged line in %s", self.path.name)
                continue
            if entry.get("type") in WANTED:
                yield self.path.name, entry
