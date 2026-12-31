"""Turns spots in both cameras' pictures into one path through the room.

Every spot is used at its own time. The two cameras never have to take a picture at the same moment.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares

from ..calibration.camera import Camera, Rig

GRAVITY = np.array([0.0, 0.0, -9.81])


@dataclass(frozen=True)
class Spot:
    camera: int
    time: float
    at: tuple[float, float]
    sigma: float


@dataclass(frozen=True)
class Fit:
    x: np.ndarray
    cov: np.ndarray
    used: tuple[Spot, ...]
    dropped: tuple[Spot, ...]
    off_px: float
    """Typical distance between the path and the spots."""


def _solve(residual, start, spots, drop_px: float, least: int, scale=None) -> Fit | None:
    """Fits, leaves out spots that clearly don't belong, and fits again."""
    used, dropped, x = list(spots), [], np.asarray(start, float)
    while True:
        if len(used) < least:
            return None
        got = least_squares(residual, x, args=(used,), loss="soft_l1", f_scale=2.0, x_scale="jac" if scale is None else scale, max_nfev=200)
        x = got.x
        miss = np.linalg.norm(residual(x, used)[: 2 * len(used)].reshape(-1, 2) * [[s.sigma] for s in used], axis=1)
        if not np.isfinite(miss).all():
            return None
        worst = int(miss.argmax())
        if miss[worst] <= max(drop_px, 3.5 * np.median(miss)):
            break
        dropped.append(used.pop(worst))
    # The real uncertainty: from the fit itself, and never better than the spots were thought to be.
    plain = residual(x, used)
    j = got.jac
    try:
        cov = np.linalg.inv(j.T @ j)
    except np.linalg.LinAlgError:
        return None
    free = max(1, len(plain) - len(x))
    cov *= max(1.0, float(plain @ plain) / free)
    return Fit(x, cov, tuple(used), tuple(dropped), float(np.sqrt(np.mean(miss**2))))


def _misses(cameras: tuple[Camera, ...], places: np.ndarray, spots: list[Spot]) -> np.ndarray:
    out = np.empty((len(spots), 2))
    which = np.array([s.camera for s in spots])
    for i in set(which.tolist()):
        out[which == i] = cameras[i].project(places[which == i])
    out = (out - np.array([s.at for s in spots])) / np.array([s.sigma for s in spots])[:, None]
    return np.nan_to_num(out, nan=1e3).ravel()


# The ball


def ball_places(x: np.ndarray, rest: np.ndarray, times: np.ndarray) -> np.ndarray:
    """x: velocity (3) and the moment it left (1)."""
    dt = np.maximum(times - x[3], 0)[:, None]
    return rest + x[:3] * dt + GRAVITY / 2 * dt**2


def fit_ball(rig: Rig, rest: np.ndarray, spots: list[Spot], start: np.ndarray, speed: tuple[float, float] | None = None, least: int = 4) -> Fit | None:
    """`speed` is the radar's (value, error) in m/s, needed when only one camera saw the ball."""

    def residual(x, used):
        miss = _misses(rig.cameras, ball_places(x, rest, np.array([s.time for s in used])), used)
        return np.append(miss, (np.linalg.norm(x[:3]) - speed[0]) / speed[1]) if speed else miss

    return _solve(residual, start, spots, 1.2, least)


# The club


def arc(x: np.ndarray, times: np.ndarray) -> np.ndarray:
    """A circle through the room. x: place at time zero (3), velocity (3), which way it bends (1), radius (1),
    how fast its speed changes (1)."""
    v = x[3:6]
    speed = np.linalg.norm(v)
    d = v / speed
    n = bend(d, x[6])
    turn = (speed * times + x[8] / 2 * times**2) / x[7]
    return x[:3] + x[7] * (np.sin(turn)[:, None] * d + (1 - np.cos(turn))[:, None] * n)


def bend(d: np.ndarray, roll: float) -> np.ndarray:
    """Across `d`, turned by `roll` from straight up. Plus leans to the golfer's left."""
    up = np.array([0, 0, 1.0]) - d * d[2]
    up /= np.linalg.norm(up)
    left = np.cross(up, d)
    return math.cos(roll) * up + math.sin(roll) * left


RADIUS_M = (1.65, 0.3)
"""From the hub to the head: what's usual, and how much it varies."""
UPRIGHT_DEG = (56.0, 9.0)
"""Swing plane, the same way."""
SPEEDS_UP = 100.0
"""m/s², up or down. The middle of a closing head also moves a little forward against its face."""


def fit_club(rig: Rig, spots: list[Spot], hit: float, start: np.ndarray, hand: str, speed: tuple[float, float] | None = None, least: int = 6) -> Fit | None:
    side = 1.0 if hand == "right" else -1.0

    def residual(x, used):
        miss = _misses(rig.cameras, arc(x, np.array([s.time for s in used]) - hit), used)
        usual = [
            (x[7] - RADIUS_M[0]) / RADIUS_M[1],
            (side * math.degrees(x[6]) - (90 - UPRIGHT_DEG[0])) / UPRIGHT_DEG[1],
            x[8] / SPEEDS_UP,
        ]
        if speed:
            usual.append((np.linalg.norm(x[3:6]) - speed[0]) / speed[1])
        return np.concatenate([miss, usual])

    first = np.concatenate([start, [side * math.radians(90 - UPRIGHT_DEG[0]), RADIUS_M[0], 0.0]])
    scale = np.array([0.01, 0.01, 0.01, 1, 1, 1, 0.2, 0.3, 50])
    return _solve(residual, first, spots, 2.0, least, scale)
