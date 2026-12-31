"""Talks to `foss-body` over a local socket: one JSON message to a line, small ones only."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
from collections.abc import Awaitable, Callable
from pathlib import Path

log = logging.getLogger(__name__)
SILENT_S = 3.0


class BodyLink:
    def __init__(self, path: Path, on_status: Callable[[dict | None], Awaitable[None]], retry_s: float = 1.0):
        self.path, self._on_status, self._retry_s = path, on_status, retry_s
        self._writer: asyncio.StreamWriter | None = None

    async def run(self) -> None:
        while True:
            try:
                reader, self._writer = await asyncio.open_unix_connection(str(self.path))
                while line := await asyncio.wait_for(reader.readline(), SILENT_S):
                    status = json.loads(line)
                    if isinstance(status, dict) and "state" in status:
                        await self._on_status(status)
            except (OSError, ValueError, TimeoutError):
                pass
            finally:
                if self._writer:
                    self._writer.close()
                    with contextlib.suppress(OSError):
                        await self._writer.wait_closed()
                    self._writer = None
                    await self._on_status(None)
            await asyncio.sleep(self._retry_s)

    def send(self, do: str, **more) -> bool:
        if self._writer is None:
            return False
        try:
            self._writer.write(json.dumps({"do": do, **more}).encode() + b"\n")
            return True
        except OSError as error:
            log.warning("Couldn't reach foss-body: %s", error)
            return False
