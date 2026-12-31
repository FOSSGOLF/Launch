"""Takes from OpenFlight's shot only what a sensor read, and works out flight from that.

OpenFlight fills in a typical launch angle when it can't read one, then uses it to work out carry and
to correct ball speed. All three are dropped here, and ball speed goes back to what the radar read
(`solve/speeds.py` corrects it again). Nothing else in our software reads OpenFlight's shot for a
number.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from datetime import datetime

from ..metrics import Value

READ_BY_RADAR = {"radar", "mock"}
"""`mock` is OpenFlight's pretend radar. Any source not listed here is dropped, also ones added later."""


def number(v: object) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return None
    return float(v)


def impact_time(shot: Mapping) -> float | None:
    """Seconds since 1970. None from the pretend radar, which has no such field."""
    return number(shot.get("impact_timestamp"))


def shot_time(shot: Mapping) -> float | None:
    try:
        return datetime.fromisoformat(str(shot.get("timestamp"))).timestamp()
    except ValueError:
        return None


def from_shot(shot: Mapping) -> dict[str, Value]:
    out: dict[str, Value] = {}
    # `ball_speed_raw_mph` appears once OpenFlight has corrected the other one.
    ball = number(shot.get("ball_speed_raw_mph")) or number(shot.get("ball_speed_mph"))
    club = number(shot.get("club_speed_mph"))
    if ball and ball > 0:
        out["ball_speed_mph"] = Value(ball, source="radar")
    if club and club > 0:
        out["club_speed_mph"] = Value(club, source="radar")
    for name in ("launch_angle_vertical", "launch_angle_horizontal"):
        v = number(shot.get(name))
        if v is not None and shot.get(f"{name}_source") in READ_BY_RADAR:
            out[name] = Value(v, source="radar")
    # `spin_source` is "calculated" when it was worked out from speed and launch, not read.
    spin = number(shot.get("spin_rpm"))
    if spin and spin > 0 and shot.get("spin_source") in (None, "measured"):
        out["spin_rpm"] = Value(spin, source="radar")
    # The pretend radar's stand-ins, so every page can be looked at. No real radar here reads these:
    # `club_path_deg` and `club_angle_deg` come from the old K-LD7 radar, which this unit doesn't have.
    if shot.get("angle_source") == "mock":
        for name in ("club_path_deg", "club_angle_deg", "spin_axis_deg"):
            v = number(shot.get(name))
            if v is not None:
                out[name] = Value(v, source="pretend")
    return out


def from_capture(entry: Mapping) -> dict[str, Value]:
    """The Pi's own slower launch result, from the `iwr6843_capture` line of the session log."""
    m = entry.get("measurement")
    if not isinstance(m, Mapping):
        return {}
    out: dict[str, Value] = {}
    up = number(m.get("launch_angle_deg"))
    if up is not None and str(m.get("status", "")).startswith("accepted"):
        out["launch_angle_vertical"] = Value(up, source="radar_full", error=number(m.get("component_std_deg")))
    side = number(m.get("horizontal_deg"))
    if side is not None and "accepted" in str(m.get("horizontal_status", "")):
        out["launch_angle_horizontal"] = Value(side, source="radar_full")
    return out
