"""How well the two-camera math does on computer-made pictures, one difficulty at a time.

    python -m tools.study            # every test, as a table (about two minutes on a laptop)
    python -m tools.study timing     # only the tests with "timing" in their name

These pictures are simple shapes. A good result says the math works, not that real clubs will read
this well. That's checked against the TrackMan and GCQuad in steps 8 and 10.
"""

from __future__ import annotations

import argparse
import os
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field, replace

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # one shot per processor core is faster

import numpy as np

from foss_launch.calibration.camera import Rig, drawing
from foss_launch.cameras.clip import Clip
from foss_launch.cameras.pictures import Look, Swing, clip
from foss_launch.solve.solver import solve

SWINGS = {
    "driver": Swing("driver", 46, 1, 2, 48, 1.75, 2500, ball_mps=68, launch_deg=12, direction_deg=1),
    "woods": Swing("woods", 43, -1, -2, 52, 1.70, 2300, ball_mps=62, launch_deg=11),
    "irons": Swing("irons", 38, 2, -4, 60, 1.60, 2200, ball_mps=52, launch_deg=17, direction_deg=1),
    "wedges": Swing("wedges", 33, -2, -5, 63, 1.50, 2000, ball_mps=38, launch_deg=29, direction_deg=-1),
}
FPS = 450.0
NAMES = ("launch_angle_vertical", "launch_angle_horizontal", "club_path_deg", "club_angle_deg", "swing_plane_deg", "swing_direction_deg", "low_point_in")
SHORT = ("launch", "direction", "path", "attack", "plane", "swing dir", "low point")


@dataclass(frozen=True)
class Case:
    name: str
    look: Look = Look()
    offset_s: float = 0.0004
    """The second camera's pictures come this much later, and the math knows it."""
    unknown_s: float = 0.0
    """And this much more, which it doesn't know."""
    calibration: float = 0.0
    """How wrong the calibration is: 1 is a careful one, see `wrong`."""
    cameras: tuple[int, ...] = (0, 1)
    drop: dict = field(default_factory=dict)
    """Pictures missing, by camera, counted from the hit: -1 is the last one before it."""
    spoil: int = 0
    """Pictures before the hit with something else bright moving through them, in each camera."""
    hand: str = "right"

    def __hash__(self):
        return hash(self.name)


CASES = (
    Case("easy"),
    Case("realistic", Look(noise=7, blur_px=1.0), calibration=1),
    Case("blurry and grainy", Look(noise=11, blur_px=1.5, exposure_s=100e-6), calibration=1),
    Case("left-handed", Look(noise=7, blur_px=1.0), calibration=1, hand="left"),
    *(Case(f"timing, known offset {ms:g} ms", offset_s=ms / 1000) for ms in (0, 0.3, 0.7, 1.1)),
    *(Case(f"timing, unknown error {us} µs", unknown_s=us * 1e-6) for us in (20, 50, 100)),
    Case("one picture lost before the hit", drop={0: (-1,)}),
    Case("both lose the hit", drop={0: (-1, 0), 1: (-1, 0)}),
    Case("four pictures lost", drop={0: (-4, -3, -2, -1), 1: (-2, -1)}),
    Case("wrong outlines in two pictures", spoil=2),
    Case("one camera", Look(noise=7, blur_px=1.0), calibration=1, cameras=(0,)),
)


def wrong(rig: Rig, amount: float, rng: np.random.Generator) -> Rig:
    """The rig as a careful calibration would get it: 0.05° and 0.3 mm off, and focal length 0.1%."""
    out = []
    for c in rig.cameras:
        turn = np.radians(rng.normal(0, 0.05 * amount, 3))
        small = np.array([[1, -turn[2], turn[1]], [turn[2], 1, -turn[0]], [-turn[1], turn[0], 1]])
        q, _ = np.linalg.qr(small @ c.R)
        q = q * np.sign(np.sum(q * c.R, axis=0))
        out.append(replace(
            c, rotation=tuple(map(tuple, q)), position=tuple(c.at + rng.normal(0, 0.0003 * amount, 3)),
            f=tuple(np.array(c.f) * (1 + rng.normal(0, 0.001 * amount))),
        ))
    return replace(rig, cameras=tuple(out))


def run(job: tuple[Case, str, int]) -> tuple[Case, str, dict, tuple, list]:
    case, club, seed = job
    rng = np.random.default_rng([seed, len(club), len(case.name)])
    swing = replace(SWINGS[club], hand=case.hand)
    if case.hand == "left":
        swing = replace(swing, path_deg=-swing.path_deg, direction_deg=-swing.direction_deg)
    rig, clips = drawing(), {}
    part = rng.uniform(0, 1 / FPS)  # where in a picture the hit falls
    for i in case.cameras:
        c = clip(rig.cameras[i], swing, case.look, rng, offset_s=part + i * (case.offset_s + case.unknown_s), before=12)
        times = c.times - i * case.unknown_s
        keep = np.ones(len(times), bool)
        before = int(np.sum(c.times <= 0))
        for k in case.drop.get(i, ()):
            keep[before + k] = False
        pictures = c.pictures.copy()
        for k in rng.choice(np.arange(2, 8), case.spoil, replace=False):
            x, y = rng.integers(60, 560), rng.integers(10, 120)
            pictures[before - k, y : y + 70, x : x + 60] = 190
        clips[i] = Clip(pictures[keep], times[keep])
    got = solve(
        wrong(rig, case.calibration, rng) if case.calibration else rig, clips, hand=case.hand,
        ball_mps=swing.ball_mps + rng.normal(0, 0.3), club_mps=swing.club_mps + rng.normal(0, 0.4),
    )
    truth = swing.truth()
    errors = {n: (v.value - truth[n], v.error) for n, v in got.values.items()}
    return case, club, errors, got.club_pictures, got.notes


def study(cases, seeds: int) -> list:
    jobs = [(c, club, s) for c in cases for club in SWINGS for s in range(seeds)]
    with ProcessPoolExecutor() as many:
        return list(many.map(run, jobs, chunksize=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("only", nargs="?", default="")
    parser.add_argument("--shots", type=int, default=5, help="for each club in each test")
    args = parser.parse_args()
    results = study([c for c in CASES if args.only in c.name], args.shots)
    groups = defaultdict(list)
    for case, club, errors, pictures, _ in results:
        groups[case.name, club].append((errors, pictures))
    print("Average size of the error, then the worst, in degrees (low point in inches). A dash count follows if any were missed.\n")
    print("| Test | Club | " + " | ".join(SHORT) + " | Club pictures |")
    print("|" + "---|" * (len(SHORT) + 3))
    inside = total = 0
    for (name, club), shots in groups.items():
        cells = []
        for n in NAMES:
            e = [s[0][n] for s in shots if n in s[0]]
            inside += sum(abs(a) <= 2 * b for a, b in e)
            total += len(e)
            missed = len(shots) - len(e)
            text = f"{np.mean([abs(a) for a, _ in e]):.2f}, {max(abs(a) for a, _ in e):.2f}" if e else "–"
            cells.append(text + (f" ({missed} missed)" if missed and e else ""))
        pics = " + ".join(f"{np.mean([s[1][i] for s in shots]):.0f}" for i in (0, 1))
        print(f"| {name} | {club} | " + " | ".join(cells) + f" | {pics} |")
    if total:
        print(f"\n{inside / total:.0%} of the errors are within twice the uncertainty given with the number (it should be about 95%).")


if __name__ == "__main__":
    main()
