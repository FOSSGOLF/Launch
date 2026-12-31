"""The copy of OpenFlight is the pinned version, and takes our exact start options."""

import hashlib
import sys

import pytest

from foss_launch.server.run_openflight import options
from foss_launch.server.settings import DISTANCES

from .conftest import OPENFLIGHT, SOFTWARE


def test_the_copy_is_the_pinned_version_plus_our_patches():
    listed = {}
    for line in (SOFTWARE / "patches/openflight.manifest").read_text().splitlines():
        _, blob, path = line.split(maxsplit=2)
        listed[path] = blob
    found = {}
    for p in OPENFLIGHT.rglob("*"):
        if p.is_file() and "__pycache__" not in p.parts:
            data = p.read_bytes()
            found[str(p.relative_to(OPENFLIGHT))] = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    changed = {p for p in listed.keys() | found.keys() if listed.get(p) != found.get(p)}
    patched = {
        line.split(" b/", 1)[1].strip()
        for patch in (SOFTWARE / "patches").glob("*.patch")
        for line in patch.read_text().splitlines() if line.startswith("diff --git ")
    }
    assert changed == patched


def run_option_check(monkeypatch, argv):
    """Runs OpenFlight's own option checks and stops right after them, before any radar is opened."""
    from openflight import server

    class Passed(Exception):
        pass

    def stop(*_, **__):
        raise Passed

    aim = []
    real = server._self_trigger_config
    monkeypatch.setattr(server, "_self_trigger_config", lambda *a, **k: aim.append(real(*a, **k)) or aim[-1])
    monkeypatch.setattr(server, "ProfileStore", stop)
    monkeypatch.setattr(sys, "argv", ["openflight-server", *argv])
    monkeypatch.chdir(OPENFLIGHT)
    try:
        server.main()
    except Passed:
        return aim[-1]
    raise AssertionError("OpenFlight started without the check")


def test_openflight_takes_our_start_options(monkeypatch, tmp_path):
    trigger = run_option_check(monkeypatch, options(DISTANCES, tmp_path))
    assert trigger.tee_bin == 42  # 6 ft. OpenFlight's own default is 36, about 11 in short


@pytest.mark.parametrize("left_out", ["--iwr6843"])
def test_openflight_refuses_without(monkeypatch, tmp_path, left_out):
    argv = [o for o in options(DISTANCES, tmp_path) if o != left_out]
    with pytest.raises(SystemExit):
        run_option_check(monkeypatch, argv)


def test_distances_reach_openflight(tmp_path):
    o = options(DISTANCES | {"ball_m": 2.0, "net_m": 4.9}, tmp_path)
    assert o[o.index("--iwr6843-tee-m") + 1] == "2"
    assert o[o.index("--iwr6843-net-m") + 1] == "4.9"
    assert float(o[o.index("--kld7-ball-distance") + 1]) == pytest.approx(6.562, abs=0.001)


def test_every_name_launch_test_reads_is_still_in_openflight():
    from datetime import datetime

    from openflight.launch_monitor import Shot
    from openflight.server import shot_to_dict

    assert shot_to_dict(Shot(ball_speed_mph=100, timestamp=datetime.now())).keys() >= {
        "timestamp", "club", "practice_swing", "ball_speed_mph", "club_speed_mph", "smash_factor",
        "launch_angle_vertical", "launch_angle_vertical_source", "launch_angle_horizontal",
        "launch_angle_horizontal_source", "angle_source", "spin_rpm", "spin_source", "spin_rpm_measured",
        "spin_quality", "spin_axis_deg", "club_path_deg", "club_angle_deg", "carry_spin_adjusted",
        "estimated_carry_yards", "descent_angle_deg", "landing_angle_deg", "landing_angle_source",
        "impact_timestamp", "shot_number", "ball_speed_raw_mph",
    }
