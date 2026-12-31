"""Finds the club head in a picture: what changed since the club wasn't there, without the shaft."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import binary_closing, binary_opening, gaussian_filter, label
from scipy.spatial import ConvexHull

from ..calibration.camera import Camera
from .find_ball import Disc

SHAFT_M = 0.0105
"""Thickest a shaft gets where it meets the head, with some room."""


@dataclass(frozen=True)
class Head:
    at: tuple[float, float]
    """The middle of its outline, from `middle`."""
    outline: np.ndarray
    area: float
    whole: bool
    """No part of it is outside the picture."""


def _round(radius: float) -> np.ndarray:
    n = int(np.ceil(radius))
    y, x = np.mgrid[-n : n + 1, -n : n + 1]
    return x * x + y * y <= radius * radius


def find_head(img: np.ndarray, background: np.ndarray, noise: float, camera: Camera, distance: float, ball: Disc | None = None) -> Head | None:
    """`distance` is about how far away the club is, in meters. It only sets how thick a shaft looks."""
    change = np.abs(gaussian_filter(img.astype(np.float32) - background, 0.8))
    seen = change > max(6.0, 3.5 * noise)
    if seen.sum() < 150:
        return None
    # The edge is where the light is halfway. Any lower, and blur makes the shaft look thick.
    club = seen & (change > 0.45 * np.percentile(change[seen], 60))
    if ball is not None:
        # In front of the resting ball the light may hardly change, because both are bright. So less
        # is enough there, and the ring where they match is filled in.
        y, x = np.mgrid[: img.shape[0], : img.shape[1]]
        over = np.hypot(x - ball.at[0], y - ball.at[1]) < ball.radius + 1.5
        club = np.where(over, seen, club)
        filled = binary_closing(np.pad(club, 8), _round(5))[8:-8, 8:-8]
        club = np.where(over, filled, club)
    seen = club
    thick = camera.f[0] * SHAFT_M / distance
    y0, y1 = np.flatnonzero(seen.any(axis=1))[[0, -1]]
    x0, x1 = np.flatnonzero(seen.any(axis=0))[[0, -1]]
    part = np.pad(seen[y0 : y1 + 1, x0 : x1 + 1], 12)
    head = binary_opening(part, _round(thick / 2 + 1.2))
    names, n = label(head)
    if n == 0:
        return None
    sizes = np.bincount(names.ravel())[1:]
    head = names == 1 + int(sizes.argmax())
    if head.sum() < 150:
        return None
    y, x = np.nonzero(head)
    x, y = x + x0 - 12, y + y0 - 12
    h, w = img.shape
    whole = bool(x.min() > 1 and y.min() > 1 and x.max() < w - 2 and y.max() < h - 2)
    spots = np.column_stack([x, y]).astype(float)
    hull = spots[ConvexHull(spots).vertices]
    return Head(middle(hull), hull, float(head.sum()), whole)


def middle(outline: np.ndarray) -> tuple[float, float]:
    """The Steiner point: the outline's reach in every direction, averaged.

    The middle of the area moves over the head as the head turns, by enough to put path a degree off.
    This one stays on the same spot of a solid head from every side, seen from far away.
    """
    a = np.radians(np.arange(0, 360, 3))
    ways = np.column_stack([np.cos(a), np.sin(a)])
    reach = (outline @ ways.T).max(axis=0)
    x, y = 2 * (reach[:, None] * ways).mean(axis=0)
    return float(x), float(y)
