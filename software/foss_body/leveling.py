"""What the feet do and when: one state machine with no waiting inside it.

`step` is called about 50 times a second with what the sensors say, and answers with what the servos
and lights do until the next call. It reads no clock and touches no part, so every rule in the
December 29 plan can be tested.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field

from .feet import STOP, Feet
from .settings import BodySettings, battery_pct


@dataclass(frozen=True)
class Seen:
    """What the sensors say right now."""

    accel: tuple[float, float, float] | None
    """In g: x forward, y right, z up, for a unit standing straight. None: the sensor didn't answer."""
    switches: tuple[bool, bool]
    """Each foot's own top switch, left then right."""
    leg_folded: bool
    volts: float | None = None


@dataclass
class Do:
    servos: tuple[int, int] = (STOP, STOP)
    lights: bool = False
    power_off: bool = False
    status: dict = field(default_factory=dict)


def angles(accel: tuple[float, float, float]) -> tuple[float, float]:
    """(roll, lean) in degrees. Roll is plus with the right side low, lean is plus leaning back."""
    x, y, z = accel
    return math.degrees(math.atan2(-y, math.hypot(x, z))), math.degrees(math.atan2(x, z))


class Body:
    def __init__(self, settings: BodySettings | None = None):
        self.s = settings or BodySettings()
        self.feet = Feet(self.s)
        self.state = "hold_still"
        self.reason: str | None = None
        self.not_level = False
        self._still_since: float | None = None
        self._rest: tuple[float, float] | None = None
        self._recent: deque[tuple[float, float, float]] = deque(maxlen=50)
        self._leg: bool | None = None
        self._leg_raw: tuple[bool, float] | None = None
        self._want: str | None = None
        """`up` or `down`: what the leg or the screen last asked of the feet."""
        self._held_up = False
        """Packed by hand with the leg open: nothing comes down until the leg is folded and opened."""
        self._last_moved = -math.inf
        self._ran = -math.inf
        self._was_running = False
        self._stood = -math.inf
        self._shot_until = -math.inf
        self._ready_until = -math.inf
        self._resume_at = -math.inf
        self._tries = 0
        self._off_since: float | None = None
        self._watch: tuple[float, tuple[float, float], float, float] | None = None
        self._stuck_since: float | None = None
        self._shutting_down = False
        self._low_since: float | None = None
        self._lights_asked = -math.inf
        self._lights_shot = -math.inf
        self._after_settling: float | None = None
        self._lifted_since_problem = False

    # From foss-server

    def order(self, do: str, now: float, **more) -> None:
        if do == "shot_may_come":
            # Sent all the time while it's ready, so it can't hold back feet that were asked to move.
            if self._want is None:
                self._ready_until = now + self.s.lock_s
        elif do == "shot":
            self._shot_until = now + self.s.lock_s
            self._lights_shot = now
            if self.feet.moving:
                self.feet.stop()
                self.not_level = True
        elif do == "ball_there":
            self._lights_asked = now
        elif do == "set_wait":
            seconds = more.get("seconds")
            if isinstance(seconds, (int, float)) and 5 <= seconds <= 10:
                self.s = self.feet.settings = _with(self.s, still_s=float(seconds))
        elif do == "level":
            self._start_over(now)
        elif do == "feet_down":
            self._held_up = False
            self._ask("down", now)
        elif do == "pack_up":
            self._held_up = self._leg is False
            self._shutting_down = True
            self._ask("up", now)

    # Every step

    def step(self, now: float, seen: Seen) -> Do:
        moved = self._motion(now, seen)
        self._leg_switch(now, seen, moved)
        if self._locked(now) and self.feet.moving:
            self.feet.stop()  # the feet never move during a shot
            self._after_settling = None
        self._decide(now, seen, moved)
        servos = self.feet.step(now, seen.switches)
        if self.feet.problem:
            self._trouble(self.feet.problem)
        self._check_not_stuck(now, servos)
        if not self.feet.moving:
            servos = (STOP, STOP)
        low = self._battery(now, seen)
        off = (self._shutting_down or low) and not self.feet.moving and (low or self.feet.folded() or self.state == "trouble")
        return Do(servos, self._lights(now), off, self._status(now, seen, low))

    # What's happening to the unit

    def _motion(self, now: float, seen: Seen) -> bool:
        """True when it was picked up or bumped. The servos' own shaking doesn't count."""
        if seen.accel is None:
            self._still_since = None
            return False
        roll, lean = angles(seen.accel)
        pull = abs(math.sqrt(sum(a * a for a in seen.accel)) - 1)
        self._recent.append((roll, lean, pull))
        if self.feet.moving:
            self._ran = now
        # A moment longer, so the last of their shaking isn't taken for a bump.
        running = now - self._ran < 0.9 * self.s.settle_s
        if self._rest is None:
            self._rest = (roll, lean)
        # Averaged, so noise isn't movement. A sharp knock shows in the pull at once.
        n = min(len(self._recent), 25 if running else 10)
        now_roll = sum(r[0] for r in list(self._recent)[-n:]) / n
        now_lean = sum(r[1] for r in list(self._recent)[-n:]) / n
        if self._was_running and not running:
            self._rest = (now_roll, now_lean)
        self._was_running = running
        off = math.hypot(now_roll - self._rest[0], now_lean - self._rest[1])
        if running:
            moved = pull > self.s.lifted_g or off > self.s.lifted_deg
        else:
            limit = self.s.bumped_deg if self.state == "level" else self.s.moved_deg
            moved = pull > self.s.moved_g or off > limit
        # What counts as rest follows along slowly. That averages out noise, and while the feet run
        # it keeps up with the tilt they cause.
        follow = 1.0 if moved else 0.05 if running else 0.02
        self._rest = (self._rest[0] + follow * (now_roll - self._rest[0]), self._rest[1] + follow * (now_lean - self._rest[1]))
        if moved:
            self._still_since, self._last_moved = None, now
        elif self._still_since is None:
            self._still_since = now
        near = abs(now_lean - self.s.lean_deg) < self.s.standing_within_deg and abs(now_roll) < 2 * self.s.standing_within_deg
        if near and now - self._last_moved > self.s.steady_s:
            self._stood = now
        return moved

    def _angles(self, readings: int = 25) -> tuple[float, float] | None:
        last = list(self._recent)[-readings:]
        if not last:
            return None
        return sum(r[0] for r in last) / len(last), sum(r[1] for r in last) / len(last)

    def _still_for(self, now: float) -> float:
        return 0.0 if self._still_since is None else now - self._still_since

    def _standing(self, now: float) -> bool:
        """On its feet, or knocked a moment ago. Lifting it takes longer than a knock."""
        return now - self._stood < self.s.lifted_s

    # The rear leg

    def _leg_switch(self, now: float, seen: Seen, moved: bool) -> None:
        if self._leg_raw is None or self._leg_raw[0] != seen.leg_folded:
            self._leg_raw = (seen.leg_folded, now)
            if self.feet.moving and self._want and seen.leg_folded != (self._want == "up"):
                self.feet.stop()  # changed their mind partway: stop, wait, go back
                self._resume_at = now + self.s.leg_wait_s
        folded, since = self._leg_raw
        if folded == self._leg or now - since < self.s.leg_wait_s:
            return
        if folded and self._standing(now):
            return  # only pressed by a finger. It rests on that leg, so folding it means moving it
        first = self._leg is None
        self._leg = folded
        if folded:
            self._held_up = False
            self._ask("up", now)
        elif not self._held_up or not first:
            self._held_up = False
            self._ask("down", now)

    def _ask(self, want: str, now: float) -> None:
        self._want, self._after_settling, self._tries = want, None, 0
        self._ready_until = 0.0
        self._watch = None
        if self.feet.moving:
            self.feet.stop()
            self._resume_at = now + self.s.leg_wait_s

    def _locked(self, now: float) -> bool:
        """During a shot, or while one may come, the feet don't move."""
        return now < max(self._shot_until, self._ready_until)

    # What to do next

    def _decide(self, now: float, seen: Seen, moved: bool) -> None:
        if self._locked(now) or now < self._resume_at:
            return
        if self.state == "trouble":
            if moved:
                self._lifted_since_problem = True
            # A jammed foot starts again from its switch, once the unit is held up.
            if not (self._lifted_since_problem and moved):
                return
            self.state, self.reason, self._want = "hold_still", None, "down" if not self._leg else "up"
        if self.feet.moving:
            if moved and self.state == "leveling" and self._want is None:
                self._start_over(now)  # picked up or bumped: stop at once and count again
            return
        if self._want == "up":
            self._go_up(now)
        elif self._want == "down":
            self._go_down(now, moved)
        else:
            self._level(now, moved)

    def _go_up(self, now: float) -> None:
        if self.feet.folded():
            self.state, self.reason = "packed", None
            return
        self.state, self.reason = "feet_up", None
        self.feet.fold(now)

    def _go_down(self, now: float, moved: bool) -> None:
        if not self.feet.known:
            if self._standing(now):
                self.state, self.reason = "hold_up", None  # a foot can't fold with weight on it
                return
            self.state, self.reason = "feet_up", "finding_switch"
            self.feet.fold(now)
            return
        away = [self.s.travel_when(i, self.s.standing_mm) - f.travel for i, f in enumerate(self.feet.feet)]
        if max(map(abs, away)) < 0.3:
            self._want = None
            self._start_over(now)
            return
        self.state, self.reason = "feet_down", None
        self.feet.move_to(now, self.s.standing_mm)

    def _level(self, now: float, moved: bool) -> None:
        if moved:
            if self.state != "hold_still":
                self._start_over(now)
            return
        at = self._angles()
        if at is None:
            self.state, self.reason = "trouble", "tilt_sensor"
            return
        off = math.hypot(at[0], at[1] - self.s.lean_deg)
        if self.state == "level":
            # Small wobbles are left alone. Only staying off starts it again.
            self._off_since = None if off <= self.s.relevel_deg else self._off_since or now
            if self._off_since is not None and now - self._off_since > self.s.relevel_after_s:
                self._start_over(now)
            return
        if self.state == "too_uneven":
            return
        if self.state != "leveling":
            self.state, self.reason = "hold_still", None
            if self._still_for(now) < self.s.still_s:
                return
            if not self.feet.known or self._leg:
                self.state = "hold_up"
                self._want = "up" if self._leg else "down"
                return
            self.state, self._tries, self._after_settling = "leveling", 0, now
        if self._after_settling is None:
            self._after_settling = now + self.s.settle_s
        if now < self._after_settling:
            return
        self._after_settling = None
        if off <= self.s.close_enough_deg:
            self.state, self.reason, self.not_level, self._off_since = "level", None, False, None
            return
        if self._tries >= self.s.tries:
            self._trouble("cant_level")
            return
        self._tries += 1
        by = self._correction(at)
        self._stuck_since = None
        self._watch = (now, at, _turned(by, self.s), max(map(abs, by)))
        if not self.feet.move(now, by):
            self.feet.stop()
            self.state, self.reason = "too_uneven", None

    def _correction(self, at: tuple[float, float]) -> tuple[float, float]:
        """How far each foot goes down. Right side low means the right foot goes down more."""
        roll, lean = math.radians(at[0]), math.radians(at[1] - self.s.lean_deg)
        both = -math.tan(lean) * self.s.feet_to_leg_mm
        apart = math.tan(roll) * self.s.feet_apart_mm / 2
        return both - apart, both + apart

    def _check_not_stuck(self, now: float, servos: tuple[int, int]) -> None:
        """Standing, a turning foot has to change the tilt. Held in the air it can't tell."""
        if self.state != "leveling" or self._watch is None or not self.feet.moving:
            return
        began, before, expected, longest = self._watch
        at = self._angles(50)
        # A smaller move is lost in the servos' shaking. Those end after a few tries instead.
        if at is None or now - began < self.s.stuck_s or expected < 1.0:
            return
        turned = math.hypot(at[0] - before[0], at[1] - before[1])
        # The average looks back half a second, and the second foot started a quarter second late.
        share = min(1.0, (now - began - 0.75) * self.s.fast_mm_s / longest)
        if turned >= 0.35 * expected * share:
            self._stuck_since = None
        elif self._stuck_since is None:
            self._stuck_since = now
        elif now - self._stuck_since > 0.5:
            self._trouble("foot_stuck")

    def _trouble(self, reason: str) -> None:
        self.feet.stop()
        self.feet.lose_count()  # a stuck foot turned less than was counted
        self.state, self.reason, self._want = "trouble", reason, None
        self._lifted_since_problem = False

    def _start_over(self, now: float) -> None:
        self.feet.stop()
        self.state, self.reason, self._tries, self._after_settling = "hold_still", None, 0, None
        self._still_since = None
        self._watch = None

    # Lights, battery, status

    def _lights(self, now: float) -> bool:
        """On only with a ball in place, and off after a few minutes without a shot."""
        if now - self._lights_asked > 2.0:
            self._lights_shot = -math.inf if self._lights_asked == -math.inf else self._lights_shot
            self._ball_since = None
            return False
        if getattr(self, "_ball_since", None) is None:
            self._ball_since = now
        return now - max(self._ball_since, self._lights_shot) < self.s.lights_off_after_s

    def _battery(self, now: float, seen: Seen) -> bool:
        if seen.volts is None or seen.volts > self.s.empty_v:
            self._low_since = None
            return False
        self._low_since = self._low_since if self._low_since is not None else now
        return now - self._low_since >= self.s.empty_for_s  # not on one dip

    def _status(self, now: float, seen: Seen, low: bool) -> dict:
        at = self._angles()
        state, reason = _SAID[self.state]
        left = None
        if self.state == "hold_still":
            left = max(0, math.ceil(self.s.still_s - self._still_for(now)))
        if low:
            state, reason = "not_ready", "battery_empty"
        return {
            "state": state, "reason": self.reason or reason,
            "tilt_deg": round(at[1], 2) if at else None, "roll_deg": round(at[0], 2) if at else None,
            "seconds_left": left, "feet_moving": self.feet.moving,
            "battery_pct": battery_pct(seen.volts) if seen.volts is not None else None,
            "shutting_down": self._shutting_down, "not_level": self.not_level or self.state != "level",
        }


_SAID = {
    "hold_still": ("hold_still", None),
    "leveling": ("leveling", None),
    "level": ("level", None),
    "feet_up": ("leveling", "feet_up"),
    "feet_down": ("leveling", "feet_down"),
    "hold_up": ("leveling", "hold_up"),
    "too_uneven": ("not_ready", "too_uneven"),
    "packed": ("not_ready", "packed"),
    "trouble": ("not_ready", "foot_stuck"),
}


def _turned(by: tuple[float, float], s: BodySettings) -> float:
    roll = math.degrees(math.atan((by[1] - by[0]) / s.feet_apart_mm))
    lean = math.degrees(math.atan(sum(by) / 2 / s.feet_to_leg_mm))
    return math.hypot(roll, lean)


def _with(s: BodySettings, **changes) -> BodySettings:
    from dataclasses import replace

    return replace(s, **changes)
