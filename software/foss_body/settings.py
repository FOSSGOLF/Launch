"""Every number the feet and leveling go by. "To tune" and "to measure" are the December 29 plan's words."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BodySettings:
    # What level means
    lean_deg: float = 10.0
    close_enough_deg: float = 0.15
    relevel_deg: float = 0.5  # to tune
    relevel_after_s: float = 3.0  # to tune

    # Movement
    still_s: float = 5.0  # 5 to 10, set on the screen
    moved_deg: float = 0.4  # to tune, with the feet still
    bumped_deg: float = 1.0  # to tune, once level, so small wobbles are left alone
    moved_g: float = 0.05  # to tune
    lifted_deg: float = 4.0  # to tune, while the feet run and shake the case
    lifted_g: float = 0.25  # to tune
    standing_within_deg: float = 5.0  # to tune
    steady_s: float = 1.0
    lifted_s: float = 1.5
    """Off its feet this long before a folded leg counts, so one knock with a finger on the button
    doesn't fold the feet under a standing unit."""

    # Feet. Travel is counted down from the click of each foot's top switch.
    fast_mm_s: float = 115 / 60 * 1.25
    """The servo is listed at 83 and 115 turns a minute. The faster one is counted with until each
    foot is measured, so a slower foot stops short instead of going too far."""
    measured_mm_s: tuple[float, float] | None = None  # to measure, for each foot
    run_on_mm: tuple[float, float] = (1.0, 1.0)  # to measure, for each foot
    standing_mm: float = 29.3  # below level with the case
    below_standing_mm: float = 17.0
    longest_down_s: float = 20.0
    fold_limit_s: float = 45.0
    start_gap_s: float = 0.25
    one_at_a_time: bool = False
    stuck_s: float = 2.0
    settle_s: float = 0.6
    tries: int = 8

    # The unit's shape, from the drawing. To measure
    feet_apart_mm: float = 230.0
    feet_to_leg_mm: float = 200.0

    # Leg switch
    leg_wait_s: float = 1.0  # to tune

    # Shots
    lock_s: float = 3.0
    """How long the feet stay locked after the last "a shot may come"."""

    # Battery, lights
    empty_v: float = 10.0
    empty_for_s: float = 5.0
    lights_off_after_s: float = 180.0

    def speed(self, foot: int) -> float:
        return self.measured_mm_s[foot] if self.measured_mm_s else self.fast_mm_s

    def travel_when(self, foot: int, below_case_mm: float) -> float:
        return below_case_mm - self.run_on_mm[foot]

    def lowest(self, foot: int) -> float:
        return self.travel_when(foot, self.standing_mm + self.below_standing_mm)


# Three lithium cells at rest, from full to where the unit shuts down. Least exact in the middle.
_CHARGE = ((12.6, 100), (12.2, 85), (11.9, 70), (11.6, 50), (11.3, 30), (11.0, 15), (10.6, 5), (10.0, 0))


def battery_pct(volts: float) -> int:
    if volts >= _CHARGE[0][0]:
        return 100
    for (hi, a), (lo, b) in zip(_CHARGE, _CHARGE[1:], strict=False):
        if volts >= lo:
            return round(b + (a - b) * (volts - lo) / (hi - lo))
    return 0
