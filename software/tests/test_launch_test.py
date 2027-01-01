"""F.O.S.S. Launch Test's side of the messages: today's app and the coming one, with our unit and
with OpenFlight itself, over links that drop."""

import asyncio
import contextlib
import random

import pytest

from foss_launch.messages import FROM_UNIT, SCHEMA_FILE, schema_text
from foss_launch.metrics import METRICS
from foss_launch.server.app import Server
from tools.launch_test import FIELDS, AppSide, Kept, Link, read, read_0_1_0, read_trials
from tools.pretend_unit import PretendUnit

from .conftest import LaunchTestLink, free_port


async def until(what, timeout=10):
    async with asyncio.timeout(timeout):
        while not what():
            await asyncio.sleep(0.01)


@pytest.fixture
async def unit(tmp_path):
    u = await PretendUnit(tmp_path, free_port(), pace=0.05, seed=1).start()
    await until(lambda: u.unit.mode_known)
    yield u
    await u.stop()


@contextlib.asynccontextmanager
async def linked(app, port):
    heard = []
    link = Link(app, f"127.0.0.1:{port}", lambda *m: heard.append(m), retry_s=0.05)
    link.heard_all = heard
    task = asyncio.create_task(link.run())
    try:
        await until(lambda: app.in_step)
        yield link
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


def on_unit(u) -> tuple[dict, set]:
    store = u.server.store
    return {s["timestamp"]: s for s in store.session_shots()}, {s["timestamp"] for s in store.session_shots(deleted=True)}


def same(app, u) -> bool:
    live, deleted = on_unit(u)
    mine = {k.id: k for k in app.live}
    # A shot that was hit and deleted while the app was away never reaches it.
    return mine.keys() == live.keys() and {i for i, k in app.shots.items() if k.deleted} <= deleted and all(
        k.sent == live[i] and k.tags == {t: live[i][t] for t in k.tags} for i, k in mine.items()
    )


class App010:
    """What version 0.1.0 does with the messages: it adds shots by their id, and never takes one away."""

    def __init__(self):
        self.shots, self.late, self.known = {}, set(), None

    def got(self, name, data):
        if name in ("shot", "shot_update"):
            self.shots[data["shot"]["timestamp"]] = data["shot"]
        elif name == "session_state":
            ids = {s["timestamp"]: s for s in data["shots"]}
            if self.known is not None:
                for i in ids.keys() - self.known:
                    self.late |= {i} - self.shots.keys()
                    self.shots[i] = ids[i]
            self.known = (self.known or set()) | ids.keys()
        if self.known is not None:
            self.known |= self.shots.keys()

    def hear(self, link):
        for m in link.events:
            self.got(*m)
        link.events.clear()


# The contract


def test_the_schema_file_is_up_to_date():
    assert SCHEMA_FILE.read_text() == schema_text(), "run python -m foss_launch.messages"


def test_every_number_the_unit_can_send_has_a_place():
    assert {f for fields in FIELDS.values() for f, _ in fields} == METRICS.keys()


async def test_everything_sent_fits_the_contract(unit):
    app = AppSide(pretend=True)
    async with linked(app, unit.port) as link:
        for line in ("shot", "practice", "miss", "retag rct", "tags outdoor", "delete", "restore"):
            await unit.do(line)
        await until(lambda: [n for n, _ in link.heard_all].count("shot_restored") == 1)
        names = {n for n, _ in link.heard_all}
        assert FROM_UNIT.keys() <= names
        for name, data in link.heard_all:
            if name in FROM_UNIT:  # this computer also hears what's for the unit's own screen
                FROM_UNIT[name].model_validate(data)


# Today's app


async def test_todays_app_with_our_unit(unit, http):
    app = App010()
    async with LaunchTestLink(http, unit.port) as mac:
        await mac.wait("session_state")
        await unit.do("shot")
        last = await mac.wait("shot_update", lambda d: d["final"])
        first = (await mac.wait("shot"))["shot"]
        app.hear(mac)
    assert read_0_1_0(first).keys() == {"ball_speed", "club_speed", "smash_factor", "carry"}  # angles come later
    got = read_0_1_0(last["shot"])
    assert got.keys() >= {"launch_angle", "launch_direction", "club_path", "attack_angle", "spin_axis", "landing_angle"}
    assert got["club_path"][0].kind == "measured" and got["carry"][0].kind == "estimated"

    await unit.do("shot 2")  # while its link is down
    async with LaunchTestLink(http, unit.port) as mac:
        await mac.wait("session_state")
        app.hear(mac)
        assert (len(app.shots), len(app.late)) == (3, 2)
        gone = max(app.shots)
        await mac.send("delete_shot", {"timestamp": gone})
        # OpenFlight answers a delete with the whole list, so anything made for it hears of it too.
        state = await mac.wait("session_state")
        assert gone not in {s["timestamp"] for s in state["shots"]} and len(state["shots"]) == 2
        app.hear(mac)
        assert len(app.shots) == 3  # kept, with what was typed for it


async def test_numbers_on_trial_never_look_real_to_either_app(tmp_path):
    u = await PretendUnit(tmp_path, free_port(), today=True, pace=0.05, seed=1).start()
    app = AppSide(pretend=True)
    async with linked(app, u.port):
        await u.do("shot")
        await until(lambda: app.live and app.live[0].final)
    await u.stop()
    kept = app.live[0]
    assert kept.numbers.keys() == {"ball_speed", "club_speed", "smash_factor", "carry"}
    assert read_0_1_0(kept.sent).keys() == kept.numbers.keys()
    assert kept.trials.keys() >= {"launch_angle", "club_path", "face_angle", "dynamic_loft"}
    assert not kept.trials.keys() & {"ball_speed", "carry"}


# The coming app with OpenFlight itself


async def test_the_coming_app_with_openflight_itself(pretend_openflight, http):
    app = AppSide(pretend=True)
    async with linked(app, pretend_openflight) as link, LaunchTestLink(http, pretend_openflight) as other:
        assert not app.ours
        app.pick("pw")
        app.tag_next(ball_type="rct")
        await link.flush()
        await until(lambda: not app.waiting)
        await other.send("simulate_shot", {})
        await until(lambda: any("launch_angle" in s.numbers for s in app.live))
        shot = app.live[0]
        assert shot.sent["club"] == "pw" and shot.numbers == read_0_1_0(shot.sent) and not shot.trials
        app.delete(shot.id)
        await link.flush()
        assert not app.waiting  # it couldn't be undone there, so it's only deleted here
        await other.ws.send_str('42["get_session"]')  # it takes no data with this one
        await other.wait("session_state", lambda d: len(d["shots"]) == 1)
        assert not app.live


# The coming app with our unit


async def test_how_and_when_each_number_was_got(unit):
    app = AppSide(pretend=True)
    async with linked(app, unit.port):
        await unit.do("shot")
        await until(lambda: app.live and app.live[0].final)
    n = app.live[0].numbers
    assert [(f.moment, f.kind) for f in n["face_angle"]] == [("first_touch", "measured"), ("max_compression", "calculated")]
    assert n["club_path"][0].error == 0.5 and n["impact_side"][0].unit == "mm"
    assert n["total"][0].kind == "estimated" and n["ball_speed"][0].kind == "measured"
    assert {"low_point", "side", "peak_height", "dynamic_loft"} <= n.keys()


async def test_a_putt(unit):
    app = AppSide(pretend=True)
    async with linked(app, unit.port) as link:
        app.pick("putter")
        await link.flush()
        await until(lambda: not app.waiting)
        await unit.do("shot")
        await until(lambda: app.live and app.live[0].final)
    putt = app.live[0]
    assert app.club == putt.sent["club"] == "putter" and putt.numbers["ball_speed"][0].value < 20
    assert not putt.numbers.keys() & {"carry", "total", "side", "peak_height", "landing_angle"}


async def test_the_green_speed_belongs_to_putts(unit):
    app = AppSide(pretend=True)
    async with linked(app, unit.port) as link:
        await unit.do("shot")
        await asyncio.sleep(0.6)  # two triggers within half a second are the same swing
        app.pick("putter")
        app.tag_next(green_speed_ft=8.0)
        await link.flush()
        await until(lambda: not app.waiting)
        await unit.do("shot")
        await until(lambda: len(app.live) == 2 and all(s.final for s in app.live))
        swing, putt = app.live
        assert (swing.tags["green_speed_ft"], putt.tags["green_speed_ft"]) == (None, 8.0)
        assert putt.numbers["putt_distance"][0].kind == "estimated" and "putt_distance" not in swing.numbers
        slow = putt.numbers["putt_distance"][0].value
        app.tag_shot(putt.id, green_speed_ft=12.0)
        app.tag_shot(swing.id, green_speed_ft=12.0)  # the unit turns this down
        await link.flush()
        await until(lambda: not app.waiting and same(app, unit))
        assert putt.numbers["putt_distance"][0].value > slow
        assert swing.tags["green_speed_ft"] is None and [e for e, _ in app.refused] == ["set_shot_tags"]


async def test_where_a_putt_met_the_face(unit):
    """Heel to toe only. The cameras can't tell how high on the face."""
    app = AppSide(pretend=True)
    async with linked(app, unit.port) as link:
        app.pick("putter")
        await link.flush()
        await until(lambda: not app.waiting)
        await unit.do("shot")
        await until(lambda: len(app.live) == 1 and app.live[0].final)
        putt = app.live[0].numbers
        assert putt["impact_side"][0].unit == "mm" and "impact_height" not in putt


async def test_a_practice_stroke_doesnt_leave_the_app_reading(unit):
    app = AppSide(pretend=True)
    async with linked(app, unit.port) as link:
        app.pick("putter")
        await link.flush()
        await until(lambda: not app.waiting)
        seen, got = [], app.got

        def watch(event, data):
            got(event, data)
            seen.append((event, app.doing))

        app.got = watch
        await unit.do("practice")
        await until(lambda: any(e == "shot_processing" and doing for e, doing in seen))
        await until(lambda: app.doing is None)
        assert not app.live


def test_a_failed_shot_stays_said_when_the_unit_is_ready_again():
    app = AppSide(pretend=True)
    app.got("shot_processing", {"state": "failed"})
    app.got("unit_status", {"state": "ready"})
    assert app.doing == "failed"


async def test_delete_and_restore_from_both_ends(unit):
    app = AppSide(pretend=True)
    async with linked(app, unit.port) as link:
        await unit.do("shot 2")
        await until(lambda: len(app.live) == 2)
        one = app.live[0].id
        app.delete(one)
        await link.flush()
        await until(lambda: not app.waiting and same(app, unit))
        assert on_unit(unit)[1] == {one}
        await unit.do("restore")
        await until(lambda: len(app.live) == 2)
        await unit.do("delete")
        await until(lambda: len(app.live) == 1)
        assert not app.refused


async def test_what_changed_while_the_link_was_down(unit):
    app = AppSide(pretend=True)
    async with linked(app, unit.port) as link:
        await unit.do("shot 4")
        await until(lambda: len(app.live) == 4 and all(s.final for s in app.live))
        a, b, c, d = app.shots
        await unit.unit.set_deleted(d, True)
        await until(lambda: len(app.live) == 3)
        away = asyncio.create_task(unit.drop(0.6))
        await until(lambda: not app.in_step)
        # On the unit: one deleted, one brought back, one retagged and one hit.
        await unit.unit.set_deleted(a, True)
        await unit.unit.set_deleted(d, False)
        await unit.unit.set_shot_tags(b, ball_type="rct")
        await unit.do("shot")
        # In the app: one deleted, one retagged twice, and tags for the next.
        app.delete(c)
        app.tag_shot(b, location="outdoor")
        app.tag_shot(b, ball_dots=True)
        app.tag_next(location="outdoor")
        await link.flush()
        assert app.shots[c].deleted  # here at once
        await away
        await until(lambda: app.in_step and not app.waiting and same(app, unit))
        assert {i for i, s in app.shots.items() if s.deleted} == {a, c}
        assert app.shots[b].tags == {"location": "outdoor", "ball_type": "rct", "ball_dots": True, "green_speed_ft": None}
        assert [s.recovered for s in app.shots.values()] == [False] * 4 + [True]
        await until(lambda: unit.unit.settings.location == "outdoor" == app.tags["location"])


@pytest.mark.parametrize("who", ["app", "unit"])
async def test_new_tags_leave_a_deleted_shot_hidden(unit, who):
    app = AppSide(pretend=True)
    async with linked(app, unit.port) as link:
        await unit.do("shot 2")
        await until(lambda: len(app.live) == 2 and all(s.final for s in app.live))
        one = app.live[0].id
        away = asyncio.create_task(unit.drop(0.4))
        await until(lambda: not app.in_step)
        app.tag_shot(one, ball_type="rct", ball_dots=True)
        await unit.unit.set_deleted(one, True)
        await away
        await until(lambda: app.in_step and not app.waiting)
        assert [s.id for s in app.live] == list(on_unit(unit)[0]) != [one]
        assert not any(n == "shot_update" and d["shot"]["timestamp"] == one for n, d in link.heard_all[-8:])
        assert app.shots[one].tags["ball_type"] == "rct"
        if who == "app":
            app.restore(one)
            await link.flush()
        else:
            await unit.unit.set_deleted(one, False)
        await until(lambda: not app.waiting and len(app.live) == 2 and same(app, unit))
        back = on_unit(unit)[0][one]
        assert (back["ball_type"], back["ball_dots"], back["location"]) == ("rct", True, "indoor")


async def test_an_update_never_adds_a_shot_from_before_the_session(unit):
    await unit.do("shot")
    unit.server.store.new_session()  # as after four hours
    app = AppSide(pretend=True)
    async with linked(app, unit.port) as link:
        old = unit.server.store.recent()[0]["timestamp"]
        await unit.unit.set_shot_tags(old, ball_type="rct")
        await until(lambda: any(n == "shot_update" for n, _ in link.heard_all))
        assert not app.shots


async def test_a_session_opened_again(unit):
    app = AppSide(pretend=True)
    await unit.do("shot")  # before the session, so not part of it
    async with linked(app, unit.port):
        assert not app.shots
        await unit.do("shot 2")
        await until(lambda: len(app.live) == 2 and app.live[1].final)
    app.delete(app.live[0].id)  # with the link already gone, and then the app is closed
    await unit.do("shot 2")
    again = AppSide(pretend=True, shots=list(app.shots.values()), waiting=app.waiting)
    async with linked(again, unit.port):
        await until(lambda: not again.waiting)
        assert len(again.shots) == 4 and len(again.live) == 3
        assert [s.recovered for s in again.shots.values()] == [False, False, True, True]
        assert len(on_unit(unit)[1]) == 1


async def test_a_real_session_takes_no_pretend_shots(unit):
    app = AppSide(pretend=False)
    link = Link(app, f"127.0.0.1:{unit.port}", retry_s=0.05)
    task = asyncio.create_task(link.run())
    await until(lambda: app.wrong_kind)
    app.delete(app.shots.setdefault("x", Kept("x")).id)
    await unit.do("shot")
    await link.flush()
    assert set(app.shots) == {"x"} and not app.in_step and app.waiting  # and nothing is sent to it
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)


async def test_the_unit_doesnt_guess_before_openflight_answers(tmp_path, http):
    from aiohttp import web

    server, port = Server(tmp_path, f"http://127.0.0.1:{free_port()}", tmp_path / "body.sock"), free_port()
    runner = web.AppRunner(server.web)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", port).start()
    async with LaunchTestLink(http, port) as mac:
        assert (await mac.wait("session_state"))["mock_mode"] is None
        await server.unit.from_openflight("session_state", {"mock_mode": False, "shots": []})
        await mac.wait("session_state", lambda d: d["mock_mode"] is False)
    await runner.cleanup()


@pytest.mark.parametrize("seed", range(6))
async def test_any_order_of_changes_and_drops_ends_the_same_on_both(unit, seed):
    r, app = random.Random(seed), AppSide(pretend=True)
    async with linked(app, unit.port) as link:
        drops = []
        for _ in range(40):
            live, deleted = on_unit(unit)
            mine = list(app.shots)
            match r.choice(["shot", "shot", "unit delete", "unit restore", "unit tag", "delete", "restore", "tag", "drop", "wait"]):
                case "shot":
                    await unit.do("shot")
                case "unit delete" if live:
                    await unit.unit.set_deleted(r.choice(list(live)), True)
                case "unit restore" if deleted:
                    await unit.unit.set_deleted(r.choice(sorted(deleted)), False)
                case "unit tag" if live:
                    await unit.unit.set_shot_tags(r.choice(list(live)), ball_type=r.choice(["rct", "normal"]))
                case "delete" if mine:
                    app.delete(r.choice(mine))
                case "restore" if mine:
                    app.restore(r.choice(mine))
                case "tag" if mine:
                    app.tag_shot(r.choice(mine), location=r.choice(["indoor", "outdoor"]))
                case "drop" if not drops or drops[-1].done():
                    drops.append(asyncio.create_task(unit.drop(r.uniform(0, 0.2))))
                case "wait":
                    await asyncio.sleep(r.uniform(0, 0.1))
            await link.flush()
        await asyncio.gather(*drops)
        await until(lambda: app.in_step and not app.waiting and same(app, unit))


# Reading and answers, without a link


def test_old_and_new_shots_are_read_by_their_own_rules():
    old = {"timestamp": "a", "club_path_deg": None, "experimental_club_path_deg": 2.0, "launch_angle_vertical": 12, "angle_source": "estimated", "face_angle_deg": 1.0}
    assert read(old)["club_path"][0].kind == read(old)["launch_angle"][0].kind == "estimated"
    assert "face_angle" not in read(old)
    new = {"timestamp": "a", "message_version": 2, "club_path_deg": 0.0, "club_path_deg_kind": "measured", "face_angle_deg": 1.0, "ball_speed_mph": None, "trial_spin_rpm": 5000, "from_the_future": [1]}
    assert read(new)["club_path"][0].value == 0 and "ball_speed" not in read(new)
    assert read(new)["face_angle"][0].kind == "estimated"  # it didn't say
    assert read_trials(new).keys() == {"spin_rate"}
    assert not read({"message_version": 1, "ball_speed_mph": True, "club_speed_mph": float("nan"), "spin_rpm": "x"})


def test_an_answer_to_an_older_change_doesnt_count():
    app = AppSide(pretend=True)
    app.link_up()
    app.got("session_state", {"mock_mode": True, "message_version": 1, "shots": []})
    app.got("shot", {"shot": {"timestamp": "a", "message_version": 1}, "final": False})
    app.delete("a")
    (first,) = app.to_send()
    app.restore("a")
    app.answered(first.number, {"ok": True})
    app.got("shot_deleted", {"timestamp": "a"})
    (second,) = app.to_send()
    assert second.event == "restore_shot" and not app.shots["a"].deleted
    app.answered(second.number, {"ok": False, "error": "no such shot"})
    assert app.refused == [("restore_shot", "no such shot")] and not app.waiting
