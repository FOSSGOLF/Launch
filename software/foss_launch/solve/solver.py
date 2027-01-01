"""One shot's pictures in, club and ball numbers out. No network, no clock, no files.

The same pictures and calibration always give the same answer.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy.ndimage import binary_dilation

from ..calibration.camera import BALL_R, Rig
from ..cameras.clip import Clip
from ..metrics import METRICS, Value
from .club_numbers import ball_numbers, club_numbers, only_usual, with_errors
from .find_ball import Disc, find_discs, fit_disc
from .find_club import find_head
from .path import Fit, Spot, ball_places, fit_ball, fit_club

CLUB_S = 0.024
"""How far back before the hit the club is followed. Longer ago it isn't in the picture."""
FLIGHT_S = 0.030
REST_WITHIN_M = 0.25
CALIBRATION_DEG = {
    "launch_angle_vertical": 0.15, "launch_angle_horizontal": 0.15, "club_path_deg": 0.2, "club_angle_deg": 0.2,
    "swing_plane_deg": 0.5, "swing_direction_deg": 0.4, "low_point_in": 0.2,
}
"""What a good calibration may still be off by. Step 7 measures ours."""
CLUB_SPOT_PX = 0.45
"""How well the middle of a head's outline follows the same spot while the head turns."""
ONE_CAMERA = "one camera, with the radar's speed for depth"


@dataclass
class Solved:
    values: dict[str, Value] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    hit: float | None = None
    """First touch, on the cameras' clock."""
    ball_pictures: tuple[int, int] = (0, 0)
    club_pictures: tuple[int, int] = (0, 0)
    ball_stayed: bool = False
    """A practice swing: nothing touched the ball."""
    ball: Fit | None = None
    club: Fit | None = None


def solve(
    rig: Rig, clips: dict[int, Clip], *, hand: str = "right", ball_mps: float | None = None, club_mps: float | None = None,
    putt: bool = False,
) -> Solved:
    """`clips` by camera, 0 or 1. The radar's speeds are only used when one camera has to do."""
    if putt:
        from .putt import solve_putt

        return solve_putt(rig, clips, hand)
    out = Solved()
    clips = {i: c for i, c in clips.items() if len(c.times) >= 6}
    if not clips:
        out.notes.append("no pictures")
        return out
    calm, noise = {}, {}
    for i, c in clips.items():
        first = c.pictures[: max(3, min(8, len(c.times) // 3))].astype(np.float32)
        calm[i] = np.median(first, axis=0)
        noise[i] = float(1.48 * np.median(np.abs(first - calm[i])))
    rest, discs = _resting(rig, calm)
    if rest is None:
        out.notes.append("no resting ball found")
        return out
    one = len(discs) == 1
    clips = {i: clips[i] for i in discs}
    if one and len(rig.cameras) > 1:
        out.notes.append(f"only camera {next(iter(clips)) + 1} saw the ball")

    if not (one and not ball_mps):
        out.ball = _ball(rig, clips, calm, noise, rest, discs, ball_mps, one)
    if out.ball is None:
        out.ball_stayed = all(_still_there(clips[i], d) for i, d in discs.items())
        out.notes.append("the ball stayed where it was" if out.ball_stayed else "couldn't follow the ball")
        return out
    out.hit = float(out.ball.x[3])
    out.ball_pictures = _count(out.ball)
    _keep(out, with_errors(ball_numbers, out.ball, CALIBRATION_DEG), one)

    if not (one and not club_mps):
        out.club = _club(rig, clips, calm, noise, discs, out.hit, hand, club_mps, one)
    if out.club is None:
        out.notes.append("couldn't follow the club")
        return out
    out.club_pictures = _count(out.club)
    if out.club.dropped:
        out.notes.append(f"left out {len(out.club.dropped)} club outlines that didn't fit")
    numbers = with_errors(club_numbers, out.club, CALIBRATION_DEG)
    if only_usual(out.club):
        for name in ("swing_plane_deg", "swing_direction_deg", "low_point_in"):
            numbers.pop(name)
    _keep(out, numbers, one)
    return out


def _count(fit: Fit) -> tuple[int, int]:
    return tuple(sum(s.camera == i for s in fit.used) for i in (0, 1))


def _keep(out: Solved, numbers: dict[str, tuple[float, float]], one: bool, putt: bool = False) -> None:
    for name, (value, error) in numbers.items():
        if not math.isfinite(value + error) or error > (METRICS[name].putt_mark if putt else METRICS[name].pass_mark):
            out.notes.append(f"{name} was too unsure (±{error:.1f})")
            continue
        moment = "first_touch" if METRICS[name].has_moment else None
        out.values[name] = Value(value, "measured", ("one camera" if putt else ONE_CAMERA) if one else "two cameras", error, moment)


def _size(rig: Rig, i: int, at: np.ndarray) -> float:
    return rig.cameras[i].f[0] * BALL_R / float(np.linalg.norm(at - rig.cameras[i].at))


def _resting(rig: Rig, calm: dict[int, np.ndarray]) -> tuple[np.ndarray | None, dict[int, Disc]]:
    """Where the ball lies, and what each camera saw of it."""
    zero = np.zeros(3)
    seen: dict[int, list[Disc]] = {}
    for i, img in calm.items():
        r, px = _size(rig, i, zero), rig.cameras[i].project(zero[None])[0]
        seen[i] = [
            d for d in find_discs(img, (0.85 * r, 1.18 * r))
            if math.dist(d.at, px) < rig.cameras[i].f[0] * REST_WITHIN_M / np.linalg.norm(rig.cameras[i].at)
        ]
    best = None
    if len(seen) == 2:
        for a in seen[0]:
            for b in seen[1]:
                at, gap = rig.triangulate((a.at, b.at))
                if gap < 0.010 and abs(at[2]) < 0.05 and (best is None or gap + a.off + b.off < best[0]):
                    best = (gap + a.off + b.off, at, {0: a, 1: b})
        if best:
            return best[1], best[2]
    # One camera: the ball lies on the mat, so its height is known.
    for i, discs in seen.items():
        for d in discs[:1]:
            ray, eye = rig.cameras[i].rays(d.at)[0], rig.cameras[i].at
            if ray[2] < -1e-3:
                return eye + ray * (-eye[2] / ray[2]), {i: d}
    return None, {}


def _still_there(clip: Clip, disc: Disc) -> bool:
    now = fit_disc(np.median(clip.pictures[-3:].astype(np.float32), axis=0), disc.at, (0.85 * disc.radius, 1.15 * disc.radius))
    return now is not None and math.dist(now.at, disc.at) < 1.0


def _ball(rig, clips, calm, noise, rest, discs, ball_mps, one) -> Fit | None:
    spots: list[Spot] = []
    for i, c in clips.items():
        near = _size(rig, i, rest)
        for img, t in zip(c.pictures, c.times, strict=True):
            change = np.abs(img.astype(np.float32) - calm[i])
            where = change > max(8.0, 4 * noise[i])
            if where.sum() < 60:
                continue
            for d in find_discs(img, (0.5 * near, 1.03 * near), where=binary_dilation(where, iterations=2)):
                if math.dist(d.at, discs[i].at) > 0.35 * near:
                    spots.append(Spot(i, float(t), d.at, d.sigma))
    if len(spots) < 3:
        return None
    speed = (ball_mps, max(0.7, 0.01 * ball_mps)) if ball_mps else None
    best, most = None, 0.0
    for a in range(len(spots)):
        for b in range(a + 1, len(spots)):
            x = _guess(rig, rest, spots[a], spots[b], ball_mps)
            if x is None:
                continue
            fits = _agree(rig, rest, x, spots, 5.0)
            score = len(fits) - 0.1 * sum(m for _, m in fits) / max(1, len(fits))
            if score > most:
                best, most = (x, fits), score
    if best is None:
        return None
    x, fits = best
    for limit in (5.0, 2.5):
        fit = fit_ball(rig, rest, [s for s, _ in fits], x, speed if one else None, least=3)
        if fit is None:
            return None
        x = fit.x
        fits = _agree(rig, rest, x, spots, limit)
    fit = fit_ball(rig, rest, [s for s, _ in fits], x, speed if one else None, least=3)
    # The resting spot has its own error. It moves the start, so it counts for as much as a picture.
    return fit if fit and 8 < np.linalg.norm(fit.x[:3]) < 100 else None


def _guess(rig: Rig, rest, a: Spot, b: Spot, ball_mps: float | None) -> np.ndarray | None:
    """Speed, direction and start from two spots, for a ball that left from `rest`."""
    if abs(a.time - b.time) < 1e-4 and a.camera == b.camera:
        return None
    if a.time > b.time:
        a, b = b, a
    # Each spot says: rest + v (t - t0) lies on this sight line. Two spots, four unknowns, and
    # linear in v and v·t0 once the line's own length is left out.
    rows, right = [], []
    for s in (a, b):
        cam = rig.cameras[s.camera]
        ray = cam.rays(s.at)[0]
        side = np.cross(ray, (0, 0, 1.0))
        side /= np.linalg.norm(side)
        for n in (side, np.cross(ray, side)):
            # n · (rest + v·t − k − eye) = 0, with k = v·t0
            rows.append(np.concatenate([n * (s.time - a.time), -n]))
            right.append(n @ (cam.at - rest))
    # k is along v, so there are only four unknowns. Try speeds, and take the one that fits.
    rows, right = np.array(rows), np.array(right)
    found = None
    for ahead in (np.linspace(0.02, 0.6, 24)):
        # `ahead`: how far forward the ball already was at the first spot.
        ray = rig.cameras[a.camera].rays(a.at)[0]
        eye = rig.cameras[a.camera].at
        if ray[0] < 0.2:
            return None
        pa = eye + ray * ((rest[0] + ahead - eye[0]) / ray[0])
        d = pa - rest
        length = np.linalg.norm(d)
        d = d / length
        # The second spot on the same line from `rest`
        rb, eb = rig.cameras[b.camera].rays(b.at)[0], rig.cameras[b.camera].at
        s, _ = np.linalg.lstsq(np.column_stack([d, -rb]), eb - rest, rcond=None)[0]
        gap = np.linalg.norm(rest + s * d - (eb + rb * (rb @ (rest + s * d - eb))))
        if s <= length * 1.02 or b.time - a.time < 5e-4:
            continue
        speed = (s - length) / (b.time - a.time)
        if not 10 < speed < 95 or gap > 0.03 or d[0] < 0.4 or d[2] < -0.2:
            continue
        cost = gap / 0.003 + (abs(speed - ball_mps) / 1.5 if ball_mps else 0)
        if found is None or cost < found[0]:
            found = (cost, np.append(d * speed, a.time - length / speed))
    return found[1] if found else None


def _agree(rig, rest, x, spots, limit_px) -> list[tuple[Spot, float]]:
    """The best spot of each picture that lies on this flight."""
    after = [s for s in spots if x[3] < s.time < x[3] + FLIGHT_S]
    if not after:
        return []
    places = ball_places(x, rest, np.array([s.time for s in after]))
    best: dict[tuple[int, float], tuple[Spot, float]] = {}
    for s, p in zip(after, places, strict=True):
        miss = math.dist(rig.cameras[s.camera].project(p[None])[0], s.at)
        key = (s.camera, s.time)
        if miss < limit_px and (key not in best or miss < best[key][1]):
            best[key] = (s, miss)
    return list(best.values())


def _club(rig, clips, calm, noise, discs, hit, hand, club_mps, one) -> Fit | None:
    spots: list[Spot] = []
    guess = club_mps or 38.0
    for i, c in clips.items():
        eye = rig.cameras[i].at
        for img, t in zip(c.pictures, c.times, strict=True):
            if not hit - CLUB_S < t < hit - 2e-5:
                continue
            away = max(0.6, -eye[0] - guess * (hit - t))
            head = find_head(img, calm[i], noise[i], rig.cameras[i], away, discs[i])
            if head and head.whole:
                spots.append(Spot(i, float(t), head.at, CLUB_SPOT_PX))
    if len(spots) < (4 if one else 5):
        return None
    start = np.array([-0.03, 0.0, 0.01, guess, 0.0, -1.0])
    speed = (club_mps, max(0.7, 0.015 * club_mps)) if club_mps else None
    fit = fit_club(rig, spots, hit, start, hand, speed if one else None, least=4 if one else 5)
    if fit is None or not 8 < np.linalg.norm(fit.x[3:6]) < 75:
        return None
    if not one and min(_count(fit)) < 2:
        return None
    return fit
