"""The real parts, and the safety stop under them. Only this file knows pins.

NOT RUN ON REAL PARTS. Pins and directions come from the wiring list, and the ones marked "to
measure" are guesses until the bench tests in step 9.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from .leveling import Seen

log = logging.getLogger(__name__)
BATCH_S = 0.25


class Batches:
    """Sends the servo signal in short batches. If nobody asks again, the feet stop by themselves."""

    def __init__(self, write: Callable[[int, int], None], clock: Callable[[], float]):
        self._write, self._clock = write, clock
        self._now, self._until = [0, 0], 0.0

    def set(self, servos: tuple[int, int]) -> None:
        self._until = self._clock() + BATCH_S
        for i, way in enumerate(servos):
            if way != self._now[i]:
                self._now[i] = way
                self._write(i, way)

    def check(self) -> None:
        """Called from its own thread, so it also works when the main loop hangs."""
        if any(self._now) and self._clock() > self._until:
            log.error("The leveling loop stopped, so the feet were stopped")
            for i in (0, 1):
                self._now[i] = 0
                self._write(i, 0)


class Parts:
    """What `program.py` needs from the hardware. `RealParts` comes in step 9, on the bench."""

    def see(self) -> Seen:
        raise NotImplementedError

    def servos(self, ways: tuple[int, int]) -> None:
        raise NotImplementedError

    def lights(self, on: bool) -> None:
        raise NotImplementedError

    def power_off(self) -> None:
        raise NotImplementedError
