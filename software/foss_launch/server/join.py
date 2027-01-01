"""Which shot is it? Ties every message, log line, clip and result to one swing.

OpenFlight's `capturing` message has no shot number or time, so the server keeps its own record,
an Attempt. This file only decides. It reads no clock and touches no network or disk, so every
order of events can be tested.
"""

from __future__ import annotations

import math
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from ..clubs import PUTTER
from ..metrics import Value
from .openflight_values import from_capture, from_shot, impact_time, number, shot_time

SAME_SWING_S = 0.5
"""A second trigger this soon after the first is the same swing."""
NO_SHOT_S = 15.0
FINAL_S = 15.0
"""Longest wait for late numbers after the shot itself."""
BEFORE_S, AFTER_S = 1.0, 0.25
"""With no clip, how far before and after `capturing` the hit can have been."""
LATE_S = 1.5
"""The radar's trigger for a putt comes at most this long after the hit. Any later, and it's for something else."""
ONE_PICTURE_S = 1 / 450
"""The radar's hit and the cameras' may be this far apart and still be the same moment."""
RADAR_ERROR_DEG = 1.0
"""When the radar doesn't say how sure it is."""


@dataclass
class Attempt:
    uid: str
    opened: float
    trigger: str
    settings: dict | None = None
    """Club, tags, hand and target line at the first trigger. None for a shot that had no trigger."""
    state: str = "open"
    """open, shot, final, failed or no_shot."""
    log_file: str | None = None
    shot_number: int | None = None
    of_timestamp: str | None = None
    impact: float | None = None
    shot_at: float | None = None
    of_shot: dict | None = None
    capture: dict | None = None
    radar_done: bool = False
    clips: dict[int, tuple[float, float]] = field(default_factory=dict)
    cameras_wanted: int = 0
    camera_done: bool = False
    camera_values: dict[str, Value] = field(default_factory=dict)
    camera_hit: float | None = None
    """When the cameras saw the hit."""
    ball_stayed: bool = False
    late_for: str | None = None
    """Probably only the radar's late trigger for this earlier putt. Nobody waits for it, but the cameras still decide."""
    notes: list[str] = field(default_factory=list)

    @property
    def putt(self) -> bool:
        """Putting mode was on. Then the cameras are enough, and a radar shot hardly ever comes."""
        return (self.settings or {}).get("club") == PUTTER

    def values(self) -> dict[str, Value]:
        """Radar first, then the Pi's slower radar result, then the cameras' own numbers."""
        return self.radar_values() | self.camera_values

    def radar_values(self) -> dict[str, Value]:
        return from_shot(self.of_shot or {}) | from_capture(self.capture or {})

    @property
    def cameras_late_s(self) -> float | None:
        """The cameras' hit after the radar's. None if either has no real time for it."""
        radar, cameras = impact_time(self.of_shot or {}), number(self.camera_hit)
        return None if radar is None or cameras is None else cameras - radar

    @property
    def cameras_on_time(self) -> bool:
        """Both saw the same hit. Not knowing is a no."""
        late = self.cameras_late_s
        return late is not None and abs(late) <= ONE_PICTURE_S

    def disagreements(self) -> list[str]:
        """Radar and cameras are never averaged. If they're further apart than both allow, it's noted."""
        radar = self.radar_values()
        out = []
        for name, c in self.camera_values.items():
            r = radar.get(name)
            if r is None:
                continue
            apart = abs(r.value - c.value)
            if apart > 3 * math.hypot(r.error or RADAR_ERROR_DEG, c.error or 0.0):
                out.append(f"radar and cameras are {apart:.1f} apart on {name}")
        return out


@dataclass(frozen=True)
class Loose:
    """Something that fits no swing, or more than one. Kept with the reason, never joined."""

    what: str
    why: str
    data: Mapping


Effect = tuple[str, object]
"""("opened" | "shot" | "update" | "closed" | "kept", Attempt) or ("loose", Loose)."""


class Joiner:
    def __init__(self, new_uid: Callable[[], str] = lambda: uuid.uuid4().hex):
        self._new_uid = new_uid
        self.attempts: list[Attempt] = []
        self._early_lines: list[tuple[dict, str, float]] = []
        self.log_file: str | None = None
        """OpenFlight's current session log. Its shot numbers start over with each new one."""

    # What arrives

    def capturing(self, now: float, cameras: int = 0, trigger: str = "radar") -> list[Effect]:
        for a in self.attempts:
            if 0 <= now - a.opened < SAME_SWING_S and a.state in ("open", "shot"):
                if trigger not in a.trigger.split("+"):
                    a.trigger += "+" + trigger
                    a.late_for = None
                return []
        return [("opened", self._open(now, trigger, cameras))]

    def failed(self, now: float) -> list[Effect]:
        # The radar always fails on a putt, which says nothing about the cameras.
        waiting = [a for a in self.attempts if a.state == "open" and not (a.putt and a.cameras_wanted)]
        if not waiting:
            return []
        a = waiting[0]  # OpenFlight works through its captures in order
        a.state = "failed"
        return [("closed", a)]

    def shot(self, data: Mapping, now: float, putting: bool = False) -> list[Effect]:
        """`shot`, `shot_update`, a shot in `session_state` or `shot_detected` in the log. `putting`: the
        putter was picked when it was hit, which only counts if it fits no swing."""
        known = self.live(data)
        if known:
            if known.of_shot == dict(data):
                return []
            known.of_shot = dict(data)
            return self._changed(known)
        impact = impact_time(data)
        fits = [a for a in self.attempts if a.state == "open" and self._could_be(a, impact)]
        putt = self._putt_of(impact, now)
        if putt and all(a.putt for a in fits):
            # Hard enough for the radar, which also reads practice strokes. Only the cameras can say there
            # was a putt, so this waits for them, or joins what they said. It's kept either way.
            self._add_radar(putt, data)
            out: list[Effect] = [("update" if putt.state == "final" else "kept", putt)]
            extra = self._late_trigger_of(putt, impact)
            if extra:
                extra.late_for = putt.uid
                extra.notes.append("probably the radar's late trigger for the putt before it")
                out.append(("kept", extra))
            if putt.state == "open" and not putt.cameras_wanted:
                putt.state = "no_shot"  # there's nobody to ask
                putt.notes.append("no camera to say whether it was a putt")
            return out
        if putting and not fits:
            return [("loose", Loose("radar shot", "the putter was picked, and no camera saw a putt then", data))]
        if len(fits) == 1:
            a = fits[0]
        else:
            # A shot is never thrown away. With no swing to join, it stands alone without a clip.
            a = self._open(now, "none", 0)
            if len(fits) > 1:
                a.notes.append(f"fits {len(fits)} triggers, so no pictures were joined")
        a.state = "shot"
        self._add_radar(a, data)
        a.impact = impact if impact is not None else shot_time(data)
        a.shot_at = now
        out: list[Effect] = [("shot", a)]
        for early in [w for w in self._early_lines if self._is_capture_of(w[0], w[1], a)]:
            self._early_lines.remove(early)
            a.capture = early[0]
            out.append(("update", a))
        return out

    def _putt_of(self, impact: float | None, now: float) -> Attempt | None:
        """The putt closest to this radar shot, still waiting for the cameras or not."""
        fits = [
            a for a in self.attempts
            if a.putt and a.of_shot is None and self._could_be(a, impact)
            and (a.state == "open" or impact is not None)
        ]
        at = now if impact is None else impact
        return min(fits, key=lambda a: abs(at - (a.opened if a.impact is None else a.impact)), default=None)

    def _late_trigger_of(self, putt: Attempt, impact: float | None) -> Attempt | None:
        """The radar can notice a putt so long after the cameras that it looked like another one."""
        if impact is None or "radar" in putt.trigger.split("+"):
            return None
        return next((
            a for a in self.attempts
            if a.putt and a.state == "open" and a.trigger == "radar" and a.of_shot is None
            and putt.opened < a.opened <= impact + LATE_S
        ), None)

    def _add_radar(self, a: Attempt, data: Mapping) -> None:
        a.of_shot = dict(data)
        a.log_file = self.log_file
        a.shot_number = data.get("shot_number")
        a.of_timestamp = data.get("timestamp")

    def capture_line(self, entry: Mapping, log_file: str, now: float) -> list[Effect]:
        fits = [a for a in self.attempts if self._is_capture_of(entry, log_file, a)]
        if not fits:
            # When reading back a log, this line comes before the shot's own.
            self._early_lines.append((dict(entry), log_file, now))
            return []
        if len(fits) > 1:
            return [self._loose("iwr6843_capture", len(fits), entry)]
        a = fits[0]
        if a.capture == dict(entry):
            return []
        a.capture = dict(entry)
        return self._changed(a)

    def radar_finished(self, data: Mapping, log_file: str, now: float) -> list[Effect]:
        """`shot_detected` in the log: OpenFlight has nothing more to add to this shot."""
        a = self.live(data, log_file)
        if a is None or a.radar_done:
            return []
        a.radar_done = True
        return self._finish_if_done(a)

    def clip(self, uid: str, camera: int, first: float, last: float, now: float) -> list[Effect]:
        a = self.find(uid)
        if a is None:
            return [("loose", Loose("clip", "no such swing", {"uid": uid, "camera": camera}))]
        a.clips[camera] = (first, last)
        if a.impact is not None and not first <= a.impact <= last:
            a.notes.append(f"camera {camera + 1} doesn't have the hit")
        return []

    def solved(
        self, uid: str, values: Mapping[str, Value], notes: list[str], now: float, ball_stayed: bool = False,
        hit: float | None = None,
    ) -> list[Effect]:
        a = self.find(uid)
        if a is None:
            return [("loose", Loose("camera numbers", "no such swing", {"uid": uid}))]
        a.camera_done = True
        a.camera_values = dict(values)
        a.camera_hit = hit
        a.ball_stayed = ball_stayed
        a.notes += notes
        if a.putt and a.state == "open":
            same = hit is not None and any(
                b.putt and b is not a and b.state == "final" and b.impact is not None and abs(b.impact - hit) <= AFTER_S
                for b in self.attempts
            )
            if same:
                a.notes.append("the same putt as the one before it")
            if same or not values:
                a.state = "no_shot" if same or ball_stayed or a.late_for else "failed"
                return [("closed", a)]
            a.state, a.impact, a.shot_at = "final", hit, now
            return [("shot", a)]
        if values and not a.cameras_on_time:
            late = a.cameras_late_s
            a.notes.append(
                "no hit time from both the radar and the cameras to compare" if late is None
                else f"the cameras saw the hit {1000 * late:+.1f} ms from the radar's time"
            )
        return self._changed(a) if a.state in ("shot", "final") else []

    def tick(self, now: float) -> list[Effect]:
        out: list[Effect] = []
        for a in list(self.attempts):
            if a.state == "open" and now - a.opened > NO_SHOT_S:
                a.state = "no_shot"
                out.append(("closed", a))
            elif a.state == "shot" and now - a.shot_at > FINAL_S:
                if a.cameras_wanted and not a.camera_done:
                    a.notes.append("camera numbers didn't arrive in time")
                a.state = "final"
                out.append(("update", a))
        for early in [w for w in self._early_lines if now - w[2] > 30]:
            self._early_lines.remove(early)
            out.append(self._loose("iwr6843_capture", 0, early[0]))
        self.attempts = [a for a in self.attempts if now - (a.shot_at or a.opened) < 120]
        return out

    # Helpers

    def busy(self) -> bool:
        return any(a.state in ("open", "shot") and not a.late_for for a in self.attempts)

    def find(self, uid: str) -> Attempt | None:
        return next((a for a in self.attempts if a.uid == uid), None)

    def is_live(self, entry: Mapping) -> bool:
        return any(self._is_capture_of(entry, a.log_file or "", a) for a in self.attempts)

    def restore(self, attempts: list[Attempt]) -> None:
        """Swings that were unfinished when this program stopped."""
        self.attempts = attempts + self.attempts

    def live(self, data: Mapping, log_file: str | None = None) -> Attempt | None:
        """The same shot again. Number and time together, since numbers start over on a restart."""
        for a in self.attempts:
            if (
                a.of_timestamp is not None and a.of_timestamp == data.get("timestamp")
                and a.shot_number == data.get("shot_number")
                and (log_file is None or a.log_file is None or a.log_file == log_file)
            ):
                return a
        return None

    def _open(self, now: float, trigger: str, cameras: int) -> Attempt:
        a = Attempt(self._new_uid(), now, trigger, cameras_wanted=cameras)
        self.attempts.append(a)
        return a

    @staticmethod
    def _could_be(a: Attempt, impact: float | None) -> bool:
        if impact is None:
            return True  # the pretend radar gives no hit time
        if a.putt:  # its pictures go back to the resting ball, seconds before
            return abs(impact - a.impact) <= AFTER_S if a.impact is not None else a.opened - BEFORE_S <= impact <= a.opened + AFTER_S
        if a.clips:
            return all(first <= impact <= last for first, last in a.clips.values())
        return a.opened - BEFORE_S <= impact <= a.opened + AFTER_S

    @staticmethod
    def _is_capture_of(entry: Mapping, log_file: str, a: Attempt) -> bool:
        hit = impact_time(a.of_shot or {})
        return (
            a.log_file == log_file and hit is not None
            and a.shot_number == entry.get("shot_number") and hit == entry.get("shot_timestamp")
        )

    def _changed(self, a: Attempt) -> list[Effect]:
        """One update, final if that was the last piece. None for a swing that hasn't become a shot."""
        if a.state not in ("shot", "final"):
            return [("kept", a)]
        return self._finish_if_done(a) or [("update", a)]

    def _finish_if_done(self, a: Attempt) -> list[Effect]:
        if a.state != "shot" or not a.radar_done or (a.cameras_wanted and not a.camera_done):
            return []
        a.state = "final"
        return [("update", a)]

    @staticmethod
    def _loose(what: str, fits: int, data: Mapping) -> Effect:
        return ("loose", Loose(what, "fits no shot" if not fits else f"fits {fits} shots", data))
