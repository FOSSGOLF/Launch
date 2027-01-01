"""Joins everything into shots, keeps them, and decides what to send. No network code in here."""

from __future__ import annotations

import asyncio
import logging
import time
from collections import deque
from collections.abc import Awaitable, Callable, Mapping
from pathlib import Path

from .. import MATH_VERSION, MESSAGE_VERSION
from ..calibration.target_line import angle_through, ball_place, overlay
from ..cameras.clip import Clip
from ..cameras.link import Cameras
from ..clubs import CLUBS, PUTTER
from ..show.passes import Passes
from ..show.rules import Conditions, states
from ..solve.solver import Solved, solve
from ..store.database import Store
from ..store.files import ClipFolder
from .join import FINAL_S, Attempt, Effect, Joiner
from .openflight_values import from_shot, impact_time
from .publish import build_shot
from .session_log import SessionLog
from .settings import DISTANCES, Distances, UnitSettings
from .status import Situation, unit_status

log = logging.getLogger(__name__)
Send = Callable[[str, dict], Awaitable[None]]
FULL_RECORDING_S = 10.0
"""Longest the angle radar is blind after a shot. It says itself when it can see again."""


class Unit:
    def __init__(
        self, store: Store, send: Send, *, log_folder: Path, passes: Passes | None = None,
        cameras: Cameras | None = None, clock: Callable[[], float] = time.time,
        to_openflight: Callable[[str, dict | None], Awaitable[bool]] | None = None,
        to_body: Callable[..., bool] | None = None, recordings: bool = True,
        boot: str = "", clips: ClipFolder | None = None,
        solver: Callable[..., Awaitable[Solved]] | None = None,
    ):
        self.store, self.send, self.clock = store, send, clock
        self.cameras = cameras or Cameras()
        self.passes = passes or Passes.load()
        self.log = SessionLog(log_folder)
        self.to_openflight = to_openflight
        self.to_body = to_body or (lambda *_, **__: False)
        self.recordings = recordings
        self.clips = clips
        self.solver = solver or _solve_here
        self._told: deque[str] = deque(maxlen=20)
        """Clubs OpenFlight was told and hasn't confirmed yet."""
        self.joiner = Joiner()
        self.joiner.restore(store.unfinished())
        self.settings = UnitSettings.model_validate(store.setting("unit") or {})
        self.distances = DISTANCES | (store.setting("distances") or {})
        self.situation = Situation(started=clock(), cameras_wanted=self.cameras.wanted)
        self.pretend_passes = Passes.for_pretend_shots()
        self.mode_known = False
        """OpenFlight has said whether its shots are real."""
        self._last_status: dict | None = None
        if boot != store.setting("boot"):
            store.set_setting("boot", boot)
            self._change(aligned=False)  # it was turned off, so it may have been moved

    # From OpenFlight

    async def from_openflight(self, event: str, data: dict) -> None:
        now, s = self.clock(), self.situation
        if event == "connected":
            s.openflight, s.ball = True, None
            self._told.clear()
            if self.to_openflight:
                await self._tell_openflight_the_club()
                await self.to_openflight("get_iwr_setup", None)
        elif event == "disconnected":
            s.openflight = False
        elif event == "iwr_setup":
            s.ball = data
        elif event == "radar_ready":
            s.radar_busy_until = 0.0
        elif event == "club_changed":
            if not data.get("selected"):
                pass
            elif data.get("club") in self._told:
                # Its answer to us, which can come after another club was picked here.
                while self._told.popleft() != data["club"]:
                    pass
            elif data.get("club") != self.settings.club:
                await self.set_club(str(data.get("club")), tell_openflight=False)
        elif event == "session_state":
            if "mock_mode" in data:
                await self._pretend(bool(data["mock_mode"]))
            for shot in data.get("shots") or []:
                await self._shot(shot, now)
        elif event in ("shot", "shot_update"):
            if isinstance(data.get("shot"), dict):
                await self._shot(data["shot"], now)
        elif event == "shot_processing":
            await self._processing(str(data.get("state")), now)
        await self.tick()

    async def _pretend(self, yes: bool) -> None:
        """OpenFlight itself says its shots are pretend. Only then may unchecked numbers be shown."""
        news = not self.mode_known or yes != self.situation.pretend
        self.situation.pretend, self.mode_known = yes, True
        if any(s["settings"].get("pretend") != yes for s in self.store.session_rows()):
            self.store.new_session()  # pretend and real shots never share one
        if news:
            if yes:
                self.passes = self.pretend_passes
            elif self.passes.everything:
                self.passes = Passes.load()
            await self._send_number_states()
            await self.send("session_state", self.session_state())

    async def _processing(self, state: str, now: float) -> None:
        if state == "capturing":
            self.to_body("shot")
            await self._do(self.joiner.capturing(now, self.cameras.recording))
            if self.recordings and not self.situation.pretend:
                self.situation.radar_busy_until = now + FULL_RECORDING_S
        elif state == "failed":
            await self._do(self.joiner.failed(now))
            if self.settings.club == PUTTER and self.cameras.recording:
                return  # the cameras may still have the putt
        if state == "calculating" and not self.joiner.busy():
            return  # the cameras already finished this putt, so nothing would say it's over
        if state in ("capturing", "calculating", "failed"):
            await self.send("shot_processing", {"state": state})

    async def _shot(self, shot: Mapping, now: float) -> None:
        if shot.get("swing_speed_duration_ms") is not None:
            return  # OpenFlight's speed training, which has no ball
        live = self.joiner.live(shot) is not None
        if not live and self.store.knows(shot):
            return
        self.joiner.log_file = self.log.name
        await self._radar_shot(shot, now)

    async def _radar_shot(self, shot: Mapping, now: float) -> None:
        impact = impact_time(shot)
        self._recall_putts(impact)
        since = self.store.setting("putter_since") or 0.0
        putting = self.settings.club == PUTTER and (impact is None or impact >= since)
        await self._do(self.joiner.shot(shot, now, putting))

    def _recall_putts(self, hit: float | None) -> None:
        """Finished ones too. What belongs to a putt can come long after it, when this program stopped in between."""
        if hit is not None:
            self.joiner.restore([a for a in self.store.swings_near(hit) if a.putt and self.joiner.find(a.uid) is None])

    async def read_log(self) -> None:
        if not self.mode_known:
            return  # whether these are real or pretend shots decides what may be shown of them
        now = self.clock()
        for file, entry in self.log.poll():
            if entry["type"] == "iwr6843_capture":
                if self.joiner.is_live(entry) or not self.store.knows_capture(entry):
                    await self._do(self.joiner.capture_line(entry, file, now))
            else:
                if self.joiner.live(entry) is None and not self.store.knows(entry):
                    self.joiner.log_file = file
                    await self._radar_shot(_as_sent(entry), now)
                await self._do(self.joiner.radar_finished(entry, file, now))

    # Cameras and the solver

    async def clip(self, uid: str, camera: int, first: float, last: float) -> None:
        await self._do(self.joiner.clip(uid, camera, first, last, self.clock()))
        self._save_attempt(self.joiner.find(uid))

    async def pictures(self, uid: str, clips: dict[int, Clip]) -> None:
        """Both cameras' pictures of one swing: keep them, then work out the numbers."""
        a = self.joiner.find(uid)
        hand = (a.settings if a and a.settings else self._settings_now())["hand"]
        for i, c in clips.items():
            if len(c.times):
                await self.clip(uid, i, float(c.times[0]), float(c.times[-1]))
        if self.clips:
            rig = self.cameras.rig
            about = {"uid": uid, "opened": a.opened if a else None, "hand": hand, "calibration": rig and rig.version}
            await asyncio.to_thread(self.clips.save, uid, clips, about)
            self.situation.storage = self.clips.room()
        await self._work_out(uid, clips, hand)

    async def _work_out(self, uid: str, clips: dict[int, Clip], hand: str) -> None:
        if self.cameras.rig is None:
            await self.solved(uid, Solved(notes=["the cameras aren't calibrated"]))
            return
        a = self.joiner.find(uid)
        if a and a.putt:
            await self.solved(uid, await self.solver(self.cameras.rig, clips, hand=hand, putt=True))
            return
        # Nothing can be sent before the radar's own shot, and one camera needs its speeds.
        until = self.clock() + FINAL_S
        while a and a.state == "open" and self.clock() < until:
            await asyncio.sleep(0.1)
        await self.solved(uid, await self.solver(self.cameras.rig, clips, hand=hand, **radar_speeds(a.of_shot if a else None)))

    async def solved(self, uid: str, got: Solved) -> None:
        a = self.joiner.find(uid)
        if a and a.putt:
            self._recall_putts(got.hit)
        await self._do(self.joiner.solved(uid, got.values, got.notes, self.clock(), got.ball_stayed, got.hit))
        if a and a.camera_done:
            a.notes += [n for n in a.disagreements() if n not in a.notes]
            self._save_attempt(a)
        if a and a.putt and a.state == "failed":
            await self.send("shot_processing", {"state": "failed"})
        await self.tick()

    async def resume(self) -> None:
        """Pictures that were kept but not worked out when this program stopped."""
        for a in list(self.joiner.attempts):
            if a.cameras_wanted and not a.camera_done and self.clips and (kept := self.clips.load(a.uid)):
                await self._work_out(a.uid, kept[0], kept[1]["hand"])

    async def ball_left(self) -> None:
        """A camera saw the ball go: the backup trigger, and the only one for a putt."""
        new = self.joiner.capturing(self.clock(), self.cameras.recording, "camera")
        await self._do(new)
        if new:
            await self.send("shot_processing", {"state": "capturing"})
        await self.tick()

    # From the screen and the Mac

    async def set_club(self, club: str, *, tell_openflight: bool = True) -> None:
        if club not in CLUBS:
            return
        if club == PUTTER != self.settings.club:
            self.store.set_setting("putter_since", self.clock())
        self._change(club=club)
        if tell_openflight:
            await self._tell_openflight_the_club()
        await self.send("club_changed", {"club": club, "selected": True})
        await self._send_number_states()
        await self.tick()  # a putt needs other things to be ready than a full swing

    async def _tell_openflight_the_club(self) -> None:
        if self.to_openflight and self.settings.club != PUTTER:  # it would turn a putter down
            self._told.append(self.settings.club)
            await self.to_openflight("set_club", {"club": self.settings.club})

    async def set_tags(self, **tags) -> None:
        self._change(**{k: v for k, v in tags.items() if v is not None})
        await self.send("tags_changed", self.tags())
        await self._send_number_states()

    async def set_shot_tags(self, timestamp: str, **tags) -> bool:
        """Corrects an old shot. Its numbers stay as they were."""
        saved = self.store.shot(timestamp=timestamp)
        if saved is None:
            return False
        tags = {k: v for k, v in tags.items() if v is not None}
        if saved["sent"]["club"] != PUTTER and tags.pop("green_speed_ft", None) and not tags:
            return False
        attempt = self.store.attempt(saved["uid"])
        settings = saved["settings"] | tags
        # Spin passes for one kind of ball only, so what may be shown is worked out again.
        sent = build_shot(attempt, timestamp, settings, self.passes) if attempt else saved["sent"] | tags
        self.store.replace_sent(saved["uid"], sent, settings)
        if not saved["deleted"]:  # a deleted one is sent when it's restored, with these tags
            await self.send("shot_update", {"shot": sent, "final": saved["final"]})
        return True

    async def set_deleted(self, timestamp: str, deleted: bool) -> bool:
        if not self.store.mark_deleted(timestamp, deleted):
            return False
        await self.send("shot_deleted" if deleted else "shot_restored", {"timestamp": timestamp})
        if not deleted:
            saved = self.store.shot(timestamp=timestamp)
            await self.send("shot_update", {"shot": saved["sent"], "final": saved["final"]})
        await self.send("session_state", self.session_state())  # all that OpenFlight itself sends
        return True

    async def change_settings(self, **changes) -> None:
        self._change(**changes)
        if "level_wait_s" in changes:
            self.to_body("set_wait", seconds=self.settings.level_wait_s)
        await self.send("unit_settings", self.settings.model_dump())
        await self.tick()

    def set_distances(self, **changes) -> dict:
        """OpenFlight reads these when it starts, so a change needs it restarted."""
        self.distances = Distances.model_validate(self.distances | changes).model_dump()
        self.store.set_setting("distances", self.distances)
        return self.distances

    # Alignment

    def alignment(self) -> dict:
        """For the screen's alignment page: what to draw over each camera's picture."""
        turn, c = self.settings.target_line_deg, self.cameras
        ball = c.ball()
        return {
            "target_line_deg": turn, "place": ball_place(ball, turn), "light_ok": c.light_ok,
            "cameras": overlay(c.rig, turn, ball) if c.rig and c.count else [],
            "calibrated": bool(c.rig and c.rig.measured),
        }

    async def drag_line(self, camera: int, x: float, y: float) -> None:
        """The line was dragged to this spot in one picture. Both pictures follow."""
        if self.cameras.rig is None or camera not in (0, 1):
            return
        angle = angle_through(self.cameras.rig, camera, (x, y), self.cameras.ball())
        if angle is not None:
            await self.change_settings(target_line_deg=round(max(-10.0, min(10.0, angle)), 1))

    # What's sent on connecting

    def tags(self) -> dict:
        return self.settings.model_dump(include={"location", "ball_type", "ball_dots", "green_speed_ft"})

    def session_state(self) -> dict:
        return {
            "mock_mode": self.situation.pretend if self.mode_known else None, "club": self.settings.club,
            "shots": self.store.session_shots(), "deleted": self.store.deleted_lately(),
            "message_version": MESSAGE_VERSION,
        }

    def number_states(self) -> dict:
        """For the unit's own screen, so a number that can't be shown isn't offered anywhere."""
        c = self.settings
        when = Conditions(c.club, c.ball_type, c.ball_dots, c.location)
        return {name: str(state) for name, state in states(when, self.passes).items()}

    # Every so often

    async def tick(self) -> None:
        now, s = self.clock(), self.situation
        await self._do(self.joiner.tick(now))
        s.cameras, s.reading, s.aligned = self.cameras.count, self.joiner.busy(), self.settings.aligned
        s.light_ok, s.putting = self.cameras.light_ok, self.settings.club == PUTTER
        s.ball_seen = not self.cameras.count or self.cameras.ball() is not None
        status = unit_status(s, now)
        if status.can_shoot or status.state == "reading":
            self.to_body("shot_may_come")  # locks the feet for a few seconds, and is sent again
        if s.pretend or (s.ball or {}).get("state") == "locked":
            self.to_body("ball_there")  # keeps the lights on
        out = status.model_dump()
        if out != self._last_status:
            self._last_status = out
            await self.send("unit_status", out)

    async def body_status(self, body: dict | None) -> None:
        before = self.situation.body
        if body is None and before and before.get("reason") == "safe_to_turn_off":
            return  # it finished folding and stopped, so that stays on the screen
        self.situation.body = body
        await self.send("body", body or {})
        if body and before and before["state"] == "level" and body["state"] != "level":
            self._change(aligned=False)  # it moved, so the target line has to be checked again
            await self.send("unit_settings", self.settings.model_dump())
        await self.tick()

    @property
    def last_status(self) -> dict | None:
        return self._last_status

    # Inside

    async def _do(self, effects: list[Effect]) -> None:
        for what, item in effects:
            if what == "loose":
                self.store.save_loose(item)
                log.warning("Not joined: %s, %s", item.what, item.why)
                continue
            if what in ("shot", "update"):
                await self._publish(what, item)
                continue
            if what == "opened":
                item.settings = self._settings_now()
                self.cameras.keep(item.uid)
            self._save_attempt(item)

    async def _publish(self, what: str, a: Attempt) -> None:
        saved = self.store.shot(uid=a.uid)
        if saved:
            timestamp, settings = saved["timestamp"], saved["settings"]
        else:
            timestamp = self.store.free_timestamp(a.of_timestamp)
            settings = (a.settings or self._settings_now()) | {"pretend": self.situation.pretend}
            if a.settings is None and settings["club"] == PUTTER:
                settings["club"] = (a.of_shot or {}).get("club")  # a full swing from before the putter was picked
        sent = build_shot(a, timestamp, settings, self.passes)
        # Saved first. Sending lets other work in, such as a tag being corrected, and saving after it
        # would put the old tag back.
        self.store.save(a, sent, settings, MATH_VERSION, self.cameras.rig.version if self.cameras.rig else None)
        if not (saved and saved["deleted"]):
            await self.send("shot_update" if saved else "shot", {"shot": sent, "final": a.state == "final"})

    def _settings_now(self) -> dict:
        body = self.situation.body or {}
        return self.settings.model_dump(
            include={"club", "location", "ball_type", "ball_dots", "hand", "target_line_deg", "green_speed_ft"}
        ) | {
            "distances": self.distances, "tilt_deg": body.get("tilt_deg"),
            "not_level": bool(body.get("not_level")), "pretend": self.situation.pretend,
        }

    def _save_attempt(self, a: Attempt | None) -> None:
        if a is not None:
            self.store.save_attempt(a)

    def _change(self, **changes) -> None:
        self.settings = UnitSettings.model_validate(self.settings.model_dump() | changes)
        self.store.set_setting("unit", self.settings.model_dump())

    async def _send_number_states(self) -> None:
        await self.send("number_states", self.number_states())


async def _solve_here(rig, clips, **more) -> Solved:
    return await asyncio.to_thread(solve, rig, clips, **more)


def radar_speeds(of_shot: Mapping | None) -> dict[str, float | None]:
    """In m/s, for when only one camera saw it."""
    got = from_shot(of_shot or {})
    return {
        name: got[field].value * 0.44704 if field in got else None
        for name, field in (("ball_mps", "ball_speed_mph"), ("club_mps", "club_speed_mph"))
    }


def _as_sent(entry: Mapping) -> dict:
    """A shot from the log, without what the log adds."""
    return {k: v for k, v in entry.items() if k not in ("ts", "type", "pipeline_ms", "readings", "iwr6843_onboard")}
