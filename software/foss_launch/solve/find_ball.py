"""Finds the ball in a picture, by its round edge. It works without knowing how bright a ball is."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter

RAYS = 72
MIN_SEEN = 0.4
"""Share of the edge that has to be in view. The club hides part of it right after the hit."""


@dataclass(frozen=True)
class Disc:
    at: tuple[float, float]
    radius: float
    seen: float
    """Share of its edge that was found."""
    off: float
    """How far the edge is from a true circle, in pixels."""

    @property
    def sigma(self) -> float:
        """One standard deviation of its middle, in pixels."""
        return max(0.08, 1.4 * self.off / math.sqrt(max(3.0, RAYS * self.seen / 6))) / min(1.0, self.seen / 0.7)


def find_discs(img: np.ndarray, radii: tuple[float, float], most: int = 4, where: np.ndarray | None = None) -> list[Disc]:
    """Bright discs with a radius in this range, best first. `where` limits the search."""
    img = gaussian_filter(img.astype(np.float32), 1.0)
    gy, gx = np.gradient(img)
    size = np.hypot(gx, gy)
    strong = size > max(3.0, 0.25 * np.percentile(size[where] if where is not None and where.any() else size, 99.5))
    if where is not None:
        strong &= where
    y, x = np.nonzero(strong)
    if len(x) < 20:
        return []
    ux, uy = gx[y, x] / size[y, x], gy[y, x] / size[y, x]
    h, w = img.shape
    pad = math.ceil(radii[1]) + 2  # a disc's middle may be just outside the picture
    votes = np.zeros((h + 2 * pad, w + 2 * pad), np.float32)
    # Every bit of edge points at the middle. Votes meet there.
    for r in np.arange(radii[0], radii[1] + 0.5, 1.0):
        cx, cy = np.rint(x + ux * r).astype(int) + pad, np.rint(y + uy * r).astype(int) + pad
        ok = (cx >= 0) & (cx < w + 2 * pad) & (cy >= 0) & (cy < h + 2 * pad)
        votes += np.bincount(cy[ok] * votes.shape[1] + cx[ok], minlength=votes.size).reshape(votes.shape).astype(np.float32) / r
    votes = gaussian_filter(votes, 1.2)
    peaks = np.argwhere((votes == maximum_filter(votes, 9)) & (votes > 0.3 * votes.max()))
    peaks = sorted(peaks, key=lambda p: -votes[tuple(p)])[: 3 * most]
    found: list[Disc] = []
    for py, px in peaks:
        disc = fit_disc(img, (px - pad, py - pad), radii)
        if disc and all(math.dist(disc.at, d.at) > 4 for d in found):
            found.append(disc)
    return sorted(found, key=lambda d: d.off - 2 * d.seen)[:most]


def fit_disc(img: np.ndarray, near: tuple[float, float], radii: tuple[float, float]) -> Disc | None:
    """Follows the edge outward from a guess of the middle, and puts a circle through it."""
    angles = np.arange(RAYS) * 2 * math.pi / RAYS
    cos, sin = np.cos(angles), np.sin(angles)
    at, radius = np.array(near, float), None
    good = np.zeros(RAYS, bool)
    for _ in range(4):
        lo, hi = (0.6 * radii[0], 1.3 * radii[1]) if radius is None else (0.65 * radius, 1.35 * radius)
        r = np.arange(lo, hi, 0.25)
        xs, ys = at[0] + cos[:, None] * r, at[1] + sin[:, None] * r
        light = map_coordinates(img, [ys, xs], order=1, mode="nearest")
        fall = -np.gradient(light, r, axis=1)
        inside = (xs >= 1) & (xs <= img.shape[1] - 2) & (ys >= 1) & (ys <= img.shape[0] - 2)
        fall = np.where(inside, fall, 0)
        k = np.clip(fall.argmax(axis=1), 1, len(r) - 2)
        a, b, c = (fall[np.arange(RAYS), k + j] for j in (-1, 0, 1))
        bend = a - 2 * b + c
        edge = r[k] + 0.25 * np.where(np.abs(bend) > 1e-6, 0.5 * (a - c) / np.where(bend == 0, 1, bend), 0).clip(-1, 1)
        good = b > max(2.0, 0.3 * np.percentile(b, 80))
        if good.sum() < RAYS * MIN_SEEN:
            return None
        px, py = at[0] + cos * edge, at[1] + sin * edge
        if radius is None:
            middle = np.median(edge[good])
            good &= np.abs(edge - middle) < 0.3 * middle
        for _again in range(5):
            if good.sum() < max(8, RAYS * MIN_SEEN * 0.8):
                return None
            rows = np.column_stack([2 * px[good], 2 * py[good], np.ones(good.sum())])
            sol = np.linalg.lstsq(rows, px[good] ** 2 + py[good] ** 2, rcond=None)[0]
            radius = math.sqrt(max(1e-6, sol[2] + sol[0] ** 2 + sol[1] ** 2))
            miss = np.hypot(px - sol[0], py - sol[1]) - radius
            limit = max(0.5, 2.5 * np.median(np.abs(miss[good])) * 1.48)
            good = (np.abs(miss) < limit) & (b > 2.0)
        if math.dist(sol[:2], at) > 0.8 * radii[1] + 3:
            return None
        at = sol[:2]
    seen, off = good.mean(), float(np.sqrt(np.mean(miss[good] ** 2)))
    if seen < MIN_SEEN or off > 0.6 or not radii[0] * 0.85 <= radius <= radii[1] * 1.15:
        return None
    return Disc((float(at[0]), float(at[1])), float(radius), float(seen), off)
