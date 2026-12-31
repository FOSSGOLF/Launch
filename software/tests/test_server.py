"""The real OpenFlight with its pretend radar, our real server, and Launch Test's kind of link."""

import asyncio
import json
import time

import pytest
import socketio
from aiohttp import web

from foss_launch.messages import FROM_UNIT
from foss_launch.server import app as app_module
from foss_launch.server.app import Server, is_local_network, is_this_unit

from .conftest import LaunchTestLink, free_port, of_shot, start_openflight


class Running:
    def __init__(self, tmp_path, openflight_port):
        self.data, self.of_port, self.port = tmp_path, openflight_port, free_port()

    async def start(self):
        self.server = Server(self.data, f"http://127.0.0.1:{self.of_port}", self.data / "body.sock")
        self.runner = web.AppRunner(self.server.web)
        await self.runner.setup()
        await web.TCPSite(self.runner, "127.0.0.1", self.port).start()
        return self

    async def stop(self):
        await self.runner.cleanup()

    async def screen(self):
        io = socketio.AsyncClient()
        await io.connect(f"http://127.0.0.1:{self.port}", transports=["websocket"])
        return io


@pytest.fixture
async def unit(tmp_path, pretend_openflight):
    r = await Running(tmp_path, pretend_openflight).start()
    yield r
    await r.stop()


async def ready(link):
    await link.wait("unit_status", lambda d: d["state"] not in ("starting", "not_ready"), timeout=20)


async def test_pretend_shots_reach_launch_test(unit, http):
    async with LaunchTestLink(http, unit.port) as mac:
        await ready(mac)
        screen = await unit.screen()
        await screen.call("simulate_shot", {})
        first = await mac.wait("shot")
        last = await mac.wait("shot_update", lambda d: d["final"])
        await screen.disconnect()
    states = [d["state"] for d in mac.all("shot_processing")]
    assert states[:2] == ["capturing", "calculating"]
    assert len(mac.all("shot")) == 1
    assert first["shot"]["timestamp"] == last["shot"]["timestamp"]
    assert first["shot"]["club_path_deg"] is None  # arrives late, as from real parts
    assert last["shot"]["club_path_deg"] is not None
    for name, data in mac.events:
        if name in FROM_UNIT:
            FROM_UNIT[name].model_validate(data)


async def test_shots_and_settings_survive_our_server_restarting(unit, http):
    async with LaunchTestLink(http, unit.port) as mac:
        await ready(mac)
        await mac.send("set_club", {"club": "7-iron"})
        await mac.send("set_tags", {"ball_type": "rct", "ball_dots": True})
        await mac.wait("tags_changed", lambda d: d["ball_dots"])
        screen = await unit.screen()
        await screen.call("simulate_shot", {})
        shot = (await mac.wait("shot_update", lambda d: d["final"]))["shot"]
    await screen.disconnect()
    await unit.stop()

    # One more is hit while our server is down. OpenFlight carries on by itself.
    direct = socketio.AsyncClient()
    await direct.connect(f"http://127.0.0.1:{unit.of_port}", transports=["websocket"])
    await direct.emit("simulate_shot")
    await asyncio.sleep(1.5)
    await direct.disconnect()

    await unit.start()
    async with LaunchTestLink(http, unit.port) as mac:
        await mac.wait("session_state")
        # The one it missed comes in once OpenFlight is back in touch.
        async with asyncio.timeout(10):
            while len(mac.all("session_state")[-1]["shots"]) < 2:
                await mac.send("get_session", {})
                await asyncio.sleep(0.1)
        state = mac.all("session_state")[-1]
        assert state["shots"][0] == shot
        assert state["club"] == "7-iron"
        assert (shot["club"], shot["ball_type"], shot["ball_dots"]) == ("7-iron", "rct", True)
        assert state["shots"][1]["ball_speed_mph"]


async def test_openflight_is_told_the_club_and_asked_about_the_ball(unit, http):
    async with LaunchTestLink(http, unit.port) as mac:
        await ready(mac)
        await mac.send("set_club", {"club": "pw"})
        await mac.wait("club_changed", lambda d: d["club"] == "pw")
    await unit.stop()
    async with LaunchTestLink(http, unit.of_port) as openflight:  # hears what it tells everyone
        openflight.events.clear()
        await unit.start()
        await openflight.wait("club_changed", lambda d: d["club"] == "pw")
        await openflight.wait("iwr_setup")


async def test_openflight_restarting(tmp_path, http):
    port = free_port()
    logs = tmp_path / "openflight"
    logs.mkdir()
    first = start_openflight(port, logs)
    unit = await Running(tmp_path, port).start()
    try:
        async with LaunchTestLink(http, unit.port) as mac:
            await ready(mac)
            screen = await unit.screen()
            await screen.call("simulate_shot", {})
            one = (await mac.wait("shot"))["shot"]["timestamp"]
            first.kill()
            first.wait()
            await mac.wait("unit_status", lambda d: d["state"] in ("starting", "not_ready") and d["reason"])
            mac.events.clear()
            await asyncio.sleep(1)  # its log is named by the second
            second = start_openflight(port, logs)
            try:
                await ready(mac)
                await screen.call("simulate_shot", {})
                await mac.wait("shot_update", lambda d: d["final"] and d["shot"]["timestamp"] != one)
            finally:
                second.kill()
                second.wait()
            await mac.send("get_session", {})
            state = await mac.wait("session_state")
            assert len({s["timestamp"] for s in state["shots"]}) == 2
            await screen.disconnect()
    finally:
        await unit.stop()


async def test_delete_and_restore(unit, http):
    async with LaunchTestLink(http, unit.port) as mac:
        await ready(mac)
        screen = await unit.screen()
        await screen.call("simulate_shot", {})
        at = (await mac.wait("shot_update", lambda d: d["final"]))["shot"]["timestamp"]
        await mac.send("delete_shot", {"timestamp": at})
        assert await mac.wait("shot_deleted") == {"timestamp": at}
        history = await screen.call("get_history", {})
        assert (history["shots"], len(history["deleted"])) == ([], 1)
        await mac.send("restore_shot", {"timestamp": at})
        assert await mac.wait("shot_restored") == {"timestamp": at}
        assert not (await screen.call("delete_shot", {"timestamp": "nope"}))["ok"]
        await screen.disconnect()


async def test_wrong_values_are_refused(unit):
    screen = await unit.screen()
    for event, data in [
        ("set_club", {"club": "rm -rf"}), ("set_club", None), ("set_tags", {"location": "moon"}),
        ("set_tags", {"ball_dots": "yes"}), ("set_shot_tags", {"location": "indoor"}),
        ("change_settings", {"target_line_deg": 90}), ("change_settings", {"club": "driver"}),
        ("change_distances", {"ball_m": -1}), ("body", {"do": "dance"}), ("no_such_thing", {}),
    ]:
        answer = await screen.call(event, data)
        assert answer["ok"] is False, event
    await screen.disconnect()


async def test_only_the_units_own_screen_can_change_the_unit(unit, monkeypatch):
    monkeypatch.setattr(app_module, "is_this_unit", lambda _: False)
    mac = await unit.screen()
    for event in app_module.SCREEN_ONLY:
        assert "own screen" in (await mac.call(event, {}))["error"]
    assert (await mac.call("set_club", {"club": "sw"}))["ok"]
    await mac.disconnect()


def test_addresses():
    assert is_local_network("192.168.1.20") and is_local_network("fe80::1%eth0") and is_local_network("::ffff:10.0.0.2")
    assert not is_local_network("8.8.8.8") and not is_local_network(None)
    assert is_this_unit("127.0.0.1") and is_this_unit("::1") and not is_this_unit("192.168.1.20")


async def test_pages_from_elsewhere_cant_connect(unit, http):
    async with http.get(
        f"http://127.0.0.1:{unit.port}/socket.io/?EIO=4&transport=polling", headers={"Origin": "http://evil.example"}
    ) as r:
        assert r.status == 400


async def test_passing_a_shot_on_takes_under_50_ms(tmp_path, http):
    """A stand-in for OpenFlight that notes when it sends, so only our own delay is measured."""
    of = socketio.AsyncServer(async_mode="aiohttp")
    of_app = web.Application()
    of.attach(of_app)
    runner, port = web.AppRunner(of_app), free_port()
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", port).start()
    unit = await Running(tmp_path, port).start()
    delays = []
    async with LaunchTestLink(http, unit.port) as mac:
        await mac.wait("unit_status", lambda d: d["state"] != "starting" or d["reason"] != "radar")
        for n in range(1, 21):
            shot = of_shot(n, time.time())
            t = time.perf_counter()
            await of.emit("shot", {"shot": shot, "stats": {}})
            await mac.wait("shot", lambda d, s=shot: d["shot"]["timestamp"] == s["timestamp"])
            delays.append((time.perf_counter() - t) * 1000)
    await unit.stop()
    await runner.cleanup()
    print("ms:", [round(d) for d in delays])
    assert sorted(delays[1:])[len(delays) * 9 // 10] < 50
    assert json.dumps(mac.all("shot"))  # nothing in it that JSON can't hold
