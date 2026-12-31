"""Starts OpenFlight with the options for this unit. The only place they are written down."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Mapping
from pathlib import Path

from .settings import DISTANCES, data_folder

OPENFLIGHT = Path(__file__).resolve().parents[2] / "openflight"
"""It has to run from its own folder, because it looks for `config/` there."""
PORT = 8081


def options(distances: Mapping[str, float], log_folder: Path, recordings: bool = True) -> list[str]:
    """`recordings` keeps the full radar recording, with its 7 to 9 second wait after each shot."""
    feet = 1 / 0.3048
    return [
        "--host", "127.0.0.1", "--web-port", str(PORT), "--log-dir", str(log_folder),
        "--iwr6843", "--iwr6843-self-trigger", "--trigger", "sound", "--inclinometer",
        # Finds the resting ball, and aims the trigger at it. OpenFlight withholds the angle radar's
        # own launch angles without `follow`.
        "--iwr6843-ball-detector", "follow",
        "--iwr6843-tee-m", f"{distances['ball_m']:g}",
        "--iwr6843-net-m", f"{distances['net_m']:g}",
        "--iwr6843-array-depth-m", f"{distances['antenna_depth_m']:g}",
        # Named after an older radar, but used for the speed radar's own correction.
        "--kld7-ball-distance", f"{distances['ball_m'] * feet:.3f}",
        "--kld7-radar-height-inches", f"{distances['speed_radar_above_ball_m'] * feet * 12:.2f}",
        *(["--debug"] if recordings else []),
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=data_folder())
    parser.add_argument("--pretend", action="store_true", help="pretend shots, with no radar")
    args = parser.parse_args()
    logs = args.data / "openflight"
    if args.pretend:
        chosen = ["--mock", "--host", "127.0.0.1", "--web-port", str(PORT), "--log-dir", str(logs), "--mock-enrichment-ms", "1500"]
    else:
        from ..store.database import Store

        store = Store(args.data / "shots.db")
        chosen = options(DISTANCES | (store.setting("distances") or {}), logs)
        store.close()
    os.chdir(OPENFLIGHT)
    os.execv(sys.executable, [sys.executable, "-m", "openflight.server", *chosen])


if __name__ == "__main__":
    main()
