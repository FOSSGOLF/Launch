"""Runs the camera math in its own process, so it can't slow down or stop the server."""

from __future__ import annotations

import asyncio
import logging
import multiprocessing
from collections.abc import Mapping
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool

from ..calibration.camera import Rig
from ..cameras.clip import Clip
from ..solve.solver import Solved, solve

log = logging.getLogger(__name__)


class SolverLink:
    def __init__(self) -> None:
        self._pool: ProcessPoolExecutor | None = None

    async def __call__(self, rig: Rig, clips: Mapping[int, Clip], **more) -> Solved:
        if self._pool is None:
            self._pool = ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn"))
        try:
            return await asyncio.wrap_future(self._pool.submit(solve, rig, dict(clips), **more))
        except BrokenProcessPool:
            log.exception("The camera math stopped")
            self._pool = None  # a new one starts for the next shot
            return Solved(notes=["the camera math stopped"])

    def close(self) -> None:
        if self._pool:
            self._pool.shutdown(wait=False, cancel_futures=True)
            self._pool = None
