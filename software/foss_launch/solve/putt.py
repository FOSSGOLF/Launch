"""A putt, from the cameras alone. The radars can't help: OpenFlight drops everything under 15 mph.

The ball stays on the floor, which makes up for it being slow: where it is in a picture says how far
away it is, even for one camera. The putter hides part of the ball until the ball has run ahead, so
the ball is followed for longer than in a full swing.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter1d, map_coordinates

from ..calibration.camera import BALL_R, Rig
from ..cameras.clip import Clip
from . import putt_distance
from .club_numbers import with_errors
from .find_ball import Disc, find_discs, fit_disc
from .find_club import find_head
from .path import Fit, Spot, _misses, _solve
from .solver import Solved, _count, _keep, _resting

MPH = 1 / 0.44704
ROLL_S = 0.55
"""How long the ball is followed."""
STROKE_S = 0.2
"""How far back before the hit the putter is followed."""
PUTTER_SPOT_PX = 0.45
SPEEDS_MPS = (0.25, 8.0)
SLIDES = (putt_distance.SLIDES, 1.5)
"""m/s² the ball loses at first, sliding on the mat: what's usual, and how much it varies."""
ROLLS = (0.6, 0.25)
"""The same, once it rolls."""
KEEPS = (putt_distance.KEEPS, 0.04)
"""The share of its first speed a ball has left when it starts to roll: 5/7, or more if it was hit with topspin."""
EVERY_S = 0.011
"""Pictures closer together than this add time and not much else."""
SLOPE_DEG = 0.5
"""How much the mat may rise or fall away from the unit's own level."""
STROKE = ((0.0, 2.0), (5.0, 1.5), (0.0, 0.5), (0.8, 0.5))
"""A putter swings like a pendulum. What's usual, and how much it varies: m/s² it's still gaining at the
ball, how quickly it swings (radians a second), and how much its path curves sideways and up (1/m)."""
TOP = np.radians(np.arange(-165, -14, 5))
"""The part of a ball's edge the putter never covers, seen from behind."""
CALIBRATION = {"ball_speed_mph": 0.015, "club_speed_mph": 0.02}
"""The share of a speed that a good calibration may still be off by."""
CALIBRATION_DEG = {"launch_angle_horizontal": 0.15, "club_path_deg": 0.2, "club_angle_deg": 0.2}
FACE_SHARE = 0.87
"""A putt starts about this much where the face points, and the rest where the putter was going."""
FACE_DEG = 1.0
"""How far off the face can be when it's worked out that way."""
HEAD_MM = 1.5
"""How far the middle of a putter's outline can be from the middle of its face. The check shows what's true of the owner's."""
FACE_MM = 65.0
"""No putter's face reaches farther from its middle."""


USUAL = (0.0, SLIDES[0], ROLLS[0], KEEPS[0])


def rolled(x: np.ndarray, rest: np.ndarray, times: np.ndarray) -> np.ndarray:
    """x: speed, direction (radians, plus is right), when it left, the mat's slope, how fast it slows while
    sliding and while rolling, and the share of its speed it keeps."""
    speed, slides, rolls = max(1e-3, x[0]), max(0.1, x[4]), max(0.05, x[5])
    dt = np.maximum(times - x[2], 0)
    until = speed * (1 - min(x[6], 0.99)) / slides
    a = np.minimum(dt, until)
    left = speed - slides * until
    b = np.clip(dt - until, 0, left / rolls)
    gone = speed * a - slides / 2 * a**2 + left * b - rolls / 2 * b**2
    return rest + gone[:, None] * np.array([math.cos(x[1]), math.sin(x[1]), x[3]])


def stroke(x: np.ndarray, times: np.ndarray) -> np.ndarray:
    """x: place at the hit (3), speed, path and attack angle (radians), and the four in STROKE."""
    along = x[3] / x[7] * np.sin(x[7] * times) + x[6] / 2 * times**2
    ahead = np.array([math.cos(x[4]), math.sin(x[4]), 0])
    side = np.array([-ahead[1], ahead[0], 0])
    up = along * math.tan(x[5]) + x[9] / 2 * along**2
    return x[:3] + along[:, None] * ahead + (x[8] / 2 * along**2)[:, None] * side + up[:, None] * np.array([0, 0, 1.0])


def follow_ball(rig: Rig, clips: dict[int, Clip], empty: dict[int, np.ndarray], noise: dict[int, float], first: dict[int, np.ndarray], rest: np.ndarray, discs: dict[int, Disc]) -> Fit | None:
    spots = []
    for i, c in clips.items():
        near = discs[i].radius
        for img, t in _thinned(c):
            where = np.abs(img.astype(np.float32) - empty[i]) > max(8.0, 4 * noise[i])
            if where.sum() < 60:
                continue
            for d in find_discs(img, (0.45 * near, 1.03 * near), where=binary_dilation(where, iterations=2)):
                # Straight ahead and on the floor means higher up in the picture, and smaller.
                if discs[i].at[1] - d.at[1] > 2.0 and d.radius < near * 1.02:
                    spots.append(Spot(i, float(t), d.at, d.sigma))
    if len(spots) < 5:
        return None
    places = [_on_floor(rig, rest, s) for s in spots]
    best, most = None, 4
    step = max(1, len(spots) // 25)
    for a, pa in list(enumerate(places))[::step]:
        for b, pb in list(enumerate(places))[::step]:
            dt = spots[b].time - spots[a].time
            if dt < 0.03 or pa is None or pb is None:
                continue
            go = pb - pa
            speed = math.hypot(go[0], go[1]) / dt
            way = math.atan2(go[1], go[0])
            off = pa - rest
            # It has to come from where the ball lay.
            if not SPEEDS_MPS[0] < speed < SPEEDS_MPS[1] or abs(way) > 0.6 or abs(off[1] * math.cos(way) - off[0] * math.sin(way)) > 0.02:
                continue
            for at_first in (speed, speed / KEEPS[0]):  # seen while it slid, or once it rolled
                x = np.array([at_first, way, 0.0, *USUAL])
                took = np.linspace(0, 1, 200)
                x[2] = spots[a].time - np.interp(math.hypot(off[0], off[1]), rolled(x, np.zeros(3), took)[:, 0] / math.cos(way), took)
                fits = _agree(rig, rest, x, spots, 6.0)
                if len(fits) > most:
                    best, most = (x, fits), len(fits)
    if best is None:
        return None
    x, fits = best
    fit = None
    for limit in (4.0, 2.0, 2.0):
        fit = _fit_ball(rig, rest, fits, x)
        if fit is None:
            return None
        x = fit.x
        fits = _agree(rig, rest, x, spots, limit)
    # Now that it's known where to look, the top of its edge is enough. That also shows the first
    # moments, with the putter still in the way, and they say most about speed.
    for _ in range(3):
        fit = _fit_ball(rig, rest, _tops(rig, clips, first, rest, x), np.append(x[:3], USUAL))
        if fit is None:
            return None
        x = fit.x
    return fit if SPEEDS_MPS[0] < fit.x[0] < SPEEDS_MPS[1] else None


def _thinned(c: Clip):
    last = -math.inf
    for img, t in zip(c.pictures, c.times, strict=True):
        if t - last >= EVERY_S:
            last = t
            yield img, t


def _on_floor(rig: Rig, rest: np.ndarray, s: Spot) -> np.ndarray | None:
    ray, eye = rig.cameras[s.camera].rays(s.at)[0], rig.cameras[s.camera].at
    return eye + ray * ((rest[2] - eye[2]) / ray[2]) if ray[2] < -1e-3 else None


def _agree(rig: Rig, rest: np.ndarray, x: np.ndarray, spots: list[Spot], limit_px: float) -> list[Spot]:
    """The best spot of each picture that lies on this roll."""
    after = [s for s in spots if x[2] < s.time < x[2] + ROLL_S]
    if not after:
        return []
    best: dict[tuple[int, float], tuple[float, Spot]] = {}
    places = rolled(x, rest, np.array([s.time for s in after]))
    for s, *uv in zip(after, *(c.project(places) for c in rig.cameras), strict=True):
        miss = math.dist(uv[s.camera], s.at)
        if miss < limit_px and miss < best.get((s.camera, s.time), (math.inf,))[0]:
            best[s.camera, s.time] = (miss, s)
    return [s for _, s in best.values()]


def _tops(rig: Rig, clips: dict[int, Clip], first: dict[int, np.ndarray], rest: np.ndarray, x: np.ndarray) -> list[Spot]:
    spots = []
    for i, c in clips.items():
        cam = rig.cameras[i]

        def look(img, place, cam=cam):
            at = cam.project(place[None])[0]
            found = _top(img, at, cam.f[0] * BALL_R / float(np.linalg.norm(place - cam.at)))
            return None if found is None else (found[0] - at, at, found[1])

        # The same look at the resting ball says what blur does to a top edge, and that comes off.
        usual = look(first[i], rest)
        if usual is None:
            continue
        near = [(img, t) for img, t in _thinned(c) if x[2] - 0.03 < t < x[2] + ROLL_S]
        for (img, t), place in zip(near, rolled(x, rest, np.array([t for _, t in near])), strict=True):
            if got := look(img.astype(np.float32), place):
                spots.append(Spot(i, float(t), tuple(got[1] + got[0] - usual[0]), got[2]))
    return spots


def _top(img: np.ndarray, at: np.ndarray, radius: float) -> tuple[np.ndarray, float] | None:
    """(the ball's middle, its standard deviation), from its upper edge and the size it must have."""
    cos, sin = np.cos(TOP), np.sin(TOP)
    at = np.array(at, float)
    for reach in (5.0, 3.0, 2.0):
        r = np.arange(radius - reach, radius + reach, 0.25)
        xs, ys = at[0] + cos[:, None] * r, at[1] + sin[:, None] * r
        if xs.min() < 1 or ys.min() < 1 or xs.max() > img.shape[1] - 2 or ys.max() > img.shape[0] - 2:
            return None
        light = gaussian_filter1d(map_coordinates(img, [ys, xs], order=1), 2, axis=1)
        fall = -np.gradient(light, r, axis=1)
        k = np.clip(fall.argmax(axis=1), 1, len(r) - 2)
        a, b, c = (fall[np.arange(len(TOP)), k + j] for j in (-1, 0, 1))
        bend = np.minimum(a - 2 * b + c, -1e-6)
        edge = r[k] + 0.25 * np.clip(0.5 * (a - c) / bend, -1, 1) - radius
        good = b > max(2.0, 0.4 * np.percentile(b, 75))
        for _ in range(4):
            if good.sum() < 24:  # a putter that hides even the top has a straight edge
                return None
            rows = np.column_stack([cos, sin])
            move = np.linalg.lstsq(rows[good], edge[good], rcond=None)[0]
            miss = edge - rows @ move
            good = (b > 2.0) & (np.abs(miss) < max(0.4, 2.5 * 1.48 * np.median(np.abs(miss[good]))))
        at = at + move
    off = float(np.sqrt(np.mean(miss[good] ** 2)))
    return at, max(0.08, 2.5 * off / math.sqrt(good.sum()))


def _fit_ball(rig: Rig, rest: np.ndarray, spots: list[Spot], start: np.ndarray) -> Fit | None:
    def residual(x, used):
        miss = _misses(rig.cameras, rolled(x, rest, np.array([s.time for s in used])), used)
        usual = [(v - u) / s for v, (u, s) in zip(x[4:], (SLIDES, ROLLS, KEEPS), strict=True)]
        return np.concatenate([miss, [x[3] / math.radians(SLOPE_DEG)], usual])

    return _solve(residual, start, spots, 1.0, 5, np.array([1, 0.05, 0.01, 0.01, 1, 0.3, 0.05]))


def follow_putter(rig: Rig, clips: dict[int, Clip], empty: dict[int, np.ndarray], noise: dict[int, float], discs: dict[int, Disc], hit: float, guess: float) -> Fit | None:
    spots = []
    for i, c in clips.items():
        eye = rig.cameras[i].at
        for img, t in zip(c.pictures, c.times, strict=True):
            if not hit - STROKE_S < t < hit - 1e-4:
                continue
            head = find_head(img, empty[i], noise[i], rig.cameras[i], max(0.6, -eye[0] - guess * (hit - t)), discs[i])
            if head and head.whole:
                spots.append(Spot(i, float(t), head.at, PUTTER_SPOT_PX))
    if len({s.camera for s in spots}) < 2 or len(spots) < 8:
        return None  # one camera can't tell a putter that's rising from one that's going away

    def residual(x, used):
        miss = _misses(rig.cameras, stroke(x, np.array([s.time for s in used]) - hit), used)
        return np.append(miss, [(v - u) / s for v, (u, s) in zip(x[6:], STROKE, strict=True)])

    start = np.array([-0.04, 0, 0, guess, 0, 0, *(u for u, _ in STROKE)])
    fit = _solve(residual, start, spots, 2.0, 8, np.array([0.01, 0.01, 0.01, 1, 0.1, 0.1, 2, 1, 0.5, 0.5]))
    return fit if fit and SPEEDS_MPS[0] / 2 < fit.x[3] < SPEEDS_MPS[1] else None


def ball_numbers(x: np.ndarray) -> dict[str, float]:
    return {"ball_speed_mph": x[0] * MPH, "launch_angle_horizontal": math.degrees(x[1])}


def putter_numbers(x: np.ndarray) -> dict[str, float]:
    return {"club_speed_mph": x[3] / math.cos(x[5]) * MPH, "club_path_deg": math.degrees(x[4]), "club_angle_deg": math.degrees(x[5])}


def toe_side(ball: np.ndarray, rest: np.ndarray, putter: Fit, hand: str) -> tuple[float, float] | None:
    """(where on the face it was hit in mm from the middle, plus toward the toe; its standard deviation).

    The cameras look from behind, so they see both ends of the putter but never its face. The middle of
    the head can be a good way behind the face, so which way it points matters too. How high the ball was
    hit isn't worked out: seen from behind, a little higher looks the same as a little farther away.
    """
    face = ball[1] + (1 - FACE_SHARE) / FACE_SHARE * (ball[1] - putter.x[4])
    ahead, right = (rest - putter.x[:3])[:2] * 1000
    side = (right * math.cos(face) - ahead * math.sin(face)) * (1 if hand == "right" else -1)
    if abs(side) > FACE_MM:
        return None
    return side, math.hypot(1000 * math.sqrt(putter.cov[1, 1]), ahead * math.radians(FACE_DEG), HEAD_MM)


def solve_putt(rig: Rig, clips: dict[int, Clip], hand: str = "right") -> Solved:
    """The first picture of each clip is of the resting ball, from before the putter was put down."""
    out = Solved()
    clips = {i: c for i, c in clips.items() if len(c.times) >= 20}
    if not clips:
        out.notes.append("no pictures")
        return out
    first = {i: c.pictures[0].astype(np.float32) for i, c in clips.items()}
    rest, discs = _resting(rig, first)
    if rest is None:
        out.notes.append("no resting ball found")
        return out
    clips = {i: clips[i] for i in discs}
    one = len(clips) == 1
    if one and len(rig.cameras) > 1:
        out.notes.append(f"only camera {next(iter(clips)) + 1} saw the ball")
    empty, with_ball = _backgrounds(clips, first, discs)
    noise = {i: float(1.48 * np.median(np.abs(c.pictures[1:6] - empty[i]))) for i, c in clips.items()}
    out.ball = follow_ball(rig, clips, empty, noise, first, rest, discs)
    if out.ball is None:
        out.ball_stayed = all(_still_there(clips[i], d) for i, d in discs.items())
        out.notes.append("the ball stayed where it was" if out.ball_stayed else "couldn't follow the ball")
        return out
    out.hit, speed = float(out.ball.x[2]), float(out.ball.x[0])
    out.ball_pictures = _count(out.ball)
    _keep(out, _with_shares(with_errors(ball_numbers, out.ball, CALIBRATION_DEG)), one, putt=True)
    out.club = follow_putter(rig, clips, with_ball, noise, discs, out.hit, speed / 1.6)
    if out.club is None:
        out.notes.append("couldn't follow the putter")
        return out
    out.club_pictures = _count(out.club)
    _keep(out, _with_shares(with_errors(putter_numbers, out.club, CALIBRATION_DEG)), one, putt=True)
    if side := toe_side(out.ball.x, rest, out.club, hand):
        _keep(out, {"impact_side_mm": side}, one, putt=True)
    return out


def _with_shares(numbers: dict[str, tuple[float, float]]) -> dict[str, tuple[float, float]]:
    return {n: (v, math.hypot(e, CALIBRATION.get(n, 0.0) * v)) for n, (v, e) in numbers.items()}


def _backgrounds(clips: dict[int, Clip], first: dict[int, np.ndarray], discs: dict[int, Disc]) -> tuple[dict, dict]:
    """Without ball and putter, and with the ball back in its place. Neither stays anywhere for half the clip."""
    empty, with_ball = {}, {}
    for i, c in clips.items():
        empty[i] = np.median(c.pictures[::3], axis=0).astype(np.float32)
        y, x = np.mgrid[: empty[i].shape[0], : empty[i].shape[1]]
        ball = np.hypot(x - discs[i].at[0], y - discs[i].at[1]) < discs[i].radius + 2
        with_ball[i] = np.where(ball, first[i], empty[i])
    return empty, with_ball


def _still_there(clip: Clip, disc: Disc) -> bool:
    now = fit_disc(np.median(clip.pictures[-5:].astype(np.float32), axis=0), disc.at, (0.85 * disc.radius, 1.15 * disc.radius))
    return now is not None and math.dist(now.at, disc.at) < 1.0
