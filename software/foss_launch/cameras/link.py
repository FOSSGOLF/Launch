"""What the server knows about the cameras. The programs that run real ones come in step 7."""

from __future__ import annotations

import time

import numpy as np

from ..calibration.camera import FULL, Rig, drawing


class Cameras:
    """No cameras: nothing recorded, and nothing to see on the alignment page."""

    count = 0
    """How many give pictures."""
    recording = 0
    """How many will answer with a clip after a shot."""
    wanted = 0
    light_ok = True
    rig: Rig | None = None

    def keep(self, uid: str) -> None:
        """Set the last second aside for this swing."""

    def ball(self) -> np.ndarray | None:
        """Where the resting ball is, from both pictures."""
        return None

    def picture(self, which: int) -> tuple[bytes, str] | None:
        """(picture, its type) for the alignment page."""
        return None


class PretendCameras(Cameras):
    """Computer-made pictures of a ball on a mat with an alignment stick, for trying the screen."""

    count = wanted = 2

    def __init__(self, ball: tuple[float, float] | None = (0.02, -0.01), stick_deg: float = 1.5):
        self.rig = drawing()
        self.at, self.stick_deg = ball, stick_deg
        self._rng = np.random.default_rng(1)
        self._kept: dict[int, tuple[float, bytes]] = {}

    def ball(self) -> np.ndarray | None:
        return None if self.at is None else np.array([*self.at, 0.0])

    def picture(self, which: int) -> tuple[bytes, str]:
        from .pictures import Look, picture, png

        made, data = self._kept.get(which, (0.0, b""))
        if time.monotonic() - made > 0.5:
            look = Look(stick_deg=self.stick_deg, ball_there=self.at is not None)
            data = png(picture(self.rig.cameras[which], 0, None, look, self._rng, FULL, self.ball()))
            self._kept[which] = (time.monotonic(), data)
        return data, "image/png"
