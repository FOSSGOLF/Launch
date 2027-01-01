import asyncio
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import aiohttp
import pytest

SOFTWARE = Path(__file__).resolve().parents[1]
OPENFLIGHT = SOFTWARE / "openflight"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def of_shot(number=1, impact=1000.0, **more) -> dict:
    """A shot as the pinned OpenFlight sends it, with only the fields that matter here."""
    return {
        "shot_number": number, "timestamp": f"2026-12-31T14:00:{number:02d}.000000", "club": "7-iron",
        "impact_timestamp": impact, "ball_speed_mph": 118.0, "ball_speed_raw_mph": None,
        "club_speed_mph": 87.0, "smash_factor": 1.36, "estimated_carry_yards": 160.0,
        "carry_spin_adjusted": 161.0, "launch_angle_vertical": None, "launch_angle_vertical_source": None,
        "launch_angle_horizontal": None, "launch_angle_horizontal_source": None, "angle_source": None,
        "spin_rpm": None, "spin_source": None, "practice_swing": False, **more,
    }


def capture(number=1, impact=1000.0, up=17.0, status="accepted") -> dict:
    return {
        "type": "iwr6843_capture", "shot_number": number, "shot_timestamp": impact,
        "measurement": {"status": status, "launch_angle_deg": up, "component_std_deg": 0.8},
    }


class LaunchTestLink:
    """The link exactly as F.O.S.S. Launch Test 0.1.0 makes it: a bare web socket, no Socket.IO code."""

    def __init__(self, session, port):
        self.session, self.url = session, f"ws://127.0.0.1:{port}/socket.io/?EIO=4&transport=websocket"
        self.events: list[tuple[str, dict]] = []
        self.connected = asyncio.Event()

    async def __aenter__(self):
        self.ws = await self.session.ws_connect(self.url)
        self.task = asyncio.create_task(self._read())
        await asyncio.wait_for(self.connected.wait(), 5)
        return self

    async def __aexit__(self, *_):
        self.task.cancel()
        await self.ws.close()

    async def _read(self):
        async for m in self.ws:
            t = m.data
            if t.startswith("0"):
                await self.ws.send_str("40")
            elif t == "2":
                await self.ws.send_str("3")
            elif t.startswith("42["):
                name, *rest = json.loads(t[2:])
                self.events.append((name, rest[0] if rest else {}))
            elif t.startswith("40"):
                self.connected.set()

    async def send(self, name, data):
        await self.ws.send_str("42" + json.dumps([name, data]))

    def all(self, name):
        return [d for n, d in self.events if n == name]

    async def wait(self, name, when=lambda d: True, timeout=10):
        async with asyncio.timeout(timeout):
            while True:
                for d in self.all(name):
                    if when(d):
                        return d
                await asyncio.sleep(0.01)


@pytest.fixture
async def http():
    async with aiohttp.ClientSession() as s:
        yield s


def start_openflight(port: int, logs: Path) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "-m", "openflight.server", "--mock", "--host", "127.0.0.1", "--web-port", str(port),
         "--log-dir", str(logs), "--mock-enrichment-ms", "300", "--profiles-path", str(logs / "profiles.json")],
        cwd=OPENFLIGHT, env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"},
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


@pytest.fixture
def pretend_openflight(tmp_path):
    port = free_port()
    logs = tmp_path / "openflight"
    logs.mkdir()
    p = start_openflight(port, logs)
    yield port
    p.kill()
    p.wait()
