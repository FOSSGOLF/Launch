"""Every message the unit sends and accepts, as typed classes. Socket.IO on port 8080.

OpenFlight's names, units and shapes are kept. New fields are single values directly on the shot.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from ..clubs import CLUBS

Location = Literal["indoor", "outdoor"]
BallType = Literal["rct", "normal"]
Hand = Literal["right", "left"]
UnitState = Literal[
    "starting", "hold_still", "leveling", "aligning", "place_ball", "move_ball", "ready", "reading",
    "not_ready",
]
Timestamp = Annotated[str, StringConstraints(min_length=1, max_length=64)]


class Message(BaseModel):
    """Unknown fields are ignored, so an older or newer app still works."""

    model_config = ConfigDict(extra="ignore")


class Shot(BaseModel):
    """One shot. Numbers are filled by `show/rules.py`, which is why extra fields are allowed here."""

    model_config = ConfigDict(extra="allow")

    timestamp: Timestamp
    """The shot's id, as in OpenFlight. No two are equal."""
    shot_uid: str
    message_version: int
    club: str
    location: Location
    ball_type: BallType
    ball_dots: bool
    hand: Hand
    impact_time_ms: float | None = None
    practice_swing: bool = False

    ball_speed_mph: float | None = None
    club_speed_mph: float | None = None
    smash_factor: float | None = None
    launch_angle_vertical: float | None = None
    launch_angle_horizontal: float | None = None
    club_path_deg: float | None = None
    club_angle_deg: float | None = None
    swing_plane_deg: float | None = None
    swing_direction_deg: float | None = None
    low_point_in: float | None = None
    face_angle_deg: float | None = None
    face_angle_max_compression_deg: float | None = None
    face_to_path_deg: float | None = None
    dynamic_loft_deg: float | None = None
    spin_loft_deg: float | None = None
    impact_side_mm: float | None = None
    impact_height_mm: float | None = None
    spin_rpm: float | None = None
    spin_axis_deg: float | None = None
    carry_spin_adjusted: float | None = None
    estimated_carry_yards: float | None = None
    total_yards: float | None = None
    side_yards: float | None = None
    peak_height_ft: float | None = None
    landing_angle_deg: float | None = None
    putt_distance_ft: float | None = None
    """How far it would roll on a flat green."""
    green_speed_ft: float | None = None
    """The green speed that distance is for. None: not a putt."""


class ShotMessage(Message):
    """`shot` once, then `shot_update` with the whole shot again. The last one wins."""

    shot: Shot
    final: bool


class ShotProcessing(Message):
    state: Literal["capturing", "calculating", "failed"]


class ClubChanged(Message):
    club: str
    selected: bool = False


class SessionState(Message):
    mock_mode: bool | None = None
    """None: OpenFlight hasn't said yet. This message comes again when it has."""
    club: str
    shots: list[Shot]
    """This session's, oldest first, without the deleted ones."""
    deleted: list[Timestamp] = []
    """Shots deleted lately, for an app that was away when it happened."""
    message_version: int | None = None
    """None: not our server, but OpenFlight itself."""


class UnitStatus(Message):
    state: UnitState
    reason: str | None = None
    can_shoot: bool
    cameras: Literal[0, 1, 2]
    tilt_deg: float | None = None
    battery_pct: int | None = None


class ShotGone(Message):
    """`shot_deleted` and `shot_restored`."""

    timestamp: Timestamp


class Tags(Message):
    """`tags_changed` and `set_tags`: for the next shots. Green speed only counts for putts."""

    model_config = ConfigDict(extra="ignore", strict=True)
    location: Location | None = None
    ball_type: BallType | None = None
    ball_dots: bool | None = None
    green_speed_ft: float | None = Field(None, ge=6, le=14)


class SetShotTags(Tags):
    timestamp: Timestamp


class SetClub(Message):
    club: str

    @field_validator("club")
    @classmethod
    def known(cls, v: str) -> str:
        if v not in CLUBS:
            raise ValueError("unknown club")
        return v


class WhichShot(Message):
    """`delete_shot` and `restore_shot`."""

    timestamp: Timestamp


FROM_UNIT: dict[str, type[Message]] = {
    "shot_processing": ShotProcessing,
    "shot": ShotMessage,
    "shot_update": ShotMessage,
    "club_changed": ClubChanged,
    "session_state": SessionState,
    "unit_status": UnitStatus,
    "shot_deleted": ShotGone,
    "shot_restored": ShotGone,
    "tags_changed": Tags,
}
TO_UNIT: dict[str, type[Message] | None] = {
    "set_club": SetClub,
    "get_session": None,
    "delete_shot": WhichShot,
    "restore_shot": WhichShot,
    "set_tags": Tags,
    "set_shot_tags": SetShotTags,
}


def schema() -> dict:
    """The whole contract as one JSON schema, for the app and for reviewers."""
    return {
        "from_unit": {n: m.model_json_schema() for n, m in FROM_UNIT.items()},
        "to_unit": {n: m.model_json_schema() if m else {} for n, m in TO_UNIT.items()},
    }


