# Software

**The software for the unit is being written.** It runs with pretend shots on any computer. It hasn't run on the real parts yet.

| | What it is |
|---|---|
| [code-plan.md](code-plan.md) | **The current plan for the code, a draft for review:** programs, folders, two-camera math, messages, tests, build order. It wins where the two plans differ |
| [software-plan.pdf](software-plan.pdf) | The December 29 plan. Still holds for how the screen, leveling, shot tags, deleting and power behave |
| [screen-design](screen-design/index.html) | The touchscreen design, 1024 × 600, with pretend shots. Download `index.html` and open it in a browser |
| [planning](planning/README.md) | Earlier studies. The plans above replace them where they differ |

The plan builds on [OpenFlight](https://github.com/open-flight/openflight) for the radars, shot detection and messages, and adds the second camera, sensor fusion, leveling and the unit's own screen.

## Try it

Needs Python 3.13 and [uv](https://docs.astral.sh/uv/), on a Mac or a Raspberry Pi. On a Linux PC, OpenFlight's `lgpio` part may refuse to install, because it comes ready-made only for the Pi.

```sh
cd software
uv venv && uv pip install -e ./openflight -e . --group dev
uv run --no-sync pytest                                             # the tests
```

To run it with pretend shots, use two Terminal windows:

```sh
uv run --no-sync python -m foss_launch.server.run_openflight --pretend   # OpenFlight, on port 8081
uv run --no-sync foss-server                                             # our server, on port 8080
```

For the screen with leveling and alignment, build it once (needs [Node](https://nodejs.org)), and add the pretend feet and cameras:

```sh
(cd ui && npm install && npm run build)
uv run --no-sync foss-body --pretend --socket ~/foss-launch-data/body.sock
uv run --no-sync foss-server --pretend-cameras --body ~/foss-launch-data/body.sock   # in place of foss-server above
```

Then open `localhost:8080` in a browser. It's drawn for 1024 × 600. The screen's tests also need [Playwright](https://playwright.dev), and are skipped without it.

To try F.O.S.S. Launch Test without the rest, run the pretend unit. Start a practice session in the app and connect to `127.0.0.1`:

```sh
uv run --no-sync python -m tools.pretend_unit
```

F.O.S.S. Launch Test connects to `localhost:8080`. Shots and settings are kept in `~/foss-launch-data`.

To try the camera math on computer-made pictures, or to work stored shots out again:

```sh
uv run --no-sync python -m tools.study realistic
uv run --no-sync python -m tools.replay ~/foss-launch-data
```

## Folders

| | |
|---|---|
| `foss_launch/` | Our server, the shot math, what may be shown, and storage |
| `foss_body/` | Leveling, feet, lights and battery |
| `ui/` | The unit's screen, with [pictures of it](ui/pictures) |
| `openflight/`, `patches/` | OpenFlight at one exact version, and our changes to it |
| `tests/`, `tools/` | Tests that need no parts, and tools for replaying shots and for trying Launch Test |

The first steps need no parts. The full order is in the code plan.

[CHANGES.md](CHANGES.md) has the notes for changes made here.
