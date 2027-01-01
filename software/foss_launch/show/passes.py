"""The record of which numbers have passed, and the check that decides it.

`passes.toml` holds one entry for each number and club type. An entry counts only for the version
of the math it was scored with, so changing the math puts the number back on trial by itself.
"""

from __future__ import annotations

import math
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from .. import MATH_VERSION
from ..metrics import METRICS, Metric

if TYPE_CHECKING:
    from .rules import Conditions

DEFAULT_FILE = Path(__file__).with_name("passes.toml")

CHECK_SHOTS = 15
MIN_READS = 12
MAX_BAD = 1
"""Shots allowed to be off by more than twice the mark."""


@dataclass(frozen=True)
class Passes:
    entries: tuple[dict, ...] = ()
    off: frozenset[str] = frozenset()
    math_version: str = MATH_VERSION
    everything: bool = False
    """Pretend shots only, so every page can be looked at. Never set for a real radar."""

    @classmethod
    def load(cls, path: Path = DEFAULT_FILE) -> Passes:
        data = tomllib.loads(path.read_text())
        entries = tuple(data.get("pass", ()))
        for e in entries:
            if e.get("number") not in METRICS:
                raise ValueError(f"{path.name}: unknown number {e.get('number')!r}")
            missing = {"club_type", "math_version", "date", "check_shots"} - e.keys()
            if missing:
                raise ValueError(f"{path.name}: {e['number']} is missing {sorted(missing)}")
            if METRICS[e["number"]].by_ball and {"ball_type", "ball_dots", "location"} - e.keys():
                raise ValueError(f"{path.name}: {e['number']} needs its ball, dots and location")
        off = frozenset(data.get("off", ()))
        if off - METRICS.keys():
            raise ValueError(f"{path.name}: unknown numbers {sorted(off - METRICS.keys())}")
        return cls(entries, off)

    @classmethod
    def for_pretend_shots(cls) -> Passes:
        return cls(everything=True)

    def is_off(self, name: str) -> bool:
        return name in self.off

    def has(self, metric: Metric, kind: str, when: Conditions) -> bool:
        if self.everything:
            return True
        return any(
            e["number"] == metric.name
            and e["club_type"] == kind
            and e["math_version"] == self.math_version
            and (
                not metric.by_ball
                or (e["ball_type"], e["ball_dots"], e["location"])
                == (when.ball_type, when.ball_dots, when.location)
            )
            for e in self.entries
        )


@dataclass(frozen=True)
class Score:
    """How one number did on the check shots."""

    number: str
    shots: int
    reads: int
    average_error: float | None = None
    bias: float | None = None
    spread: float | None = None
    bias_range: tuple[float, float] | None = None
    worst: tuple[float, ...] = ()
    bad: int = 0
    passed: bool = False
    why_not: tuple[str, ...] = field(default=())
    mark: float = math.inf


# Student's t for a two-sided 95% range, by degrees of freedom.
_T95 = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26, 10: 2.23, 11: 2.20, 12: 2.18, 13: 2.16, 14: 2.14, 19: 2.09, 29: 2.05}


def score(number: str, pairs: Iterable[tuple[float | None, float]], *, putts: bool = False) -> Score:
    """Score (ours, theirs) for the check shots only. Ours is None where it showed a dash.

    A reading that isn't a real number, on either side, can't be scored, and the set can't pass with
    it in. It's a mistake to look into and not a dash.
    """
    metric = METRICS[number]
    mark = metric.putt_mark if putts else metric.pass_mark
    if mark is None:
        raise ValueError(f"{number} has no pass mark of its own")
    pairs = list(pairs)
    broken = [(a, b) for a, b in pairs if not _usable(a, b, metric.relative)]
    read = [(a, b) for a, b in pairs if a is not None and _usable(a, b, metric.relative)]
    errors = [(a - b) / b if metric.relative else a - b for a, b in read]
    why = [f"{len(broken)} of {len(pairs)} pairs can't be compared, like {broken[0]}"] if broken else []
    if not errors:
        return Score(number, len(pairs), 0, why_not=(*why, "nothing was read"))
    n = len(errors)
    average = sum(map(abs, errors)) / n
    bias = sum(errors) / n
    spread = math.sqrt(sum((e - bias) ** 2 for e in errors) / (n - 1)) if n > 1 else 0.0
    t = _T95.get(n - 1) or next((_T95[k] for k in sorted(_T95) if k >= n - 1), 1.96)
    half = t * spread / math.sqrt(n)
    bad = sum(abs(e) > 2 * mark for e in errors)

    if len(pairs) < CHECK_SHOTS:
        why.append(f"only {len(pairs)} of {CHECK_SHOTS} check shots")
    if metric.needs_reads and n < MIN_READS * len(pairs) / CHECK_SHOTS:
        why.append(f"read {n} of {len(pairs)}")
    if not metric.needs_reads and n < CHECK_SHOTS:
        why.append(f"only {n} of {CHECK_SHOTS} readings")
    if average > mark:
        why.append(f"average error {average:.3g} is over {mark:g}")
    if bad > MAX_BAD * max(1, len(pairs) // CHECK_SHOTS):
        why.append(f"{bad} shots off by more than twice the mark")
    if number == "spin_rpm" and any(_double_or_half(a, b) for a, b in read):
        why.append("a reading was double or half the real spin")
    return Score(
        number, len(pairs), n, average, bias, spread, (bias - half, bias + half),
        tuple(sorted(errors, key=abs, reverse=True)[:3]), bad, not why, tuple(why), mark,
    )


def is_close_call(result: Score) -> bool:
    """Passed, but near enough to its mark that about 10 more shots come first."""
    return result.passed and result.average_error is not None and result.average_error > 0.8 * result.mark


def _usable(ours: float | None, theirs: float | None, relative: bool) -> bool:
    if theirs is None or not math.isfinite(theirs) or (relative and theirs <= 0):
        return False
    return ours is None or math.isfinite(ours)


def _double_or_half(ours: float, theirs: float) -> bool:
    return any(abs(ours / theirs - r) < 0.1 * r for r in (0.5, 2.0))
