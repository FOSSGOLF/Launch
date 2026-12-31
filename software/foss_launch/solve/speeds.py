"""Ball speed corrected for the angle the radar sees it from, and smash factor.

The speed radar reads a ball going up a little slow, by about 2 mph for a driver and 4 for a wedge.
OpenFlight's correction needs the launch angle. If that was read, ball speed counts as measured. If it
wasn't, the club's typical angle is used and ball speed says estimated: being 4 degrees off then
costs about half a mile an hour.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace

from ..metrics import Value
from .flight import typical_launch

FEET = 1 / 0.3048
MAX_SMASH = 1.55
"""Above this the club speed was read wrong. A little over the real limit, to allow for both errors."""


def correct_speeds(values: Mapping[str, Value], club: str, distances: Mapping[str, float]) -> dict[str, Value]:
    from openflight.speed_correction import correct_ball_speed

    out = dict(values)
    ball = values.get("ball_speed_mph")
    if ball is None:
        return out
    up = values.get("launch_angle_vertical")
    true = correct_ball_speed(
        ball.value, up.value if up else typical_launch(club),
        distances["ball_m"] * FEET, -distances["speed_radar_above_ball_m"] * FEET,
    )
    out["ball_speed_mph"] = replace(ball, value=true, kind="measured" if up else "estimated")
    return out


def smash(values: Mapping[str, Value]) -> dict[str, Value]:
    ball, club = values.get("ball_speed_mph"), values.get("club_speed_mph")
    if ball is None or club is None or club.value <= 0:
        return {}
    ratio = ball.value / club.value
    kind = "estimated" if ball.kind == "estimated" else "calculated"
    return {"smash_factor": Value(ratio, kind)} if ratio <= MAX_SMASH else {}
