"""The target line and hitting zone, drawn into each camera's picture from one stored angle.

Both pictures always agree, because the line is a real line on the mat that each camera's
calibration puts in its own picture.
"""

from __future__ import annotations

import math

import numpy as np

from .camera import BALL_R, FULL, Rig

ZONE_AHEAD, ZONE_BEHIND, ZONE_SIDE = 0.10, 0.10, 0.10
"""Half sizes of the hitting zone. To tune in step 8, once the radar's own limits are measured."""
LINE = (-0.35, 1.2)
"""How far behind and ahead of the ball the line is drawn."""


def line_on_mat(target_line_deg: float, start: tuple[float, float] = (0.0, 0.0)) -> np.ndarray:
    along = np.linspace(*LINE, 24)
    a = math.radians(target_line_deg)
    return np.column_stack([start[0] + along * math.cos(a), start[1] + along * math.sin(a), np.full(24, -BALL_R)])


def zone_on_mat(target_line_deg: float) -> np.ndarray:
    a = math.radians(target_line_deg)
    turn = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    corners = np.array([(-ZONE_BEHIND, -ZONE_SIDE), (ZONE_AHEAD, -ZONE_SIDE), (ZONE_AHEAD, ZONE_SIDE), (-ZONE_BEHIND, ZONE_SIDE)])
    return np.column_stack([corners @ turn.T, np.full(4, -BALL_R)])


def overlay(rig: Rig, target_line_deg: float, ball: np.ndarray | None) -> list[dict]:
    """What to draw over each picture, in its own 640 x 400 pixels."""
    start = (float(ball[0]), float(ball[1])) if ball is not None else (0.0, 0.0)
    out = []
    for camera in rig.cameras:
        def pixels(points, camera=camera):
            uv = camera.project(points, strip=False)
            return [[round(float(u), 1), round(float(v), 1)] for u, v in uv if math.isfinite(u) and math.isfinite(v)]

        out.append({
            "size": list(FULL), "line": pixels(line_on_mat(target_line_deg, start)),
            "zone": pixels(zone_on_mat(target_line_deg)),
            "ball": (pixels(ball[None]) or [None])[0] if ball is not None else None,
            "ball_px": round(camera.f[0] * BALL_R / float(np.linalg.norm(ball - camera.at)), 1) if ball is not None else None,
        })
    return out


def angle_through(rig: Rig, camera: int, pixel: tuple[float, float], ball: np.ndarray | None) -> float | None:
    """The target line that passes through this spot in the picture, when it's dragged there."""
    c = rig.cameras[camera]
    d = c.rays(np.array([pixel]), strip=False)[0]
    x0, y0 = (float(ball[0]), float(ball[1])) if ball is not None else (0.0, 0.0)
    if d[2] < -1e-3:
        s = (-BALL_R - c.at[2]) / d[2]
        x, y = (c.at + s * d)[:2]
    else:
        # Above the horizon there's no mat, so only the direction counts: far away along the ray.
        x, y = (c.at + 200 * d)[:2]
    if x - x0 < 0.1:
        return None  # beside or behind the ball gives no useful direction
    return math.degrees(math.atan2(y - y0, x - x0))


def ball_place(ball: np.ndarray | None, target_line_deg: float = 0.0) -> str:
    """`none`, `in_zone`, `too_close`, `too_far` or `outside`, seen from the unit."""
    if ball is None:
        return "none"
    a = math.radians(target_line_deg)
    along = ball[0] * math.cos(a) + ball[1] * math.sin(a)
    side = -ball[0] * math.sin(a) + ball[1] * math.cos(a)
    if abs(side) > ZONE_SIDE:
        return "outside"
    return "too_close" if along < -ZONE_BEHIND else "too_far" if along > ZONE_AHEAD else "in_zone"
