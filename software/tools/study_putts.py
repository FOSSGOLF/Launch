"""How well the camera math does on computer-made putts.

    python -m tools.study_putts              # about a minute on a laptop
    python -m tools.study_putts --putts 30

Each putt gets its own speed, line, putter path, slide and mat, which the math isn't told. These
are simple shapes on a plain mat, so a good result says the math works and not that real putts will
read this well. That's checked against the TrackMan.
"""

from __future__ import annotations

import argparse
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np

from foss_launch.calibration.camera import Rig, drawing
from foss_launch.cameras.clip import Clip
from foss_launch.cameras.pictures import Look, Putt, clip, picture
from foss_launch.metrics import METRICS
from foss_launch.solve.solver import Solved, solve

from .study import wrong

NAMES = ("ball_speed_mph", "launch_angle_horizontal", "club_speed_mph", "club_path_deg", "club_angle_deg", "impact_side_mm")
CASES = {"two cameras": ((0, 1), 0.3), "two cameras, mat off level by 1°": ((0, 1), 1.0), "one camera": ((0,), 0.3)}
LOOK = Look(noise=7, blur_px=1.0)
FPS = 150.0
"""Every third picture is plenty for a putt."""


def putt_clip(rig: Rig, which: int, putt: Putt, look: Look, rng: np.random.Generator, offset_s: float = 0.0, hit: float = 0.0) -> Clip:
    """What one camera keeps of a putt: the resting ball from 5 s earlier, then 0.3 s before to 0.6 s after."""
    still = np.mean([picture(rig.cameras[which], 0, None, look, rng) for _ in range(4)], axis=0).astype(np.uint8)
    c = clip(rig.cameras[which], putt, look, rng, offset_s, hit, FPS, before=45, after=90, quiet=0)
    return Clip(np.concatenate([still[None], c.pictures]), np.concatenate([[c.times[0] - 5], c.times]))


def random_putt(rng: np.random.Generator, tilt_deg: float) -> Putt:
    ball = rng.uniform(1.0, 4.5)  # from about 2 to 35 ft on a 10 ft green
    path, face, share = rng.uniform(-4, 4), rng.uniform(-2, 2), rng.uniform(0.8, 0.94)
    return Putt(
        str(rng.choice(["putter", "mallet"])), ball / rng.uniform(1.5, 1.7), path, rng.uniform(-1, 4), face,
        ball, share * face + (1 - share) * path + rng.normal(0, 0.15), rng.choice([-1, 1]) * tilt_deg, str(rng.choice(["right", "left"])),
        slides=rng.uniform(2, 4.5), rolls=rng.uniform(0.4, 0.8), keeps=rng.uniform(5 / 7, 0.8),
        side_m=rng.uniform(-0.02, 0.02), high_m=rng.uniform(-0.004, 0.004),
    )


def run(job: tuple[str, int]) -> tuple[str, Putt, Solved]:
    name, seed = job
    cameras, tilt = CASES[name]
    rng = np.random.default_rng([seed, 7])
    putt, rig, part = random_putt(rng, tilt), drawing(), rng.uniform(0, 1 / FPS)
    clips = {i: putt_clip(rig, i, putt, LOOK, rng, part + i * 0.0004) for i in cameras}
    return name, putt, replace(solve(wrong(rig, 1, rng), clips, hand=putt.hand, putt=True), ball=None, club=None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--putts", type=int, default=12, help="in each test")
    args = parser.parse_args()
    with ProcessPoolExecutor() as many:
        results = list(many.map(run, [(c, s) for c in CASES for s in range(args.putts)]))
    print("Average size of the error, then the worst. A dash count follows if any were missed.\n")
    print("| Test | " + " | ".join(f"{n} (mark {METRICS[n].putt_mark:g})" for n in NAMES) + " |\n|" + "---|" * (len(NAMES) + 1))
    inside = total = 0
    for case in CASES:
        cells = []
        for n in NAMES:
            shots = [(g, p) for c, p, g in results if c == case]
            e = [(g.values[n].value - p.truth()[n], g.values[n].error) for g, p in shots if n in g.values]
            inside, total = inside + sum(abs(a) <= 2 * b for a, b in e), total + len(e)
            missed = f" ({len(shots) - len(e)} missed)" if len(e) < len(shots) else ""
            cells.append((f"{np.mean([abs(a) for a, _ in e]):.2f}, {max(abs(a) for a, _ in e):.2f}" if e else "–") + missed)
        print(f"| {case} | " + " | ".join(cells) + " |")
    print(f"\n{inside / max(1, total):.0%} of the errors are within twice the uncertainty given with the number (it should be about 95%).")
    for c, p, g in results:
        for note in g.notes:
            if "only camera" not in note and "one camera" not in c:
                print(f"{c}, {p.ball_mps:.1f} m/s {p.club}: {note}")


if __name__ == "__main__":
    main()
