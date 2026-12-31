"""A pretend unit: its tilt, feet, switches, leg and hands. For the tests and for trying the screen."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from .leveling import Seen
from .settings import BodySettings


@dataclass
class PretendUnit:
    settings: BodySettings = field(default_factory=BodySettings)
    ground_roll: float = 0.0
    """How uneven the ground is, in degrees."""
    ground_lean: float = 0.0
    in_hand: bool = False
    leg_folded: bool = True
    depth: list[float] = field(default_factory=lambda: [0.0, 0.0])
    """How far each foot stands out below the case, in mm."""
    speed: list[float] = field(default_factory=lambda: [1.9, 2.1])
    stuck: list[bool] = field(default_factory=lambda: [False, False])
    dead_switch: list[bool] = field(default_factory=lambda: [False, False])
    volts: float | None = 11.8
    noise_g: float = 0.004
    shake_g: float = 0.02
    """The running servos shake the case a little."""
    knock_g: float = 0.0
    sensor_ok: bool = True
    seed: int = 1

    def __post_init__(self):
        self._rng, self._t, self._running = random.Random(self.seed), 0.0, False
        self.starts: list[float] = []
        self._was = [0, 0]

    def run(self, servos: tuple[int, int], dt: float) -> None:
        self._t += dt
        self._running = any(servos)
        for i, way in enumerate(servos):
            if way and not self._was[i]:
                self.starts.append(self._t)
            self._was[i] = way
            if way and not self.stuck[i]:
                self.depth[i] = min(53.0, max(-1.5, self.depth[i] + way * self.speed[i] * dt))

    def lean_roll(self) -> tuple[float, float]:
        if self.in_hand:
            return 24 + 3 * math.sin(self._t * 2.1), 4 * math.sin(self._t * 1.3)
        s = self.settings
        lean = s.lean_deg + self.ground_lean + math.degrees(math.atan((sum(self.depth) / 2 - s.standing_mm) / s.feet_to_leg_mm))
        roll = self.ground_roll - math.degrees(math.atan((self.depth[1] - self.depth[0]) / s.feet_apart_mm))
        return lean, roll

    def see(self) -> Seen:
        lean, roll = (math.radians(v) for v in self.lean_roll())
        g = self.noise_g + (self.shake_g if self._running else 0)
        up = (math.sin(lean) * math.cos(roll), -math.sin(roll), math.cos(lean) * math.cos(roll))
        accel = tuple(v + self._rng.gauss(0, g) for v in up)
        if self.knock_g:
            accel = (accel[0] + self.knock_g, accel[1], accel[2])
            self.knock_g = 0.0
        pressed = tuple(d <= r and not x for d, r, x in zip(self.depth, self.settings.run_on_mm, self.dead_switch, strict=True))
        return Seen(accel if self.sensor_ok else None, pressed, self.leg_folded, self.volts)
