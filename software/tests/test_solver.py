"""The two-camera math on computer-made pictures. `python -m tools.study` tries many more."""

import numpy as np
import pytest

from foss_launch.calibration.camera import drawing
from foss_launch.cameras.clip import Clip
from foss_launch.cameras.pictures import Look, Swing, clip
from foss_launch.solve.solver import solve
from tools.study import CASES, SWINGS, Case, run

CASE = {c.name: c for c in CASES}
LIMIT = {"launch_angle_vertical": 0.5, "launch_angle_horizontal": 0.5, "club_path_deg": 1.0, "club_angle_deg": 1.0}


def close(errors, names=LIMIT, times=1.0):
    for n in names:
        assert n in errors, f"{n} was a dash"
        assert abs(errors[n][0]) < LIMIT[n] * times, (n, errors[n])


@pytest.mark.parametrize("club", SWINGS)
def test_every_club_type_with_realistic_pictures(club):
    # One calibration error can alone take launch to its limit, so this checks one shot of each.
    _, _, errors, pictures, _ = run((CASE["realistic"], club, 1))
    close(errors, times=1.2)
    assert min(pictures) >= 5


@pytest.mark.parametrize("ms", [0, 0.7, 1.1])
def test_a_known_offset_between_the_cameras_changes_nothing(ms):
    _, _, errors, _, _ = run((CASE[f"timing, known offset {ms:g} ms"], "irons", 1))
    close(errors, times=0.6)


def test_a_small_unknown_time_error_does_no_harm():
    close(run((CASE["timing, unknown error 100 µs"], "wedges", 1))[2])


def test_a_left_hander_gets_the_same_signs():
    close(run((CASE["left-handed"], "irons", 1))[2])


def test_lost_pictures_make_it_less_sure():
    whole, some = run((CASE["easy"], "irons", 1))[2], run((CASE["four pictures lost"], "irons", 1))[2]
    for n in ("club_path_deg", "club_angle_deg"):
        assert n not in some or some[n][1] > whole[n][1] * 1.2
    assert all(abs(e) < 3 * s for e, s in some.values())


def test_wrong_outlines_are_left_out():
    _, _, errors, _, notes = run((CASE["wrong outlines in two pictures"], "irons", 1))
    close(errors)


def test_one_camera_needs_the_radars_speed():
    case = CASE["one camera"]
    close(run((case, "irons", 1))[2], times=1.5)
    rng = np.random.default_rng(0)
    c = clip(drawing().cameras[0], SWINGS["irons"], Look(), rng)
    got = solve(drawing(), {0: c})
    assert not got.values and "couldn't follow the ball" in got.notes


def test_no_club_in_the_picture_still_gives_the_ball():
    rig, rng = drawing(), np.random.default_rng(0)
    clips = {i: clip(rig.cameras[i], SWINGS["irons"], Look(club_there=False), rng) for i in (0, 1)}
    got = solve(rig, clips)
    assert set(got.values) == {"launch_angle_vertical", "launch_angle_horizontal"}


def test_a_practice_swing_isnt_a_shot():
    """The club goes past and the ball stays."""
    rig, rng = drawing(), np.random.default_rng(0)
    swing = Swing("irons", 38, 2, -4, ball_mps=0.0)
    clips = {i: clip(rig.cameras[i], swing, Look(), rng, before=8, after=14) for i in (0, 1)}
    # Long after the club has gone
    calm = {i: c.pictures[:4] for i, c in clips.items()}
    clips = {i: Clip(np.concatenate([c.pictures, calm[i]]), np.append(c.times, c.times[-1] + 0.1 + np.arange(4) / 450)) for i, c in clips.items()}
    got = solve(rig, clips)
    assert got.ball_stayed and not got.values


def test_no_ball_and_no_pictures():
    rig, rng = drawing(), np.random.default_rng(0)
    empty = rng.normal(45, 4, (20, 200, 640)).clip(0, 255).astype(np.uint8)
    assert solve(rig, {i: Clip(empty, np.arange(20) / 450) for i in (0, 1)}).notes == ["no resting ball found"]
    assert solve(rig, {}).notes == ["no pictures"]


def test_the_same_pictures_give_the_same_answer():
    job = (Case("easy"), "driver", 3)
    assert run(job)[2] == run(job)[2]


def test_a_clip_with_mixed_up_times_is_refused():
    with pytest.raises(ValueError):
        Clip(np.zeros((2, 4, 4), np.uint8), np.array([1.0, 0.9]))
