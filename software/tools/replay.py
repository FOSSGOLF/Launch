"""Works out stored shots again, to see what a change to the math does.

    python -m tools.replay ~/foss-launch-data                # every stored shot, against what was sent
    python -m tools.replay ~/foss-launch-data --compare      # and radar alone, each camera, and both
    python -m tools.replay --log session_….jsonl             # shots from one OpenFlight session log

It only reads. Nothing stored is changed.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sqlite3
import tempfile
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

from foss_launch.calibration.camera import Rig
from foss_launch.metrics import METRICS
from foss_launch.server.join import Attempt
from foss_launch.server.publish import build_shot
from foss_launch.server.unit import Unit, radar_speeds
from foss_launch.show.passes import Passes
from foss_launch.solve.solver import Solved, solve
from foss_launch.store.database import Store
from foss_launch.store.files import ClipFolder

NAMES = [n for m in METRICS for n in (m, f"trial_{m}")]
WAYS = {"radar alone": (), "left camera": (0,), "right camera": (1,), "both cameras": (0, 1)}


def _copy(data: Path, to: Path) -> Store:
    """Opened as a copy, so nothing here can touch the real one, even while the unit is running."""
    with sqlite3.connect(f"file:{data / 'shots.db'}?mode=ro", uri=True) as old, sqlite3.connect(to) as new:
        old.backup(new)
    return Store(to)


def again(data: Path, rig: Rig | None = None, passes: Passes | None = None) -> Iterator[tuple[dict, dict, Attempt]]:
    """(as it was sent, as today's math has it, everything known about it), oldest first."""
    passes = passes or Passes.load()
    folder = data / "clips"
    clips = ClipFolder(folder) if folder.is_dir() else None
    with tempfile.TemporaryDirectory() as temp:
        store = _copy(data, Path(temp) / "shots.db")
        rows = store.db.execute("SELECT uid FROM shots ORDER BY saved_at, rowid").fetchall()
        for (uid,) in rows:
            saved, a = store.shot(uid=uid), store.attempt(uid)
            if a is None:
                continue
            if rig and clips and (kept := clips.load(uid)):
                got = solve(rig, kept[0], hand=kept[1]["hand"], putt=a.putt, **radar_speeds(a.of_shot))
                a = replace(a, camera_values=got.values, camera_hit=got.hit, notes=got.notes)
            yield saved["sent"], build_shot(a, saved["timestamp"], saved["settings"], passes), a
        store.close()


def ways(a: Attempt, kept, rig: Rig, settings: dict, passes: Passes) -> dict[str, dict]:
    """The same shot from the radar alone, from each camera with the radar, and from both."""
    out = {}
    for name, use in WAYS.items():
        clips = {i: c for i, c in kept[0].items() if i in use}
        got = solve(rig, clips, hand=kept[1]["hand"], putt=a.putt, **radar_speeds(a.of_shot)) if clips else Solved()
        out[name] = build_shot(replace(a, camera_values=got.values, camera_hit=got.hit), "", settings, passes)
    return out


def shots_in(log: Path) -> list[dict]:
    """What our server makes of one OpenFlight log. The same log always gives the same answer."""

    async def run() -> list[dict]:
        async def quiet(*_):
            pass

        with tempfile.TemporaryDirectory() as temp:
            count = iter(range(1, 1_000_000))
            now = [1_000_000_000.0]
            unit = Unit(Store(":memory:", clock=lambda: now[0]), quiet, log_folder=Path(temp), clock=lambda: now[0])
            unit.mode_known = True
            unit.joiner._new_uid = lambda: f"replay-{next(count)}"
            # One line at a time, as they came, so nothing depends on how fast it's read.
            session = Path(temp) / "session_0.jsonl"
            with session.open("w") as out:
                for line in log.read_text().splitlines():
                    if '"iwr6843_capture"' not in line[:200] and '"shot_detected"' not in line[:200]:
                        continue
                    entry = json.loads(line)
                    entry.setdefault("timestamp", entry.get("ts"))  # logs from before OpenFlight wrote it
                    out.write(json.dumps(entry) + "\n")
                    out.flush()
                    await unit.read_log()
                    now[0] += 20
                    await unit.tick()
            return unit.store.session_shots()

    return asyncio.run(run())


def changes(before: dict, after: dict) -> dict[str, tuple]:
    return {n: (before.get(n), after.get(n)) for n in NAMES if before.get(n) != after.get(n)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("data", type=Path, nargs="?")
    parser.add_argument("--log", type=Path)
    parser.add_argument("--rig", type=Path, help="calibration file, to work the pictures out again too")
    parser.add_argument("--compare", action="store_true", help="needs --rig")
    args = parser.parse_args()
    if args.log:
        for shot in shots_in(args.log):
            print(json.dumps({k: v for k, v in shot.items() if v is not None}))
        return
    if not args.data or (args.compare and not args.rig):
        parser.error("name the data folder, and a calibration with --rig for --compare")
    rig, passes = Rig.load(args.rig) if args.rig else None, Passes.load()
    total = changed = 0
    for before, after, a in again(args.data, rig, passes):
        total += 1
        if different := changes(before, after):
            changed += 1
            print(before["timestamp"], before["club"], ", ".join(f"{n}: {x} → {y}" for n, (x, y) in different.items()))
        if args.compare and (kept := ClipFolder(args.data / "clips").load(a.uid)):
            settings = {k: before[k] for k in ("club", "ball_type", "ball_dots", "location", "hand")}
            for name, shot in ways(a, kept, rig, settings, passes).items():
                read = {n: shot[n] for n in NAMES if shot.get(n) is not None}
                print(f"  {name}: {json.dumps(read)}")
    print(f"{changed} of {total} shots changed")


if __name__ == "__main__":
    main()
