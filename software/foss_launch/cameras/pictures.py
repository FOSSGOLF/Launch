"""Computer-made pictures of a ball, a club and a mat, as the two cameras would see them.

Used by the pretend cameras and to test the camera math. The shapes are simple solids, so this shows
whether the math works, not whether real clubs look like this.
"""

from __future__ import annotations

import math
import struct
import zlib
from dataclasses import dataclass, replace

import numpy as np

from ..calibration.camera import BALL_R, FULL, STRIP, Camera
from .clip import Clip

SHAFT_R = 0.0048
FINE = 3
"""Each pixel is made from this many by this many."""


@dataclass(frozen=True)
class Head:
    """A club head as a cloud of corners. Its outline is their hull. x forward, y right, z up."""

    corners: np.ndarray
    hosel: tuple[float, float, float]
    lie_deg: float
    brightness: float


def _ellipsoid(deep, wide, high, n=12):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rows = [
        np.column_stack([deep / 2 * math.cos(e) * np.cos(a), wide / 2 * math.cos(e) * np.sin(a), np.full(n, high / 2 * math.sin(e))])
        for e in np.linspace(-1.35, 1.35, 7)
    ]
    return np.vstack(rows)


def _blade(length, heel_high, toe_high, sole, loft_deg):
    lean = math.tan(math.radians(loft_deg))
    pts = []
    for y, high in ((-length / 2, heel_high), (length * 0.3, toe_high), (length / 2, toe_high * 0.75)):
        for z in (0, high):
            for thick in (0.0, sole if z == 0 else 0.004):
                pts.append((-z * lean - thick, y, z - 0.021))
    return np.array(pts)


def _box(deep, wide, high):
    """A mallet: square at the face, narrower at the back."""
    return np.array([(x, y * s, z - 0.021) for x, s in ((0.0, 1.0), (-deep, 0.7)) for y in (-wide / 2, wide / 2) for z in (0.0, high)])


HEADS = {
    "driver": Head(_ellipsoid(0.105, 0.118, 0.060) + (-0.0525, 0, 0.012), (-0.02, -0.048, 0.035), 58, 150),
    "woods": Head(_ellipsoid(0.075, 0.095, 0.040) + (-0.0375, 0, 0.0), (-0.012, -0.040, 0.022), 58, 150),
    "irons": Head(_blade(0.078, 0.032, 0.055, 0.020, 33), (-0.006, -0.040, 0.014), 62, 185),
    "wedges": Head(_blade(0.080, 0.034, 0.062, 0.024, 54), (-0.008, -0.041, 0.014), 64, 185),
    "putter": Head(_blade(0.110, 0.025, 0.027, 0.020, 3), (-0.008, -0.045, 0.006), 70, 170),
    "mallet": Head(_box(0.085, 0.095, 0.027), (-0.030, -0.030, 0.006), 70, 120),
}


@dataclass(frozen=True)
class Swing:
    """One hit. The moment of first touch is zero, and the head's middle then touches the ball."""

    club: str = "irons"
    club_mps: float = 39.0
    path_deg: float = 0.0
    attack_deg: float = -4.0
    plane_deg: float = 60.0
    radius_m: float = 1.6
    closing_deg_s: float = 2200.0
    face_deg: float = 0.0
    lean_deg: float = 0.0
    side_m: float = 0.0
    """Where the ball sits on the face: plus toward the toe."""
    ball_mps: float = 53.0
    launch_deg: float = 17.0
    direction_deg: float = 0.0
    spin_rpm: float = 6500.0
    hand: str = "right"

    def direction(self) -> np.ndarray:
        a, p = math.radians(self.attack_deg), math.radians(self.path_deg)
        return np.array([math.cos(a) * math.cos(p), math.cos(a) * math.sin(p), math.sin(a)])

    def toward_hub(self) -> np.ndarray:
        """Across the direction of travel, inside the swing plane, toward the golfer's hands."""
        d = self.direction()
        s = -1.0 if self.hand == "right" else 1.0  # a right-hander stands on the left
        lean = math.radians(self.plane_deg)
        raw = np.array([0.0, s * math.cos(lean), math.sin(lean)])
        u = raw - d * (raw @ d)
        return u / np.linalg.norm(u)

    def head_at(self, t: float, slows: bool = True) -> tuple[np.ndarray, np.ndarray]:
        """(middle of the face, rotation) at this time. Slows a little after the hit."""
        d, u = self.direction(), self.toward_hub()
        if t > 0 and slows:
            t = t * 0.8
        turn = self.club_mps * t / self.radius_m
        at = self.radius_m * (math.sin(turn) * d + (1 - math.cos(turn)) * u)
        axis = np.cross(d, u)
        r = _about(axis, turn) @ _about(np.array([0, 0, 1.0]), math.radians(self.face_deg + (1 if self.hand == "left" else -1) * self.closing_deg_s * t)) @ _about(np.array([0, 1.0, 0]), math.radians(self.lean_deg))
        start = np.array([-BALL_R - 0.0005, 0, 0]) - r @ np.array([0, self.side_m if self.hand == "right" else -self.side_m, 0])
        return start + at, r

    def middle_at(self, t: float) -> np.ndarray:
        """The middle of the whole head, as if there was no ball to slow it down."""
        from scipy.spatial import Delaunay

        head = HEADS[self.club].corners * (1, 1 if self.hand == "right" else -1, 1)
        solid = Delaunay(head, qhull_options="QJ")
        parts = head[solid.simplices]
        size = np.abs(np.linalg.det(parts[:, 1:] - parts[:, :1]))
        at, r = self.head_at(t, slows=False)
        return at + r @ (parts.mean(axis=1) * size[:, None]).sum(axis=0) / size.sum()

    def truth(self) -> dict[str, float]:
        """What a perfect launch monitor would say. Club numbers follow the middle of the head, as
        TrackMan defines them, so they differ a little from `path_deg`, which is the face's."""
        h = 5e-4
        a, b, c = (self.middle_at(t) for t in (-h, 0.0, h))
        v, bend = (c - a) / (2 * h), (a - 2 * b + c) / h**2
        across = bend - v * (bend @ v) / (v @ v)
        flat = np.cross(v, across)
        flat = flat / np.linalg.norm(flat) * (1 if flat[2] >= 0 else -1)
        along = np.cross(flat, (0, 0, 1.0))
        along = along * (1 if along[0] > 0 else -1)
        ahead = np.arange(-0.012, 0.012, 1e-4)
        low = min(ahead, key=lambda t: self.middle_at(t)[2])
        return {
            "launch_angle_vertical": self.launch_deg, "launch_angle_horizontal": self.direction_deg,
            "club_path_deg": math.degrees(math.atan2(v[1], v[0])),
            "club_angle_deg": math.degrees(math.atan2(v[2], math.hypot(v[0], v[1]))),
            "swing_plane_deg": math.degrees(math.acos(abs(flat[2]))),
            "swing_direction_deg": math.degrees(math.atan2(along[1], along[0])),
            "low_point_in": float(self.middle_at(low)[0] - b[0]) / 0.0254,
            "ball_mps": self.ball_mps, "club_mps": float(np.linalg.norm(v)),
        }

    def ball_at(self, t: float) -> np.ndarray:
        if t <= 0:
            return np.zeros(3)
        up, side = math.radians(self.launch_deg), math.radians(self.direction_deg)
        v = self.ball_mps * np.array([math.cos(up) * math.cos(side), math.cos(up) * math.sin(side), math.sin(up)])
        return v * t + np.array([0, 0, -4.9]) * t * t


@dataclass(frozen=True)
class Putt:
    """One putt, flat on the ground. The moment of first touch is zero."""

    club: str = "putter"
    club_mps: float = 1.3
    path_deg: float = 0.0
    attack_deg: float = 1.0
    face_deg: float = 0.0
    ball_mps: float = 2.1
    direction_deg: float = 0.0
    slope_deg: float = 0.0
    """How much the floor rises away from the unit, which the camera math isn't told."""
    hand: str = "right"
    side_m: float = 0.0
    """Where on the face the ball is hit: plus toward the toe."""
    high_m: float = 0.0
    """The same, up from the middle of the face."""

    DOWN_S = 0.30
    """From the top of the backswing to the ball."""
    slides: float = 3.0
    rolls: float = 0.55
    """m/s² lost while the ball slides, and once it rolls."""
    keeps: float = 5 / 7
    """The share of its speed it has left when it starts to roll."""

    def head_at(self, t: float) -> tuple[np.ndarray, np.ndarray]:
        """(middle of the face, rotation). It swings like a pendulum, slows when it hits the ball, and holds the finish."""
        rate = math.pi / 2 / self.DOWN_S
        t = max(-self.DOWN_S, min(self.DOWN_S, t))
        along = (self.club_mps if t < 0 else 0.8 * self.club_mps) / rate * math.sin(rate * t)
        side = -1.0 if self.hand == "right" else 1.0
        inside = side * along * along / (2 * 3.0)
        rise = along * math.tan(math.radians(self.attack_deg)) + along * along / (2 * 1.2)
        a = math.radians(self.path_deg)
        at = np.array([along * math.cos(a) - inside * math.sin(a), along * math.sin(a) + inside * math.cos(a), rise])
        up = np.array([0, 0, 1.0])
        start = _about(up, math.radians(self.face_deg)) @ np.array([-BALL_R - 0.0005, side * self.side_m, -self.high_m])
        return at + start, _about(up, math.radians(self.face_deg) + side * along / 3.0)

    def ball_at(self, t: float) -> np.ndarray:
        if t <= 0:
            return np.zeros(3)
        until = self.ball_mps * (1 - self.keeps) / self.slides
        s = min(t, until)
        gone = self.ball_mps * s - self.slides * s * s / 2
        if t > until:
            v = self.ball_mps * self.keeps
            s = min(t - until, v / self.rolls)
            gone += v * s - self.rolls * s * s / 2
        a = math.radians(self.direction_deg)
        return gone * np.array([math.cos(a), math.sin(a), math.tan(math.radians(self.slope_deg))])

    def truth(self) -> dict[str, float]:
        """Club numbers follow the middle of the head, as for a full swing."""
        h, mid = 5e-4, HEADS[self.club].corners.mean(axis=0) * (1, 1 if self.hand == "right" else -1, 1)
        a, b = (at + r @ mid for at, r in (self.head_at(-h), self.head_at(-1e-9)))
        v = (b - a) / h
        return {
            "ball_speed_mph": self.ball_mps / 0.44704, "club_speed_mph": float(np.linalg.norm(v)) / 0.44704,
            "launch_angle_horizontal": self.direction_deg, "club_path_deg": math.degrees(math.atan2(v[1], v[0])),
            "club_angle_deg": math.degrees(math.atan2(v[2], math.hypot(v[0], v[1]))), "impact_side_mm": self.side_m * 1000,
        }


@dataclass(frozen=True)
class Look:
    """How good the pictures are."""

    exposure_s: float = 60e-6
    noise: float = 5.0
    blur_px: float = 0.7
    """The lens."""
    background: float = 45.0
    ball_brightness: float = 215.0
    ball_there: bool = True
    club_there: bool = True
    stick_deg: float | None = None
    """An alignment stick on the mat in front of the ball, at this angle."""


def picture(camera: Camera, t: float, swing: Swing | None, look: Look, rng: np.random.Generator, size=STRIP, ball: np.ndarray | None = None) -> np.ndarray:
    """One 8-bit picture whose exposure is centered on `t`. `ball` moves a resting ball off zero."""
    strip = size == STRIP
    w, h = size
    out = _mat(camera, size, look)
    if look.stick_deg is not None:
        a = math.radians(look.stick_deg)
        d = np.array([math.cos(a), math.sin(a), 0])
        _shape(out, _tube(camera, np.array([0.15, 0, -0.017]), np.array([0.15, 0, -0.017]) + d * 1.1, 0.004, strip), 200.0)
    # Nothing blurs at putting speed, or with nothing moving.
    moments = np.linspace(-0.5, 0.5, 5) * look.exposure_s + t if isinstance(swing, Swing) else [t]
    layers = np.zeros((h, w))
    for m in moments:
        one = out.copy()
        _ball(one, camera, swing.ball_at(m) if swing else np.zeros(3) if ball is None else ball, look, strip)
        if swing and look.club_there:
            _club(one, camera, swing, m, strip)
        layers += one
    out = layers / len(moments)
    if look.blur_px:
        from scipy.ndimage import gaussian_filter

        out = gaussian_filter(out, look.blur_px)
    return _noisy(out, look, rng)


def _noisy(out: np.ndarray, look: Look, rng: np.random.Generator) -> np.ndarray:
    out = out + rng.normal(0, 1, out.shape) * look.noise * np.sqrt(np.maximum(out, 10) / 100)
    return np.clip(out, 0, 255).astype(np.uint8)


def _mat(camera: Camera, size, look: Look) -> np.ndarray:
    w, h = size
    v = np.arange(h)[:, None] + (0 if size == FULL else (FULL[1] - STRIP[1]) // 2)
    u = np.arange(w)[None, :]
    base = look.background * (0.55 + 0.6 * v / FULL[1])
    return base + 3 * np.sin(u * 0.9 + v * 0.35) * np.cos(v * 1.3) + np.zeros((h, w))


def _ball(img, camera, at, look, strip):
    if not look.ball_there:
        return
    uv = camera.project(at[None], strip)[0]
    if not np.isfinite(uv).all():
        return
    r = camera.f[0] * BALL_R / float(np.linalg.norm(at - camera.at))

    def shade(x, y):
        rr = np.hypot(x - uv[0], y - uv[1]) / r
        return rr <= 1, look.ball_brightness * (1 - 0.35 * np.minimum(rr, 1) ** 2)

    _fine(img, uv[0] - r, uv[0] + r, uv[1] - r, uv[1] + r, shade)


def _club(img, camera, swing, t, strip):
    head = HEADS[swing.club]
    at, r = swing.head_at(t)
    mirror = np.array([1, 1 if swing.hand == "right" else -1, 1.0])
    corners = (head.corners * mirror) @ r.T + at
    hosel = r @ (np.array(head.hosel) * mirror) + at
    lie = math.radians(head.lie_deg)
    up = r @ (np.array([0.0, -math.cos(lie), math.sin(lie)]) * mirror)
    _shape(img, _tube(camera, hosel, hosel + up * 0.7, SHAFT_R, strip), 170.0)
    uv = camera.project(corners, strip)
    if np.isfinite(uv).all():
        _shape(img, _hull(uv), head.brightness)


def _tube(camera, a, b, radius, strip) -> np.ndarray:
    ends = np.array([a, b])
    p = camera.project(ends, strip)
    if not np.isfinite(p).all():
        return np.empty((0, 2))
    size = camera.f[0] * radius / np.linalg.norm(ends - camera.at, axis=1)
    d = p[1] - p[0]
    n = np.array([-d[1], d[0]]) / max(1e-9, np.hypot(*d))
    return np.array([p[0] + n * size[0], p[1] + n * size[1], p[1] - n * size[1], p[0] - n * size[0]])


def _hull(p: np.ndarray) -> np.ndarray:
    from scipy.spatial import ConvexHull

    return p[ConvexHull(p).vertices]


def _shape(img, polygon, brightness):
    """Fills a polygon whose corners bulge outward."""
    if len(polygon) < 3:
        return
    a, b = polygon, np.roll(polygon, -1, axis=0)
    area = np.sum(a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1])
    if area < 0:
        a, b = b, a

    def shade(x, y):
        inside = np.ones(x.shape, bool)
        for (ax, ay), (bx, by) in zip(a, b, strict=True):
            inside &= (bx - ax) * (y - ay) - (by - ay) * (x - ax) >= 0
        return inside, np.full(x.shape, brightness)

    _fine(img, polygon[:, 0].min(), polygon[:, 0].max(), polygon[:, 1].min(), polygon[:, 1].max(), shade)


def _fine(img, left, right, top, bottom, shade):
    h, w = img.shape
    x0, x1 = max(0, math.floor(left)), min(w, math.ceil(right) + 1)
    y0, y1 = max(0, math.floor(top)), min(h, math.ceil(bottom) + 1)
    if x0 >= x1 or y0 >= y1:
        return
    # A pixel's own coordinate is its middle, the same as in `Camera.project`.
    x = x0 - 0.5 + (np.arange((x1 - x0) * FINE) + 0.5) / FINE
    y = y0 - 0.5 + (np.arange((y1 - y0) * FINE) + 0.5) / FINE
    inside, value = shade(*np.meshgrid(x, y))
    cells = (y1 - y0, FINE, x1 - x0, FINE)
    share = inside.reshape(cells).mean(axis=(1, 3))
    light = np.where(inside, value, 0).reshape(cells).mean(axis=(1, 3))
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - share) + light


def _about(axis: np.ndarray, angle: float) -> np.ndarray:
    x, y, z = axis / np.linalg.norm(axis)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * k @ k


def clip(camera: Camera, swing: Swing, look: Look, rng: np.random.Generator, offset_s: float = 0.0, hit: float = 0.0, fps: float = 450.0, before: int = 11, after: int = 9, quiet: int = 8) -> Clip:
    """What one camera keeps around a hit at `hit` seconds. `offset_s` is how far into a picture the
    hit falls. The first `quiet` pictures are from before the club comes into view."""
    calm = replace(look, club_there=False)
    one = picture(camera, 0.0, None, replace(calm, noise=0.0), rng).astype(float)
    still = [_noisy(one, look, rng) for _ in range(quiet)]
    when = (np.arange(-before, after) + 0.0) / fps + offset_s
    moving = [picture(camera, t, swing, look, rng) for t in when]
    early = when[0] - np.arange(quiet, 0, -1) / fps
    return Clip(np.array(still + moving), np.concatenate([early, when]) + hit)


def png(img: np.ndarray) -> bytes:
    h, w = img.shape
    rows = b"".join(b"\0" + r.tobytes() for r in img)

    def part(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows, 1)) + part(b"IEND", b"")
