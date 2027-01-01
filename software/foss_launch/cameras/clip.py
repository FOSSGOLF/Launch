"""The pictures one camera took around one hit, each with its own time."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Clip:
    pictures: np.ndarray
    """(n, height, width), 8-bit gray. For a putt the first one is from earlier: the resting ball, before
    the putter was put down behind it. The rest go from 0.3 s before the ball left to 0.6 s after."""
    times: np.ndarray
    """Middle of each exposure, in seconds since 1970, on the one clock both cameras share. A known
    offset between the cameras is already in here, so nothing later has to know about it."""

    def __post_init__(self):
        if len(self.pictures) != len(self.times):
            raise ValueError("a clip needs one time for each picture")
        if np.any(np.diff(self.times) <= 0):
            raise ValueError("a clip's times have to go up")

    def around(self, hit: float, before: float, after: float) -> Clip:
        keep = (self.times >= hit - before) & (self.times <= hit + after)
        return Clip(self.pictures[keep], self.times[keep])
