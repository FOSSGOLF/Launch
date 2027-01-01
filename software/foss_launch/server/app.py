"""foss-server: the one program the screen and the Mac talk to. Socket.IO on port 8080."""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import ipaddress
import logging
import random
import time
from collections.abc import Mapping
from pathlib import Path

import socketio
from aiohttp import web
from pydantic import ValidationError

from ..cameras.link import Cameras, PretendCameras
from ..cameras.pretend_putt import pretend_putt
from ..clubs import PUTTER
from ..messages.types import TO_UNIT
from ..solve.solver import Solved
from ..store.database import Store
from ..store.files import ClipFolder
from .body_link import BodyLink
from .openflight_client import OpenFlightClient
from .settings import BodyOrder, data_folder
from .solver_link import SolverLink
from .unit import Unit

log = logging.getLogger(__name__)
PORT = 8080
SCREEN = "screen"
SCREEN_FILES = Path(__file__).resolve().parents[2] / "ui" / "dist"
SCREEN_ONLY = {
    "change_settings", "change_distances", "save_pages", "body", "get_history", "simulate_shot",
    "get_alignment", "drag_line",
}
"""The unit's own screen may do these. A Mac or phone on the Wi-Fi can't."""
FOR_SCREEN = {"unit_settings", "distances", "pages", "number_states", "body"}


def is_local_network(address: str | None) -> bool:
    try:
        a = ipaddress.ip_address((address or "").split("%")[0])
    except ValueError:
        return False
    a = getattr(a, "ipv4_mapped", None) or a
    return a.is_loopback or a.is_link_local or a.is_private


def is_this_unit(address: str | None) -> bool:
    try:
        a = ipaddress.ip_address(address or "")
    except ValueError:
        return False
    return (getattr(a, "ipv4_mapped", None) or a).is_loopback


class Server:
    def __init__(self, data: Path, openflight_url: str, body_socket: Path, recordings: bool = True, cameras: Cameras | None = None):
        # Only pages from this server itself may connect from a browser. Launch Test isn't one.
        self.io = socketio.AsyncServer(async_mode="aiohttp", cors_allowed_origins=None, always_connect=True, max_http_buffer_size=100_000)
        self.web = web.Application(middlewares=[_local_only])
        self.store = Store(data / "shots.db")
        self.openflight = OpenFlightClient(openflight_url, self._from_openflight)
        self.body = BodyLink(body_socket, self._from_body)
        self.solver = SolverLink()
        self.unit = Unit(
            self.store, self._send, log_folder=data / "openflight",
            to_openflight=self.openflight.send, to_body=self.body.send, recordings=recordings, boot=_boot(),
            cameras=cameras, clips=ClipFolder(data / "clips"), solver=self.solver,
        )
        self.io.on("connect", self._connect)
        self.io.on("*", self._event)
        self.io.attach(self.web)
        self.web.router.add_get("/camera/{which:[01]}", self._picture)
        if SCREEN_FILES.is_dir():
            self.web.router.add_get("/", lambda _: web.FileResponse(SCREEN_FILES / "index.html"))
            self.web.router.add_static("/", SCREEN_FILES)
        self._tasks: list[asyncio.Task] = []
        self.web.on_startup.append(self._start)
        self.web.on_cleanup.append(self._stop)

    async def _send(self, event: str, data: dict) -> None:
        await self.io.emit(event, data, room=SCREEN if event in FOR_SCREEN else None)

    async def _picture(self, request: web.Request) -> web.Response:
        """A live picture for the alignment page. Pictures of the room never leave the unit."""
        if not is_this_unit(request.remote):
            raise web.HTTPForbidden
        got = await asyncio.to_thread(self.unit.cameras.picture, int(request.match_info["which"]))
        if got is None:
            raise web.HTTPNotFound
        return web.Response(body=got[0], content_type=got[1], headers={"Cache-Control": "no-store"})

    async def _start(self, _) -> None:
        self.unit.clips.clean()
        await self.unit.read_log()  # shots hit while this program was down
        self._tasks = [
            asyncio.create_task(t)
            for t in (self.openflight.run(), self.body.run(), self._every_so_often(), self.unit.resume())
        ]

    async def _stop(self, _) -> None:
        for t in self._tasks:
            t.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self.solver.close()
        self.store.close()

    async def _every_so_often(self) -> None:
        while True:
            await asyncio.sleep(0.2)
            try:
                await self.unit.read_log()
                await self.unit.tick()
            except Exception:
                log.exception("A regular check failed")

    async def _from_openflight(self, event: str, data: dict) -> None:
        if event == "shot":
            await self.unit.read_log()  # so a new log file is known before its first shot
        await self.unit.from_openflight(event, data)

    async def _from_body(self, status: dict | None) -> None:
        await self.unit.body_status(status)

    async def _connect(self, sid: str, environ: Mapping, auth: object = None) -> None:
        # The same three things OpenFlight sends first, then ours.
        u = self.unit
        await self.io.emit("club_changed", {"club": u.settings.club}, to=sid)
        await self.io.emit("session_state", u.session_state(), to=sid)
        await self.io.emit("tags_changed", u.tags(), to=sid)
        if u.last_status:
            await self.io.emit("unit_status", u.last_status, to=sid)
        if self._on_unit(environ):
            await self.io.enter_room(sid, SCREEN)
            await self.io.emit("unit_settings", u.settings.model_dump(), to=sid)
            await self.io.emit("distances", u.distances, to=sid)
            await self.io.emit("pages", self.store.setting("pages"), to=sid)
            await self.io.emit("number_states", u.number_states(), to=sid)
            await self.io.emit("body", u.situation.body or {}, to=sid)

    @staticmethod
    def _on_unit(environ: Mapping) -> bool:
        return is_this_unit(environ["aiohttp.request"].remote)

    async def _event(self, event: str, sid: str, data: object = None) -> dict:
        """Checks every value before using it. Answers with ok, or the reason why not."""
        try:
            if event in TO_UNIT:
                return await self._from_anyone(event, sid, data)
            if event in SCREEN_ONLY:
                if not self._on_unit(self.io.get_environ(sid)):
                    return {"ok": False, "error": "only on the unit's own screen"}
                return await self._from_screen(event, sid, data if isinstance(data, dict) else {})
        except ValidationError as error:
            return {"ok": False, "error": "; ".join(e["msg"] for e in error.errors())}
        except Exception:
            log.exception("%s failed", event)
            return {"ok": False, "error": "something went wrong on the unit"}
        return {"ok": False, "error": "unknown event"}

    async def _from_anyone(self, event: str, sid: str, data: object) -> dict:
        u, kind = self.unit, TO_UNIT[event]
        said = kind.model_validate(data) if kind else None
        match event:
            case "get_session":
                await self.io.emit("session_state", u.session_state(), to=sid)
            case "set_club":
                await u.set_club(said.club)
            case "set_tags":
                await u.set_tags(**said.model_dump())
            case "set_shot_tags":
                if not await u.set_shot_tags(**said.model_dump()):
                    return {"ok": False, "error": "no such shot, or nothing to change on it"}
            case "delete_shot" | "restore_shot":
                if not await u.set_deleted(said.timestamp, event == "delete_shot"):
                    return {"ok": False, "error": "no such shot, or already done"}
        return {"ok": True}

    async def _from_screen(self, event: str, sid: str, data: dict) -> dict:
        u = self.unit
        match event:
            case "change_settings":
                allowed = {"hand", "target_line_deg", "level_wait_s", "brightness", "aligned"}
                if data.keys() - allowed:
                    return {"ok": False, "error": "unknown setting"}
                await u.change_settings(**data)
            case "change_distances":
                await self._send("distances", u.set_distances(**data))
            case "save_pages":
                self.store.set_setting("pages", data)
            case "get_history":
                return {"ok": True, "shots": self.store.recent(), "deleted": self.store.recent(deleted=True)}
            case "body":
                if data.get("do") not in BodyOrder.__args__:
                    return {"ok": False, "error": "unknown order"}
                if not self.body.send(data["do"]):
                    return {"ok": False, "error": "the leveling program isn't answering"}
            case "get_alignment":
                return {"ok": True, **u.alignment()}
            case "drag_line":
                spot = [data.get(k) for k in ("camera", "x", "y")]
                if not all(isinstance(v, (int, float)) and abs(v) < 5000 for v in spot):
                    return {"ok": False, "error": "that isn't a spot in a picture"}
                await u.drag_line(*spot)
            case "simulate_shot":
                if not u.situation.pretend:
                    return {"ok": False, "error": "only with pretend shots"}
                fail, practice = data.get("fail") is True, data.get("practice") is True
                if u.settings.club == PUTTER:  # OpenFlight can't pretend one
                    await u.ball_left()
                    await u.solved(u.joiner.attempts[-1].uid, Solved(ball_stayed=practice) if fail or practice else pretend_putt(random.Random(), time.time()))
                else:
                    await self.openflight.send("simulate_shot", {"fail": fail})
        return {"ok": True}


@web.middleware
async def _local_only(request: web.Request, handler):
    if not is_local_network(request.remote):
        raise web.HTTPForbidden(text="Only from the local network")
    return await handler(request)


def _boot() -> str:
    with contextlib.suppress(OSError):
        return Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    return f"started {time.time():.0f}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--data", type=Path, default=data_folder())
    parser.add_argument("--openflight", default="http://127.0.0.1:8081")
    parser.add_argument("--body", type=Path, default=Path("/run/foss-launch/body.sock"))
    parser.add_argument("--no-recordings", action="store_true", help="OpenFlight runs without --debug")
    parser.add_argument("--pretend-cameras", action="store_true", help="computer-made pictures")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    server = Server(args.data, args.openflight, args.body, not args.no_recordings, PretendCameras() if args.pretend_cameras else None)
    web.run_app(server.web, host=args.host, port=args.port, access_log=None, print=lambda *_: log.info("Ready on port %d", args.port))


if __name__ == "__main__":
    main()
