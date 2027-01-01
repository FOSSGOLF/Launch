"""Which numbers may be shown. A number that hasn't passed never leaves under its own name."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from ..clubs import PUTTER, club_type
from ..metrics import METRICS, PUTT, PUTT_ONLY, Metric, Value
from .passes import Passes


class State(StrEnum):
    OFF = "off"
    TRIAL = "trial"
    SHOWN = "shown"


@dataclass(frozen=True)
class Conditions:
    """What a pass is looked up by."""

    club: str | None
    ball_type: str = "normal"
    ball_dots: bool = False
    location: str = "indoor"


def state_of(metric: Metric, when: Conditions, passes: Passes) -> State:
    kind = club_type(when.club)
    putt = kind == PUTTER
    if passes.is_off(metric.name) or (metric.name not in PUTT if putt else metric.name in PUTT_ONLY):
        return State.OFF
    if metric.from_start and not putt:
        return State.SHOWN
    if kind is None:
        return State.TRIAL
    if metric.follows:
        parts = [state_of(METRICS[n], when, passes) for n in metric.follows]
        return State.SHOWN if all(p is State.SHOWN for p in parts) else State.TRIAL
    return State.SHOWN if passes.has(metric, kind, when) else State.TRIAL


def states(when: Conditions, passes: Passes) -> dict[str, State]:
    return {name: state_of(m, when, passes) for name, m in METRICS.items()}


def outgoing_numbers(
    values: Mapping[str, Value], when: Conditions, passes: Passes
) -> dict[str, object]:
    """The flat fields for a shot message.

    Shown: its own name, null when it was missed. On trial: `trial_` names only, and its own name is
    null, because today's Launch Test and OpenFlight both expect the name to be there. Off: null.
    """
    out: dict[str, object] = {}
    for name, metric in METRICS.items():
        state = state_of(metric, when, passes)
        got = values.get(name)
        shown = got if state is State.SHOWN else None
        out[name] = _round(metric, shown.value) if shown else None
        if state is State.OFF or got is None:
            continue
        at = name if state is State.SHOWN else f"trial_{name}"
        out[at] = _round(metric, got.value)
        out[f"{at}_kind"] = got.kind
        if got.moment:
            out[f"{at}_moment"] = got.moment
        if got.error is not None:
            out[f"{at}_error"] = round(got.error, metric.digits + 1)
        if got.source:
            out[f"{at}_source"] = got.source
    return out


def _round(metric: Metric, value: float) -> float | int:
    return round(value, metric.digits) if metric.digits else round(value)
