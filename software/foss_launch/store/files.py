"""Keeps each shot's pictures: one folder for each shot, whole or not there at all."""

from __future__ import annotations

import json
import logging
import os
import shutil
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Literal

import numpy as np

from ..cameras.clip import Clip

log = logging.getLogger(__name__)
GB = 1e9
WARN_BELOW, STOP_BELOW = 10 * GB, 5 * GB
UNFINISHED = ".part"


class ClipFolder:
    def __init__(self, folder: Path, free: Callable[[Path], float] = lambda p: shutil.disk_usage(p).free):
        self.folder, self._free = folder, free
        folder.mkdir(parents=True, exist_ok=True)

    def clean(self) -> None:
        """Only at the server's start. What's left half written is from when the power went."""
        for left in self.folder.glob(f"*{UNFINISHED}"):
            shutil.rmtree(left, ignore_errors=True)

    def room(self) -> Literal["fine", "low", "full"]:
        free = self._free(self.folder)
        return "full" if free < STOP_BELOW else "low" if free < WARN_BELOW else "fine"

    def save(self, uid: str, clips: Mapping[int, Clip], about: Mapping) -> bool:
        """False when the card is nearly full. The shot's numbers are kept either way."""
        if self.room() == "full":
            log.warning("Under 5 GB free, so the pictures of %s weren't kept", uid)
            return False
        part, whole = self.folder / f"{uid}{UNFINISHED}", self.folder / uid
        shutil.rmtree(part, ignore_errors=True)
        part.mkdir()
        for i, c in clips.items():
            _write(part / f"camera{i}.npy", c.pictures)
            _write(part / f"camera{i}_times.npy", c.times)
        with (part / "about.json").open("w") as f:
            json.dump(dict(about), f, indent=1)
            f.flush()
            os.fsync(f.fileno())
        _sync(part)
        if whole.exists():
            shutil.rmtree(whole)
        part.rename(whole)
        _sync(self.folder)
        return True

    def load(self, uid: str) -> tuple[dict[int, Clip], dict] | None:
        whole = self.folder / uid
        if not whole.is_dir():
            return None
        clips = {
            i: Clip(np.load(whole / f"camera{i}.npy"), np.load(whole / f"camera{i}_times.npy"))
            for i in (0, 1) if (whole / f"camera{i}.npy").exists()
        }
        return clips, json.loads((whole / "about.json").read_text())


def _write(path: Path, data: np.ndarray) -> None:
    with path.open("wb") as f:
        np.save(f, data)
        f.flush()
        os.fsync(f.fileno())


def _sync(folder: Path) -> None:
    handle = os.open(folder, os.O_RDONLY)
    try:
        os.fsync(handle)
    finally:
        os.close(handle)
