"""Pictures are kept whole or not at all, and joined to the right shot. The same recording gives the
same answer, and nothing that was finished is lost when a program is killed."""

import asyncio
import json
import signal
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

from foss_launch.calibration.camera import drawing
from foss_launch.cameras.clip import Clip
from foss_launch.cameras.link import Cameras
from foss_launch.cameras.pictures import Look, clip
from foss_launch.metrics import Value
from foss_launch.server.unit import Unit
from foss_launch.show.passes import Passes
from foss_launch.solve.solver import Solved
from foss_launch.store.database import Store
from foss_launch.store.files import GB, ClipFolder
from tools.replay import again, changes, shots_in, ways
from tools.study import SWINGS

from .conftest import SOFTWARE, LaunchTestLink, free_port, of_shot, start_openflight

RECORDING = Path(__file__).with_name("recordings") / "openflight_2026-05-06_shots.jsonl"
HIT = 1000.0


def small() -> dict[int, Clip]:
    return {i: Clip(np.full((3, 4, 5), i, np.uint8), np.array([1.0, 1.1, 1.2])) for i in (0, 1)}


# Files


def test_pictures_come_back_as_they_were(tmp_path):
    f = ClipFolder(tmp_path)
    assert f.save("a", small(), {"hand": "left"})
    clips, about = f.load("a")
    assert about == {"hand": "left"}
    assert np.array_equal(clips[1].pictures, small()[1].pictures) and np.array_equal(clips[0].times, small()[0].times)
    assert f.load("b") is None


def test_half_written_pictures_never_look_whole(tmp_path):
    (tmp_path / "a.part").mkdir()
    (tmp_path / "a.part" / "camera0.npy").write_bytes(b"half")
    f = ClipFolder(tmp_path)
    assert f.load("a") is None
    f.clean()
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("free,room,kept", [(50, "fine", True), (9, "low", True), (4, "full", False)])
def test_warns_and_then_stops_keeping_pictures(tmp_path, free, room, kept):
    f = ClipFolder(tmp_path, free=lambda _: free * GB)
    assert f.room() == room and f.save("a", small(), {}) is kept


# From pictures to a shot


class TwoCameras(Cameras):
    count = wanted = recording = 2
    rig = drawing()


class Bench:
    def __init__(self, folder: Path, cameras=None, solver=None, store=None):
        self.sent, self.now = [], HIT + 0.1
        self.store = store or Store(folder / "shots.db", clock=lambda: self.now)
        self.unit = Unit(
            self.store, self.send, log_folder=folder / "openflight", cameras=cameras or TwoCameras(),
            clock=lambda: self.now, clips=ClipFolder(folder / "clips"), solver=solver, passes=Passes.for_pretend_shots(),
        )

    async def send(self, event, data):
        self.sent.append((event, data))

    def last(self):
        return [d["shot"] for e, d in self.sent if e in ("shot", "shot_update")][-1]


@pytest.fixture(scope="module")
def hit():
    """An iron shot as both cameras saw it, with the hit at 1000 s."""
    rng = np.random.default_rng(1)
    return {i: clip(drawing().cameras[i], SWINGS["irons"], Look(), rng, offset_s=0.001 + 0.0004 * i, hit=HIT) for i in (0, 1)}


async def swing(b, clips, shot=True):
    await b.unit.from_openflight("shot_processing", {"state": "capturing"})
    uid = b.unit.joiner.attempts[-1].uid
    if shot:
        b.now += 0.5
        await b.unit.from_openflight("shot", {"shot": of_shot(1, HIT, launch_angle_vertical=9.0, launch_angle_vertical_source="radar")})
    if clips:
        await b.unit.pictures(uid, clips)
    return uid


async def test_pictures_become_numbers_on_the_right_shot(tmp_path, hit):
    b = Bench(tmp_path)
    uid = await swing(b, hit)
    truth, got = SWINGS["irons"].truth(), b.last()
    for n in ("club_path_deg", "club_angle_deg", "launch_angle_vertical"):
        assert got[n] == pytest.approx(truth[n], abs=1.0) and got[f"{n}_source"] == "two cameras"
        assert got[f"{n}_error"] > 0
    assert got["shot_uid"] == uid and b.unit.clips.load(uid)
    assert b.store.shot(uid=uid)["calibration_version"] == "drawing"
    # The radar said 9.0. It isn't mixed in, and the gap is written down.
    assert any("apart on launch_angle_vertical" in n for n in b.store.attempt(uid).notes)

    # Worked out again from what was stored, it's the same shot.
    (before, after, a), = again(tmp_path, drawing(), Passes.for_pretend_shots())
    assert not changes(before, after)
    settings = {k: before[k] for k in ("club", "ball_type", "ball_dots", "location", "hand")}
    three = ways(a, b.unit.clips.load(uid), drawing(), settings, Passes.for_pretend_shots())
    assert three["radar alone"]["club_path_deg"] is None and three["radar alone"]["launch_angle_vertical"] == 9.0
    assert three["left camera"]["club_path_deg_source"].startswith("one camera")
    assert three["both cameras"]["club_path_deg"] == got["club_path_deg"]


async def test_pictures_that_were_kept_are_worked_out_after_a_restart(tmp_path, hit):
    async def dies(*_, **__):
        raise RuntimeError("killed")

    b = Bench(tmp_path, solver=dies)
    with pytest.raises(RuntimeError):
        await swing(b, hit)
    assert b.last()["club_path_deg"] is None
    b.store.close()
    c = Bench(tmp_path)
    await c.unit.resume()
    assert c.last()["club_path_deg"] == pytest.approx(SWINGS["irons"].truth()["club_path_deg"], abs=1.0)


async def test_a_ball_that_stayed_makes_it_a_practice_swing(tmp_path):
    async def stayed(*_, **__):
        return Solved(ball_stayed=True)

    b = Bench(tmp_path, solver=stayed)
    await swing(b, small())
    assert b.last()["practice_swing"] is True


async def test_no_calibration_no_camera_numbers(tmp_path):
    class Uncalibrated(TwoCameras):
        rig = None

    b = Bench(tmp_path, cameras=Uncalibrated())
    uid = await swing(b, small())
    assert b.last()["club_path_deg"] is None
    assert "the cameras aren't calibrated" in b.store.attempt(uid).notes


# Replaying


def test_the_same_recording_gives_the_same_answer():
    one, two = shots_in(RECORDING), shots_in(RECORDING)
    assert len(one) == 24 and one == two
    assert all(s["ball_speed_mph"] and s["carry_spin_adjusted"] for s in one)
    # This old recording doesn't say whether a sensor read its launch angles, so none is used.
    assert all(s["launch_angle_vertical"] is None and "trial_launch_angle_vertical" not in s for s in one)


def test_replaying_changes_nothing_stored(tmp_path):
    lines = [json.loads(x) for x in RECORDING.read_text().splitlines()[:2]]
    store = Store(tmp_path / "shots.db")
    from foss_launch.server.join import Joiner

    j = Joiner()
    from .test_values import NOW, sent

    for line in lines:
        (_, a), = j.shot(line | {"timestamp": line["ts"]}, 1.0)
        store.save(a, sent(Passes()) | {"timestamp": line["ts"]}, NOW, "old")
        store.save_attempt(a)
    store.close()
    before = (tmp_path / "shots.db").read_bytes()
    assert len(list(again(tmp_path))) == 2
    assert (tmp_path / "shots.db").read_bytes() == before


# Killed at any moment


async def test_killed_while_saving_a_shot_it_and_the_next_one_both_come_back(tmp_path):
    """The shot and its swing are two writes. Dying between them once left the swing open for the next shot."""

    class Dies(Store):
        def save_attempt(self, a):
            if a.state == "shot":
                raise RuntimeError("killed")
            super().save_attempt(a)

    first, second = of_shot(1, None), of_shot(2, None)  # with no hit time, as pretend shots come
    b = Bench(tmp_path, store=Dies(tmp_path / "shots.db", clock=lambda: HIT))
    await b.unit.from_openflight("shot_processing", {"state": "capturing"})
    with pytest.raises(RuntimeError):
        await b.unit.from_openflight("shot", {"shot": first})
    uid = b.unit.joiner.attempts[-1].uid
    assert b.store.shot(uid=uid) is None and b.store.attempt(uid).state == "open"  # neither, not half
    b.store.close()

    c = Bench(tmp_path)
    for shot in (first, second):
        await c.unit.from_openflight("shot", {"shot": shot})
    shots = c.store.session_shots()
    assert [s["timestamp"] for s in shots] == [first["timestamp"], second["timestamp"]]
    assert shots[0]["shot_uid"] == uid != shots[1]["shot_uid"]


async def test_a_tag_corrected_while_an_update_goes_out_stays_corrected(tmp_path):
    b = Bench(tmp_path)
    await swing(b, None)
    shot, plain = b.last(), b.unit.send

    async def send(event, data):
        b.unit.send = plain
        await plain(event, data)
        assert await b.unit.set_shot_tags(shot["timestamp"], ball_type="rct")

    assert shot["ball_type"] != "rct"
    b.unit.send = send
    await b.unit.from_openflight("shot_update", {"shot": of_shot(1, HIT, club_speed_mph=88.0)})
    (kept,) = b.store.session_shots()
    assert kept["ball_type"] == "rct" and kept["club_speed_mph"] == 88.0


async def test_a_mistimed_camera_result_is_kept_but_not_shown(tmp_path):
    camera = {"launch_angle_vertical": Value(30.0, "measured", source="two cameras")}

    async def late(*_, **__):
        return Solved(camera, hit=HIT + 0.012)

    b = Bench(tmp_path, solver=late)
    uid = await swing(b, None)
    before = b.last()
    await b.unit.pictures(uid, small())
    assert b.last() == before and before["launch_angle_vertical"] == 9.0
    kept = b.store.attempt(uid)
    assert kept.camera_values == camera and not kept.cameras_on_time
    assert "the cameras saw the hit +12.0 ms from the radar's time" in kept.notes


def start_server(port: int, data: Path, openflight: int) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "-m", "foss_launch.server.app", "--host", "127.0.0.1", "--port", str(port), "--data", str(data),
         "--openflight", f"http://127.0.0.1:{openflight}", "--body", str(data / "body.sock")],
        cwd=SOFTWARE, stderr=subprocess.DEVNULL,
    )


async def link(http, port):
    for _ in range(100):
        try:
            return await LaunchTestLink(http, port).__aenter__()
        except OSError:
            await asyncio.sleep(0.1)
    raise AssertionError("it didn't start")


async def hit_one(http, of_port):
    async with LaunchTestLink(http, of_port) as of:
        await of.send("simulate_shot", {})
        await of.wait("shot")


async def test_killing_our_server_or_openflight_loses_no_shot(tmp_path, http):
    """`kill -9`, before, during and after a shot, and with shots hit while our server is down."""
    (tmp_path / "openflight").mkdir()
    of_port, port = free_port(), free_port()
    of = start_openflight(of_port, tmp_path / "openflight")
    ours = start_server(port, tmp_path, of_port)
    try:
        mac = await link(http, port)
        await mac.wait("unit_status", lambda d: d["state"] not in ("starting", "not_ready"), timeout=20)
        seen = set()
        for wait in (0.0, 0.02, 0.35):  # as the shot leaves, right after, and around its last update
            await hit_one(http, of_port)
            await mac.wait("shot", lambda d, old=seen: d["shot"]["timestamp"] not in old)
            seen = {d["shot"]["timestamp"] for d in mac.all("shot")} | seen
            await asyncio.sleep(wait)
            ours.send_signal(signal.SIGKILL)
            ours.wait()
            await mac.__aexit__()
            await hit_one(http, of_port)  # nobody of ours is listening
            ours = start_server(port, tmp_path, of_port)
            mac = await link(http, port)
            count = len(seen) + 1
            got = await _session(mac, count)
            assert seen <= {s["timestamp"] for s in got}
            seen = {s["timestamp"] for s in got}
        of.kill()
        of.wait()
        await asyncio.sleep(0.5)
        assert {s["timestamp"] for s in await _session(mac, len(seen))} == seen
        await mac.__aexit__()
    finally:
        for p in (of, ours):
            p.kill()
            p.wait()


async def _session(mac, count):
    until = time.monotonic() + 15
    while time.monotonic() < until:
        mac.events.clear()
        await mac.send("get_session", {})
        shots = (await mac.wait("session_state"))["shots"]
        if len(shots) >= count:
            assert len(shots) == count, "a shot is there twice"
            return shots
        await asyncio.sleep(0.2)
    raise AssertionError(f"{len(shots)} of {count} shots")


# Tags


@pytest.mark.parametrize("restart", [False, True])
async def test_a_shot_keeps_the_settings_of_its_first_trigger(tmp_path, restart):
    b = Bench(tmp_path, cameras=Cameras())
    await b.unit.set_club("7-iron")
    await b.unit.from_openflight("shot_processing", {"state": "capturing"})
    await b.unit.set_tags(ball_type="rct", ball_dots=True, location="outdoor")
    await b.unit.set_club("driver")
    await b.unit.change_settings(hand="left", target_line_deg=3.0)
    b.now += 0.2
    await b.unit.ball_left()  # a second trigger of the same swing
    if restart:
        sent, b = b.sent, Bench(tmp_path, cameras=Cameras())
        b.sent, b.now = sent, HIT + 0.5
    # OpenFlight names the club picked when it finished.
    await b.unit.from_openflight("shot", {"shot": of_shot(1, HIT, club="driver")})
    first = b.last()
    assert [first[k] for k in ("ball_type", "ball_dots", "location", "hand", "club")] == ["normal", False, "indoor", "right", "7-iron"]
    assert b.store.shot(uid=first["shot_uid"])["settings"]["target_line_deg"] == 0.0

    # Corrected by hand, and that holds when its late numbers come.
    await b.unit.set_shot_tags(first["timestamp"], ball_dots=True)
    await b.unit.from_openflight("shot_update", {"shot": of_shot(1, HIT, club="driver", launch_angle_vertical=15.0, launch_angle_vertical_source="radar")})
    late = b.last()
    assert late["launch_angle_vertical"] == 15.0 or late.get("trial_launch_angle_vertical") == 15.0
    assert (late["ball_type"], late["ball_dots"], late["club"]) == ("normal", True, "7-iron")

    b.now += 20
    await b.unit.from_openflight("shot_processing", {"state": "capturing"})
    await b.unit.from_openflight("shot", {"shot": of_shot(2, b.now - 0.1, club="driver")})
    nxt = b.last()
    assert [nxt[k] for k in ("ball_type", "ball_dots", "location", "hand", "club")] == ["rct", True, "outdoor", "left", "driver"]


async def test_new_tags_dont_send_a_deleted_shot(tmp_path):
    b = Bench(tmp_path, cameras=Cameras())
    await b.unit.from_openflight("shot_processing", {"state": "capturing"})
    await b.unit.from_openflight("shot", {"shot": of_shot(1, HIT)})
    at = b.last()["timestamp"]
    await b.unit.set_deleted(at, True)
    b.sent.clear()
    assert await b.unit.set_shot_tags(at, ball_type="rct")
    assert not b.sent and not b.unit.session_state()["shots"]
    await b.unit.set_deleted(at, False)
    assert b.last()["ball_type"] == "rct" and len(b.unit.session_state()["shots"]) == 1
