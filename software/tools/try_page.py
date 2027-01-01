"""Makes the page for trying the unit's screen in any browser, with pretend shots and no unit.

    python -m tools.try_page            # writes ui/try/dist/unit-screen.html, one file with everything in it

It's the unit's real screen. Only the link to the unit is swapped, for `ui/try/pretend-link.ts`. The
shots are made ahead of time by our real server, so they look just as a real one would send them.
Needs `npm install` in `ui` first.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import re
import subprocess
import tempfile
from pathlib import Path

from foss_launch.cameras.link import PretendCameras
from foss_launch.clubs import CLUBS, PUTTER
from foss_launch.server.join import SAME_SWING_S

from .pretend_unit import PretendUnit

UI = Path(__file__).parents[1] / "ui"
DATA, BUILT = UI / "try" / "data.json", UI / "try" / "dist"
SHOTS = 10
"""For each club. After these, they come round again."""


def _kept(shot: dict) -> dict:
    """Without what the screen never reads, so the page stays small."""
    drop = re.compile(r"_(source|moment|error)$|_kind$|^(shot_uid|timestamp|impact_time_ms|message_version)$")
    return {
        k: v for k, v in shot.items()
        if v is not None and (not drop.search(k) or k in ("impact_side_mm_error", "impact_height_mm_error") or v == "estimated")
    }


async def _make(folder: Path, seed: int) -> dict:
    unit = PretendUnit(folder, 0, pace=0, seed=seed)
    await unit.start()
    clubs = {}
    try:
        for club in CLUBS:
            await unit.unit.set_club(club)
            states = unit.unit.number_states()
            if club == PUTTER:
                await asyncio.sleep(SAME_SWING_S)  # or the first putt counts as part of the last swing
            shots: list[dict] = []
            for n in range(1, SHOTS + 1):
                await unit.do("shot")
                async with asyncio.timeout(5):  # a shot is stored a moment after it's hit
                    while len(shots) < n:
                        await asyncio.sleep(0.02)
                        shots = [s for s in unit.server.store.session_shots() if s["club"] == club]
            clubs[club] = {"states": states, "shots": [_kept(s) for s in shots]}
        settings, distances = unit.unit.settings.model_dump(), unit.unit.distances
    finally:
        await unit.stop()
    cameras = PretendCameras()
    return {
        "clubs": clubs, "settings": settings, "distances": distances, "ball": list(cameras.at),
        "cameras": [
            {"f": c.f[0], "c": c.c, "rotation": c.rotation, "position": c.position,
             "picture": "data:image/png;base64," + base64.b64encode(cameras.picture(i)[0]).decode()}
            for i, c in enumerate(cameras.rig.cameras)
        ],
    }


def _one_file() -> str:
    """The built page with its script and style inside it."""
    page = (BUILT / "index.html").read_text()

    def inside(match: re.Match) -> str:
        text = (BUILT / match["file"].lstrip("./")).read_text()
        if match["tag"] == "link":
            return f"<style>{text}</style>"
        return '<script type="module">' + text.replace("</script", "<\\/script") + "</script>"

    page, found = re.subn(r'<(?P<tag>script|link)\b[^>]*?(?:src|href)="(?P<file>\./[^"]+)"[^>]*>(?:</script>)?', inside, page)
    if found != 2:
        raise RuntimeError(f"Expected one script and one style in the built page, found {found}")
    return page


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seed", type=int, default=7)
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        DATA.write_text(json.dumps(asyncio.run(_make(Path(folder), args.seed)), separators=(",", ":")))
    subprocess.run(["npx", "tsc", "--noEmit", "-p", "try"], cwd=UI, check=True)
    subprocess.run(["npx", "vite", "build", "--config", "try/vite.config.ts", "--logLevel", "warn"], cwd=UI, check=True)
    out = BUILT / "unit-screen.html"
    out.write_text(_one_file())
    print(f"{out} ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
