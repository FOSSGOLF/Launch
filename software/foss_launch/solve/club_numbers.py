"""Golf numbers from the fitted paths, each with its uncertainty."""

from __future__ import annotations

import math

import numpy as np

from .path import RADIUS_M, UPRIGHT_DEG, Fit, bend


def ball_numbers(x: np.ndarray) -> dict[str, float]:
    v = x[:3]
    return {
        "launch_angle_vertical": math.degrees(math.atan2(v[2], math.hypot(v[0], v[1]))),
        "launch_angle_horizontal": math.degrees(math.atan2(v[1], v[0])),
    }


def club_numbers(x: np.ndarray) -> dict[str, float]:
    v, radius = x[3:6], x[7]
    d = v / np.linalg.norm(v)
    n = bend(d, x[6])
    flat = np.cross(d, n)
    flat = flat if flat[2] >= 0 else -flat
    along = np.cross(flat, (0, 0, 1.0))
    along = along if along[0] > 0 else -along
    # On the circle, height is lowest where the direction of travel has no up or down in it.
    turn = math.atan2(-d[2], n[2])
    low = radius * (math.sin(turn) * d + (1 - math.cos(turn)) * n)
    return {
        "club_path_deg": math.degrees(math.atan2(v[1], v[0])),
        "club_angle_deg": math.degrees(math.atan2(v[2], math.hypot(v[0], v[1]))),
        "swing_plane_deg": math.degrees(math.acos(min(1.0, abs(flat[2])))),
        "swing_direction_deg": math.degrees(math.atan2(along[1], along[0])),
        "low_point_in": float(low[0]) / 0.0254,
    }


def with_errors(numbers, fit: Fit, extra: dict[str, float]) -> dict[str, tuple[float, float]]:
    """(value, one standard deviation). `extra` is what the calibration itself may be off by."""
    base = numbers(fit.x)
    steps = np.sqrt(np.maximum(np.diag(fit.cov), 1e-18)) * 0.5
    slopes = {k: np.zeros(len(fit.x)) for k in base}
    for i, h in enumerate(steps):
        a, b = fit.x.copy(), fit.x.copy()
        a[i] += h
        b[i] -= h
        up, down = numbers(a), numbers(b)
        for k in base:
            slopes[k][i] = (up[k] - down[k]) / (2 * h)
    return {k: (v, math.sqrt(max(0.0, slopes[k] @ fit.cov @ slopes[k]) + extra.get(k, 0.0) ** 2)) for k, v in base.items()}


def only_usual(fit: Fit) -> bool:
    """The pictures added little to what every swing looks like, so plane and low point say nothing."""
    s = np.sqrt(np.diag(fit.cov))
    return s[7] > 0.6 * RADIUS_M[1] or math.degrees(s[6]) > 0.6 * UPRIGHT_DEG[1]
