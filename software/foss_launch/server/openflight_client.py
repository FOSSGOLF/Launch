"""Our connection to OpenFlight, as one of its ordinary clients. It keeps trying until it's there."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

import socketio

log = logging.getLogger(__name__)
EVENTS = ("shot_processing", "shot", "shot_update", "session_state", "club_changed", "iwr_setup", "radar_ready")


class OpenFlightClient:
    def __init__(self, url: str, on_event: Callable[[str, dict], Awaitable[None]], retry_s: float = 1.0):
        self.url, self._on_event, self._retry_s = url, on_event, retry_s
        # Reconnecting is done here, so a restart of OpenFlight is always noticed the same way.
        self._io = socketio.AsyncClient(reconnection=False)
        self._io.on("*", self._got)
        self._io.on("disconnect", self._disconnected)

    async def run(self) -> None:
        while True:
            try:
                await self._io.connect(self.url, transports=["websocket"], wait_timeout=5)
                # Not from its "connect" event, because nothing can be sent yet at that point.
                await self._on_event("connected", {})
                await self._io.wait()
            except socketio.exceptions.ConnectionError:
                pass
            except asyncio.CancelledError:
                await self._io.disconnect()
                raise
            except Exception:
                log.exception("The link to OpenFlight failed")
            await asyncio.sleep(self._retry_s)

    async def send(self, event: str, data: dict | None = None) -> bool:
        if not self._io.connected:
            return False
        await self._io.emit(event, data)
        return True

    # These have to be real coroutine functions, or Socket.IO never waits for them.
    async def _disconnected(self, *_) -> None:
        await self._on_event("disconnected", {})

    async def _got(self, event: str, data: object = None) -> None:
        if event in EVENTS and isinstance(data, dict):
            try:
                await self._on_event(event, data)
            except Exception:
                log.exception("Couldn't handle OpenFlight's %s", event)
