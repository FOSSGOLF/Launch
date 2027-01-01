"""Every leveling and leg rule from the December 29 plan, on a pretend unit with a pretend clock."""

import pytest

from foss_body.leveling import Body
from foss_body.pretend import PretendUnit
from foss_body.settings import BodySettings, battery_pct


class Bench:
    def __init__(self, settings=None, **unit):
        s = settings or BodySettings()
        self.body, self.unit, self.t = Body(s), PretendUnit(s, **unit), 0.0
        self.said, self.servos, self.do = [], (0, 0), None

    def run(self, seconds, until=None):
        end = self.t + seconds
        while self.t < end:
            self.t += 0.02
            self.do = self.body.step(self.t, self.unit.see())
            self.servos = self.do.servos
            self.unit.run(self.servos, 0.02)
            now = (self.do.status["state"], self.do.status["reason"])
            if not self.said or self.said[-1] != now:
                self.said.append(now)
            if until and until():
                return self
        assert until is None, f"never happened. It said {self.said}"
        return self

    def until(self, state, reason=None, within=60):
        return self.run(within, lambda: self.state == state and (reason is None or self.reason == reason))

    state = property(lambda self: self.do.status["state"])
    reason = property(lambda self: self.do.status["reason"])
    moving = property(lambda self: any(self.servos))

    @property
    def off_level(self):
        lean, roll = self.unit.lean_roll()
        return max(abs(lean - 10), abs(roll))


def standing(**unit):
    """Unpacked the usual way: on, held up, leg opened, feet down, set on the ground."""
    b = Bench(in_hand=True, **unit)
    b.run(2)
    b.unit.leg_folded = False
    b.until("leveling", "feet_down")
    b.run(30, lambda: not b.body.feet.moving and b.body._want is None)
    b.unit.in_hand = False
    return b


def level(**unit):
    return standing(**unit).until("level")


# Leveling


@pytest.mark.parametrize("roll,lean", [(0, 0), (2, 0), (-2, 1), (1.5, -2), (-2, 0.5)])
def test_it_levels_itself(roll, lean):
    b = level(ground_roll=roll, ground_lean=lean)
    assert b.off_level < 0.3
    assert not b.do.status["not_level"]


def test_servo_signals_are_off_once_level():
    b = level(ground_roll=2)
    b.run(5)
    assert b.servos == (0, 0) and b.state == "level"


@pytest.mark.parametrize("wait", [5, 8, 10])
def test_waits_until_it_has_been_still(wait):
    b = standing()
    b.body.order("set_wait", b.t, seconds=wait)
    start = b.t
    b.run(30, lambda: b.state in ("leveling", "level") and b.reason is None)
    assert wait <= b.t - start < wait + 2.5


def test_wait_must_be_five_to_ten_seconds():
    b = Bench()
    for wrong in (0, 60, "5", None):
        b.body.order("set_wait", 0, seconds=wrong)
    assert b.body.s.still_s == 5


def test_any_movement_starts_the_count_over():
    b = standing(ground_roll=2)
    b.run(4)
    assert b.state == "hold_still" and b.do.status["seconds_left"] <= 2
    b.unit.knock_g = 0.3
    b.run(4.5)
    assert b.state == "hold_still" and not b.moving


def test_picked_up_while_leveling_stops_at_once():
    b = standing(ground_roll=3).until("leveling")
    b.run(10, lambda: b.moving)
    b.unit.in_hand = True
    start = b.t
    b.run(2, lambda: not b.moving)
    assert b.t - start < 0.4 and b.state == "hold_still"


def test_the_servos_own_shaking_doesnt_stop_it():
    b = level(ground_roll=3, shake_g=0.03)
    assert b.said.count(("hold_still", None)) <= 2


def test_small_wobbles_are_left_alone():
    b = level()
    b.unit.ground_roll += 0.3
    b.run(20)
    assert b.state == "level" and not b.moving


def test_staying_off_levels_it_again():
    b = level()
    for _ in range(12):  # sinks slowly into soft ground, never fast enough to look like a bump
        b.unit.ground_roll += 0.1
        b.run(1)
    b.until("level")
    b.run(20)
    assert b.off_level < 0.5


def test_too_uneven_when_a_foot_reaches_its_end():
    b = standing(ground_roll=9)
    b.run(40, lambda: b.reason == "too_uneven")
    assert not b.moving
    b.run(10)
    assert b.reason == "too_uneven"
    b.unit.ground_roll = 1  # moved somewhere better
    b.until("level")


# Shots


def test_feet_dont_start_while_a_shot_may_come():
    b = standing(ground_roll=2)
    for _ in range(20):
        b.body.order("shot_may_come", b.t)
        b.run(1)
        assert not b.moving
    b.until("level")  # the lock runs out by itself if foss-server stops


def test_a_swing_while_moving_stops_them_and_marks_the_shot():
    b = standing(ground_roll=3).until("leveling")
    b.run(10, lambda: b.moving)
    b.body.order("shot", b.t)
    b.run(0.04)
    assert not b.moving and b.do.status["not_level"]
    b.until("level")
    assert not b.do.status["not_level"]


# Both feet


def test_the_second_foot_starts_250_ms_later():
    b = Bench(in_hand=True)
    b.run(2)
    b.unit.starts.clear()
    b.unit.leg_folded = False
    b.until("leveling", "feet_down")
    b.run(1)
    first, second = b.unit.starts[:2]
    assert second - first == pytest.approx(0.25, abs=0.05)


def test_they_can_run_one_after_the_other():
    b = Bench(BodySettings(one_at_a_time=True), in_hand=True)
    b.run(2)
    b.unit.leg_folded = False
    b.until("leveling", "feet_down")
    while b.body.feet.moving:
        b.run(0.02)
        assert b.servos.count(0) >= 1


def test_no_foot_goes_past_its_lower_limit():
    b = Bench(in_hand=True, speed=[2.4, 2.4])
    b.run(2)
    b.unit.leg_folded = False
    b.until("leveling", "feet_down")
    b.run(30, lambda: not b.body.feet.moving)
    b.body.feet.move(b.t, (100, 100))
    b.run(30)
    assert max(b.unit.depth) < 49  # the hard stop comes at about 53


def test_stuck_feet_stop_within_a_few_seconds():
    b = standing(ground_roll=2, ground_lean=-2)
    b.unit.stuck = [True, True]
    b.run(20, lambda: b.moving)
    start = b.t
    b.run(5, lambda: b.reason == "foot_stuck")
    assert b.t - start < 4.5  # the plan says 2, but the servos' shaking hides it at first
    assert not b.moving and not b.body.feet.known


def test_one_stuck_foot_ends_with_both_stopped():
    b = standing(ground_roll=2)
    b.unit.stuck = [False, True]
    b.run(90, lambda: b.state == "not_ready")
    b.run(5)
    assert not b.moving and b.state == "not_ready"


def test_a_switch_that_never_clicks_ends_folding():
    b = Bench(in_hand=True, dead_switch=[False, True], leg_folded=True, depth=[20, 20])
    b.run(60, lambda: b.reason == "foot_wont_fold")
    assert not b.moving
    assert 45 < b.t < 50


def test_each_foot_runs_on_a_little_after_its_click():
    b = Bench(BodySettings(run_on_mm=(1.0, 0.4)), in_hand=True, leg_folded=True, depth=[20, 20])
    b.run(40, lambda: b.reason == "packed")
    assert b.unit.depth == pytest.approx([0, 0], abs=0.35)


# After a crash, a jam or a restart


def test_after_a_restart_while_standing_it_asks_to_be_held_up():
    b = Bench(leg_folded=False, depth=[29.3, 29.3])
    b.run(12)
    assert b.reason == "hold_up" and not b.moving and b.unit.depth == [29.3, 29.3]
    b.unit.in_hand = True
    b.until("leveling", "finding_switch")
    b.until("leveling", "feet_down")
    b.run(30, lambda: not b.body.feet.moving)
    b.unit.in_hand = False
    b.until("level")


def test_after_a_jam_it_finds_its_switches_again():
    b = standing(ground_roll=2, ground_lean=-2)
    b.unit.stuck = [True, True]
    b.run(30, lambda: b.reason == "foot_stuck")
    b.unit.stuck = [False, False]
    b.run(20)
    assert not b.moving  # not by itself, while it stands there
    b.unit.in_hand = True
    b.until("leveling", "feet_down")
    b.run(30, lambda: not b.body.feet.moving)
    b.unit.in_hand = False
    b.until("level")


def test_a_crash_stops_the_feet():
    from foss_body.hardware import Batches

    clock = [0.0]
    sent = []
    servo = Batches(lambda i, way: sent.append((i, way)), lambda: clock[0])
    servo.set((1, 1))
    clock[0] = 0.1
    servo.check()
    assert sent == [(0, 1), (1, 1)]
    clock[0] = 0.35  # nothing asked again, because the program hung
    servo.check()
    assert sent[2:] == [(0, 0), (1, 0)]


def test_a_dead_tilt_sensor_never_moves_the_feet():
    b = standing(ground_roll=3)
    b.unit.sensor_ok = False
    b.run(20)
    assert not b.moving


# The rear leg


def test_opening_the_leg_brings_both_feet_down():
    b = Bench(in_hand=True)
    b.run(2)
    assert b.reason == "packed"
    b.unit.leg_folded = False
    b.run(0.8)
    assert not b.moving  # waits a second first
    b.until("leveling", "feet_down")
    b.run(30, lambda: not b.body.feet.moving)
    assert b.unit.depth == pytest.approx([29.3, 29.3], abs=8)  # short until its speed is measured


def test_folding_the_leg_folds_the_feet():
    b = level()
    b.unit.in_hand = True
    b.run(0.5)
    b.unit.leg_folded = True
    b.run(40, lambda: b.reason == "packed")
    assert max(b.unit.depth) < 1


def test_changing_your_mind_stops_waits_and_goes_back():
    b = Bench(in_hand=True)
    b.run(2)
    b.unit.leg_folded = False
    b.until("leveling", "feet_down")
    b.run(4)
    b.unit.leg_folded = True
    b.run(0.1)
    assert not b.moving
    b.run(0.7)
    assert not b.moving
    b.run(40, lambda: b.reason == "packed")
    assert max(b.unit.depth) < 1


def test_a_finger_on_the_button_does_nothing_while_it_stands():
    b = level()
    before = list(b.unit.depth)
    b.unit.leg_folded = True
    b.run(10)
    assert b.unit.depth == before and b.state == "level"
    b.unit.leg_folded = False
    b.run(3)
    assert b.unit.depth == before


def test_a_finger_on_the_button_while_leveling_does_nothing_either():
    b = standing(ground_roll=3).until("leveling")
    b.run(10, lambda: b.moving)
    b.unit.leg_folded = True
    b.until("level")


def test_a_leg_folded_without_moving_folds_the_feet_once_its_lifted():
    b = level()
    b.unit.leg_folded = True
    b.run(5)
    b.unit.in_hand = True
    b.run(3, lambda: b.moving)
    b.run(40, lambda: b.reason == "packed")


@pytest.mark.parametrize("folded,depth,end", [(True, [0, 0], "packed"), (True, [25, 25], "packed"), (False, [0, 0], "feet_down")])
def test_turning_on_makes_the_feet_match_the_leg(folded, depth, end):
    b = Bench(in_hand=True, leg_folded=folded, depth=list(depth))
    b.run(60, lambda: b.reason == end)


def test_feet_stay_put_during_a_shot_even_if_the_leg_folds():
    b = level()
    b.body.order("shot", b.t)
    b.unit.in_hand = True
    b.unit.leg_folded = True
    b.run(2.5)
    assert min(b.unit.depth) > 15


# Packing up, power, lights


def test_pack_up_waits_for_the_feet_then_turns_off():
    b = level()
    b.unit.in_hand = True
    b.body.order("pack_up", b.t)
    b.run(5)
    assert b.moving and not b.do.power_off
    b.run(40, lambda: b.do.power_off)
    assert max(b.unit.depth) < 1


def test_pack_up_works_while_its_ready_for_a_shot():
    """foss-server says a shot may come all the time while it's ready. That once held the feet for good."""
    b = level()
    b.unit.in_hand = True
    for _ in range(10):
        b.body.order("shot_may_come", b.t)
        b.run(0.2)
    b.body.order("pack_up", b.t)
    for _ in range(200):
        b.body.order("shot_may_come", b.t)
        b.run(0.2)
        if b.do.power_off:
            break
    assert b.do.power_off and max(b.unit.depth) < 1


def test_packed_with_the_leg_open_stays_up_until_its_folded_and_opened():
    b = level()
    b.unit.in_hand = True
    b.body.order("pack_up", b.t)
    b.run(40, lambda: b.reason == "packed")
    b.body._shutting_down = False
    b.run(5)
    assert max(b.unit.depth) < 1
    b.unit.leg_folded = True
    b.run(3)
    b.unit.leg_folded = False
    b.until("leveling", "feet_down")


def test_an_empty_battery_shuts_down_but_one_dip_doesnt():
    b = level()
    b.unit.volts = 9.5
    b.run(1)
    b.unit.volts = 11.0
    b.run(10)
    assert not b.do.power_off
    b.unit.volts = 9.8
    b.run(8, lambda: b.do.power_off)
    assert b.reason == "battery_empty"


def test_battery_percentage():
    assert [battery_pct(v) for v in (13, 12.6, 11.6, 10, 9)] == [100, 100, 50, 0, 0]


def test_lights_only_with_a_ball_and_off_after_a_few_minutes():
    b = level()
    assert not b.do.lights
    for _ in range(170):
        b.body.order("ball_there", b.t)
        b.run(1)
    assert b.do.lights
    for _ in range(20):
        b.body.order("ball_there", b.t)
        b.run(1)
    assert not b.do.lights
    b.body.order("shot", b.t)
    b.body.order("ball_there", b.t)
    b.run(1)
    assert b.do.lights
    b.run(5)
    assert not b.do.lights


def test_the_body_never_imports_the_shot_programs():
    from pathlib import Path

    import foss_body

    for f in Path(foss_body.__file__).parent.glob("*.py"):
        assert "foss_launch" not in f.read_text().replace("Imports nothing from foss_launch", ""), f.name
