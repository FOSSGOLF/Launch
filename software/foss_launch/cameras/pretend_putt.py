"""Made-up numbers of a putt, for trying the screen and Launch Test with no cameras."""

from __future__ import annotations

from random import Random

from ..metrics import Value
from ..solve.solver import Solved


def pretend_putt(r: Random, hit: float) -> Solved:
    def seen(v: float, error: float, moment: str | None = None) -> Value:
        return Value(v, "measured", "pretend", error, moment)

    ball, path = max(1.5, r.gauss(5, 1.2)), r.gauss(0, 1)
    return Solved({
        "ball_speed_mph": seen(ball, 0.1), "launch_angle_horizontal": seen(0.3 * path + r.gauss(0, 0.8), 0.15),
        "club_speed_mph": seen(ball / 1.6, 0.2), "club_path_deg": seen(path, 0.5, "first_touch"),
        "club_angle_deg": seen(r.gauss(1.5, 0.8), 0.6, "first_touch"), "impact_side_mm": seen(r.gauss(0, 6), 2.0),
    }, hit=hit)
