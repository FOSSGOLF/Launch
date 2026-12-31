# Code plan for the unit's software

December 31, 2026. **Draft for review. No code has been written, and nothing here has run on real parts.**

The unit turns on, levels itself, shows an alignment screen from its two cameras, then works out and shows every number on its own screen. It runs [OpenFlight](https://github.com/open-flight/openflight) for the radars and adds our own two-camera, leveling, checking and screen code. The Mac app is F.O.S.S. Launch Test, which connects over Wi-Fi.

This plan covers the code: programs, folders, messages, tests and build order. The [December 29 plan](software-plan.pdf) still holds for how the screen, leveling, shot tags, deleting and power behave. **Where the two differ, this one wins.** The differences are listed in [What changed from December 29](#what-changed-from-december-29).

**Contents:** [Goals](#goals-and-limits) · [Decisions to check](#decisions-to-check-first) · [Programs](#programs) · [Folders](#folders) · [OpenFlight](#what-we-take-from-openflight) · [Cameras](#two-cameras-in-step) · [One shot](#one-shot-start-to-finish) · [Camera math](#the-camera-math) · [Which numbers show](#which-numbers-show) · [Messages](#messages) · [Launch Test](#fitting-launch-test) · [Alignment](#start-up-leveling-and-alignment) · [Storage](#storage) · [Build order](#build-order-and-tests) · [Risks](#risks) · [Open questions](#open-questions) · [Sources](#sources)

## Goals and limits

- Two cameras in step at 400 to 500 pictures a second, used for better club data and spin.
- All numbers worked out on the unit. The Mac app is never needed for a shot.
- As much club data as can be measured honestly. A number the unit can't measure isn't shown. One it can measure but missed on a shot shows a dash. **Never a made-up value.**
- Indoors first, ball 8 to 10 ft from the net, one golfer.
- Spin is tested first with RCT balls that also have dots drawn on them. **The goal is spin from an ordinary, unmarked ball outdoors.**
- Checked against a TrackMan and a GCQuad.
- On-device software first, the Mac app second.

Not in this plan: GSPro and other games, putting, the long-range radar, phone app, and any change to Foss Studio.

## Decisions to check first

These shape everything else, so a reviewer should start here.

| # | Decision | Why | What would change it |
|---|---|---|---|
| D1 | **OpenFlight runs as its own program, almost unchanged.** Our server connects to it as a client, and the screen and the Mac app talk only to our server | OpenFlight's `server.py` is 7,363 lines and changes often. Staying outside it keeps our changes to a few small patches | The extra step adds more than 50 ms, or we need more than about five patches |
| D2 | **The two cameras are not triggered picture by picture.** Each runs freely at the same speed, Raspberry Pi's software sync keeps them close, and the math uses each picture's own time stamp | The stock Pi driver takes one picture per pulse and then waits. Our data sheet notes put that at about 220 a second at 640 × 200 | A driver change that starts a long burst from one pulse, proven on the bench |
| D3 | **What has to be within 20 µs is how well we know each picture's time**, not how closely the two cameras fire | The solver places the club at each picture's own time, so a known offset does no harm. An unknown one does | The bench test in step 7 can't get the time error under 20 µs |
| D4 | **Start from OpenFlight's `feat/iwr-self-trigger`** and copy single files from the fusion branch | Our unit has no microphone. Merging the two branches clashes in 77 files | OpenFlight merges them itself |
| D5 | **Every number has to earn its place on the screen**, per club type, from a file of recorded passes | Keeps unproven numbers off the screen without separate code for each | Nothing expected |

## Programs

```mermaid
flowchart LR
  OPS[Speed radar] --> OF
  IWR[Angle radar] --> OF[OpenFlight<br/>127.0.0.1:8081]
  C1[Camera 1] --> W1[Camera program 1]
  C2[Camera 2] --> W2[Camera program 2]
  OF --> S[Our server<br/>port 8080]
  W1 --> S
  W2 --> S
  B[Body control] <--> S
  S --> M[Shot math]
  M --> S
  S <--> UI[Unit screen]
  S <--> LT[F.O.S.S. Launch Test<br/>on the Mac]
```

| Program | Job | Written by | If it stops |
|---|---|---|---|
| `openflight-server` | Both radars, trigger, speeds, radar spin, radar angles | OpenFlight | Screen says not ready. systemd restarts it |
| `foss-camera@0`, `foss-camera@1` | One camera each. Keeps the last second, saves a clip on request, gives preview pictures | Ours, using OpenFlight's capture code | The unit carries on with one camera, then radar only |
| `foss-solve` | Turns the saved clips and radar data into numbers. Runs only after the clips are saved | Ours, plus copied fusion files | That shot keeps its radar numbers |
| `foss-server` | Joins everything into one shot, decides what shows, stores it, talks to the screen and the Mac | Ours | OpenFlight keeps recording, and shots are read back from its log |
| `foss-body` | Tilt, feet, lights, battery, leg switch, pack up | Ours, plus OpenFlight's LIS3DH driver | The feet stop. Shots carry on |
| Screen | Chromium in full screen, showing pages from `foss-server` | Ours | systemd restarts it |

Two rules keep these safe:

- **`foss-body` can't lose a shot and the shot programs can't move the feet.** They share only small status messages over a local socket. `foss-server` tells it "a shot may come" and it locks the feet.
- **Only OpenFlight touches the radars. Only the camera programs touch the cameras.**

Each camera gets its own program because Raspberry Pi says two cameras running at once must be in separate processes. It also lets one fail without the other.

**Processor use.** OpenFlight measured about 1.1 cores for one camera at 576 pictures a second. By simple scaling, two at 450 would need about 1.7 of the Pi's 4 cores. That is a guess. Plan: cores 2 and 3 for the cameras, core 1 for OpenFlight, core 0 for the rest. Step 7 measures it.

## Folders

```text
software/
  openflight/              copy of OpenFlight at one exact version, brought in with git subtree
  patches/                 each change to it as its own small patch, with the reason
  foss_launch/             our Python package (Python 3.13, same as OpenFlight)
    messages/              every message as a typed class, and the JSON schema made from them
    server/                app.py, openflight_client.py, join.py, sessions.py, status.py
    cameras/               worker.py, sync.py, clip.py, preview.py, light.py
    calibration/           lens.py, stereo.py, radar_to_camera.py, target_line.py
    solve/                 clock.py, find_ball.py, find_club.py, path.py, contact.py,
                           club_numbers.py, face.py, impact.py, spin.py, flight.py
    show/                  rules.py, passes.py, passes.toml
    store/                 database.py, files.py, cleanup.py
    fusion/                files copied from OpenFlight's fusion branch, with FROM.md naming the version
  foss_body/               leveling.py, feet.py, leg.py, lights.py, battery.py, hardware.py, pretend.py
  ui/                      the unit's screen: React, TypeScript and Vite, like OpenFlight's
  tools/                   replay.py, pretend_unit.py, make_pictures.py, score.py
  tests/                   tests that need no parts
  bench/                   tests that need the real unit
  setup/                   install script and systemd files
  code-plan.md             this plan
  CHANGES.md
```

`foss_body` is separate from `foss_launch` and imports nothing from it.

## What we take from OpenFlight

Pinned versions, both read on December 31, 2026:

- **Base:** `feat/iwr-self-trigger` at `a998b36fbe2964b67b6e771608ec138102c374f8` (December 29). It has everything in `main` plus 544 commits.
- **Pieces only:** `integration/fusion-2026-11-17` at `2bb8a1e40e94012f1561fd438112d322431d7bbb` (December 4).

| Piece | From | How we use it |
|---|---|---|
| Both radar drivers, self-trigger, rolling buffer, speed and spin math | Base | Runs inside `openflight-server`, unchanged |
| `camera/capture_runtime.py`, `process.py`, `triggered_buffer.py`, `auto_exposure.py` | Base | One copy per camera, through patch 1 |
| `drivers/ov9281` high-speed driver | Base | Installed as is. Needs rebuilding after a Pi kernel update, so the setup script checks for that |
| `inclinometer/` (LIS3DH at 0x18) | Base | Imported by `foss_body` |
| `ballistics.py` | Base | Flight, using only launch and spin values we accept |
| `iwr_setup` message (ball distance and how far to move it) | Base | Ball messages on the alignment screen |
| `camera/target_line.py`, `placement_box.py`, `ground_patch.py`, `camera_roll.py` | Fusion | Target line and hitting zone, used once per camera |
| `camera/ball_pixels.py`, `ball_rest.py` | Fusion | Finding the resting ball |
| `camera/checkerboard_calibration.py`, `optical_calibration.py` | Fusion | Lens calibration. We add the part between the two cameras |
| `metric_definitions.py` | Fusion | What each number means, following TrackMan's public definitions |
| `collision_model.py`, `collision_forward.py` | Fusion | Face, loft and spin axis, in step 10 only |

**Not taken:** `club_delivery.py`, `head_track.py` and `club_arc.py` as they are. They work from one camera and fill in depth from the radar or a typical swing. Two cameras can measure depth, so we write that part new and use theirs as the one-camera comparison.

**Patches we expect**, each with its own test:

1. Choose which camera to open and pass extra camera settings. Today it always opens the first one.
2. A local request that saves the speed radar's buffer, for the camera backup trigger. Only in step 8.

**How OpenFlight is started:** `--trigger sound --iwr6843-self-trigger --host 127.0.0.1 --web-port 8081`, no camera options, and `--debug` while we use full radar recordings. The option is called `sound`, but with the self-trigger the angle radar does the triggering and no microphone is used. The exact option set is fixed in `setup/` and checked by a test.

**Three things OpenFlight does that our server corrects:**

- **It fills in a typical launch angle when it can't read one** (`launch_angle_vertical_source: "estimated"`). Our server drops that value.
- **Its carry can rest on that typical angle.** We work out carry again from the values we accepted. If launch wasn't read, carry is marked estimated.
- **The launch angle on the shot is only the radar board's own.** The Pi's slower result, which has done better, is in the `iwr6843_capture` line of the session log. Our server reads it there.

**Updating:** a newer OpenFlight goes in on its own branch. It is accepted only if its own tests pass, our patches still apply, and `tools/replay.py` gives results at least as good on every stored recording.

## Two cameras in step

**Picture size and speed.** 640 × 200 at 450 to start. OpenFlight measured one camera at about 536 at this size. Software sync needs room below the top speed, because it works by making pictures slightly shorter or longer. Then try 480 and 500. Accept 400 to 450 if that's what runs without gaps.

**Why the pulse wire can't drive every picture.** The December 29 plan has a steady pulse from pin 26 keeping the cameras in step. The stock Pi driver sets this sensor to one picture per pulse, returning to standby in between. Our data sheet notes give about 2.6 ms to wake up each time, so roughly 220 pictures a second at this size, less than half of what we want. Keep the wire. It costs nothing and allows a later test of one pulse starting a long run.

**What we do instead:**

1. Both cameras run freely at the same set speed. Camera 0 leads and camera 1 follows, using `SyncMode` in Raspberry Pi's camera software.
2. Raspberry Pi expects "several tens of microseconds" between matching cameras on one Pi. Nobody has published a result at 450.
3. `sync.py` fits a straight line through each camera's last few hundred time stamps. That smooths out single late stamps and shows drift or a dropped picture.
4. The solver uses each picture's own middle-of-exposure time. It never assumes two pictures were taken together.
5. **Check on the bench:** one blinking light seen by both cameras, with the blink moved in small steps. The time error between the cameras must be 20 µs or less, including uncertainty. At 110 mph the club moves about 1 mm in that time.

If the time error passes but the two cameras drift apart by up to half a picture, the system still works. If the time error fails, two-camera numbers stay off.

**Recording.** Each program keeps the last 1.0 second in memory, about 58 MB per camera at 450. On a shot it saves 200 ms before and 100 ms after. That is about 17 MB per camera, 35 MB a shot.

**Falling back**, in order: fewer pictures a second, then a narrower strip, then one camera, then radar only. The screen says which one is active, and numbers that need two cameras show a dash.

**Seeing the ball long enough.** With the 8 mm lens and the ball 6 ft away, the 640 × 200 strip covers roughly 35 in wide by 11 in tall. This is calculated from nominal lens and sensor sizes. High wedge shots may leave the strip after a few pictures. Step 5 counts how many usable pictures each club leaves before the strip height is fixed.

## One shot, start to finish

| When | What happens | Who |
|---|---|---|
| Before | Ball found, level, light good, all programs healthy. Screen says Ready. Feet locked | `foss-server` |
| 0 | Club reaches the ball | |
| Soon after | The angle radar fires. OpenFlight tells the speed radar to save | OpenFlight |
| Within about 0.1 s | OpenFlight sends `shot_processing: capturing`. Our server tells both camera programs to save the clip around that time | `foss-server` |
| When known | `shot` with ball speed, club speed and smash. The screen and the Mac show them | OpenFlight, then our server |
| Seconds | Clips saved, then solved. `shot_update` with camera numbers | `foss-solve` |
| 7 to 9 s | The full radar recording arrives and the last numbers fill in. `shot_update` marked final | OpenFlight, then our server |
| Then | Ready, but only when both radars and the cameras can see again | `foss-server` |

- **The 0.1 s is an estimate.** The clip must be asked for within about 0.75 s or the start is lost. A bench test measures the real delay on every shot, and the server logs it.
- **Lining up in time.** The trigger time can be several milliseconds off. `clock.py` finds contact separately in the pictures and in each radar, then lines those up. If they can't be lined up within one picture, the shot keeps separate radar and camera numbers and nothing is mixed.
- **Matching.** Everything for one swing carries one `shot_uid`. A late result that belongs to another swing is stored but never joined.
- **Practice swings.** If the ball is still in place in both cameras, it's a practice swing and isn't counted.
- **Backup trigger.** In OpenFlight's own replay the angle radar fired on 57 of 71 marked swings. In step 8 the camera programs watch the ball while Ready. If it leaves and no radar trigger came, they save the clip and ask for the speed radar's buffer. Whichever comes first counts, and the other is ignored until the next Ready.
- **Early triggers.** On December 25, next to a TrackMan, it fired early on 24 of 62 shots. The clip shows this, because contact comes after the trigger. The server marks the shot "early" and keeps numbers only from sensors that saw contact.

**The wait.** The slower launch math needs the full recording, which blinds the angle radar for 7 to 9 seconds. We start that way, and the owner agreed to it. Once the cameras or the radar's own quick result are as good on the same shots, `--debug` goes away and so does most of the wait.

## The camera math

All positions use one frame: forward along the target line, right, and up, with the resting ball at zero. Signs match TrackMan and Launch Test: right, up, toe and ahead of the ball are plus, for right and left handers.

1. **Resting ball.** Find it in both cameras and work out where it is in 3D. Compare with the angle radar's distance. This check runs before every shot, so a bumped camera is noticed.
2. **Club before contact.** In each picture, subtract the background and find the moving club: the outline of the head and the lower end of the shaft.
3. **One 3D path.** Fit a smooth curve to all club points from both cameras at once, each at its own time. We guess four to six usable pictures before contact at 450 a second. A 100 mph club moves about 4 in between them.
4. **Contact.** The moment the ball first moves in the pictures, between two pictures.
5. **Club path and attack angle.** The direction of the curve at contact. The fit stops at contact so the hit doesn't mix in.
6. **Ball.** The same fit for the ball's first pictures gives launch angle and direction.
7. **Compare with the radar.** The cameras and the radar are solved separately first. If they disagree by more than three times their combined uncertainty, neither is averaged. The better proven one is kept, and the disagreement is logged.
8. **Uncertainty.** Every number comes with one, from the fit and the calibration. Too wide means a dash.

**What the geometry allows.** With the cameras 314 mm apart, the ball 6 ft away and nominal optics, being one pixel off moves a point about 1.4 mm sideways and about 8 mm in depth. Path and attack angle depend mostly on the sideways and up-down part, so picture sharpness isn't the limit. Following the same spot on the club from picture to picture is. Step 5 measures that with computer-made pictures of each club type.

| Number | How | Expected |
|---|---|---|
| Launch angle and direction | Ball path, both cameras | Likely |
| Club path, attack angle | Club path at contact | Likely |
| Swing plane, swing direction | The curve's shape near contact | Possible |
| Low point | Same curve, carried on past contact | Possible, sensitive to small errors |
| Face angle, face to path, dynamic loft, spin loft | Calculated from launch, path and a collision model | Possible. Both cameras are behind the ball and can't see the face |
| Impact spot | Head position against ball position at contact | Hard. OpenFlight's version read none of its marked test shots |
| Spin rate | Radar when it reads, best with RCT balls. Cameras by following dots on the ball | Possible with RCT and dots. Hard with a plain ball |
| Spin axis | Cameras with dots on the ball. Otherwise calculated from face and path | Possible |

"Likely", "possible" and "hard" are our estimates.

**No circles.** A calculated face angle comes from launch and path, so it is never used to correct either of them.

**Spin, in three stages.** Each stage is scored on its own, and passing one doesn't switch on the next.

1. **RCT ball with dots.** An RCT ball has a radar mark inside, so the radar and the cameras can each read the same shot and check each other.
2. **RCT ball without dots, and an ordinary ball with dots.** This shows what each method does alone.
3. **Ordinary ball, no dots, then outdoors.** This is the goal and it isn't proven. OpenFlight's radar math read 11 of 61 shots in one test. The cameras would have to follow the ball's own printing, which may face away or be too small at 6 ft. Sunlight also adds infrared the cameras weren't tested in. If neither works well enough, spin shows a dash.

**Dots.** At 450 pictures a second a 3,000 rpm ball turns 40° between pictures and a 9,000 rpm wedge turns 120°. A single line, or evenly spaced dots, can look the same after part of a turn, so fast spin could be misread. Use several dots with uneven spacing, spread over the whole ball so some always face the cameras. The ink has to look dark in infrared, and many inks don't, so try a few pens under the unit's own light first.

## Which numbers show

Each number has a state for each club type (driver, woods and hybrids, irons, wedges). Spin rate and spin axis also have one for each kind of ball and for indoors and outdoors, so passing with RCT balls and dots never turns on spin for a plain ball:

| State | Unit's screen | Launch Test |
|---|---|---|
| **Off** | Hidden | Not sent |
| **On trial** | Hidden | Sent under a `trial_` name, for scoring only |
| **Shown** | Shown, or a dash when missed | Sent under its normal name |

A number moves to Shown when a recorded session passes. `passes.toml` keeps the session, the date, the number of shots, the average error, the spread and the version of the math. **If the math for a number changes, it goes back to On trial** until the stored recordings are run again and still pass.

Starting pass marks, on average, on shots that weren't used for tuning:

| Number | Pass mark | Checked against |
|---|---|---|
| Ball speed, club speed | 1 mph, 1.5 mph | Either |
| Launch angle, launch direction | 1° | Either |
| Club path, attack angle, swing plane, swing direction | 2° | TrackMan |
| Face angle, dynamic loft | 2° | GCQuad |
| Impact spot | 5 mm | GCQuad, and foot spray on the face |
| Spin rate | 5%, and never double or half | GCQuad |

Each also needs at least 20 shots per club type and a reading on at least 80% of them, spin excepted. Average error alone isn't enough: the report also shows the spread, the worst shot and how often it was missing.

**The same moment.** TrackMan gives face and path at maximum compression. We believe the GCQuad gives them at first touch, but Foresight hasn't confirmed it. Ours are at first touch. Launch Test already keeps the moment with each number, and scores must not mix them silently.

**At first**, speeds and smash show from the first real session. Launch angle has to pass in that session, because OpenFlight's latest test read a 7 iron 5.4° low. Carry shows from the start, marked estimated until launch passes. The Club data and Impact pages stay hidden until something on them passes.

## Messages

The link is OpenFlight's: Socket.IO on port 8080. Its names, units and shapes stay the same, so today's Launch Test keeps working. We only add.

**Rules**

- Every new field is a single value directly on the shot, never a nested group. Launch Test 0.1.0 already saves every single value into its files, even ones it doesn't know.
- A missing number is `null`, never zero.
- `shot` comes once and `shot_update` replaces the whole shot. The last one wins.
- `timestamp` stays the shot's id, as in OpenFlight. The server makes sure no two are equal, even if the clock jumps.
- Unknown events and fields are ignored by both sides. `message_version` goes up only when a meaning changes.

**From the unit**

| Event | What it carries | New? |
|---|---|---|
| `shot_processing` | `state`: capturing, calculating, failed | No |
| `shot`, `shot_update` | `{ "shot": {…}, "final": true or false }` | `final` is new |
| `club_changed` | `club`, `selected` | No |
| `session_state` | `mock_mode`, `club`, and every shot of the current session. Sent on connecting and on `get_session` | Same shape, from our own storage |
| `unit_status` | `state`, `reason`, `can_shoot`, `cameras` (2, 1 or 0), `tilt_deg`, `battery_pct` | Yes |
| `shot_deleted`, `shot_restored` | `timestamp` | Yes |
| `tags_changed` | `location`, `ball_type`, `ball_dots` for the next shots | Yes |

`unit_status.state` is one of `starting`, `hold_still`, `leveling`, `aligning`, `place_ball`, `move_ball`, `ready`, `reading`, `not_ready`. `reason` is a short code such as `low_light`, `too_uneven`, `radar_lost` or `radar_busy`.

**To the unit**

| Event | What it carries | New? |
|---|---|---|
| `set_club` | `club` | No |
| `get_session` | | No |
| `delete_shot` | `timestamp` | No |
| `restore_shot` | `timestamp` | Yes |
| `set_tags` | `location`, `ball_type`, `ball_dots` | Yes |
| `set_shot_tags` | `timestamp`, `location`, `ball_type`, `ball_dots` | Yes |

**New fields on a shot**

| Field | Unit | Plus is |
|---|---|---|
| `shot_uid`, `message_version` | | |
| `location` (`indoor`, `outdoor`), `ball_type` (`rct`, `normal`), `ball_dots` (true, false), `hand` (`right`, `left`) | | |
| `impact_time_ms` | ms since 1970, best estimate of contact | |
| `face_angle_deg`, `face_to_path_deg` | degrees | right |
| `face_angle_max_compression_deg` | degrees | right |
| `dynamic_loft_deg`, `spin_loft_deg` | degrees | up |
| `swing_plane_deg`, `swing_direction_deg` | degrees | right |
| `low_point_in` | inches | ahead of the ball |
| `impact_side_mm`, `impact_height_mm` | mm | toe, up |
| `total_yards`, `side_yards`, `peak_height_ft` | yards, yards, feet | right |
| `<field>_kind` | `measured`, `calculated`, `estimated` | |
| `<field>_moment` | `first_touch`, `max_compression` | |
| `<field>_error` | same unit as the field, one standard deviation | |
| `trial_<field>` | same as the field | |

Existing names we fill once they pass: `club_path_deg`, `club_angle_deg` (attack angle), `launch_angle_vertical`, `launch_angle_horizontal`, `spin_rpm`, `spin_axis_deg`, `carry_spin_adjusted`. **OpenFlight's `experimental_…` fields are not passed on**, because Launch Test 0.1.0 would show them as estimates. They become `trial_…`.

Example, shortened:

```json
["shot_update", { "final": true, "shot": {
  "timestamp": "2027-01-15T14:05:09.123000", "shot_uid": "01JHK3…", "message_version": 1,
  "club": "7-iron", "location": "indoor", "ball_type": "rct", "ball_dots": true, "hand": "right",
  "ball_speed_mph": 118.4, "ball_speed_mph_kind": "measured",
  "club_speed_mph": 86.1, "smash_factor": 1.38,
  "launch_angle_vertical": 17.2, "launch_angle_vertical_source": "camera",
  "club_path_deg": null,
  "trial_club_path_deg": 2.4, "trial_club_path_deg_error": 0.9,
  "carry_spin_adjusted": 164, "carry_spin_adjusted_kind": "calculated"
}}]
```

**Who may connect.** OpenFlight has no password, and neither does this. That's acceptable on a home network. The server answers only on the local network, checks every value it receives, and offers no command that runs programs or moves the feet.

## Fitting Launch Test

F.O.S.S. Launch Test 0.1.0 is a separate Mac app and isn't in this repository. We read its code on December 31 and compared it with the pinned OpenFlight version. This was reading only. The app wasn't run.

**It still fits.** All 31 shot fields it reads exist in the pinned version, and so do its five events. So it can connect to stock OpenFlight or to our server without a change.

| Area | Today | Needed |
|---|---|---|
| Speeds, launch, spin, path, attack, carry, landing angle | Read | Nothing |
| Shots hit while the Wi-Fi was down | Collected when the link returns, as long as the app stays open. The December 29 plan says this was missing. The code is there, but we found no sign it was tested | Our server keeps shots through a restart, so more can be collected. Test it |
| Shots hit while the app was closed | Skipped when a session is reopened | Collect those from after the session's last shot |
| Face, loft, impact spot, low point, total, side, height | Has a place for them, but reads none from the unit | Read the new fields |
| Measured, calculated or estimated | Guessed from a few fields. Carry is always "estimated" | Read `_kind` |
| The moment of a club number | Always "unknown" | Read `_moment` |
| Deleting and restoring | Only inside the app | Send and follow both |
| Indoor, outdoor and ball type | Set in the app only | Keep the two in step, and add dots. The shot's own tags win |
| Ready and why not | Not shown | Read `unit_status` |
| Numbers on trial | Saved in the files as `sent_trial_…`, not shown | Score them in Compare, never among the main numbers |

The app changes are step 11 and get their own review. Until then the current app is enough for steps 1 to 10. `tools/score.py` reads its session files and scores the trial numbers.

## Start-up, leveling and alignment

1. **Power on.** systemd starts `foss-body` first, then OpenFlight, the cameras and our server. The screen shows what it's waiting for.
2. **Leveling.** The rules in the December 29 plan apply as written. `foss-body` is one state machine with no waiting inside it, so every rule can be tested against a pretend sensor and clock.
3. **Alignment screen.** The cameras run at 640 × 400 and about 30 pictures a second here. Both live views show side by side.
   - **Target line:** drag it onto the target, or nudge it 0.1° at a time. One angle is stored and drawn through each camera's calibration, so both views always agree.
   - **Hitting zone:** the part of the mat both cameras and the angle radar can see. It turns green when the ball is inside and at a good distance.
   - **Ball:** found, not found, too close, too far, or outside.
   - **Level and light status**, and Done.
4. **Done.** The cameras switch to the fast strip, exposure is set and locked, and the memory fills. Only then can the screen say Ready.

If the tilt changes or the resting ball no longer matches the calibration, the unit levels again and returns here. The target line applies to new shots only.

The cameras see only the unit's own infrared light, so the picture is black and white. A white alignment stick should show. A laser line won't. The alignment and leveling screens aren't in the current [screen design](screen-design/index.html), so step 2 designs them first.

## Storage

- **`shots.db` (SQLite):** one row per shot with the values sent, what OpenFlight sent, tags, calibration version, math version and a deleted mark. A second table keeps every trigger, including early, missed and practice ones.
- **Files:** one folder per shot with both clips, the radar recording and the tilt reading. Written to a temporary name, then renamed, so a power cut never leaves half a file that looks whole.
- **Room:** about 35 MB of pictures a shot, so 100 shots take about 3.5 GB. While testing, everything stays. The unit warns at 10 GB free and stops saving clips at 5 GB, but keeps the numbers.
- **Calibration:** saved with a version and the lens, size and position it belongs to. The unit refuses to use one that doesn't match.

## Build order and tests

Steps 1 to 6 need no parts. Each step is one or more pull requests with its tests and a note in `CHANGES.md`.

| Step | What gets built | Done when |
|---|---|---|
| 1 | Folders, OpenFlight copy, `messages/`, `foss-server` passing pretend shots through | OpenFlight's own tests pass. Launch Test shows a pretend session through our server. No filled-in launch angle gets through. Added delay under 50 ms |
| 2 | The unit's screen, with leveling and alignment pages designed first | Every page works at 1024 × 600 by touch. Settings survive a restart. Undo works. A number that's off never appears, in any page or menu |
| 3 | `foss_body` with a pretend sensor, servos and clock | Every leveling and leg rule from December 29 has a test, including crash, jam, lift during a move and a shot during a move |
| 4 | Storage, joining, `show/` and `tools/replay.py` | The same recording gives the same answer every time. Killing any program at any moment loses no finished shot. A late result never lands on the wrong shot |
| 5 | Calibration and camera math on computer-made pictures | With realistic blur, noise, 20 µs time error and small calibration errors: path and attack within 1°, launch within 0.5°. Report how many pictures each club leaves. Wrong or missing club outlines give a dash |
| 6 | Launch Test's side of the messages, tested with `tools/pretend_unit.py` | Shots, updates, deletes, tags and dropped links arrive right. An old app and a new unit still work together, and the reverse |
| 7 | Two real cameras | 10 minutes with both radars running. No missing pictures around 20 saved clips. Time error 20 µs or less on the blinking light. Processor, heat and memory card speed recorded |
| 8 | Real radars, first real shots, backup trigger | Ball speed passes on 20 shots. Every trigger counted as right, early, late or missed. Launch angle tried against its pass mark |
| 9 | Real leveling, alignment, power | 20 lifts and set-downs with no wrong move. Target line matches a stick on the mat within 0.5° |
| 10 | Club data, then spin with RCT balls and dots, then face, then impact spot | Each passes on shots not used for tuning before it shows. Spin without dots and with ordinary balls is scored separately |
| 11 | Launch Test changes from the table above | A full session: 50 shots on battery with the Mac connected, dropped and reconnected |

**Tests that run on every change:** Python and screen unit tests, the message schema against recorded OpenFlight messages, replay of a small set of OpenFlight's shared recordings, and a check that `openflight/` differs from the pinned version only by the listed patches.

**Kinds of evidence stay apart.** Every result says whether it came from computer-made pictures, someone else's recordings, or our own unit. OpenFlight's recordings can test the radar path and the joining. They can't test two cameras, because nobody has any.

**Step 7 comes before the case is printed**, because it decides whether the camera plan works at all.

## What changed from December 29

| Topic | December 29 | Now | Why |
|---|---|---|---|
| Camera sync | A steady pulse drives every picture | Software sync and each picture's time stamp | The stock driver can't reach the speed that way |
| Wait between shots | No long wait, using the radar's quick result | 7 to 9 seconds at first | The quick result gave a usable launch angle once in the December 25 session |
| OpenFlight | Our code added inside it | It runs beside ours, with few patches | Easier to update and to test |
| Unproven numbers | Shown as estimated or experimental | Not shown | The rule about not showing what we can't measure |
| Alignment screen | An optional idea | Part of start-up | Asked for |
| Mac app | Launch Test for testing | Launch Test is the app | Asked for |

## Risks

| Risk | What we do |
|---|---|
| Two cameras are too much for one Pi | Step 7 answers it early. Fall back as listed |
| Software sync isn't tight enough at 450 | Only the time error matters. If that fails too, test one pulse starting a burst, which needs a driver change |
| The same spot on the club can't be followed in both views | Step 5 tests it per club type. Path from the shaft and hosel is the second method |
| The angle radar triggers early or misses | Camera backup, and early triggers are marked |
| Bright infrared from the ball or the mat washes out pictures | Exposure is locked per session, and a too-bright or too-dark picture gives a dash |
| The camera math agrees with itself but is wrong | It's compared with the radar, and scored only on shots not used for tuning |
| The TrackMan's radar disturbs ours, or the Quad's flash disturbs the cameras | Hit shots with each alone, then together, before trusting any comparison |
| A Pi update breaks the camera driver | Updates are held, and the setup script checks the driver at every start |
| OpenFlight changes quickly | One pinned version, moved only on purpose |

## Open questions

Answered by the owner on December 31: a 7 to 9 second wait between shots is fine at first, and testing starts with RCT balls with dots drawn on them. Spin should work without them outdoors in the end.

For the reviewer:

1. **D1:** is running OpenFlight beside our server better than adding to it, given what we need from its session log?
2. **D2 and D3:** is the pulse limit right for this exact camera, and does 20 µs of known time error hold for path and attack angle?
3. Is asking for the camera clip from OpenFlight's `capturing` message early enough, or should the camera programs get the radar's trigger directly?
4. Are the pass marks and 20 shots per club type enough to call a number proven?
5. Do the message names clash with anything in OpenFlight or Launch Test?
6. Which failure is missing from the tests?
7. What is the most promising way to read spin from an ordinary, unmarked ball outdoors with this hardware?

## Sources

- OpenFlight at the pinned base: [server](https://github.com/open-flight/openflight/blob/a998b36fbe2964b67b6e771608ec138102c374f8/src/openflight/server.py), [camera guide](https://github.com/open-flight/openflight/blob/a998b36fbe2964b67b6e771608ec138102c374f8/docs/camera/README.md), [angle radar and trigger results](https://github.com/open-flight/openflight/blob/a998b36fbe2964b67b6e771608ec138102c374f8/docs/how-it-works/iwr6843.md), [spin tests](https://github.com/open-flight/openflight/blob/a998b36fbe2964b67b6e771608ec138102c374f8/docs/development/spin-replay.md)
- OpenFlight at the pinned fusion version: [camera code](https://github.com/open-flight/openflight/tree/2bb8a1e40e94012f1561fd438112d322431d7bbb/src/openflight/camera), [fusion guide](https://github.com/open-flight/openflight/blob/2bb8a1e40e94012f1561fd438112d322431d7bbb/docs/development/fusion-integration.md)
- Raspberry Pi: [using two cameras and software sync](https://github.com/raspberrypi/documentation/blob/master/documentation/asciidoc/accessories/camera/rpicam-apps-multicam.adoc), and the [camera driver](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/drivers/media/i2c/ov9282.c) that sets one picture per pulse
- InnoMaker: [trigger mode for this camera](https://github.com/INNO-MAKER/CAM-OV9281RAW-V2/blob/main/readme.md)
- Here: [sensor outline](planning/sensor-outline.md) for the data sheet timing and the simulation behind D3, the [earlier fusion plan](planning/Launch-Monitor-Fusion-Software-Plan.md) for the 20 µs limit, and [wiring](../hardware/wiring/README.md)
- F.O.S.S. Launch Test 0.1.0, read on the Mac. Not public
