"""Builds the shot that leaves the unit from everything known about one swing."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace

from .. import MESSAGE_VERSION
from ..clubs import PUTTER
from ..metrics import METRICS, Value
from ..show.passes import Passes
from ..show.rules import Conditions, State, outgoing_numbers, states
from ..solve.flight import add_flight
from ..solve.putt_distance import putt_distance
from ..solve.speeds import MAX_PUTT_SMASH, MAX_SMASH, correct_speeds, smash
from .join import Attempt
from .settings import DISTANCES

FROM_TARGET_LINE = (
    "launch_angle_horizontal", "club_path_deg", "swing_direction_deg", "face_angle_deg",
    "face_angle_max_compression_deg",
)
"""Directions measured from the unit's own straight ahead, so the target line comes off them."""


def build_shot(a: Attempt, timestamp: str, settings: Mapping, passes: Passes) -> dict:
    """`settings` are the tags, hand and target line when the ball was hit, not now."""
    # OpenFlight names the club picked when it finished the shot, which may be the next shot's.
    at_trigger = (a.settings or {}).get("club")
    club = at_trigger or (a.of_shot or {}).get("club") or settings.get("club") or "unknown"
    if settings.get("club") == PUTTER:
        club = PUTTER  # OpenFlight has no putter, so it still names the club before it
    when = Conditions(club, settings["ball_type"], settings["ball_dots"], settings["location"])
    state = states(when, passes)
    line = settings.get("target_line_deg", 0.0)
    values, radar = turn(a.values(), line), turn(a.radar_values(), line)
    putt = club == PUTTER
    if putt and a.camera_values:
        # The cameras measure a putt. A radar shot that came too changes nothing, whenever it came.
        values = turn(a.camera_values, line)
    elif not a.cameras_on_time:
        # Maybe not this hit, or nobody can say. The cameras' numbers can still go out on trial, but none is shown.
        values = {n: v for n, v in values.items() if state[n] is not State.SHOWN}
        values |= {n: v for n, v in radar.items() if state[n] is State.SHOWN}
    if (a.of_shot or {}).get("angle_source") != "mock" and "ball_speed_mph" not in a.camera_values:
        passed = state["launch_angle_vertical"] is State.SHOWN
        up = (values if passed else radar).get("launch_angle_vertical")
        values = correct_speeds(values, up, club, settings.get("distances") or DISTANCES)
    values |= smash(values, MAX_PUTT_SMASH if putt else MAX_SMASH)
    green = settings.get("green_speed_ft", 10.0) if putt else None
    if putt:
        values |= putt_distance(values, green)
    shown = {} if putt else add_flight(values, club, lambda n: state[n] is State.SHOWN)
    tried = {} if putt else add_flight(values, club)
    flight = {n: (shown if state[n] is State.SHOWN else tried).get(n) for n in shown | tried}
    values |= {n: v for n, v in flight.items() if v is not None}
    return {
        "timestamp": timestamp,
        "shot_uid": a.uid,
        "message_version": MESSAGE_VERSION,
        "club": club,
        "location": settings["location"],
        "ball_type": settings["ball_type"],
        "ball_dots": settings["ball_dots"],
        "hand": settings["hand"],
        "green_speed_ft": green,
        "impact_time_ms": round(a.impact * 1000, 3) if a.impact is not None else None,
        # The cameras saw the ball go, or there'd be no putt. The radar's own word on it stays with the swing.
        "practice_swing": a.ball_stayed or (not putt and bool((a.of_shot or {}).get("practice_swing"))),
        "not_level": bool(settings.get("not_level")),
        # Always empty: OpenFlight's own can rest on a launch angle it filled in.
        "estimated_carry_yards": None,
        **outgoing_numbers(values, when, passes),
    }


def turn(values: Mapping[str, Value], target_line_deg: float) -> dict[str, Value]:
    return {
        n: replace(v, value=v.value - target_line_deg) if n in FROM_TARGET_LINE else v
        for n, v in values.items()
        if n in METRICS
    }
