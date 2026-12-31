"""Every case listed under "Which shot is it" in the code plan. No clock and no network."""

import itertools
import json
import random

import pytest

from foss_launch.server.join import Joiner

from .conftest import capture, of_shot

T = 1000.0  # the first hit
LOG = "session_1.jsonl"


@pytest.fixture
def j():
    n = itertools.count(1)
    j = Joiner(lambda: f"swing{next(n)}")
    j.log_file = LOG
    return j


def kinds(effects):
    return [e[0] for e in effects]


def joined(j):
    return {a.uid: a.shot_number for a in j.attempts}


@pytest.mark.parametrize("late", [0.1, 0.3, 0.7])
def test_capturing_can_come_late(j, late):
    j.capturing(T + late)
    assert kinds(j.shot(of_shot(1, T), T + late + 0.5)) == ["shot"]
    assert joined(j) == {"swing1": 1}


def test_a_late_hit_must_be_inside_the_clip(j):
    j.capturing(T + 0.7, cameras=2)
    for c in (0, 1):
        j.clip("swing1", c, T + 0.1, T + 1.1, T + 1)  # starts after the hit
    j.shot(of_shot(1, T), T + 1.2)
    assert joined(j) == {"swing1": None, "swing2": 1}  # kept, but without those pictures


def test_both_triggers_make_one_swing(j):
    j.capturing(T + 0.1)
    assert j.capturing(T + 0.3, trigger="camera") == []
    assert [a.trigger for a in j.attempts] == ["radar+camera"]


def test_camera_trigger_first_then_radar(j):
    j.capturing(T + 0.02, trigger="camera")
    assert j.capturing(T + 0.2) == []
    j.shot(of_shot(1, T), T + 0.6)
    assert joined(j) == {"swing1": 1}


def test_two_camera_triggers(j):
    j.capturing(T, trigger="camera")
    j.capturing(T + 0.1, trigger="camera")
    assert len(j.attempts) == 1
    j.capturing(T + 0.6, trigger="camera")
    assert len(j.attempts) == 2


def test_two_swings_two_seconds_apart(j):
    j.capturing(T + 0.1)
    j.capturing(T + 2.1)
    j.shot(of_shot(1, T), T + 2.5)
    j.shot(of_shot(2, T + 2), T + 4)
    assert joined(j) == {"swing1": 1, "swing2": 2}


def test_radar_result_after_the_next_shot(j):
    j.capturing(T + 0.1)
    j.shot(of_shot(1, T), T + 0.5)
    j.capturing(T + 9)
    j.shot(of_shot(2, T + 8.9), T + 9.5)
    j.capture_line(capture(1, T, up=17.5), LOG, T + 10)
    first, second = j.attempts
    assert first.values()["launch_angle_vertical"].value == 17.5
    assert "launch_angle_vertical" not in second.values()


def test_shot_numbers_starting_over_after_a_restart(j):
    j.capturing(T + 0.1)
    j.shot(of_shot(1, T), T + 0.5)
    j.log_file = "session_2.jsonl"
    j.capturing(T + 12)
    j.shot(of_shot(1, T + 11.9, timestamp="2026-12-31T14:00:30"), T + 12.5)
    j.capture_line(capture(1, T + 11.9, up=20), "session_2.jsonl", T + 20)
    assert [a.capture is not None for a in j.attempts] == [False, True]
    # The first never got its update, so it closes with what it had.
    assert ("update", j.attempts[0]) in j.tick(T + 16)
    assert j.attempts[0].state == "final"


def test_a_line_that_fits_nothing_is_kept_with_the_reason(j):
    j.capturing(T + 0.1)
    j.shot(of_shot(1, T), T + 0.5)
    assert j.capture_line(capture(1, T + 0.004), LOG, T + 1) == []
    loose = [e for e in j.tick(T + 40) if e[0] == "loose"]
    assert loose[0][1].why == "fits no shot"


def test_a_shot_that_fits_two_triggers_is_kept_without_pictures(j):
    j.capturing(T - 0.2, cameras=2)
    j.capturing(T + 0.4, cameras=2)
    j.shot(of_shot(1, T - 0.3), T + 1)
    alone = j.attempts[-1]
    assert (alone.shot_number, alone.cameras_wanted) == (1, 0)
    assert "fits 2 triggers" in alone.notes[0]


def test_failed_closes_the_oldest(j):
    j.capturing(T)
    j.capturing(T + 2)
    j.failed(T + 2.5)
    assert [a.state for a in j.attempts] == ["failed", "open"]


def test_no_shot_within_fifteen_seconds(j):
    j.capturing(T)
    assert j.tick(T + 14.9) == []
    assert kinds(j.tick(T + 15.1)) == ["closed"]
    assert not j.busy()


def test_one_camera_is_enough_to_join(j):
    j.capturing(T + 0.1, cameras=1)
    j.clip("swing1", 1, T - 0.8, T + 0.2, T + 1)
    j.shot(of_shot(1, T), T + 1)
    assert joined(j) == {"swing1": 1}


def test_final_only_when_radar_and_cameras_are_done(j):
    j.capturing(T + 0.1, cameras=2)
    j.shot(of_shot(1, T), T + 0.5)
    assert j.radar_finished(of_shot(1, T), LOG, T + 8) == []
    (what, a), = j.solved("swing1", {}, [], T + 9)
    assert (what, a.state) == ("update", "final")


def test_cameras_that_never_answer_dont_hold_the_shot(j):
    j.capturing(T + 0.1, cameras=2)
    j.shot(of_shot(1, T), T + 0.5)
    j.radar_finished(of_shot(1, T), LOG, T + 8)
    j.tick(T + 16)
    assert j.attempts[0].state == "final"
    assert "didn't arrive" in j.attempts[0].notes[0]


def test_the_same_message_twice_sends_nothing_new(j):
    j.capturing(T + 0.1)
    j.shot(of_shot(1, T), T + 0.5)
    assert j.shot(of_shot(1, T), T + 0.6) == []


def test_any_order_gives_the_same_shot():
    """Three swings, with every message for each shuffled as far as the real links allow."""
    want = None
    for seed in range(200):
        n = itertools.count(1)
        j = Joiner(lambda n=n: f"swing{next(n)}")
        j.log_file = LOG
        rng, steps = random.Random(seed), []
        for k, hit in enumerate((T, T + 2, T + 12), 1):
            at = hit + rng.uniform(0.05, 0.7)
            steps.append((at, lambda t, j=j: j.capturing(t, 0)))
            shot = at + rng.uniform(0.1, 0.9)
            steps.append((shot, lambda t, j=j, k=k, hit=hit: j.shot(of_shot(k, hit), t)))
            steps.append((shot + rng.uniform(-0.3, 9), lambda t, j=j, k=k, hit=hit: j.capture_line(capture(k, hit, 15 + k), LOG, t)))
            steps.append((shot + rng.uniform(0, 9), lambda t, j=j, k=k, hit=hit: j.shot(of_shot(k, hit, spin_rpm=6000 + k), t)))
        for t, step in sorted(steps, key=lambda s: s[0]):
            step(t)
        got = json.dumps([[a.shot_number, {k: v.value for k, v in a.values().items()}] for a in j.attempts])
        want = want or got
        assert got == want, seed
