"""How F.O.S.S. Launch Test reads the unit, and keeps in step with it.

The app itself is in Swift and isn't in this repository. This is the pattern for its changes in
step 11, small enough to carry over, and what the unit's messages are tested with. It works with
our unit and with OpenFlight itself.

    python -m tools.launch_test 127.0.0.1:8080       # prints what the app would see
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

import aiohttp

# Reading one shot


@dataclass(frozen=True)
class Number:
    """Just as the unit sent it. Nothing is converted here."""

    value: float
    unit: str
    kind: str
    field: str
    moment: str | None = None
    error: float | None = None


FIELDS: dict[str, tuple[tuple[str, str], ...]] = {
    "ball_speed": (("ball_speed_mph", "mph"),),
    "club_speed": (("club_speed_mph", "mph"),),
    "smash_factor": (("smash_factor", ""),),
    "launch_angle": (("launch_angle_vertical", "deg"),),
    "launch_direction": (("launch_angle_horizontal", "deg"),),
    "spin_rate": (("spin_rpm", "rpm"),),
    "spin_axis": (("spin_axis_deg", "deg"),),
    "club_path": (("club_path_deg", "deg"),),
    "attack_angle": (("club_angle_deg", "deg"),),
    "face_angle": (("face_angle_deg", "deg"), ("face_angle_max_compression_deg", "deg")),
    "dynamic_loft": (("dynamic_loft_deg", "deg"),),
    "impact_side": (("impact_side_mm", "mm"),),  # the app compares in inches
    "impact_height": (("impact_height_mm", "mm"),),
    "low_point": (("low_point_in", "in"),),
    "carry": (("carry_spin_adjusted", "yd"),),
    "total": (("total_yards", "yd"),),
    "side": (("side_yards", "yd"),),
    "peak_height": (("peak_height_ft", "ft"),),
    "landing_angle": (("landing_angle_deg", "deg"),),
    "putt_distance": (("putt_distance_ft", "ft"),),  # the roll on a flat green, always estimated
    # The app has no place for these four yet.
    "face_to_path": (("face_to_path_deg", "deg"),),
    "spin_loft": (("spin_loft_deg", "deg"),),
    "swing_plane": (("swing_plane_deg", "deg"),),
    "swing_direction": (("swing_direction_deg", "deg"),),
}
CLUB_NUMBERS = {"club_speed", "club_path", "attack_angle"}
"""The ones with a moment that 0.1.0 reads."""


def _number(v: object) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return None
    return float(v)


def is_ours(shot: Mapping) -> bool:
    """Sent by our unit, not by OpenFlight itself."""
    return _number(shot.get("message_version")) is not None


def read(shot: Mapping) -> dict[str, list[Number]]:
    """The numbers to show. The first of each is the one shown big."""
    return _read(shot, "") if is_ours(shot) else read_0_1_0(shot)


def read_trials(shot: Mapping) -> dict[str, list[Number]]:
    """For scoring in Compare only, never among the numbers above."""
    return _read(shot, "trial_") if is_ours(shot) else {}


def _read(shot: Mapping, prefix: str) -> dict[str, list[Number]]:
    out: dict[str, list[Number]] = {}
    for name, fields in FIELDS.items():
        for f, unit in fields:
            at = prefix + f
            v = _number(shot.get(at))
            if v is not None:
                # A number that doesn't say how it was got is never called measured.
                kind = shot.get(f"{at}_kind") or "estimated"
                out.setdefault(name, []).append(
                    Number(v, unit, kind, at, shot.get(f"{at}_moment"), _number(shot.get(f"{at}_error")))
                )
    return out


def read_0_1_0(shot: Mapping) -> dict[str, list[Number]]:
    """What version 0.1.0 of the app gets from a shot, by its rules. Still right for OpenFlight itself."""
    out: dict[str, list[Number]] = {}

    def put(name: str, at: str, kind: str, above_zero: bool = False) -> None:
        v = _number(shot.get(at))
        if v is not None and (v > 0 or not above_zero):
            moment = "unknown" if name in CLUB_NUMBERS else None
            out.setdefault(name, []).append(Number(v, FIELDS[name][0][1], kind, at, moment))

    put("ball_speed", "ball_speed_mph", "measured", True)
    put("club_speed", "club_speed_mph", "measured", True)
    put("smash_factor", "smash_factor", "calculated", True)
    for name, at in (("launch_angle", "launch_angle_vertical"), ("launch_direction", "launch_angle_horizontal")):
        source = shot.get(f"{at}_source") or shot.get("angle_source")
        put(name, at, "estimated" if source == "estimated" else "measured")
    worked_out = shot.get("spin_source") == "calculated"
    put("spin_rate", "spin_rpm", "calculated" if worked_out else "measured", True)
    if worked_out:
        put("spin_rate", "spin_rpm_measured", "measured", True)
    put("spin_axis", "spin_axis_deg", "measured")
    fused = isinstance(shot.get("experimental_fused_status"), str)
    for name, own, tried in (("club_path", "club_path_deg", "club_path_deg"), ("attack_angle", "club_angle_deg", "attack_angle_deg")):
        if _number(shot.get(own)) is not None:
            put(name, own, "measured")
        elif _number(shot.get(f"experimental_fused_{tried}")) is not None:
            put(name, f"experimental_fused_{tried}", "estimated")
        elif not fused:
            put(name, f"experimental_{tried}", "estimated")
    put("carry", "carry_spin_adjusted" if (_number(shot.get("carry_spin_adjusted")) or 0) > 0 else "estimated_carry_yards", "estimated", True)
    if _number(shot.get("descent_angle_deg")) is not None:
        put("landing_angle", "descent_angle_deg", "measured")
    else:
        put("landing_angle", "landing_angle_deg", "estimated")
    return out


# A session

TAGS = ("location", "ball_type", "ball_dots", "green_speed_ft")
"""The green speed is None on a shot that isn't a putt."""


@dataclass
class Kept:
    """One shot as the app keeps it."""

    id: str
    sent: dict = field(default_factory=dict)
    numbers: dict[str, list[Number]] = field(default_factory=dict)
    trials: dict[str, list[Number]] = field(default_factory=dict)
    tags: dict = field(default_factory=dict)
    final: bool = False
    deleted: bool = False
    deleted_on_unit: bool = False
    """As the unit last said. A delete or restore there counts only when this changes."""
    recovered: bool = False
    """Hit while the link was down."""


@dataclass
class Waiting:
    """Something changed in the app that the unit hasn't confirmed."""

    number: int
    event: str
    data: dict


class AppSide:
    """No network in here: messages go in with `got`, and `to_send` is what goes out."""

    def __init__(self, pretend: bool = False, shots: list[Kept] | None = None, waiting: dict[str, Waiting] | None = None):
        """For a session that's opened again: the shots it has, and what the unit hadn't confirmed."""
        self.pretend = pretend
        self.shots: dict[str, Kept] = {s.id: s for s in shots or []}
        self.waiting: dict[str, Waiting] = waiting or {}
        self.refused: list[tuple[str, str]] = []
        self.status: dict = {}
        self.doing: str | None = None
        self.club: str | None = None
        self.tags: dict = {}
        self.wrong_kind: bool | None = None
        """The unit's shots aren't what this session is for. None: it hasn't said."""
        self.ours = False
        """Our unit, not OpenFlight itself."""
        self.in_step = False
        self._unit_club: str | None = None
        self._unit_tags: dict = {}
        self._before: set[str] | None = None
        """What the unit already had when this session first met it."""
        self._count = max((w.number for w in self.waiting.values()), default=0)

    # What the unit sends

    def link_up(self) -> None:
        self.in_step, self.wrong_kind, self.ours = False, None, False

    def link_down(self) -> None:
        self.in_step, self.doing, self.status = False, None, {}

    def got(self, event: str, data: Mapping) -> None:
        """Unknown events are ignored."""
        match event:
            case "session_state":
                self._state(data)
            case "shot" | "shot_update":
                self.doing = None
                self._take(data.get("shot") or {}, new=event == "shot", final=bool(data.get("final")))
            case "shot_deleted" | "shot_restored":
                self._on_unit(str(data.get("timestamp")), event == "shot_deleted")
            case "shot_processing":
                self.doing = data.get("state")
            case "club_changed":
                self._unit_club = data.get("club")
                self._agree("club")
            case "tags_changed":
                self._unit_tags = {k: data[k] for k in TAGS if k in data}
                self._agree("tags")
            case "unit_status":
                self.status = dict(data)
                # After a practice stroke with the putter there's no shot and no "failed". Only this says it's over.
                if data.get("state") != "reading" and self.doing != "failed":
                    self.doing = None

    def _state(self, data: Mapping) -> None:
        self.ours = _number(data.get("message_version")) is not None
        if isinstance(data.get("mock_mode"), bool):
            self.wrong_kind = data["mock_mode"] != self.pretend
        if self.wrong_kind is None:
            return  # it comes again once the unit knows
        if self.wrong_kind:
            return
        shots = {s["timestamp"]: s for s in data.get("shots") or [] if s.get("timestamp")}
        new = self._missed(list(shots))
        if self._before is None:
            self._before = set(shots) - self.shots.keys() - new
        for i, s in shots.items():
            if i in self.shots or i in new:
                # A list doesn't say whether a shot is finished, so it doesn't change that.
                self._take(s, late=i in new)
                self._on_unit(i, False)
        for i in data.get("deleted") or []:
            self._on_unit(i, True)
        self.in_step = True

    def _missed(self, listed: list[str]) -> set[str]:
        """The ones hit while the app wasn't listening."""
        if self._before is not None:
            return {i for i in listed if i not in self._before and i not in self.shots}
        mine = [n for n, i in enumerate(listed) if i in self.shots]
        if mine:  # the session was opened again: everything after its last shot
            return set(listed[mine[-1] + 1:])
        last = max(self.shots, default=None)
        return {i for i in listed if last is not None and i > last}

    def _take(self, shot: Mapping, *, new: bool = True, late: bool = False, final: bool | None = None) -> None:
        i = shot.get("timestamp")
        if not i or self.wrong_kind is not False or shot.get("swing_speed_duration_ms") is not None:
            return
        kept = self.shots.get(i)
        if kept is None:
            if not new or (self._before and i in self._before):
                return  # an update never adds a shot: it can be for one from before this session
            kept = self.shots[i] = Kept(i, recovered=late)
        kept.sent, kept.numbers, kept.trials = dict(shot), read(shot), read_trials(shot)
        if final is not None:
            kept.final = final
        self._agree(f"tags {i}")

    def _on_unit(self, i: str, deleted: bool) -> None:
        kept = self.shots.get(i)
        if kept is None or kept.deleted_on_unit == deleted:
            return
        kept.deleted_on_unit = deleted
        self._agree(f"deleted {i}")

    def _agree(self, key: str) -> None:
        """The unit's word counts, unless something changed here is still waiting."""
        if key in self.waiting:
            return
        what, _, i = key.partition(" ")
        if what == "club":
            self.club = self._unit_club or self.club
        elif not i:
            self.tags = self.tags | self._unit_tags
        elif kept := self.shots.get(i):
            if what == "deleted":
                kept.deleted = kept.deleted_on_unit
            else:
                kept.tags |= {k: kept.sent[k] for k in TAGS if k in kept.sent}

    # What's changed in the app. It counts here at once, and is sent when the unit can hear it.

    def delete(self, i: str) -> None:
        self.shots[i].deleted = True
        self._later(f"deleted {i}", "delete_shot", {"timestamp": i})

    def restore(self, i: str) -> None:
        self.shots[i].deleted = False
        self._later(f"deleted {i}", "restore_shot", {"timestamp": i})

    def tag_shot(self, i: str, **tags) -> None:
        self.shots[i].tags |= tags
        self._later(f"tags {i}", "set_shot_tags", {"timestamp": i, **self._not_sent(f"tags {i}"), **tags})

    def tag_next(self, **tags) -> None:
        self.tags |= tags
        self._later("tags", "set_tags", self._not_sent("tags") | tags)

    def pick(self, club: str) -> None:
        self.club = club
        self._later("club", "set_club", {"club": club})

    def _not_sent(self, key: str) -> dict:
        return {k: v for k, v in self.waiting[key].data.items() if k in TAGS} if key in self.waiting else {}

    def _later(self, key: str, event: str, data: dict) -> None:
        self._count += 1
        self.waiting[key] = Waiting(self._count, event, data)  # in place of an earlier one for the same thing

    def to_send(self) -> list[Waiting]:
        """Oldest first. Nothing before the unit has said what it is and what it has."""
        if not self.in_step:
            return []
        if not self.ours:
            # OpenFlight itself knows only the club. A delete there couldn't be undone, so it isn't sent.
            self.waiting = {k: w for k, w in self.waiting.items() if w.event == "set_club"}
        return sorted(self.waiting.values(), key=lambda w: w.number)

    def answered(self, number: int, answer: Mapping | None) -> None:
        """The unit has it. An answer to something that was changed again since doesn't count."""
        key = next((k for k, w in self.waiting.items() if w.number == number), None)
        if key is None:
            return
        done = self.waiting.pop(key)
        if answer and not answer.get("ok", True):
            self.refused.append((done.event, str(answer.get("error"))))
        elif done.event == "set_shot_tags" and (kept := self.shots.get(done.data["timestamp"])) and kept.deleted_on_unit:
            # No update comes for a deleted shot until it's restored.
            kept.sent |= {k: done.data[k] for k in TAGS if k in done.data}
        # What came of it was sent before the answer, and so was anything that changed it again.
        self._agree(key)

    @property
    def live(self) -> list[Kept]:
        return [s for s in self.shots.values() if not s.deleted]


# The link


class Link:
    """A bare web socket with Socket.IO's messages in it, like the app's own. Tries again until closed."""

    def __init__(self, app: AppSide, address: str, heard: Callable[[str, dict], None] = lambda *_: None, retry_s: float = 1.0):
        self.app, self.heard, self._retry_s = app, heard, retry_s
        self.url = f"ws://{address}/socket.io/?EIO=4&transport=websocket"
        self._ws: aiohttp.ClientWebSocketResponse | None = None
        self._sent: set[int] = set()

    async def run(self) -> None:
        async with aiohttp.ClientSession() as session:
            while True:
                with contextlib.suppress(aiohttp.ClientError, OSError, TimeoutError, ValueError):
                    async with session.ws_connect(self.url, timeout=aiohttp.ClientWSTimeout(ws_close=1), max_msg_size=1 << 24) as ws:
                        await self._talk(ws)
                self._ws = None
                self.app.link_down()
                await asyncio.sleep(self._retry_s)

    async def _talk(self, ws: aiohttp.ClientWebSocketResponse) -> None:
        quiet = 8.0
        while True:
            m = await ws.receive(timeout=quiet)
            if m.type is not aiohttp.WSMsgType.TEXT:
                return
            t = m.data
            if t.startswith("0"):
                said = json.loads(t[1:])
                quiet = (said["pingInterval"] + said["pingTimeout"]) / 1000 + 5
                self.app.link_up()
                self._sent.clear()
                await ws.send_str("40")
            elif t == "2":
                await ws.send_str("3")
            elif t.startswith("40"):
                self._ws = ws
            elif t.startswith("42["):
                name, *rest = json.loads(t[2:])
                data = rest[0] if rest and isinstance(rest[0], dict) else {}
                self.app.got(name, data)
                self.heard(name, data)
            elif t.startswith("43"):
                number, _, rest = t[2:].partition("[")
                answer = json.loads("[" + rest)
                self.app.answered(int(number), answer[0] if answer and isinstance(answer[0], dict) else None)
            elif t.startswith(("1", "41", "44")):
                return
            await self.flush()

    async def flush(self) -> None:
        """Call after every change made in the app."""
        if self._ws is None or self._ws.closed:
            return
        for w in self.app.to_send():
            if w.number not in self._sent:
                self._sent.add(w.number)
                await self._ws.send_str(f"42{w.number}" + json.dumps([w.event, w.data]))


async def _watch(address: str, pretend: bool) -> None:
    app = AppSide(pretend=pretend)

    def heard(event: str, data: dict) -> None:
        if event in ("shot", "shot_update") and app.wrong_kind is False:
            kept = app.shots.get(data["shot"]["timestamp"])
            shown = {n: f"{v[0].value:g} {v[0].unit} {v[0].kind}" for n, v in kept.numbers.items()} if kept else {}
            print(event, "final" if data.get("final") else "", kept and kept.tags, json.dumps(shown, indent=1))
        elif event == "session_state":
            print("connected to", "our unit" if app.ours else "OpenFlight", "with the wrong kind of shots" if app.wrong_kind else "")
        else:
            print(event, json.dumps(data))

    await Link(app, address, heard).run()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("address", nargs="?", default="127.0.0.1:8080")
    p.add_argument("--real", action="store_true", help="for a unit with real shots. Otherwise only pretend ones are read")
    a = p.parse_args()
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(_watch(a.address, not a.real))
