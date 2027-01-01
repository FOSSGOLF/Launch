"""A pretend launch monitor for F.O.S.S. Launch Test: our real server, with made-up shots.

    python -m tools.pretend_unit                     # a shot each time you press Return
    python -m tools.pretend_unit --every 15          # and one every 15 seconds
    python -m tools.pretend_unit --numbers today     # only what the real unit would show today

In Launch Test, start a practice session and connect to 127.0.0.1. Everything it sends says it's
pretend, so Launch Test never saves it among real shots. Type `help` for the rest: a missed shot,
a dropped link, deleting, and changing tags.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import logging
import math
import random
import shlex
import sys
import tempfile
import time
from collections.abc import Awaitable, Callable
from datetime import datetime
from pathlib import Path

from aiohttp import web

from foss_launch.clubs import PUTTER
from foss_launch.metrics import Value
from foss_launch.server.app import PORT, Server
from foss_launch.show.passes import Passes
from foss_launch.solve.solver import Solved

HELP = """Return or shot   one shot (shot 5: five)       miss            a shot it can't read
practice         a swing with no ball          drop 10         no link for 10 seconds
delete, restore  the newest shot               club 7-iron     pick a club
tags outdoor rct dots   for the next shots     retag indoor normal plain   the newest shot
quit"""
WORDS = {
    "indoor": {"location": "indoor"}, "outdoor": {"location": "outdoor"}, "rct": {"ball_type": "rct"},
    "normal": {"ball_type": "normal"}, "dots": {"ball_dots": True}, "plain": {"ball_dots": False},
}


class PretendOpenFlight:
    """Stands in for our link to OpenFlight. Says what OpenFlight says for one shot, at its pace."""

    def __init__(self, on_event: Callable[[str, dict], Awaitable[None]], logs: Path, pace: float, seed: int | None):
        self._on_event, self._pace, self._random = on_event, pace, random.Random(seed)
        self._log = logs / f"session_{datetime.now():%Y%m%d_%H%M%S_%f}.jsonl"
        self._club, self._number, self._one = "7-iron", 0, asyncio.Lock()
        self._shots: set[asyncio.Task] = set()
        self.putting: Callable[[], bool] = lambda: False
        """OpenFlight has no putter and can't read a putt, so a pretend one comes from the cameras alone."""
        self.putt: Callable[[float, bool, bool], Awaitable[None]]
        self.solved: Callable[[dict, Solved], Awaitable[None]]

    async def run(self) -> None:
        self._log.parent.mkdir(parents=True, exist_ok=True)
        self._log.touch()
        await self._on_event("connected", {})
        await self._on_event("session_state", {"mock_mode": True, "shots": []})
        try:
            await asyncio.Event().wait()
        finally:
            for t in self._shots:
                t.cancel()

    async def send(self, event: str, data: dict | None = None) -> bool:
        data = data or {}
        if event == "set_club":
            self._club = data["club"]
        elif event == "simulate_shot":  # not waited for, as with the real one
            t = asyncio.create_task(self.hit(miss=data.get("fail") is True))
            self._shots.add(t)
            t.add_done_callback(self._shots.discard)
        return True

    async def hit(self, *, miss: bool = False, practice: bool = False) -> None:
        """Speeds first, then the radar's angles, then what the cameras saw. One shot at a time."""
        async with self._one:
            impact = time.time()
            if self.putting():
                await self.putt(impact, miss, practice)
                return
            await self._on_event("shot_processing", {"state": "capturing"})
            await self._wait(0.2)
            await self._on_event("shot_processing", {"state": "calculating"})
            await self._wait(0.4)
            if miss:
                await self._on_event("shot_processing", {"state": "failed"})
                return
            shot, seen = self._make(impact, practice)
            await self._on_event("shot", {"shot": shot | dict.fromkeys(("launch_angle_vertical", "launch_angle_horizontal", "spin_rpm"))})
            if not practice:
                await self._wait(0.7)
                await self._on_event("shot_update", {"shot": shot})
            await self._wait(0.5)
            await self.solved(shot, seen)
            with self._log.open("a") as f:  # its log says when it's done with a shot
                f.write(json.dumps({"type": "shot_detected", **shot}) + "\n")

    async def _wait(self, seconds: float) -> None:
        await asyncio.sleep(seconds * self._pace)

    def _make(self, impact: float, practice: bool) -> tuple[dict, Solved]:
        from openflight.clubs import ClubType
        from openflight.clubs.physics import get_club_physics

        r, club = self._random, get_club_physics(ClubType(self._club))
        self._number += 1
        ball = r.gauss(club.average_ball_speed_mph, 3)
        up, side = r.gauss(club.optimal_launch_deg, 1.5), r.gauss(0, 2)
        spin, attack, path = r.gauss(club.typical_spin_rpm, 300), r.gauss(-3, 1), r.gauss(0, 2)
        shot = {
            "shot_number": self._number, "timestamp": datetime.fromtimestamp(impact).isoformat(), "impact_timestamp": impact,
            "club": self._club, "ball_speed_mph": 0.0 if practice else ball, "club_speed_mph": ball / club.optimal_smash,
            "launch_angle_vertical": up, "launch_angle_vertical_source": "mock",
            "launch_angle_horizontal": side, "launch_angle_horizontal_source": "mock", "angle_source": "mock",
            "spin_rpm": spin if r.random() < 0.7 else None, "spin_source": "measured", "practice_swing": practice,
        }
        if practice:
            shot |= dict.fromkeys(("launch_angle_vertical", "launch_angle_horizontal", "spin_rpm"))
        face, loft = side + 0.2 * (side - path), up * 1.2

        def seen(v: float, error: float, club_number: bool = True) -> Value:
            return Value(v, "measured", "pretend", error, "first_touch" if club_number else None)

        values = {
            "club_path_deg": seen(path, 0.5), "club_angle_deg": seen(attack, 0.5),
            "swing_plane_deg": seen(r.gauss(58, 2), 1.5), "swing_direction_deg": seen(path + attack / math.tan(math.radians(58)), 0.8),
            "low_point_in": Value(r.gauss(3, 1), "measured", "pretend", 0.6),
        }
        if not practice:
            values |= {
                "face_angle_deg": seen(face, 0.7), "dynamic_loft_deg": seen(loft, 0.8),
                "face_angle_max_compression_deg": Value(face + r.gauss(0.3, 0.2), "calculated", "pretend", 1.0, "max_compression"),
                "face_to_path_deg": Value(face - path, "calculated", "pretend", 0.9, "first_touch"),
                "spin_loft_deg": Value(loft - attack, "calculated", "pretend", 1.0, "first_touch"),
                "impact_side_mm": Value(r.gauss(0, 8), "measured", "pretend", 2.0),
                "impact_height_mm": Value(r.gauss(0, 5), "measured", "pretend", 2.0),
                "spin_axis_deg": Value(r.gauss(0, 5), "measured", "pretend", 1.5),
            }
        for name in ("swing_plane_deg", "impact_height_mm"):
            if r.random() < 0.15:
                values.pop(name, None)  # a dash now and then, as with real shots
        return shot, Solved(values, hit=impact, ball_stayed=practice)


class PretendUnit:
    """The real server and the stand-in, on one port, with a link that can be cut."""

    def __init__(self, data: Path, port: int, host: str = "127.0.0.1", *, today: bool = False, pace: float = 1.0, seed: int | None = None):
        self.host, self.port = host, port
        self.server = s = Server(data, "", data / "body.sock", recordings=False)
        self.unit = s.unit
        s.openflight = self.openflight = PretendOpenFlight(s._from_openflight, data / "openflight", pace, seed)
        self.openflight.solved, self.openflight.putt = self._solved, self._putt
        self.openflight.putting = lambda: self.unit.settings.club == PUTTER
        self.unit.to_openflight = self.openflight.send
        if today:
            self.unit.pretend_passes = Passes.load()

    async def start(self) -> PretendUnit:
        await self.unit.change_settings(aligned=True)
        self._runner = web.AppRunner(self.server.web, access_log=None)
        await self._runner.setup()
        await self._listen()
        return self

    async def _listen(self) -> None:
        self._site = web.TCPSite(self._runner, self.host, self.port, reuse_address=True)
        await self._site.start()

    async def stop(self) -> None:
        self.cut()
        await self._runner.cleanup()

    def cut(self) -> None:
        """Every link goes at once, with no goodbye."""
        io = self.server.io
        for sid, _ in list(io.manager.get_participants("/", None)):
            transport = io.get_environ(sid)["aiohttp.request"].transport
            if transport:
                transport.abort()

    async def drop(self, seconds: float) -> None:
        """Out of reach for a while, but shots carry on. Then it's back."""
        await self._site.stop()
        self.cut()
        await asyncio.sleep(seconds)
        await self._listen()

    async def _solved(self, shot: dict, seen: Solved) -> None:
        a = self.unit.joiner.live(shot)
        if a:
            await self.unit.solved(a.uid, seen)

    async def _putt(self, impact: float, miss: bool, practice: bool) -> None:
        """As the real cameras will: they see the ball go, and a little later know how."""
        r, wait, joiner = self.openflight._random, self.openflight._wait, self.unit.joiner
        await self._on_ball_left()
        a = joiner.attempts[-1]
        await wait(1.2)
        ball, path = max(1.5, r.gauss(5, 1.2)), r.gauss(0, 1)

        def seen(v: float, error: float, club_number: bool = False) -> Value:
            return Value(v, "measured", "pretend", error, "first_touch" if club_number else None)

        values = {
            "ball_speed_mph": seen(ball, 0.1), "launch_angle_horizontal": seen(0.3 * path + r.gauss(0, 0.8), 0.15),
            "club_speed_mph": seen(ball / 1.6, 0.2), "club_path_deg": seen(path, 0.5, True), "club_angle_deg": seen(r.gauss(1.5, 0.8), 0.6, True),
        }
        none = miss or practice
        await self.unit.solved(a.uid, Solved({} if none else values, ball_stayed=practice, hit=None if none else impact))

    async def _on_ball_left(self) -> None:
        cameras = self.unit.cameras
        before, cameras.recording = cameras.recording, 2
        try:
            await self.unit.ball_left()
        finally:
            cameras.recording = before

    def newest(self, deleted: bool = False) -> str | None:
        shots = self.server.store.session_shots(deleted)
        return shots[-1]["timestamp"] if shots else None

    async def do(self, line: str) -> str | None:
        """One typed line. What to say back, if anything."""
        what, *more = shlex.split(line) or ["shot"]
        of = self.openflight
        match what:
            case "shot":
                for _ in range(int(more[0]) if more else 1):
                    await of.hit()
            case "miss":
                await of.hit(miss=True)
            case "practice":
                await of.hit(practice=True)
            case "drop":
                await self.drop(float(more[0]) if more else 10)
                return "The link is back."
            case "delete" | "restore":
                at = self.newest(deleted=what == "restore")
                if at is None:
                    return "There's no shot for that."
                await self.unit.set_deleted(at, what == "delete")
            case "club":
                await self.unit.set_club(more[0])
            case "tags" | "retag":
                tags = {k: v for w in more for k, v in WORDS[w].items()}
                if what == "tags":
                    await self.unit.set_tags(**tags)
                elif at := self.newest():
                    await self.unit.set_shot_tags(at, **tags)
            case _:
                return HELP
        return None


async def _run(args: argparse.Namespace, data: Path) -> None:
    unit = await PretendUnit(data, args.port, args.host, today=args.numbers == "today").start()
    print(f"Pretend unit on {args.host}:{args.port}. Nothing here is a real shot.\n{HELP}", flush=True)
    lines: asyncio.Queue[str] = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def typed() -> None:
        line = sys.stdin.readline()
        if not line:
            loop.remove_reader(sys.stdin)  # nobody's typing: carry on
        else:
            lines.put_nowait(line)

    async def every() -> None:
        while args.every:
            await asyncio.sleep(args.every)
            await unit.openflight.hit()

    async def one(line: str) -> None:
        try:
            said = await unit.do(line)
        except (KeyError, ValueError, IndexError):
            said = HELP
        if said:
            print(said, flush=True)

    with contextlib.suppress(OSError, PermissionError):
        loop.add_reader(sys.stdin, typed)
    tasks = {asyncio.create_task(every())}
    try:
        while (line := (await lines.get()).strip()) != "quit":
            t = asyncio.create_task(one(line))  # so shots can be hit while the link is down
            tasks.add(t)
            t.add_done_callback(tasks.discard)
    finally:
        for t in list(tasks):
            t.cancel()
        await unit.stop()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--host", default="127.0.0.1", help="0.0.0.0 lets other computers on your network connect")
    p.add_argument("--port", type=int, default=PORT)
    p.add_argument("--every", type=float, metavar="SECONDS", help="hit a shot by itself this often")
    p.add_argument("--numbers", choices=("all", "today"), default="all", help="today: only the ones that have passed")
    p.add_argument("--data", type=Path, help="keep the shots here. Otherwise they're gone when it stops")
    args = p.parse_args()
    logging.basicConfig(level=logging.WARNING)
    with contextlib.suppress(KeyboardInterrupt), tempfile.TemporaryDirectory() as temp:
        asyncio.run(_run(args, args.data or Path(temp)))


if __name__ == "__main__":
    main()
