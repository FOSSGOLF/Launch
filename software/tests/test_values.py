"""Nothing made up gets through, and nothing unproven gets its own name."""

import pytest

from foss_launch.clubs import CLUBS, PUTTER
from foss_launch.messages import Shot
from foss_launch.metrics import FLIGHT, METRICS, Value
from foss_launch.server.join import Attempt
from foss_launch.server.openflight_values import from_shot
from foss_launch.server.publish import build_shot
from foss_launch.server.settings import DISTANCES
from foss_launch.show.passes import Passes, is_close_call, score
from foss_launch.show.rules import Conditions, State, states

from .conftest import capture, of_shot

NOW = {"club": "7-iron", "location": "indoor", "ball_type": "rct", "ball_dots": True, "hand": "right", "target_line_deg": 0.0, "distances": DISTANCES}


def sent(passes, settings=NOW, camera=None, line=None, camera_hit=None, **shot):
    a = Attempt("u", 0, "radar", of_shot=of_shot(**shot), capture=line, camera_values=camera or {}, camera_hit=camera_hit)
    out = build_shot(a, "t", settings, passes)
    Shot.model_validate(out)
    return out


def entry(number, kind="irons", **more):
    return {"number": number, "club_type": kind, "math_version": Passes().math_version, "date": "x", "check_shots": 15} | more


ALL = Passes.for_pretend_shots()
NONE = Passes.load()


@pytest.mark.parametrize("source", ["estimated", None, "something_new"])
@pytest.mark.parametrize("passes", [ALL, NONE])
def test_a_filled_in_launch_angle_never_gets_through(source, passes):
    out = sent(passes, launch_angle_vertical=16.321, launch_angle_vertical_source=source, launch_angle_horizontal=0.0, launch_angle_horizontal_source=source, angle_source=source)
    assert not [k for k, v in out.items() if "launch" in k and v is not None]
    assert 16.3 not in out.values()


def test_carry_doesnt_use_openflights_own():
    out = sent(NONE, carry_spin_adjusted=999.0, estimated_carry_yards=999.0)
    assert 120 < out["carry_spin_adjusted"] < 200
    assert out["carry_spin_adjusted_kind"] == "estimated"
    assert out["estimated_carry_yards"] is None
    assert out["total_yards"] is None and "trial_total_yards" not in out


def test_ball_speed_goes_back_to_what_the_radar_read():
    # OpenFlight has corrected 118 to 125 with an angle it made up.
    made_up = dict(ball_speed_mph=125.0, ball_speed_raw_mph=118.0, launch_angle_vertical=30, launch_angle_vertical_source="estimated")
    assert from_shot(of_shot(**made_up))["ball_speed_mph"].value == 118.0
    out = sent(NONE, **made_up)
    assert 119 < out["ball_speed_mph"] < 122
    assert out["ball_speed_mph_kind"] == "estimated"
    read = sent(NONE, line=capture(up=17.0), **made_up)
    assert read["ball_speed_mph_kind"] == "measured"


SAME_PICTURE, OTHER_MOMENT = 1000.001, 1000.012  # the radar says 1000.0
SHOWN_SPEEDS = ("ball_speed_mph", "ball_speed_mph_kind", "smash_factor", "carry_spin_adjusted", "carry_spin_adjusted_kind")


def up(deg):
    return {"launch_angle_vertical": Value(deg, "measured", error=0.3, source="two cameras")}


@pytest.mark.parametrize("line", [capture(up=12.0), None])
@pytest.mark.parametrize("camera_hit", [SAME_PICTURE, OTHER_MOMENT])
def test_a_camera_angle_on_trial_changes_no_number_that_is_shown(line, camera_hit):
    """On time or not. It still goes out on trial, so it can be checked."""
    radar, both = sent(NONE, line=line), sent(NONE, camera=up(30.0), line=line, camera_hit=camera_hit)
    assert [both[n] for n in SHOWN_SPEEDS] == [radar[n] for n in SHOWN_SPEEDS]
    assert both["launch_angle_vertical"] is None and both["trial_launch_angle_vertical"] == 30.0


def test_a_passed_camera_angle_corrects_ball_speed_only_when_its_hit_is_the_radars():
    passes = Passes((entry("launch_angle_vertical"),))
    radar = sent(passes, line=capture(up=12.0))
    on_time = sent(passes, camera=up(30.0), line=capture(up=12.0), camera_hit=SAME_PICTURE)
    assert on_time["launch_angle_vertical"] == 30.0
    assert on_time["ball_speed_mph"] > radar["ball_speed_mph"] + 1
    late = sent(passes, camera=up(30.0), line=capture(up=12.0), camera_hit=OTHER_MOMENT)
    assert late == radar


NAN, INF = float("nan"), float("inf")


@pytest.mark.parametrize("radar_hit,camera_hit,on_time", [
    (1000.0, 1000.0, True), (0.0, 0.0, True),
    (1000.0, 1000.0022, True), (1000.0, 999.9978, True), (1000.0, 1000.0023, False), (1000.0, 999.9977, False),
    (None, 1000.0, False), (1000.0, None, False), (None, None, False),
    (NAN, 1000.0, False), (1000.0, NAN, False), (NAN, NAN, False),
    (INF, 1000.0, False), (1000.0, -INF, False), (INF, INF, False),
])
def test_camera_numbers_are_shown_only_when_both_hit_times_are_known_and_agree(radar_hit, camera_hit, on_time):
    passes = Passes((entry("launch_angle_vertical"),))
    radar = sent(passes, line=capture(up=12.0), impact_timestamp=radar_hit)
    both = sent(passes, camera=up(30.0), line=capture(up=12.0), camera_hit=camera_hit, impact_timestamp=radar_hit)
    if on_time:
        assert both["launch_angle_vertical"] == 30.0
        assert all(both[n] > radar[n] for n in ("ball_speed_mph", "smash_factor"))
        assert both["carry_spin_adjusted"] != radar["carry_spin_adjusted"]
    else:
        assert both == radar  # speed, smash and carry included


def test_a_mistimed_swing_shows_no_camera_number_but_keeps_trying_the_rest():
    passes = Passes((entry("club_path_deg"),))
    camera = {"club_path_deg": Value(3.0, "measured"), "club_angle_deg": Value(-4.0, "measured")}
    on_time, late = (sent(passes, camera=camera, camera_hit=hit) for hit in (SAME_PICTURE, OTHER_MOMENT))
    assert on_time["club_path_deg"] == 3.0 and late["club_path_deg"] is None
    assert on_time["trial_club_angle_deg"] == late["trial_club_angle_deg"] == -4.0


def test_only_speeds_smash_and_carry_show_before_anything_has_passed():
    shown = {n for n, s in states(Conditions("7-iron"), NONE).items() if s is State.SHOWN}
    assert shown == {"ball_speed_mph", "club_speed_mph", "smash_factor", "carry_spin_adjusted"}


def test_numbers_on_trial_go_out_under_a_trial_name_only():
    out = sent(NONE, line=capture(up=17.04), camera={"club_path_deg": Value(2.44, error=0.9, moment="first_touch", source="cameras")})
    assert out["launch_angle_vertical"] is None and out["club_path_deg"] is None
    assert out["trial_launch_angle_vertical"] == 17.0
    assert (out["trial_club_path_deg"], out["trial_club_path_deg_error"], out["trial_club_path_deg_moment"]) == (2.4, 0.9, "first_touch")
    assert "club_path_deg_kind" not in out


def test_a_number_that_is_off_is_not_sent_at_all():
    out = sent(Passes(off=frozenset({"launch_angle_vertical"})), line=capture())
    assert not [k for k, v in out.items() if "launch_angle_vertical" in k and v is not None]


def test_a_pass_counts_for_its_own_club_type_and_math_only():
    p = Passes((entry("launch_angle_vertical"),))
    assert states(Conditions("7-iron"), p)["launch_angle_vertical"] is State.SHOWN
    assert states(Conditions("driver"), p)["launch_angle_vertical"] is State.TRIAL
    assert states(Conditions(None), p)["launch_angle_vertical"] is State.TRIAL
    old = Passes((entry("launch_angle_vertical", math_version="older"),))
    assert states(Conditions("7-iron"), old)["launch_angle_vertical"] is State.TRIAL


def test_spin_passing_with_dots_doesnt_turn_it_on_for_a_plain_ball():
    p = Passes((entry("spin_rpm", ball_type="rct", ball_dots=True, location="indoor"),))
    seen = {
        (b, d, w): states(Conditions("7-iron", b, d, w), p)["spin_rpm"]
        for b in ("rct", "normal") for d in (True, False) for w in ("indoor", "outdoor")
    }
    assert [k for k, v in seen.items() if v is State.SHOWN] == [("rct", True, "indoor")]


def test_calculated_spin_isnt_spin():
    assert "spin_rpm" not in from_shot(of_shot(spin_rpm=6500, spin_source="calculated"))
    assert "spin_rpm" in from_shot(of_shot(spin_rpm=6500, spin_source="measured"))


def test_a_rejected_radar_result_isnt_used():
    assert sent(ALL, line=capture(status="rejected_low_coherence"))["launch_angle_vertical"] is None


def test_a_better_result_replaces_the_radars_own_quick_one():
    out = sent(ALL, line=capture(up=17.0), launch_angle_vertical=12.0, launch_angle_vertical_source="radar")
    assert (out["launch_angle_vertical"], out["launch_angle_vertical_source"]) == (17.0, "radar_full")


def test_the_target_line_comes_off_every_direction_and_nothing_else():
    camera = {n: Value(3.0) for n in ("club_path_deg", "face_angle_deg", "face_to_path_deg", "club_angle_deg", "swing_direction_deg", "launch_angle_horizontal")}
    out = sent(ALL, NOW | {"target_line_deg": 1.0}, camera=camera, camera_hit=SAME_PICTURE)
    assert [out[n] for n in camera] == [2.0, 2.0, 3.0, 3.0, 2.0, 2.0]


def test_every_club_but_the_putter_has_a_flight():
    for club in CLUBS.keys() - {PUTTER}:
        assert sent(ALL, NOW | {"club": club}, club=club)["carry_spin_adjusted"] > 50


def test_a_putt_has_no_flight_and_isnt_named_after_the_club_before_it():
    out = sent(ALL, NOW | {"club": PUTTER}, club="7-iron", ball_speed_mph=8.0, club_speed_mph=5.0)
    assert out["club"] == PUTTER and out["ball_speed_mph"] and out["club_speed_mph"]
    assert all(out[n] is None and f"trial_{n}" not in out for n in FLIGHT)


def test_missed_is_null_and_never_zero():
    out = sent(ALL, ball_speed_mph=0, club_speed_mph=float("nan"), spin_rpm=0)
    assert all(out[n] is None for n in METRICS)


# Scoring

GOOD = [(100 + d, 100.0) for d in (0.5, -0.4, 0.2, 0.9, -0.6, 0.1, 0.3, -0.2, 0.5, 0.0, -0.7, 0.4, 0.8, -0.1, 0.2)]


def test_a_good_set_passes():
    s = score("ball_speed_mph", GOOD)
    assert s.passed and s.reads == 15 and s.bias_range[0] < s.bias < s.bias_range[1]


@pytest.mark.parametrize("pairs,why", [
    (GOOD[:10], "only 10 of 15"),
    ([(a + 1.2, b) for a, b in GOOD], "average error"),
    ([(103.0, 100.0)] * 2 + GOOD[2:], "2 shots off by more than twice"),
    ([(None, 100.0)] * 4 + GOOD[4:], "read 11 of 15"),
    ([], "nothing was read"),
])
def test_a_set_that_isnt_good_enough_says_why(pairs, why):
    s = score("ball_speed_mph", pairs)
    assert not s.passed and why in " ".join(s.why_not)


def test_spin_may_miss_shots_but_never_read_double_or_half():
    good = [(6000 + 100 * (-1) ** i, 6000.0) for i in range(15)]
    assert score("spin_rpm", good + [(None, 6000.0)] * 20).passed
    assert "double or half" in " ".join(score("spin_rpm", good + [(3010.0, 6000.0)]).why_not)


@pytest.mark.parametrize("number,real", [("ball_speed_mph", 100.0), ("launch_angle_vertical", 20.0), ("spin_rpm", 6000.0)])
@pytest.mark.parametrize("broken", [NAN, INF, -INF])
@pytest.mark.parametrize("count", [1, 15])
def test_a_reading_that_isnt_a_number_never_passes(number, real, broken, count):
    for pair in ((broken, real), (real, broken)):
        s = score(number, [pair] * count + [(real, real)] * 15)
        assert not s.passed and s.reads == 15 and "can't be compared" in s.why_not[0]
        assert not score(number, [pair] * 15).passed


@pytest.mark.parametrize("theirs", [0, 0.0, -3000.0, None])
def test_spin_without_a_real_one_to_compare_to_never_passes(theirs):
    assert not score("spin_rpm", [(3000, theirs)] * 15).passed
    assert not score("spin_rpm", [(None, theirs)] + [(3000, 3000)] * 15).passed


def test_a_real_zero_is_fine_for_an_angle():
    assert score("launch_angle_horizontal", [(0.1, 0.0)] * 15).passed


def test_close_calls_wait_for_more():
    assert is_close_call(score("ball_speed_mph", [(100.9, 100.0)] * 15))
    assert not is_close_call(score("ball_speed_mph", GOOD))


def test_passes_file_must_be_complete(tmp_path):
    f = tmp_path / "p.toml"
    f.write_text('[[pass]]\nnumber = "spin_rpm"\nclub_type = "irons"\nmath_version = "1"\ndate = "x"\ncheck_shots = 15\n')
    with pytest.raises(ValueError, match="ball, dots and location"):
        Passes.load(f)
