"""What the unit is doing, in one state with one reason. Says Ready only when a shot can be read."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..messages.types import UnitStatus

STARTING_S = 90.0


@dataclass
class Situation:
    """Everything the status depends on."""

    started: float = 0.0
    pretend: bool = False
    openflight: bool = False
    ball: dict | None = None
    """OpenFlight's `iwr_setup`: where the angle radar sees the resting ball."""
    radar_busy_until: float = 0.0
    cameras: int = 0
    cameras_wanted: int = 0
    light_ok: bool = True
    body: dict | None = None
    """The last status from `foss-body`, or None if it isn't answering."""
    aligned: bool = False
    ball_seen: bool = True
    """By the cameras. The radar's own answer counts first."""
    putting: bool = False
    """The putter is picked, so the cameras measure and the radars don't matter."""
    reading: bool = False
    storage: str = "fine"
    """For pictures. "low" under 10 GB, and "full" under 5, when only numbers are kept."""
    notes: list[str] = field(default_factory=list)


def unit_status(s: Situation, now: float) -> UnitStatus:
    state, reason = _state(s, now)
    cameras = s.cameras if s.light_ok else 0
    if state == "ready" and s.cameras_wanted and cameras < s.cameras_wanted:
        reason = "low_light" if not s.light_ok else "one_camera" if cameras else "radar_only"
    if state == "ready" and reason is None and s.storage != "fine":
        reason = f"storage_{s.storage}"
    body = s.body or {}
    return UnitStatus(
        state=state, reason=reason, can_shoot=state == "ready", cameras=min(cameras, 2),
        tilt_deg=body.get("tilt_deg"), battery_pct=body.get("battery_pct"),
    )


def _state(s: Situation, now: float) -> tuple[str, str | None]:
    # A shot on its way comes first, so its numbers aren't hidden behind anything else.
    if s.reading:
        return "reading", None
    if s.body and s.body["state"] != "level":
        return s.body["state"], s.body.get("reason")
    if s.putting and not s.pretend:
        if not s.cameras or not s.light_ok:
            return "not_ready", "low_light" if s.cameras else "putting_needs_cameras"
        if not s.aligned:
            return "aligning", None
        return ("ready", None) if s.ball_seen else ("place_ball", None)
    if not s.openflight:
        return ("starting", "radar") if now - s.started < STARTING_S else ("not_ready", "radar_lost")
    if not s.aligned:
        return "aligning", None
    if now < s.radar_busy_until:
        return "reading", "radar_busy"
    if s.pretend:
        return ("ready", None) if s.ball_seen else ("place_ball", None)
    return _ball(s.ball)


def _ball(ball: dict | None) -> tuple[str, str | None]:
    if ball is None:
        return "starting", "radar"
    if ball.get("error") or not ball.get("enabled", True):
        return "not_ready", "radar_lost"
    if ball.get("state") != "locked":
        return "place_ball", None
    if ball.get("ok") is False or ball.get("aim_warning"):
        far = (ball.get("move_cm") or ball.get("aim_offset_bins") or 0) > 0
        return "move_ball", "closer" if far else "farther"
    return "ready", None
