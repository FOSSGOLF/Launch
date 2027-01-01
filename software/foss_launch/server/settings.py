"""What the unit remembers when it's turned off."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ..messages.types import BallType, Hand, Location

DISTANCES = {
    "ball_m": 1.829,  # front of the unit to the middle of the ball, 6 ft
    "net_m": 4.6,  # front of the unit to the net
    "antenna_depth_m": 0.027,  # OpenFlight's own case. Ours has to be measured
    "speed_radar_above_ball_m": 0.1016,  # OpenFlight's default, 4 in. Ours has to be measured
}


class Distances(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    ball_m: float = Field(DISTANCES["ball_m"], ge=1.0, le=4.0)
    net_m: float = Field(DISTANCES["net_m"], ge=2.0, le=100.0)
    antenna_depth_m: float = Field(DISTANCES["antenna_depth_m"], ge=0, le=0.2)
    speed_radar_above_ball_m: float = Field(DISTANCES["speed_radar_above_ball_m"], ge=-0.5, le=0.5)


class UnitSettings(BaseModel):
    """Everything but the pages, which the screen keeps as its own block."""

    model_config = ConfigDict(extra="ignore", strict=True)
    club: str = "driver"
    location: Location = "indoor"
    ball_type: BallType = "normal"
    ball_dots: bool = False
    green_speed_ft: float = Field(10.0, ge=6, le=14)
    """How far a ball rolls off a stimpmeter. Only for working out a putt's distance."""
    hand: Hand = "right"
    target_line_deg: float = Field(0.0, ge=-10, le=10)
    level_wait_s: int = Field(5, ge=5, le=10)
    brightness: int = Field(100, ge=20, le=100)
    aligned: bool = False


BodyOrder = Literal["level", "feet_down", "pack_up"]


def data_folder() -> Path:
    return Path(os.environ.get("FOSS_DATA", Path.home() / "foss-launch-data"))
