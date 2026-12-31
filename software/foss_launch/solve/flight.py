"""Carry and flight, from accepted launch and spin values only.

Uses OpenFlight's flight model in standard weather. Carry always has a value, as in the plan: whatever
wasn't read is filled with the club's typical value for the calculation alone, and it says estimated.
Total, height and landing need a launch angle that was read.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from functools import lru_cache

from ..clubs import PUTTER
from ..metrics import Value

STEP_S = 0.02
"""Ten times OpenFlight's own step, and ten times faster. Carry changes by about 0.01 yd."""


def add_flight(
    values: Mapping[str, Value], club: str, accepted: Callable[[str], bool] = lambda name: True
) -> dict[str, Value]:
    """Adds carry, total, side, height and landing. `accepted` says which numbers have passed."""
    ball = values.get("ball_speed_mph")
    if ball is None:
        return {}
    model = _model()
    use = {n: values[n].value for n in ("launch_angle_vertical", "launch_angle_horizontal", "spin_rpm", "spin_axis_deg") if n in values and accepted(n)}
    kind = _club(club)
    up = use.get("launch_angle_vertical", model.physics(kind).optimal_launch_deg)
    spin = use.get("spin_rpm", model.typical_spin[kind])
    path = model.simulate(
        model.LaunchConditions(
            ball_speed_mph=ball.value, launch_angle_v=up,
            launch_angle_h=use.get("launch_angle_horizontal", 0.0), spin_rpm=spin,
            spin_axis_deg=use.get("spin_axis_deg", 0.0),
            spin_source="measured" if "spin_rpm" in use else "club_typical",
        ),
        dt=STEP_S,
    )
    known = {"launch_angle_vertical", "spin_rpm"} <= use.keys()
    how = "calculated" if known else "estimated"
    out = {"carry_spin_adjusted": Value(path.carry_yards, how, "flight model")}
    if "launch_angle_vertical" not in use:
        return out  # a height or landing from a typical launch would be made up
    out |= {
        "total_yards": Value(path.total_yards, "estimated", "flight model"),
        "peak_height_ft": Value(path.apex_yards * 3, how, "flight model"),
        "landing_angle_deg": Value(path.landing_angle_deg, how, "flight model"),
    }
    if {"launch_angle_horizontal", "spin_axis_deg"} <= use.keys():
        out["side_yards"] = Value(path.lateral_yards, how, "flight model")
    return out


@lru_cache(1)
def _model():
    # Imported late: it brings in OpenFlight's radar code, which nothing else here needs.
    from types import SimpleNamespace

    from openflight.ballistics import CLUB_TYPICAL_SPIN_RPM, LaunchConditions, simulate
    from openflight.clubs.physics import get_club_physics

    return SimpleNamespace(
        simulate=simulate, LaunchConditions=LaunchConditions, physics=get_club_physics,
        typical_spin=CLUB_TYPICAL_SPIN_RPM,
    )


def _club(name: str):
    from openflight.clubs import ClubType

    try:
        return ClubType(name)
    except ValueError:
        return ClubType.UNKNOWN


def typical_launch(club: str) -> float:
    if club == PUTTER:
        return 2.0  # degrees, about what a putter's loft gives
    return _model().physics(_club(club)).optimal_launch_deg
