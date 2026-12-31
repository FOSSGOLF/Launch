"""The unit's screen in a real browser, used by touch. Needs `npm run build` in ui/ and Playwright."""

import asyncio
import contextlib
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
import socketio
from aiohttp import web

from foss_launch.server.app import SCREEN_FILES

from .conftest import SOFTWARE, free_port, of_shot, start_openflight

NODE = shutil.which("node")
PLAYWRIGHT = os.environ.get("PLAYWRIGHT") or "playwright"
PICTURES = os.environ.get("SCREEN_PICTURES")
"""Set to a folder to keep a picture of every page."""


def _can_run() -> bool:
    return bool(NODE) and SCREEN_FILES.is_dir() and not subprocess.run(
        [NODE, "-e", f"require({PLAYWRIGHT!r})"], capture_output=True, cwd=SOFTWARE
    ).returncode


pytestmark = pytest.mark.skipif(not _can_run(), reason="needs Node, Playwright and a built screen")


def server(port: int, data: Path, openflight: int, *more: str) -> subprocess.Popen:
    p = subprocess.Popen([
        sys.executable, "-m", "foss_launch.server.app", "--host", "127.0.0.1", "--port", str(port),
        "--data", str(data), "--openflight", f"http://127.0.0.1:{openflight}", "--body", str(data / "body.sock"), *more,
    ], cwd=SOFTWARE, stderr=subprocess.DEVNULL)
    for _ in range(100):
        with contextlib.suppress(OSError), socket.create_connection(("127.0.0.1", port), 1):
            return p
        time.sleep(0.1)
    p.kill()
    raise RuntimeError("foss-server didn't start")


def use(port: int, what: str, folder: Path) -> None:
    got = subprocess.run(
        [NODE, "ui/tests/screen.mjs", f"http://127.0.0.1:{port}/", what, *([PICTURES] if PICTURES else [])],
        cwd=SOFTWARE, env=os.environ | {"FAILED": str(folder)}, capture_output=True, text=True, timeout=240,
    )
    assert got.returncode == 0, f"{got.stderr}\nThe screen when it failed: {folder / 'failed.png'}"


def test_every_page_by_touch_and_after_a_restart(tmp_path):
    (tmp_path / "openflight").mkdir()
    of, port = free_port(), free_port()
    running = [
        start_openflight(of, tmp_path / "openflight"),
        subprocess.Popen([sys.executable, "-m", "foss_body.program", "--pretend", "--socket", str(tmp_path / "body.sock")],
                         cwd=SOFTWARE, stderr=subprocess.DEVNULL),
        server(port, tmp_path, of, "--pretend-cameras"),
    ]
    try:
        use(port, "everything", tmp_path)
        running[-1].terminate()
        running[-1].wait(20)
        running.append(server(port, tmp_path, of, "--pretend-cameras"))
        use(port, "again", tmp_path)
    finally:
        for p in running:
            p.kill()
            p.wait()


async def test_a_number_that_hasnt_passed_is_nowhere_on_the_screen(tmp_path):
    """An OpenFlight that says its shots are real, and one shot with a launch angle and spin."""
    io, app = socketio.AsyncServer(async_mode="aiohttp"), web.Application()
    io.attach(app)

    async def connect(sid, _):
        shot = of_shot(launch_angle_vertical=17.2, launch_angle_vertical_source="radar", spin_rpm=6400, spin_source="measured")
        await io.emit("session_state", {"mock_mode": False, "club": "7-iron", "shots": [shot]}, to=sid)

    async def setup(sid):
        await io.emit("iwr_setup", {"enabled": True, "state": "locked", "ok": True}, to=sid)

    io.on("connect", connect)
    io.on("get_iwr_setup", setup)
    runner = web.AppRunner(app)
    await runner.setup()
    of, port = free_port(), free_port()
    await web.TCPSite(runner, "127.0.0.1", of).start()
    p = await asyncio.to_thread(server, port, tmp_path, of)
    try:
        await asyncio.to_thread(use, port, "unproven", tmp_path)
    finally:
        p.kill()
        p.wait()
        await runner.cleanup()
