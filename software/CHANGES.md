# Software change notes

What changed in this folder and why. Newest at the top.

## December 31, 2026: code plan, after the first review

The review is in [pull request 2](https://github.com/FOSSGOLF/Launch/pull/2#issuecomment-8264396245). All four points were right and are in [code-plan.md](code-plan.md).

| Changed | Why |
|---|---|
| Added `--iwr6843` to OpenFlight's start options, and a test of the exact options | OpenFlight refused to start without it |
| Ball distance, net distance and antenna depth are now set for our unit | OpenFlight's 1.575 m ball distance would have the trigger watching about 11 in short of a ball 6 ft away. The net distance wasn't in the review, but has the same problem |
| The cameras keep their whole second first and trim it around the measured hit | A late request could otherwise have missed the hit |
| New section on matching every piece to the right shot, with tests | OpenFlight's `capturing` message doesn't say which shot it's for, and its shot numbers start over after a restart |
| Timing is measured with both radars at full load, known and unknown camera offsets are tested separately, and dropped pictures at the hit are tested | They fail in different ways, and a quiet bench test would look better than real use |
| Radar alone, radar with one camera and radar with both are compared on the same shots | It shows whether the second camera really helps |
| 10 shots to tune and 15 to check per club type, with bias, spread, worst and missed shots reported | The review called 20 only a pilot, and we suggested 20 and 30. The owner asked for fewer. The plan says what that makes less certain |

**What was checked:** the start options were run through the pinned OpenFlight version's own option check, which also gave the trigger's range steps (36 by default, 42 at 6 ft). Nothing else was run, and nothing has been tested on real parts.

## December 31, 2026: code plan

**What:** added [code-plan.md](code-plan.md), the plan for the code itself: programs, folders, what comes from OpenFlight, the camera math, the messages, tests and build order. Linked it from the software README. No code was written.

**Why:** the owner asked for OpenFlight customized to use two cameras in step, a leveling and alignment start-up, all numbers on the unit, and F.O.S.S. Launch Test as the Mac app. It's here so it can be reviewed before anything is built.

**Where it differs from the December 29 plan:**

- **Camera sync:** a pulse for every picture can't reach 400 to 500 a second with the stock Raspberry Pi driver, which takes one picture per pulse. The new plan uses software sync and each picture's own time stamp.
- **Wait between shots:** 7 to 9 seconds at first. The angle radar's quick result, which was meant to avoid it, gave a usable launch angle only once in OpenFlight's December 25 session.
- **OpenFlight:** runs as its own program beside ours, instead of having our code added inside it.
- **Unproven numbers:** hidden until they pass a check, instead of shown as estimated.

**Added after the owner's answers, same day:** the 7 to 9 second wait is accepted for now. Spin is tested in stages, starting with RCT balls with dots drawn on them, and ending with an ordinary ball outdoors. Each kind of ball is scored separately, and shots get a new tag for dots, so results aren't mixed.

`software-plan.pdf` was not changed. It still holds for the screen, leveling, tags, deleting and power.

**What was checked:** the pinned OpenFlight versions, Raspberry Pi's camera driver and documentation, and Launch Test's code were read. Nothing was run, and nothing has been tested on real parts.

## December 31, 2026: first upload

**What:** added the software plan, the touchscreen design and the earlier planning notes with their two calculation scripts.

**Why:** so the plan is public next to the hardware, and the unit's code has a place to go.

**Changed from the original files:** the screen design is now `screen-design/index.html`, and one link to a folder that isn't here was taken out of `OpenFlight-Stage-1.md`. Nothing else was changed.

**Left out:** Foss Studio, and the experiments with 3D club heads.
