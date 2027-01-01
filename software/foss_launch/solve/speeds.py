"""Ball speed corrected for the angle the radar sees it from, and smash factor.

The speed radar reads a ball going up a little slow, by about 2 mph for a driver and 4 for a wedge.
OpenFlight's correction needs the launch angle. If that was read, ball speed counts as measured. If it
wasn't, the club's typical angle is used and ball speed says estimated: being 4 degrees off then
costs about half a mile an hour.

Ball speed is shown from the start, so the cameras' angle may only steer it once that angle has passed.
Until then the radar's own is used.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace

from ..metrics import Value
from .flight import typical_launch

FEET = 1 / 0.3048
MAX_SMASH = 1.55
"""Above this the club speed was read wrong. A little over the real limit, to allow for both errors."""
MAX_PUTT_SMASH = 1.9
"""A putter has hardly any loft, so the ball leaves faster for its speed."""


def correct_speeds(
    values: Mapping[str, Value], up: Value | None, club: str, distances: Mapping[str, float]
) -> dict[str, Value]:
    """`up` is the launch angle to trust, which isn't always the one in `values`."""
    from openflight.speed_correction import correct_ball_speed

    out = dict(values)
    ball = values.get("ball_speed_mph")
    if ball is None:
        return out
    true = correct_ball_speed(
        ball.value, up.value if up else typical_launch(club),
        distances["ball_m"] * FEET, -distances["speed_radar_above_ball_m"] * FEET,
    )
    out["ball_speed_mph"] = replace(ball, value=true, kind="measured" if up else "estimated")
    return out


def smash(values: Mapping[str, Value], most: float = MAX_SMASH) -> dict[str, Value]:
    ball, club = values.get("ball_speed_mph"), values.get("club_speed_mph")
    if ball is None or club is None or club.value <= 0:
        return {}
    ratio = ball.value / club.value
    kind = "estimated" if ball.kind == "estimated" else "calculated"
    return {"smash_factor": Value(ratio, kind)} if ratio <= most else {}
