# Software change notes

What changed in this folder and why. Newest at the top.

## January 1, 2027: Astra's third look at putting

Astra checked 7b705a1. The fixes hold, but one of them went too far: an old radar shot that OpenFlight sent again could throw away a new putt while the cameras were still working on it. It happened here too.

| Changed | Why |
|---|---|
| A radar trigger counts as late for a putt only within 1.5 s of the hit (`server/join.py`) | It was any later trigger, also 30 s later |
| Such a trigger isn't closed anymore. The unit goes back to Ready and nobody waits for it, but the cameras still decide. If they see another putt, it's a shot. If they see nothing, nothing is said | Within 1.5 s nobody can be sure it isn't the next stroke |
| Two triggers whose putts the cameras saw at the same moment (within 0.25 s) are one putt, also after a restart | Otherwise the late trigger could save the same putt twice |

## January 1, 2027: Astra's second look at putting, and a club pick that could be undone

Astra checked faf6d4d and found three more. All three happened here too.

| Finding | Fix |
|---|---|
| If our server stopped after the cameras' answer and before the radar's shot, the same putt was saved twice after the restart, or a practice stroke became a putt | A radar shot is first compared with the swings stored around its time, also finished ones (`server/unit.py`, `store/database.py`). One that fits none is a putt only if a camera saw it. With the putter picked at that time it's kept aside with the reason. One from before the putter was picked is still a full swing, under the club OpenFlight names |
| The radar could mark a measured putt as a practice swing, which left it out of the trends | For a putt the cameras' word counts (`server/publish.py`). The radar's stays with the stored swing |
| A radar trigger that came late, after the putt was done, put the unit back on "Reading shot" for up to 15 s | When the radar's shot turns out to belong to the putt before, its extra trigger is closed (`server/join.py`). A stroke that comes next still counts |

Also changed:

- **With no cameras, the radar makes no putt.** It used to, which didn't fit the rule above. The status already says putting needs the cameras, and the radar's shot is kept.
- **Putts are matched by time only.** Their pictures go back to the resting ball, seconds earlier, so the length of the clip said too much fitted.
- **A new club pick could be undone.** OpenFlight confirms each club we tell it. If its answer came after a newer pick, the unit went back to the older club, and could leave putting. Now an answer to us changes nothing, and a club picked on OpenFlight's own side still counts. This is older than putting mode. A test that failed now and then showed it: 4 of 16 runs with the computer busy before, and 0 of 32 after.

## January 1, 2027: switching to putting clears the screen

| Changed | Why |
|---|---|
| Picking the putter takes the last full swing off the unit's screen until the first putt, and picking another club takes the last putt off (`ui/src/unit.ts`) | The owner asked for it. Old numbers under a new mode look like they belong to it |
| The shots stay saved and in the history, and tapping one there still shows it. After a restart, a putt and a full swing don't stand in for each other either | Only the display clears |
| With no shot on the screen, the face has no "Not measured" under it (`ui/src/metrics.ts`) | Nothing was hit yet |

## January 1, 2027: the app's pattern after a practice putt

| Changed | Why |
|---|---|
| `tools/launch_test.py` stops saying a shot is being read once `unit_status` is no longer `reading`. A failed shot is still said | A practice stroke with the putter ends with no shot and no "failed". The pattern had the same bug as the unit's screen |
| Three new tests in `tests/test_launch_test.py` | Two for that, and one that a putt's impact reaches the app as heel to toe only, never with a height |

## January 1, 2027: impact location on putts, and three fixes from Astra's review

The owner asked for impact location on putts, and for Astra's notes on pull request 4 to be checked. All three were right.

**Impact location**

| Changed | Why |
|---|---|
| A putt now sends `impact_side_mm`, how far toward the heel or toe it was hit (`toe_side` in `solve/putt.py`). Plus is toe | From behind, both cameras see both ends of the putter, and they know exactly where the ball lay. No dots on the putter are needed |
| How high on the face is never sent for a putt | From behind, a little higher looks the same as a little farther away. In the first 24 made-up putts it was 4 to 15 mm off, on a face about 25 mm tall |
| It starts on trial, like the rest of a putt. Its mark is 3 mm (`metrics.py`) | Full swings have 5 mm. On a putt the head is slower and the ball stays put |
| The screen draws a line down the face, not a dot, and says how far in words. It's on the Putting page in place of smash, which can still be picked | A dot would claim a height nobody measured |
| The made-up putts are now hit off the middle, and start mostly where the face points (`tools/study_putts.py`, `cameras/pictures.py`) | They were all hit in the middle, and the face had nothing to do with the direction |
| The math version is now `2027-01-01.1` | No number had passed yet |

Results on 24 made-up putts a row, average error and then the worst. The putts are different ones from December 31, and hitting them off the middle makes the putter's own numbers harder to read:

| Test | Heel to toe, mm | Ball speed, mph | Direction | Club speed, mph | Path | Attack |
|---|---|---|---|---|---|---|
| Two cameras | 0.6, 2.8 | 0.08, 0.29 | 0.04°, 0.08° | 0.15, 0.65 (5 dashes) | 0.43°, 2.53° (3 dashes) | 0.22°, 0.98° (8 dashes) |
| Mat off level by 1° | 0.6, 2.8 | 0.08, 0.39 | 0.04°, 0.07° | 0.15, 0.67 (5 dashes) | 0.42°, 2.35° (3 dashes) | 0.21°, 0.81° (8 dashes) |

With one camera it's a dash. Real putters can be lopsided, which moves every reading the same way. Foot spray or tape on the face shows by how much. What we found of TrackMan's and Foresight's own pages on putting lists no impact location, so those may not be able to check it.

**Astra's three findings**

| Finding | Fix |
|---|---|
| A radar shot that came before the cameras' answer made a putt by itself, even if the ball never moved | The radar shot is kept with the swing and nothing goes out until the cameras say the ball went. The same if it comes after they said it didn't, or again after a restart (`server/join.py`, `store/database.py`) |
| A radar shot that came after a putt could replace the cameras' ball speed, and so the roll distance | Once the cameras have measured a putt, only their numbers count (`server/publish.py`) |
| After a practice stroke the screen kept saying "Reading shot" | The screen stops when the unit's status is no longer `reading` (`ui/src/unit.ts`). The unit also no longer passes on "calculating" for a putt that's already done (`server/unit.py`) |

The new tests for the first two fail on the code from before. The third is tested by touch on the real screen, for which `simulate_shot` now takes `practice`.

## January 1, 2027: a page for trying the screen without a unit

The owner asked for the unit's screen in a form they can try. Nothing the unit runs has changed.

| Changed | Why |
|---|---|
| `tools/try_page.py` is new. It writes one HTML file, `ui/try/dist/unit-screen.html`, that opens in any browser | It works on a phone, with nothing to install |
| `ui/try/` is new: the page around the screen, and `pretend-link.ts`, which answers in place of the unit | It builds the real `ui/src`, so it can't drift from the unit's screen. Only the link to the unit and the two camera pictures are swapped |
| Its shots are made ahead of time by our real server, 10 for each club. After that they come round again | So the page needs no second version of the math. The one exception is a putt's roll distance, which is worked out again so that green speed does something |
| Buttons beside the screen hit a shot, hit one it can't read, switch to putting, and turn it on again | There's no radar to start a shot. These aren't on the unit, and the page says so |

Tried by touch in Chromium at phone sizes. Not yet tried in Safari on an iPhone.

## December 31, 2026: putting mode

The owner asked for it. Picking the putter is putting mode: there's no separate switch, so the Mac app and the unit always agree.

| Changed | Why |
|---|---|
| The cameras measure a putt alone: they see the ball go, and no radar shot is needed (`server/join.py`, `server/unit.py`) | OpenFlight drops everything under 15 mph, in its trigger and in its speed math. A putt leaves at about 2 to 10 mph. OpenFlight giving up on one no longer closes it |
| `solve/putt.py` is new | A putted ball slides, then rolls, and the putter hides most of it at first. So the ball is followed for 0.55 s, by the top of its edge once it's known where to look |
| A putt sends ball speed, club speed, smash, start direction, path, attack angle and roll distance. Every other number is off | Those are what the cameras can see. Launch angle on a putt moves the ball by less than a picture can show |
| Ball speed, club speed and smash start on trial for putts, with tighter marks (`metrics.py`) | The radar isn't behind them here, and 1 mph is a fifth of a putt. The marks: ball speed 0.2 mph, club speed 0.3, direction 0.5°, path and attack 1°, distance 10% |
| Roll distance is worked out from ball speed and a green speed, 6 to 14 ft, kept with each putt (`solve/putt_distance.py`) | The net stops the ball, so distance can't be measured. It always says "estimated". How much a ball loses while it slides is a usual value, to be checked against the TrackMan |
| With the putter picked, Ready depends on the cameras and not the radars | The unit said Ready only when the radar saw the ball, which says nothing about a putt |
| The screen has a Putting page, and a green speed setting. Until a number passes, the page says why it's empty | The pages for full swings have nothing to show for a putt |
| Both cameras may now place the resting ball 10 mm apart, not 4 (`solve/solver.py`) | Found on the way, and it also affects full swings: a careful calibration can be off by more than 4 mm, and then one camera was left out for no reason |
| The math version is now `2026-12-31.3` | No number had passed yet, so nothing goes back on trial |

**Results on computer-made putts**, each with its own speed (2 to 10 mph), line, putter, slide and mat, and a careful calibration's errors. 24 putts a row. Average error, then the worst:

| Test | Ball speed, mph | Direction | Club speed, mph | Path | Attack |
|---|---|---|---|---|---|
| Two cameras | 0.09, 0.17 | 0.04°, 0.12° | 0.10, 0.29 (1 dash) | 0.44°, 1.21° | 0.21°, 0.60° (5 dashes) |
| Mat off level by 1° | 0.09, 0.18 | 0.04°, 0.11° | 0.10, 0.31 (1 dash) | 0.44°, 1.35° | 0.20°, 0.55° (4 dashes) |
| One camera | dash | 0.19°, 0.53° | dash | dash | dash |

These are simple shapes on a plain mat. They show the math works, not how real putts will read.

**Only real parts can settle:** whether the cameras notice a slow ball leaving, whether the light is good enough over the longer clip, how a shiny or dark putter reads, shadows and feet in the picture, and the roll distance. Putts need the camera trigger from step 8.

## December 31, 2026: the app's pattern for putts

**What:** `tools/launch_test.py` reads `putt_distance_ft`, and keeps the green speed in step like the other tags. It's empty on anything but a putt, and the unit turns it down there.

**Why:** the owner asked for a putting mode in the unit and in Launch Test. This is the pattern the app's own change follows.

**Checked:** one new test, with pretend putts.

## December 31, 2026: two fixes from the review of step 6

The review is in [pull request 3](https://github.com/FOSSGOLF/Launch/pull/3#issuecomment-8270434798). Both findings were right, and both were seen happening before they were fixed.

| Changed | Why |
|---|---|
| Each shot keeps the club, ball, place, hand, target line and distances from its first trigger, also through a restart | They were read when the shot's numbers came out. Changing the ball or club in between changed the shot too, which could have scored its spin with the wrong kind of ball. OpenFlight's own name for the club is also set late, so ours from the trigger counts |
| New tags on a deleted shot are kept, but nothing is sent until it's restored | The update put the shot back on the unit's screen |
| An update never adds a shot, on the unit's screen or in the app's pattern. Only a new shot or the session's list does | The same could happen with a shot from an earlier session. Launch Test 0.1.0 does add one from an update, so that's a change for step 11 |

A shot that arrives with no trigger, for example one hit while our server was down, still gets the settings from when it's read back. Nothing better is known about it.

**Checked:** 6 new tests, with pretend shots. They cover a change between trigger and shot, a second trigger, a restart, edits by hand with late numbers after them, and tags queued in the app while the shot is deleted on the unit.

## December 31, 2026: step 6, Launch Test's side of the messages

| Added | Why |
|---|---|
| `tools/pretend_unit.py` | A pretend launch monitor for F.O.S.S. Launch Test: our real server with made-up shots, late numbers, missed shots and a link that can be cut. Everything it sends says it's pretend |
| `tools/launch_test.py` | How the app should read the unit and keep in step with it, as the pattern for the app's own changes in step 11. It also reads OpenFlight itself. The app's code isn't in this repository, and the app wasn't changed |
| `foss_launch/messages/messages.schema.json` | Every message in one file, for the app and for reviewers. A test fails if it's out of date |

**Changed in the server's messages.** Each one only adds to what was there:

- **`session_state` has a list of deleted shots.** Without it, an app that was away when a shot was deleted never found out.
- **`session_state` has `message_version`,** so an app can tell our unit from OpenFlight itself.
- **`mock_mode` is empty until OpenFlight has said whether its shots are real.** It used to say "real" while it didn't know, which could have let pretend shots into a real session. Launch Test 0.1.0 already allows for it being empty.
- **Deleting or restoring a shot also sends `session_state`.** That's all OpenFlight itself sends, so anything made for OpenFlight now hears of it too.

**Rules in the app's pattern:**

- A change made in the app counts there at once, waits while the link is down, and is sent when the unit is back. Until the unit confirms it, the app's version stays.
- A delete is never sent to OpenFlight itself, because it couldn't be undone there.
- A number that doesn't say how it was got is called estimated, never measured.
- Numbers on trial are kept apart from the rest.

**Found for step 11:** the unit sends the impact spot in mm and the app compares in inches, so it has to convert. The app has no place yet for swing plane, swing direction, face to path and spin loft. It doesn't know the putter either: until it does, **a putt hit with the putter picked on the unit is filed under whatever club the app has picked.** The unit's own name for the club is still in its files.

**Not covered:** a shot restored on the unit while the app was away stays deleted in the app if it's from an earlier unit session. A shot both hit and deleted while the app was away never reaches it.

**Checked:** 21 new tests, all with pretend shots. They include 6 runs of 40 random shots, deletes, restores, tags and dropped links, which must end with the app and the unit agreeing. A Wi-Fi link that goes quiet without closing wasn't tested.

**Launch Test 0.1.0's own checks, run on the owner's Mac against the pretend unit:** all 50 number checks passed, and 22 of 23 in the whole-session test. The one that failed, the same way in two runs, looks for a deleted shot's id anywhere in `session_state`, and now finds it in the new `deleted` list. The shot itself was gone from `shots`, as it should be. That check needs to look only in `shots`, which is a change to the app's tests for step 11. This ran the app's code without its window, so the screens weren't tried.

## December 31, 2026: no hit time counts as the wrong time

| Changed | Why |
|---|---|
| The cameras' numbers are shown, and their launch angle corrects ball speed, only when the radar and the cameras both have a hit time and the two agree (`server/join.py`) | The first version of this check let a missing time through as if it agreed. Found in review: with a passed camera angle and either time missing, ball speed still moved from 120.0 to 122.1 mph. Not knowing is now a no. The result is kept with a note, and numbers on trial still go out on trial |

## December 31, 2026: three fixes from the code review

| Changed | Why |
|---|---|
| Ball speed is corrected with the radar's own launch angle until the cameras' angle has passed (`server/publish.py`, `solve/speeds.py`) | A camera angle still on trial was moving the shown ball speed, smash and carry. 30° instead of 12° moved ball speed by 2 mph and carry by 3 yards, and it still said "measured" |
| If the cameras saw the hit more than one picture (2.2 ms) away from the radar's time, none of their numbers is shown for that swing (`server/join.py`) | They may belong to another moment. The result, its hit time and the gap are kept with the swing, and numbers on trial still go out on trial. **Watch this on the first real shots:** if the radar's time is always off by a few milliseconds, that has to be measured and taken out first |
| A check set with a reading that isn't a real number, on either side, can't pass, and the score says why. The same goes for a real spin of zero (`show/passes.py`) | 15 blank readings passed as perfect, and a real spin of zero crashed the scoring. A dash is still a dash, and a real angle of zero is still fine |
| A shot and its swing are saved together, both or neither (`store/database.py`) | This was why the restart test failed now and then. Killed between the two writes, the swing stayed open, and the next pretend shot joined it and was lost |
| A shot is saved before it's sent, not after (`server/unit.py`) | A tag corrected while an update was going out was put back to the old one |
| The math version is now `2026-12-31.2` | The shown ball speed can come out different. No number had passed yet, so nothing goes back on trial |

The restart test was run 24 at a time on 4 cores, which used to fail about 4 in 24. It now passes all of them, 48 runs in a row.

## December 31, 2026: the screen's second look

The owner asked for all of these after seeing the first one. `screen-design/` still has the original.

| Changed | Why |
|---|---|
| Green became Studio's blue, `#0A84FF`, everywhere but the dot on the impact view | The unit and Studio should look like one product. Text on a dark blue button is a lighter blue, so it stays readable. "Ready", the hitting zone and the level bubble are blue when good now, and still yellow or white when not |
| The small line drawings are gone from the tiles | Asked for on club path and launch angle. The other angles lost theirs too, so tiles match |
| Names and numbers are about a third bigger, and the unit is beside the name: "CARRY YDS", then 138 | Easier to read from the ball. Long numbers still shrink to fit |
| Path, face, direction, spin axis, offline and attack show + or − instead of words | That's how a TrackMan shows them. + is right, or up for attack, for right and left-handed players alike. Tapping a tile still says it in words. Impact offset and height keep "toe", "heel", "high" and "low" |

## December 31, 2026: clubhead drawings and a putter

| Changed | Why |
|---|---|
| `ui/src/clubheads.ts` is new, and the impact view in `ui/src/art.tsx` uses it | The owner wanted their own clubheads on the impact view, as thin lines with a crosshair. There's one each for driver, woods, hybrids, irons, wedges and putter. They're outlines traced from the owner's pictures. No picture, logo or marking is in this repository |
| The dot is green and there's no heat spot | It's the style the owner picked. The ticks are 5 mm apart and the dot is placed on the same scale, set by eye for each head. The ring for how sure the spot is stays |
| The impact picture and its page are always there, and say "Not measured" | Nothing measures the impact spot before step 10. The club is still worth showing, and an empty face alone could look like a missed read. Offset and height still wait for their pass |
| The putter is in the club list | OpenFlight has no putter, so it isn't told, and the shot is renamed after OpenFlight names the club before it. A putt has no carry or flight, and none of its angles can pass yet. Nobody has tested whether the radar sees a putt |

## December 31, 2026: steps 4 and 5, storage, replay and the two-camera math

| Added | Why |
|---|---|
| `foss_launch/solve/` | Finds the ball and club head in both cameras' pictures and turns them into launch angle and direction, club path, attack angle, swing plane, swing direction and low point. Each comes with how sure it is, and shows a dash when it's too unsure |
| `foss_launch/store/files.py` | Keeps each shot's pictures, whole or not at all. Warns under 10 GB free and stops keeping pictures under 5 |
| `foss_launch/server/solver_link.py` | Runs the camera math in its own process, so a crash there can't lose a shot |
| `tools/replay.py` | Works stored shots out again after the math changes, and compares radar alone, each camera and both. It never changes what's stored |
| `tools/study.py` | Tries the camera math on computer-made pictures, one difficulty at a time |

**Results on computer-made pictures**, with noise, blur and a careful calibration's errors, 8 shots for each club type. Average error, then the worst, in degrees:

| Club | Launch angle | Direction | Club path | Attack angle | Swing plane |
|---|---|---|---|---|---|
| Driver | 0.13, 0.40 | 0.04, 0.12 | 0.33, 0.46 | 0.24, 0.37 | 1.3, 1.8 (1 dash) |
| Woods | 0.08, 0.33 | 0.02, 0.05 | 0.12, 0.18 | 0.12, 0.48 | 0.9, 1.2 (1 dash) |
| Irons | 0.14, 0.39 | 0.03, 0.04 | 0.29, 0.43 | 0.29, 0.54 | 1.3, 1.7 (4 dashes) |
| Wedges | 0.23, 0.50 (1 dash) | 0.03, 0.05 | 0.26, 0.45 | 0.31, 0.46 | 2.4, 2.5 (5 dashes) |

That meets step 5's marks: path and attack within 1°, launch within 0.5°. **It shows the math works, not that real clubs will read this well.** The computer-made clubs are simple shapes that stand out from the background. Real ones have dark crowns, shiny faces and grooves.

**What else it showed** (one or two shots for each club type in each of these):

- **Timing between the cameras matters less than we feared.** A known offset from 0 to 1.1 ms changes nothing, and an unknown error of 100 µs cost under 0.2°.
- **More pictures than expected.** 6 to 10 from each camera before the hit, not the 4 to 6 we guessed. The computer-made club stays in view for its last 35 to 45 cm.
- **One camera with the radar's speeds does nearly as well** for launch, path and attack. The second camera mainly adds swing plane and low point, better wedges, and a check on the first. Real shots have to settle this in step 10.
- **Wedges are the hardest.** The ball climbs out of the picture after 4 or 5 pictures.
- **Losing 4 pictures right before the hit** still gave path and attack within 1°, with less certainty, and mostly dashes for swing plane.

**Two choices that mattered:** the club is followed by the average reach of its outline in every direction, because the middle of its area drifts as the head turns and put wedge path 1° off. The path is a circle that may speed up a little, because the middle of a closing driver head moves forward against its face.

**Found by the tests, and fixed:** after a restart, a shot hit while our server was down could start a new session, which hid the earlier ones. The server now waits until OpenFlight says whether its shots are real.

**Not done yet:** face, loft, spin and impact spot, which are step 10. The camera programs are step 7. A real ball stays on the face for about half a millisecond, which these pictures leave out, so the moment of first touch has to be checked on real shots.

**Checked:** 29 new tests. They include killing our server with no warning before, during and after shots, and replaying a shared OpenFlight recording of 24 shots. That recording is from its older angle radar.

## December 31, 2026: steps 2 and 3, the screen, leveling and feet

| Added | Why |
|---|---|
| `ui/` | The unit's own screen: the owner's design with real shots in place of the demo ones, plus the starting, leveling and alignment pages. [Pictures](ui/pictures) |
| `foss_body/` | Leveling and the feet, with a pretend unit in place of the sensor and servos. The real parts come in step 9 |
| `foss_launch/calibration/` | Where each camera sits, and the target line and hitting zone drawn through that. Both pictures always show the same line |
| `foss_launch/cameras/` | Computer-made pictures of a ball, club and alignment stick, for the alignment page and for step 5 |

**Added to the screen design:** status, battery and a bin with Undo in the top bar; every club; a face picture for woods and hybrids; left-handed pictures; deleting, bringing back and fixing the tags of old shots; and settings for the ball, place, golfer, leveling wait, distances and feet. Removed: the Demo label and the Next shot button. Estimated numbers say so, and a number that wasn't read is a dash.

**Numbers that haven't passed aren't there at all.** With real shots today the screen has one page with ball speed, club speed, smash and carry. Other numbers and pages appear when they pass.

**Found by using the screen by touch, and fixed:**

- **Pack up never started while the unit was Ready.** The feet are locked while a shot may come, and that was renewed all the time. Asking the feet to move now ends that lock. A real shot still stops them.
- **Our server never told OpenFlight the club, or asked it about the ball.** It tried a moment before the link was open, so both were dropped.
- **The first tap after a swipe was lost, and lifting a finger after a hold also tapped whatever opened under it.** Both came from how the browser turns touches into clicks.

**Different from the plan:** a stuck foot is noticed after about 4 seconds with the pretend servos, not 2, because their shaking hides it for longer. Until the real foot speeds are measured, ground that is more than 1 to 2° uneven can end in "Too uneven". Both get settled on the real parts.

**Checked:** 46 tests for leveling and feet, and two that use every page by touch in a real browser, one of them restarting the server in between. All with pretend shots, cameras and feet.

## December 31, 2026: step 1, OpenFlight and our server

The owner gave the go-ahead to start building. This is the first step of the [build order](code-plan.md#build-order-and-tests).

| Added | Why |
|---|---|
| `openflight/`, `patches/` | The pinned OpenFlight, unchanged. Only the parts that run, about 3 MB of its 223 MB. The plan said git subtree, but that can't leave parts out, so every file's hash is listed and tested instead |
| `foss_launch/server/` | Connects to OpenFlight, ties every message to the right shot, and is the only thing the screen and the Mac talk to |
| `foss_launch/show/` | Decides which numbers may be shown. Nothing has passed yet, so only speeds, smash and carry show |
| `foss_launch/store/` | Keeps every shot, trigger and setting through a restart |
| `foss_launch/messages/` | Every message as a typed class, checked on the way in |

**Found while building, and fixed in the plan:**

- **OpenFlight has to be started with `--iwr6843-ball-detector follow`.** It's off by default. Without it, there would be no ball messages, and the radar board's own launch angles would be withheld.
- **OpenFlight corrects ball speed with the launch angle, even one it filled in.** We go back to what the radar read and correct it ourselves. Without a launch angle that was read, ball speed is marked estimated.
- **It has to start from its own folder**, or it doesn't find its settings files.

**Checked:** OpenFlight's own tests at the pinned version, run on the full repository: 7,096 passed in the full run. The other 14 tests and 2 files failed only because of how it was installed here, and passed when run again. Ours: 61 passed, including the real OpenFlight with its pretend radar, our server, and a plain web socket that connects the way Launch Test does. Passing a shot on took 11 ms here. A Raspberry Pi is slower and hasn't been measured. Launch Test itself hasn't been run against it yet.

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
