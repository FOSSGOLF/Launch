"""Where the two cameras are and how they see. One frame everywhere, in meters:

x forward along the unit's own straight ahead, y right, z up, with the resting ball at zero.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import numpy as np

BALL_R = 0.021335
STRIP = (640, 200)
"""Picture size for shots: a strip out of the middle of the 640 x 400 used for setting up."""
FULL = (640, 400)


@dataclass(frozen=True)
class Camera:
    f: tuple[float, float]
    c: tuple[float, float]
    """In the 640 x 400 picture."""
    distortion: tuple[float, float, float, float, float]
    """k1, k2, p1, p2, k3, as OpenCV and OpenFlight's checkerboard calibration write them."""
    rotation: tuple[tuple[float, ...], ...]
    """Turns this frame into the camera's: x right, y down, z along the lens."""
    position: tuple[float, float, float]

    @cached_property
    def R(self) -> np.ndarray:
        return np.array(self.rotation, float)

    @cached_property
    def at(self) -> np.ndarray:
        return np.array(self.position, float)

    def project(self, points: np.ndarray, strip: bool = True) -> np.ndarray:
        """(n, 3) places to (n, 2) pixels. NaN behind the camera."""
        p = (np.atleast_2d(points) - self.at) @ self.R.T
        z = np.where(p[:, 2] > 1e-6, p[:, 2], np.nan)
        uv = self._distort(p[:, :2] / z[:, None]) * self.f + self.c
        return uv - (0, strip_top()) if strip else uv

    def rays(self, pixels: np.ndarray, strip: bool = True) -> np.ndarray:
        """Unit directions from the camera through these pixels."""
        px = np.atleast_2d(np.asarray(pixels, float))
        if strip:
            px = px + (0, strip_top())
        want = (px - self.c) / self.f
        got = want.copy()
        for _ in range(12):  # undoing the lens has no exact formula
            got = got - (self._distort(got) - want)
        d = np.column_stack([got, np.ones(len(got))]) @ self.R
        return d / np.linalg.norm(d, axis=1, keepdims=True)

    def _distort(self, xy: np.ndarray) -> np.ndarray:
        k1, k2, p1, p2, k3 = self.distortion
        x, y = xy[:, 0], xy[:, 1]
        r2 = x * x + y * y
        k = 1 + r2 * (k1 + r2 * (k2 + r2 * k3))
        return np.column_stack([
            x * k + 2 * p1 * x * y + p2 * (r2 + 2 * x * x),
            y * k + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y,
        ])


def strip_top() -> int:
    return (FULL[1] - STRIP[1]) // 2


@dataclass(frozen=True)
class Rig:
    """Both cameras, and what the calibration was made for. It isn't used for anything else."""

    cameras: tuple[Camera, Camera]
    version: str
    lens: str = "8 mm"
    size: tuple[int, int] = FULL
    measured: bool = True
    """False for the drawing's numbers, which are only good enough for pretend shots."""

    @classmethod
    def load(cls, path: Path, lens: str = "8 mm") -> Rig:
        d = json.loads(path.read_text())
        rig = cls(
            tuple(Camera(**{k: _tuple(v) for k, v in c.items()}) for c in d["cameras"]),
            d["version"], d["lens"], tuple(d["size"]), d["measured"],
        )
        if rig.lens != lens or rig.size != FULL:
            raise ValueError(f"{path.name} is for a {rig.lens} lens at {rig.size}, not {lens} at {FULL}")
        return rig

    def save(self, path: Path) -> None:
        path.write_text(json.dumps({
            "version": self.version, "lens": self.lens, "size": self.size, "measured": self.measured,
            "cameras": [{k: getattr(c, k) for k in ("f", "c", "distortion", "rotation", "position")} for c in self.cameras],
        }, indent=1))

    def triangulate(self, pixels: tuple[np.ndarray, np.ndarray], strip: bool = True) -> tuple[np.ndarray, float]:
        """The place closest to both sight lines, and how far apart those lines pass."""
        a, b = (c.rays(p, strip)[0] for c, p in zip(self.cameras, pixels, strict=True))
        pa, pb = (c.at for c in self.cameras)
        s, t = np.linalg.lstsq(np.column_stack([a, -b]), pb - pa, rcond=None)[0]
        qa, qb = pa + s * a, pb + t * b
        return (qa + qb) / 2, float(np.linalg.norm(qa - qb))


def look_at(position, target) -> tuple[tuple[float, ...], ...]:
    """Rotation of a camera at `position`, held level, looking at `target`."""
    z = np.subtract(target, position)
    z = z / np.linalg.norm(z)
    x = np.cross(z, (0, 0, 1.0))
    x = -x / np.linalg.norm(x) if x[1] < 0 else x / np.linalg.norm(x)
    y = np.cross(z, x)
    if y[2] > 0:
        y = -y
    return tuple(tuple(map(float, r)) for r in (x, y, z))


def drawing(ball_m: float = 1.829, height_m: float = 0.25) -> Rig:
    """The rig as drawn: 314 mm apart, 8 mm lenses, 3 micron pixels used two by two.

    The lens height isn't measured. It only matters for pretend shots, because the real numbers
    come from the calibration.
    """
    f = 0.008 / 0.000006
    cams = []
    for side in (-0.157, 0.157):
        at = (-ball_m, side, height_m)
        cams.append(Camera((f, f), (320.0, 200.0), (0.0,) * 5, look_at(at, (0.05, 0.0, 0.05)), at))
    return Rig(tuple(cams), "drawing", measured=False)


def _tuple(v):
    return tuple(_tuple(x) for x in v) if isinstance(v, list) else v
