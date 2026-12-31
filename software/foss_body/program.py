"""foss-body: runs the feet, lights and battery, and tells foss-server about them over a local socket."""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import logging
import threading
import time
from pathlib import Path

from .hardware import Batches, Parts
from .leveling import Body, Do, Seen
from .pretend import PretendUnit
from .settings import BodySettings

log = logging.getLogger(__name__)
STEP_S = 0.02
TELL_S = 0.2
ORDERS = {"shot_may_come", "shot", "ball_there", "set_wait", "level", "feet_down", "pack_up"}


class PretendParts(Parts):
    """A pretend unit that is unpacked, set down a little uneven, and left alone."""

    def __init__(self, settings: BodySettings):
        self.unit = PretendUnit(settings, ground_roll=1.6, ground_lean=-0.8, leg_folded=False, in_hand=True)
        self.batches = Batches(lambda i, way: None, time.monotonic)
        self._last, self._began = time.monotonic(), time.monotonic()
        self._ways = (0, 0)

    def see(self) -> Seen:
        now = time.monotonic()
        self.unit.run(self._ways, now - self._last)
        self._last = now
        if self.unit.in_hand and now - self._began > 3 and min(self.unit.depth) > 20 and self._ways == (0, 0):
            self.unit.in_hand = False
        return self.unit.see()

    def servos(self, ways: tuple[int, int]) -> None:
        self._ways = ways

    def lights(self, on: bool) -> None:
        pass

    def power_off(self) -> None:
        log.info("The pretend unit would turn off now")


class Program:
    def __init__(self, body: Body, parts: Parts, socket: Path):
        self.body, self.parts, self.socket = body, parts, socket
        self._told: set[asyncio.StreamWriter] = set()
        self.last = Do()

    async def run(self) -> None:
        self.socket.parent.mkdir(parents=True, exist_ok=True)
        self.socket.unlink(missing_ok=True)
        server = await asyncio.start_unix_server(self._client, str(self.socket))
        self.socket.chmod(0o660)
        tell = 0.0
        try:
            while True:
                now = time.monotonic()
                self.last = self.body.step(now, self.parts.see())
                self.parts.servos(self.last.servos)
                self.parts.lights(self.last.lights)
                if now >= tell:
                    tell = now + TELL_S
                    self._tell(self.last.status)
                if self.last.power_off:
                    self._tell(self.last.status | {"reason": "safe_to_turn_off"})
                    self.parts.power_off()
                    await asyncio.sleep(0.5)  # time for that last line to be read
                    return
                await asyncio.sleep(max(0.0, STEP_S - (time.monotonic() - now)))
        finally:
            self.parts.servos((0, 0))
            server.close()
            with contextlib.suppress(FileNotFoundError):
                self.socket.unlink()

    def _tell(self, status: dict) -> None:
        line = json.dumps(status).encode() + b"\n"
        for w in list(self._told):
            # One that stopped reading is dropped, so it can never hold up the feet.
            if w.is_closing() or w.transport.get_write_buffer_size() > 50_000:
                self._told.discard(w)
                w.close()
            else:
                w.write(line)

    async def _client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self._told.add(writer)
        try:
            while line := await reader.readline():
                try:
                    said = json.loads(line)
                except ValueError:
                    continue
                if isinstance(said, dict) and said.get("do") in ORDERS:
                    self.body.order(said["do"], time.monotonic(), seconds=said.get("seconds"))
        except (ConnectionError, ValueError):
            pass
        finally:
            self._told.discard(writer)
            writer.close()


def watch(batches: Batches) -> None:
    """The safety stop, in a thread of its own."""
    def loop():
        while True:
            batches.check()
            time.sleep(0.05)

    threading.Thread(target=loop, daemon=True, name="servo-stop").start()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", type=Path, default=Path("/run/foss-launch/body.sock"))
    parser.add_argument("--pretend", action="store_true", help="a pretend unit, with no parts")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    if not args.pretend:
        raise SystemExit("The real parts come in step 9. Use --pretend for now.")
    settings = BodySettings()
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(Program(Body(settings), PretendParts(settings), args.socket).run())


if __name__ == "__main__":
    main()
