"""Runs the two feet. Decides only which way each servo turns right now, and when it has to stop."""

from __future__ import annotations

from dataclasses import dataclass, field

from .settings import BodySettings

UP, STOP, DOWN = -1, 0, 1


@dataclass
class Foot:
    travel: float | None = None
    """Millimeters down from the click of its top switch. None: the count is lost."""
    way: int = STOP
    left_mm: float = 0.0
    """Still to go. Folding up ignores it and stops by the switch."""
    to_switch: bool = False
    begin: float = 0.0
    began: float | None = None
    clicked: bool = False


@dataclass
class Feet:
    settings: BodySettings
    feet: tuple[Foot, Foot] = field(default_factory=lambda: (Foot(), Foot()))
    problem: str | None = None
    _last: float | None = None

    @property
    def moving(self) -> bool:
        return any(f.way != STOP for f in self.feet)

    @property
    def known(self) -> bool:
        return all(f.travel is not None for f in self.feet)

    def folded(self) -> bool:
        return all(f.clicked and f.way == STOP for f in self.feet)

    def fold(self, now: float) -> None:
        self._start(now, [None, None])

    def move(self, now: float, by: tuple[float, float]) -> bool:
        """Each foot by this many millimeters, down is plus. False if a foot would go past its end."""
        fits = True
        moves = []
        for i, (foot, mm) in enumerate(zip(self.feet, by, strict=True)):
            assert foot.travel is not None, "never moved down without a count"
            low, high = self.settings.lowest(i), 0.0
            to = min(max(foot.travel + mm, high), low)
            fits = fits and abs(to - (foot.travel + mm)) < 0.05
            moves.append(to - foot.travel)
        self._start(now, moves)
        return fits

    def move_to(self, now: float, below_case_mm: float) -> None:
        self.move(now, tuple(self.settings.travel_when(i, below_case_mm) - f.travel for i, f in enumerate(self.feet)))

    def stop(self) -> None:
        for f in self.feet:
            f.way, f.began = STOP, None

    def lose_count(self) -> None:
        for f in self.feet:
            if not f.clicked:
                f.travel = None

    def _start(self, now: float, moves: list[float | None]) -> None:
        self.problem = None
        begin = now
        for i, (f, mm) in enumerate(zip(self.feet, moves, strict=True)):
            f.to_switch, f.began = mm is None, None
            if mm is None:
                f.way, f.left_mm = (STOP if f.clicked else UP), 0.0
                longest = self.settings.fold_limit_s
            else:
                f.way = DOWN if mm > 0.02 else UP if mm < -0.02 else STOP
                f.left_mm = abs(mm)
                longest = f.left_mm / self.settings.speed(i)
            if f.way != STOP:
                f.begin = begin
                # The gap keeps both starting currents from hitting the supply together.
                begin += longest if self.settings.one_at_a_time else self.settings.start_gap_s

    def step(self, now: float, switches: tuple[bool, bool]) -> tuple[int, int]:
        """Which way each servo turns until the next step."""
        dt = 0.0 if self._last is None else min(now - self._last, 0.2)
        self._last = now
        s = self.settings
        for i, (f, pressed) in enumerate(zip(self.feet, switches, strict=True)):
            running = f.way != STOP and now >= f.begin
            if running and f.began is None:
                f.began = now
            elif running:
                went = s.speed(i) * dt
                if f.travel is not None:
                    f.travel += f.way * went
                f.left_mm -= went
            if pressed and not f.clicked and f.way != DOWN:
                f.travel = 0.0
                if f.way == UP:
                    # The switch clicks a little early, so the foot runs on by its own small distance.
                    f.to_switch, f.left_mm = False, s.run_on_mm[i]
            f.clicked = pressed
            if not running or f.began is None:
                continue
            if f.to_switch:
                if now - f.began > s.fold_limit_s:
                    self.problem = "foot_wont_fold"
            elif f.left_mm <= 0:
                f.way, f.began = STOP, None
                if f.travel is not None and f.travel < 0:
                    f.travel = -s.run_on_mm[i] if f.clicked else f.travel
            elif f.way == DOWN and now - f.began > s.longest_down_s * s.fast_mm_s / s.speed(i):
                self.problem = "foot_too_long"
        if self.problem:
            self.stop()
            self.lose_count()
        return tuple(f.way if f.way != STOP and now >= f.begin else STOP for f in self.feet)
