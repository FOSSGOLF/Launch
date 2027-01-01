"""How far a putt would roll on a flat green, from its ball speed and the green's speed.

Nothing measures this. The ball slides first and then rolls, and a stimpmeter says how fast a rolling
ball slows down. How much it loses while sliding is a usual value, so the distance is an estimate. The
check against the TrackMan decides whether it's good enough to show.
"""

from __future__ import annotations

import math
from collections.abc import Mapping

from ..metrics import Value

MPS = 0.44704
STIMP_MPS = 1.83
"""A ball's speed as it leaves a stimpmeter."""
SLIDES, KEEPS = 3.0, 0.73
"""m/s² lost while sliding, and the share of its speed left when it starts to roll."""
MODEL_ERROR = 0.08


def putt_distance(values: Mapping[str, Value], green_speed_ft: float) -> dict[str, Value]:
    ball = values.get("ball_speed_mph")
    if ball is None:
        return {}
    v = ball.value * MPS
    slid = v * v * (1 - KEEPS**2) / (2 * SLIDES)
    slows = STIMP_MPS**2 / (2 * green_speed_ft * 0.3048)
    feet = (slid + (KEEPS * v) ** 2 / (2 * slows)) / 0.3048
    share = math.hypot(MODEL_ERROR, 2 * (ball.error or 0.0) / max(ball.value, 0.1))
    return {"putt_distance_ft": Value(feet, "estimated", "green speed", feet * share)}
