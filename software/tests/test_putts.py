"""Putting mode: the putter is picked, and the cameras measure the putt without the radars."""

import numpy as np
import pytest

from foss_launch.calibration.camera import drawing
from foss_launch.cameras.link import Cameras
from foss_launch.cameras.pictures import Look, Putt
from foss_launch.messages import Shot
from foss_launch.metrics import METRICS, PUTT, Value
from foss_launch.server.status import Situation, unit_status
from foss_launch.server.unit import Unit
from foss_launch.show.passes import Passes, is_close_call, score
from foss_launch.solve.putt_distance import putt_distance
from foss_launch.solve.solver import Solved, solve
from foss_launch.store.database import Store
from foss_launch.store.files import ClipFolder
from tools.replay import again, changes
from tools.study_putts import LOOK, putt_clip

from .conftest import of_shot

HIT = 1000.0
SEEN = {
    "ball_speed_mph": Value(5.0, error=0.1, source="two cameras"), "club_speed_mph": Value(3.0), "club_path_deg": Value(1.0),
    "launch_angle_horizontal": Value(0.5), "impact_side_mm": Value(4.0),
}


class TwoCameras(Cameras):
    count = wanted = recording = 2
    rig = drawing()

    def ball(self):
        return np.zeros(3)


class Bench:
    def __init__(self, folder, got=None, passes=None, cameras=None, pretend=False):
        async def solver(*_, **more):
            assert more["putt"]
            return got

        self.sent, self.now = [], HIT + 0.05
        self.store = Store(folder / "shots.db", clock=lambda: self.now)
        self.unit = Unit(
            self.store, self.send, log_folder=folder / "openflight", cameras=cameras or TwoCameras(), clock=lambda: self.now,
            clips=ClipFolder(folder / "clips"), solver=solver if got else None, passes=passes or Passes.load(),
        )

    async def send(self, event, data):
        self.sent.append((event, data))

    def all(self, event):
        return [d for e, d in self.sent if e == event]

    async def putt(self, clips=None):
        await self.unit.set_club("putter")
        await self.unit.ball_left()
        uid = self.unit.joiner.attempts[-1].uid
        self.now += 1
        await self.unit.pictures(uid, clips or {})
        return uid


async def test_the_cameras_alone_make_a_shot_of_a_putt(tmp_path):
    b = Bench(tmp_path, Solved(SEEN, hit=HIT))
    await b.putt()
    (sent,) = b.all("shot")
    shot = sent["shot"]
    Shot.model_validate(shot)
    assert sent["final"] and not b.all("shot_update") and not b.unit.joiner.busy()
    assert shot["club"] == "putter" and shot["impact_time_ms"] == HIT * 1000 and shot["green_speed_ft"] == 10.0
    # Nothing has passed, and the radar didn't see it, so even speed is on trial.
    assert all(shot[n] is None for n in METRICS)
    assert shot["trial_ball_speed_mph"] == 5.0 and shot["trial_ball_speed_mph_source"] == "two cameras"
    assert shot["trial_smash_factor"] == pytest.approx(1.67) and shot["trial_putt_distance_ft_kind"] == "estimated"
    assert {n for n in METRICS if f"trial_{n}" in shot} == {*SEEN, "smash_factor", "putt_distance_ft"} <= set(PUTT)
    assert [d["state"] for d in b.all("shot_processing")] == ["capturing"]


async def test_a_number_that_passed_for_putts_is_shown_without_the_radar(tmp_path):
    entry = {"number": "ball_speed_mph", "club_type": "putter", "math_version": Passes().math_version, "date": "x", "check_shots": 15}
    b = Bench(tmp_path, Solved(SEEN, hit=HIT), Passes((entry,)))
    await b.putt()
    shot = b.all("shot")[0]["shot"]
    assert shot["ball_speed_mph"] == 5.0 and shot["club_path_deg"] is None and shot["smash_factor"] is None


async def test_openflight_failing_on_a_putt_doesnt_lose_it(tmp_path):
    """It gives up on everything under 15 mph, before or after the cameras saw the ball go."""
    for first in ("camera", "radar"):
        (folder := tmp_path / first).mkdir()
        b = Bench(folder, Solved(SEEN, hit=HIT))
        await b.unit.set_club("putter")
        steps = [b.unit.ball_left, lambda b=b: b.unit.from_openflight("shot_processing", {"state": "capturing"})]
        for step in steps if first == "camera" else steps[::-1]:
            await step()
        await b.unit.from_openflight("shot_processing", {"state": "failed"})
        (a,) = b.unit.joiner.attempts
        await b.unit.pictures(a.uid, {})
        assert len(b.all("shot")) == 1 and "failed" not in [d["state"] for d in b.all("shot_processing")]


async def test_openflight_failing_on_a_full_swing_still_counts(tmp_path):
    b = Bench(tmp_path)
    await b.unit.set_club("7-iron")
    await b.unit.from_openflight("shot_processing", {"state": "capturing"})
    await b.unit.from_openflight("shot_processing", {"state": "failed"})
    assert b.unit.joiner.attempts[0].state == "failed" and b.all("shot_processing")[-1] == {"state": "failed"}


async def test_a_putt_the_cameras_couldnt_follow_is_a_miss_and_not_a_shot(tmp_path):
    b = Bench(tmp_path, Solved(notes=["couldn't follow the ball"]))
    await b.putt()
    assert not b.all("shot") and b.all("shot_processing")[-1] == {"state": "failed"} and not b.unit.joiner.busy()


async def test_a_ball_that_stayed_is_nothing(tmp_path):
    b = Bench(tmp_path, Solved(ball_stayed=True))
    uid = await b.putt()
    assert not b.all("shot") and b.store.attempt(uid).state == "no_shot"
    assert "failed" not in [d["state"] for d in b.all("shot_processing")]


async def test_a_putt_hard_enough_for_the_radar_is_still_one_shot(tmp_path):
    hard = Solved(SEEN | {"ball_speed_mph": Value(17.0)}, hit=HIT)
    b = Bench(tmp_path, hard)
    uid = await b.putt()
    await b.unit.from_openflight("shot", {"shot": of_shot(1, HIT + 0.001, ball_speed_mph=16.5, club_speed_mph=10.0)})
    (shot,), (update,) = b.all("shot"), b.all("shot_update")
    assert shot["shot"]["shot_uid"] == update["shot"]["shot_uid"] == uid
    assert update["shot"]["trial_ball_speed_mph"] == 17.0 and update["shot"]["club"] == "putter"
    b.store.close()
    again_up = Bench(tmp_path, hard)
    await again_up.unit.from_openflight("session_state", {"shots": [of_shot(1, HIT + 0.001, ball_speed_mph=16.5, club_speed_mph=10.0)]})
    assert len(again_up.store.session_shots()) == 1


RADAR = of_shot(1, HIT + 0.005, ball_speed_mph=16.5, club_speed_mph=10.0)


@pytest.mark.parametrize("got,state", [(Solved(ball_stayed=True), "no_shot"), (Solved(notes=["couldn't follow the ball"]), "failed")])
@pytest.mark.parametrize("radar_first", [True, False])
async def test_the_radar_alone_never_makes_a_putt(tmp_path, got, state, radar_first):
    """It reads a practice stroke too. Only the cameras know whether the ball went."""
    b = Bench(tmp_path, got)
    await b.unit.set_club("putter")
    await b.unit.ball_left()
    (a,) = b.unit.joiner.attempts
    if radar_first:
        await b.unit.from_openflight("shot", {"shot": RADAR})
        await b.unit.from_openflight("shot_update", {"shot": RADAR | {"launch_angle_horizontal": 1.0}})
        assert a.state == "open" and b.unit.last_status["state"] == "reading"
    await b.unit.pictures(a.uid, {})
    if not radar_first:
        await b.unit.from_openflight("shot", {"shot": RADAR})
    assert not b.all("shot") and not b.all("shot_update") and not b.store.session_shots()
    kept = b.store.attempt(a.uid)
    assert kept.state == state and kept.of_shot["ball_speed_mph"] == 16.5  # not shown, but not thrown away
    assert b.unit.last_status["state"] != "reading"
    # Nor after a restart, when OpenFlight sends all its shots again.
    b.store.close()
    again_up = Bench(tmp_path, got)
    await again_up.unit.set_club("putter")
    await again_up.unit.from_openflight("session_state", {"shots": [RADAR]})
    assert not again_up.all("shot") and not again_up.store.session_shots()


@pytest.mark.parametrize("radar_first", [True, False])
async def test_the_cameras_numbers_stand_when_the_radar_saw_the_putt_too(tmp_path, radar_first):
    passed = Passes(tuple(
        {"number": n, "club_type": "putter", "math_version": Passes().math_version, "date": "x", "check_shots": 15}
        for n in ("ball_speed_mph", "club_speed_mph", "putt_distance_ft")
    ))
    hard = Solved(SEEN | {"ball_speed_mph": Value(17.0, error=0.1, source="two cameras")}, hit=HIT)
    (alone_in := tmp_path / "alone").mkdir()
    alone = Bench(alone_in, hard, passed)
    await alone.putt()
    b = Bench(tmp_path, hard, passed)
    await b.unit.set_club("putter")
    await b.unit.ball_left()
    uid = b.unit.joiner.attempts[0].uid
    for step in ("radar", "cameras") if radar_first else ("cameras", "radar"):
        if step == "cameras":
            await b.unit.pictures(uid, {})
        else:
            await b.unit.from_openflight("shot", {"shot": RADAR})
            await b.unit.from_openflight("shot_update", {"shot": RADAR | {"launch_angle_horizontal": 4.0}})
    (only,), (shot,) = alone.store.session_shots(), b.store.session_shots()
    assert len(b.all("shot")) == 1 and {d["shot"]["shot_uid"] for d in b.all("shot_update")} <= {uid}
    for sent in [b.all("shot")[0]["shot"], *(d["shot"] for d in b.all("shot_update")), shot]:
        assert {k: v for k, v in sent.items() if k not in ("timestamp", "shot_uid")} == {k: v for k, v in only.items() if k not in ("timestamp", "shot_uid")}
    assert shot["ball_speed_mph"] == 17.0 and shot["ball_speed_mph_source"] == "two cameras"


async def test_a_radar_still_working_doesnt_reopen_a_finished_putt(tmp_path):
    b = Bench(tmp_path, Solved(SEEN, hit=HIT))
    await b.putt()
    before = len(b.all("shot_processing"))
    await b.unit.from_openflight("shot_processing", {"state": "calculating"})
    assert len(b.all("shot_processing")) == before


ANSWERS = {"putt": Solved(SEEN | {"ball_speed_mph": Value(17.0, error=0.1, source="two cameras")}, hit=HIT), "stayed": Solved(ball_stayed=True), "missed": Solved(notes=["couldn't follow the ball"])}


@pytest.mark.parametrize("answer", ANSWERS)
async def test_radar_sent_again_after_a_restart_joins_what_the_cameras_said(tmp_path, answer):
    """We stopped after the cameras answered and before the radar's shot came."""
    b = Bench(tmp_path, ANSWERS[answer])
    uid = await b.putt()
    before = b.store.session_shots()
    b.store.close()
    b = Bench(tmp_path)
    b.now = HIT + 30
    await b.unit.from_openflight("session_state", {"shots": [RADAR]})
    b.now += 16
    await b.unit.tick()
    after = b.store.session_shots()
    assert len(after) == len(before) == (answer == "putt") and b.unit.last_status["state"] != "reading"
    assert [s["shot_uid"] for s in after] == [s["shot_uid"] for s in before]
    if after:
        assert after[0]["trial_ball_speed_mph"] == 17.0 and after[0]["trial_putt_distance_ft"] == before[0]["trial_putt_distance_ft"]
    assert b.store.attempt(uid).of_shot["ball_speed_mph"] == 16.5


async def test_radar_shots_from_while_we_were_down(tmp_path):
    """A full swing from before the putter was picked is still a full swing. After that, nobody can say it was a putt."""
    b = Bench(tmp_path)
    await b.unit.set_club("7-iron")
    b.now = HIT + 20
    await b.unit.set_club("putter")
    b.store.close()
    b = Bench(tmp_path)
    b.now = HIT + 60
    shots = [of_shot(1, HIT, club="7-iron"), of_shot(2, HIT + 40, ball_speed_mph=16.5, club="7-iron")]
    for _ in range(2):
        await b.unit.from_openflight("session_state", {"shots": shots})
    (only,) = b.store.session_shots()
    assert only["club"] == "7-iron" and only["green_speed_ft"] is None and only["ball_speed_mph"]
    assert b.store.db.execute("SELECT count(*) FROM loose").fetchone()[0] == 1  # kept once, with the reason


@pytest.mark.parametrize("radar_first", [True, False])
async def test_the_radar_cant_call_a_measured_putt_practice(tmp_path, radar_first):
    b = Bench(tmp_path, Solved(SEEN, hit=HIT))
    await b.unit.set_club("putter")
    await b.unit.ball_left()
    uid = b.unit.joiner.attempts[0].uid
    steps = [lambda: b.unit.from_openflight("shot", {"shot": RADAR | {"practice_swing": True}}), lambda: b.unit.pictures(uid, {})]
    for step in steps if radar_first else steps[::-1]:
        await step()
    assert not any(d["shot"]["practice_swing"] for d in b.all("shot") + b.all("shot_update")) and b.all("shot")
    assert b.store.attempt(uid).of_shot["practice_swing"]


@pytest.mark.parametrize("answer", ANSWERS)
async def test_a_late_radar_trigger_is_part_of_the_same_putt(tmp_path, answer):
    b = Bench(tmp_path, ANSWERS[answer])
    await b.putt()
    await b.unit.from_openflight("shot_processing", {"state": "capturing"})
    await b.unit.from_openflight("shot", {"shot": RADAR})
    assert b.unit.last_status["state"] != "reading" and not b.unit.joiner.busy()
    putts = len(b.all("shot"))
    assert putts == (answer == "putt")
    # The next stroke is its own, also right after it.
    b.now += 0.2
    await b.unit.ball_left()
    uid = b.unit.joiner.attempts[-1].uid
    await b.unit.solved(uid, Solved(SEEN, hit=b.now))
    assert len(b.all("shot")) == putts + 1 and b.all("shot")[-1]["shot"]["shot_uid"] == uid


async def test_an_old_radar_shot_sent_again_leaves_a_new_putt_alone(tmp_path):
    b = Bench(tmp_path, ANSWERS["putt"])
    await b.putt()
    b.now = HIT + 30
    await b.unit.from_openflight("shot_processing", {"state": "capturing"})
    second = b.unit.joiner.attempts[-1]
    await b.unit.from_openflight("session_state", {"shots": [RADAR]})
    assert b.unit.last_status["state"] == "reading"
    await b.unit.solved(second.uid, Solved(SEEN, hit=b.now))
    assert len(b.store.session_shots()) == 2


@pytest.mark.parametrize("restart", [False, True])
@pytest.mark.parametrize("got,putts", [
    (Solved(SEEN, hit=HIT + 1.0), 2), (Solved(SEEN, hit=HIT + 0.002), 1), (Solved(notes=["couldn't follow the ball"]), 1), (Solved(ball_stayed=True), 1),
], ids=["another putt", "the same putt", "nothing read", "stayed"])
async def test_the_cameras_decide_about_a_late_radar_trigger_too(tmp_path, got, putts, restart):
    """It may be the next stroke after all, so it isn't thrown away. If it's nothing, nothing is said."""
    b = Bench(tmp_path, ANSWERS["putt"])
    await b.putt()
    await b.unit.from_openflight("shot_processing", {"state": "capturing"})
    uid = b.unit.joiner.attempts[-1].uid
    await b.unit.from_openflight("shot", {"shot": RADAR})
    assert b.unit.last_status["state"] != "reading"
    if restart:
        await b.unit.from_openflight("session_state", {"shots": [RADAR]})
        now = b.now
        b.store.close()
        b = Bench(tmp_path)
        b.now = now + 1
        await b.unit.from_openflight("session_state", {"shots": [RADAR]})
    await b.unit.solved(uid, got)
    assert len(b.store.session_shots()) == putts and not b.unit.joiner.busy()
    assert "failed" not in [d["state"] for d in b.all("shot_processing")]


async def test_a_next_stroke_already_started_isnt_taken_for_the_last_putts_radar(tmp_path):
    b = Bench(tmp_path, ANSWERS["putt"])
    await b.unit.set_club("putter")
    await b.unit.ball_left()
    await b.unit.from_openflight("shot_processing", {"state": "capturing"})  # the first putt's own
    first = b.unit.joiner.attempts[0].uid
    await b.unit.pictures(first, {})
    b.now += 0.8
    await b.unit.from_openflight("shot_processing", {"state": "capturing"})
    await b.unit.from_openflight("shot", {"shot": RADAR})
    assert b.unit.joiner.attempts[-1].state == "open" and b.store.attempt(first).of_shot


async def test_without_cameras_the_radar_makes_no_putt(tmp_path):
    b = Bench(tmp_path, cameras=Cameras())
    await b.unit.set_club("putter")
    await b.unit.from_openflight("shot_processing", {"state": "capturing"})
    await b.unit.from_openflight("shot", {"shot": RADAR})
    assert not b.all("shot") and b.unit.last_status["reason"] == "putting_needs_cameras"
    assert b.unit.joiner.attempts[0].of_shot


async def test_openflights_late_answer_doesnt_undo_a_newer_pick(tmp_path):
    told = []

    async def to_openflight(event, data):
        told.append((event, data))

    b = Bench(tmp_path)
    b.unit.to_openflight = to_openflight
    for club in ("7-iron", "pw", "putter"):
        await b.unit.set_club(club)
    assert [d["club"] for _, d in told] == ["7-iron", "pw"]
    for club in ("7-iron", "pw"):
        await b.unit.from_openflight("club_changed", {"club": club, "selected": True})
        assert b.unit.settings.club == "putter"
    # One picked on OpenFlight's own side still counts.
    await b.unit.from_openflight("club_changed", {"club": "pw", "selected": True})
    assert b.unit.settings.club == "pw"


async def test_green_speed_is_kept_with_each_putt_and_can_be_corrected(tmp_path):
    b = Bench(tmp_path, Solved(SEEN, hit=HIT))
    await b.putt()
    await b.unit.set_tags(green_speed_ft=12.0)
    assert b.all("tags_changed")[-1]["green_speed_ft"] == 12.0
    (old,) = b.store.session_shots()
    assert old["green_speed_ft"] == 10.0
    assert await b.unit.set_shot_tags(old["timestamp"], green_speed_ft=12.0)
    (new,) = b.store.session_shots()
    assert new["green_speed_ft"] == 12.0 and new["trial_putt_distance_ft"] > old["trial_putt_distance_ft"] + 1
    assert new["trial_ball_speed_mph"] == old["trial_ball_speed_mph"]


async def test_green_speed_is_turned_down_on_a_full_swing(tmp_path):
    b = Bench(tmp_path)
    await b.unit.set_club("7-iron")
    await b.unit.from_openflight("shot", {"shot": of_shot(1, HIT)})
    (shot,) = b.store.session_shots()
    assert shot["green_speed_ft"] is None and "trial_putt_distance_ft" not in shot and shot["ball_speed_mph"]
    assert not await b.unit.set_shot_tags(shot["timestamp"], green_speed_ft=12.0)
    assert await b.unit.set_shot_tags(shot["timestamp"], green_speed_ft=12.0, ball_type="rct")
    (shot,) = b.store.session_shots()
    assert shot["ball_type"] == "rct" and shot["green_speed_ft"] is None
    assert b.store.shot(timestamp=shot["timestamp"])["settings"]["green_speed_ft"] == 10.0


@pytest.mark.parametrize("more,state,reason", [
    ({}, "ready", None),
    ({"openflight": False, "radar_busy_until": 99.0}, "ready", None),
    ({"cameras": 1}, "ready", "one_camera"),
    ({"cameras": 0}, "not_ready", "putting_needs_cameras"),
    ({"light_ok": False}, "not_ready", "low_light"),
    ({"ball_seen": False}, "place_ball", None),
    ({"aligned": False}, "aligning", None),
])
def test_ready_for_a_putt_depends_on_the_cameras_and_not_the_radars(more, state, reason):
    s = Situation(**({"putting": True, "cameras": 2, "cameras_wanted": 2, "aligned": True} | more))
    got = unit_status(s, 0.0)
    assert (got.state, got.reason, got.can_shoot) == (state, reason, state == "ready")


def test_distance_follows_ball_speed_and_the_green():
    def feet(mph, green):
        return putt_distance({"ball_speed_mph": Value(mph)}, green)["putt_distance_ft"].value

    assert 8 < feet(5.0, 10) < 11  # about a 10 ft putt
    assert feet(5.0, 13) > feet(5.0, 10) > feet(5.0, 8) and feet(7.0, 10) > 1.8 * feet(5.0, 10)
    assert putt_distance({}, 10) == {}


def test_putts_are_scored_against_tighter_marks():
    off = [(5.5, 5.0)] * 15
    assert score("ball_speed_mph", off).passed and not score("ball_speed_mph", off, putts=True).passed
    assert is_close_call(score("ball_speed_mph", [(5.18, 5.0)] * 15, putts=True))
    assert score("putt_distance_ft", [(10.5, 10.0)] * 15, putts=True).passed
    with pytest.raises(ValueError):
        score("spin_rpm", off, putts=True)


# The math


@pytest.mark.parametrize("putt", [
    Putt(club_mps=1.3, ball_mps=2.1, path_deg=1.5, direction_deg=1.0, face_deg=1.0, side_m=0.012),
    Putt("mallet", club_mps=0.9, ball_mps=1.45, path_deg=-2.0, direction_deg=-1.0, face_deg=-1.0, hand="left", keeps=0.78, side_m=-0.009),
    Putt("mallet", club_mps=2.1, ball_mps=3.4, path_deg=-1.6, attack_deg=3.8, direction_deg=1.4, hand="left", slides=4.0),  # hides the ball
], ids=["blade", "mallet", "hidden"])
def test_two_cameras_read_a_putt(putt):
    rng = np.random.default_rng(3)
    got = solve(drawing(), {i: putt_clip(drawing(), i, putt, LOOK, rng, 0.002 + 0.0004 * i, HIT) for i in (0, 1)}, hand=putt.hand, putt=True)
    truth = putt.truth()
    for name, most in (("ball_speed_mph", 0.3), ("launch_angle_horizontal", 0.3), ("club_speed_mph", 0.4), ("club_path_deg", 1.5), ("impact_side_mm", 3.0)):
        assert got.values[name].value == pytest.approx(truth[name], abs=most), name
    assert got.hit == pytest.approx(HIT, abs=0.006)


def test_one_camera_reads_the_line_but_not_the_putter():
    rng = np.random.default_rng(3)
    got = solve(drawing(), {0: putt_clip(drawing(), 0, Putt(direction_deg=1.0), LOOK, rng, 0.002)}, putt=True)
    assert got.values["launch_angle_horizontal"].value == pytest.approx(1.0, abs=0.6)
    assert got.values["launch_angle_horizontal"].source == "one camera" and not got.values.keys() & {"club_path_deg", "impact_side_mm"}


def test_a_ball_left_alone_stayed():
    rng = np.random.default_rng(3)
    still = Putt(club_mps=0.001, ball_mps=0.0)
    got = solve(drawing(), {i: putt_clip(drawing(), i, still, Look(club_there=False), rng) for i in (0, 1)}, putt=True)
    assert got.ball_stayed and not got.values


async def test_a_putt_from_pictures_to_a_shot_and_worked_out_again(tmp_path):
    putt, rng = Putt(path_deg=1.0, direction_deg=0.5), np.random.default_rng(4)
    b = Bench(tmp_path)
    await b.putt({i: putt_clip(drawing(), i, putt, LOOK, rng, 0.001, HIT) for i in (0, 1)})
    (shot,) = b.store.session_shots()
    assert shot["trial_ball_speed_mph"] == pytest.approx(putt.truth()["ball_speed_mph"], abs=0.3)
    (before, after, _), = again(tmp_path, drawing())
    assert not changes(before, after)
