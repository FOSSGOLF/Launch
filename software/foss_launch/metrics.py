"""Every number the unit can work out: its name on the wire, and what it takes to be shown."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Kind = Literal["measured", "calculated", "estimated"]
Moment = Literal["first_touch", "max_compression"]


@dataclass(frozen=True)
class Metric:
    name: str
    """Its field on a shot. Names OpenFlight already has are kept."""
    unit: str
    digits: int
    pass_mark: float | None = None
    """Largest average error to pass, in its own unit. None: it follows from other numbers."""
    putt_mark: float | None = None
    """The same for a putt. Everything about a putt is slower, so its marks are tighter."""
    relative: bool = False
    """The pass mark is a share of the value, not an amount."""
    needs_reads: bool = True
    """A dash counts against it. False for spin, where a dash is normal."""
    by_ball: bool = False
    """Passes separately for each kind of ball, with and without dots, indoors and out."""
    has_moment: bool = False
    from_start: bool = False
    """Shown from the first session, before anything has passed. Not for a putt: the radar misses those."""
    follows: tuple[str, ...] = ()
    """Shown once all of these are."""


_ALL = (
    Metric("ball_speed_mph", "mph", 1, 1.0, 0.2, from_start=True),
    Metric("club_speed_mph", "mph", 1, 1.5, 0.3, from_start=True),
    Metric("smash_factor", "", 2, from_start=True, follows=("ball_speed_mph", "club_speed_mph")),
    Metric("launch_angle_vertical", "deg", 1, 1.0),
    Metric("launch_angle_horizontal", "deg", 1, 1.0, 0.5),
    Metric("club_path_deg", "deg", 1, 2.0, 1.0, has_moment=True),
    Metric("club_angle_deg", "deg", 1, 2.0, 1.0, has_moment=True),
    Metric("swing_plane_deg", "deg", 1, 2.0, has_moment=True),
    Metric("swing_direction_deg", "deg", 1, 2.0, has_moment=True),
    Metric("low_point_in", "in", 1, 1.0),
    Metric("face_angle_deg", "deg", 1, 2.0, has_moment=True),
    Metric("face_angle_max_compression_deg", "deg", 1, 2.0, has_moment=True),
    Metric("face_to_path_deg", "deg", 1, has_moment=True, follows=("face_angle_deg", "club_path_deg")),
    Metric("dynamic_loft_deg", "deg", 1, 2.0, has_moment=True),
    Metric("spin_loft_deg", "deg", 1, has_moment=True, follows=("dynamic_loft_deg", "club_angle_deg")),
    Metric("impact_side_mm", "mm", 1, 5.0, 3.0),
    Metric("impact_height_mm", "mm", 1, 5.0),
    Metric("spin_rpm", "rpm", 0, 0.05, relative=True, needs_reads=False, by_ball=True),
    Metric("spin_axis_deg", "deg", 1, 2.0, needs_reads=False, by_ball=True),
    Metric("carry_spin_adjusted", "yd", 0, from_start=True),
    Metric("total_yards", "yd", 0, follows=("launch_angle_vertical",)),
    Metric("side_yards", "yd", 1, follows=("launch_angle_vertical", "launch_angle_horizontal", "spin_axis_deg")),
    Metric("peak_height_ft", "ft", 0, follows=("launch_angle_vertical",)),
    Metric("landing_angle_deg", "deg", 1, follows=("launch_angle_vertical",)),
    Metric("putt_distance_ft", "ft", 1, putt_mark=0.10, relative=True),
)

METRICS: dict[str, Metric] = {m.name: m for m in _ALL}
FLIGHT = ("carry_spin_adjusted", "total_yards", "side_yards", "peak_height_ft", "landing_angle_deg")
PUTT = (*(m.name for m in _ALL if m.putt_mark), "smash_factor")
"""All that can be worked out for a putt. Every other number is off while the putter is picked."""
PUTT_ONLY = ("putt_distance_ft",)


@dataclass(frozen=True)
class Value:
    """One number as worked out for one shot, before deciding whether it may be shown."""

    value: float
    kind: Kind = "measured"
    source: str = ""
    error: float | None = None
    """One standard deviation, in the number's own unit."""
    moment: Moment | None = None
