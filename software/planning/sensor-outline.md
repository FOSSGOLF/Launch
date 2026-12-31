# What each sensor does: general outline

December 27, 2026, updated with impact spot, stereo and faster cameras. Our unit: two radars and two cameras in one box, 6 ft behind the ball. This is an outline, not the full software plan. Nothing here has been tested on our own parts yet.

**In short**

- **The speed radar** gives speed and, on some shots, spin rate.
- **The angle radar** gives distance and direction. It also notices the swing and starts the recording.
- **The cameras** give the sharpest up/down and left/right positions for the ball and club.
- **The Raspberry Pi** lines all of it up in time, combines it, and calculates the rest.

## 1. What each radar tracks

| | Speed radar (OPS243-A) | Angle radar (TI IWR6843LEVM) |
| --- | --- | --- |
| Ball | Speed, and the spin wobble in the echo | Distance, launch angle and launch direction as it leaves |
| Club | Club head speed | Club head distance and path just before impact |
| Extra job | None | Senses the swing and triggers the recording |
| Records | About 0.14 seconds around impact | About 0.07 seconds around impact, 12 to 18 snapshots |
| Can't do | Distance or direction. It has one receiver | Sharp up/down angles near the ground, because echoes also bounce off the floor |

Neither radar follows the ball down the range. They see only the first few yards of flight, so carry is calculated.

## 2. What the cameras do

Two OV9281 cameras, one on each side of the screen, with infrared lights. Two picture sizes matter:

| Picture size | Speed OpenFlight measured, one camera | View at the ball | Use |
| --- | --- | --- | --- |
| 640 × 400 | About 288 a second | About 34 × 21 in | Setup and first tests |
| 640 × 200 | About 536 a second | About 34 × 11 in | Main mode. Aim for 500 |

The faster mode crops the top and bottom of the picture. It isn't overclocking or zooming, and each pixel still covers about 1.3 mm. It needs OpenFlight's camera driver. The ball and club head stay in the shorter view long enough by our geometry. A 320 × 200 mode exists, but it is only a little faster and half as wide. Nobody has measured two cameras at 500 on one Pi, so test that early.

- **Before the shot:** find the ball and check that it is in the hitting area.
- **Before impact:** see the club head in about 5 to 7 pictures at 300 a second, or 7 to 10 at 500, for club path and attack angle.
- **After impact:** see the ball in about 3 to 8 pictures, for launch angle and direction.
- **Correct the radar:** replace or adjust the angle radar's up/down angle, which is its weak spot.
- **Impact spot (experimental):** outline the club head and work out where the ball met the face. See section 5.
- **Confirm a real shot:** if the ball is still there, it was a practice swing.

**What they can't do well**

- **Judge distance.** From behind the ball, the two cameras are only about 10° apart, so distance comes from the angle radar.
- **See the club face.** It points away from the cameras, so face angle is calculated.
- **Work in poor light.** Without a clear picture, the unit falls back to radar only.

**The 90° setup** (one camera behind the ball, one beside it) gives very good 3D. It doesn't fit in one box, so we use it only as a test to check our unit's accuracy.

## 3. How we sync them

The goal is to know where the ball and club were, on every sensor, at the same moment. Timing matters: in one thousandth of a second (1 ms), a 100 mph club moves 1.8 in and a 160 mph ball moves 2.8 in.

**During the shot**

1. Both radars and both cameras record all the time, keeping only the last moment.
2. The angle radar sees the club arrive and tells the Pi.
3. The Pi tells the speed radar and both cameras to save what they have, including a little after impact.
4. The Pi reads everything back. The angle radar's full recording takes about 7 to 9 seconds.

**After the shot, lining it up**

1. **One clock.** Convert every sensor's times to the Pi's clock. Each picture has its own time stamp.
2. **Use impact as the shared mark.** The trigger message alone isn't exact enough. OpenFlight's logged times for it scatter by about 3.6 ms. Every sensor can find impact in its own data, so we line them up there.
3. **Fill in between.** The sensors don't record at the same moments, so we work out the radar's distance at the exact time of each picture.
4. **Fine-tune.** Shift the times slightly until the radar's path and the cameras' path agree best.

**Area of interest.** The radar's distance and direction are turned into a spot in the picture, and only a small box around that spot is searched. If the ball isn't there, the box gets wider. Because the radar data arrives late, this runs on saved pictures, not live.

**The two cameras with each other: hardware sync comes first**

- **Wire both cameras' trigger inputs to one Pi pin**, plus ground. Pin 26 is free. Check the camera board's trigger voltage before connecting it.
- **Don't trigger every single picture.** The sensor needs about 2.6 ms to wake up for each trigger. From its data sheet, that limits us to roughly 170 pictures a second at 640 × 400, or 220 at 640 × 200.
- **Trigger a burst instead.** One pulse starts both cameras together, and each then takes a long run of pictures at full speed. The sensor has a setting for this, but the driver is fixed at one picture per pulse, so it needs a small change. This is untested.
- **Backup: software sync.** Raspberry Pi's camera software can keep two cameras within "several tens of microseconds" with no wiring. It has to run a little below top speed, and we haven't found a test at 500.
- **Always keep the time stamps.** In our simulation of the club head, cameras running freely with correct time stamps did as well as synced ones. Being 1 ms off without knowing it added about 1 mm of error. So sync mainly protects us from hidden timing errors.
- **Check it** by filming one blinking LED with both cameras.

**One-time setup**

- Photograph a printed checkerboard to correct each lens and find where the cameras sit relative to each other.
- Put a target the radar and cameras can both see at several known spots, and match radar positions to picture positions.
- Use the tilt sensor to correct for the unit not being level, each session.

## 4. What we measure and what we calculate

**Measured** means a sensor sees it. **Calculated** means we work it out from measured numbers. Errors are average differences from a reference launch monitor.

### Measured

| Number | Main source | Backup or check | Expected error |
| --- | --- | --- | --- |
| Ball speed | Speed radar | Angle radar | About 0.5%, OpenFlight's figure |
| Club speed | Speed radar | Angle radar | Not known yet |
| Launch angle | Angle radar, corrected by cameras | Either one alone | 0.9° irons, 1.3° driver, OpenFlight radar tests |
| Launch direction | Angle radar and cameras | Either one alone | 0.8 to 1°, OpenFlight tests |
| Club path | Cameras and angle radar | Either one alone | 1 to 2°, our estimate |
| Attack angle | Cameras, with speed from the radar | None yet | 1 to 2°, our estimate |
| Spin rate, some shots | Speed radar with RCT balls | None yet | About 1% when it locks on, but only 11 of 61 shots in OpenFlight's test |

### Calculated

| Number | Worked out from | How far to trust it |
| --- | --- | --- |
| Smash factor | Ball speed ÷ club speed | Good, once club speed is checked |
| Face angle | Launch direction, club path and impact spot | 1 to 1.7° in our simulation, which didn't use impact spot. Off-center hits are worse |
| Face to path | Face angle minus club path | Same as face angle |
| Impact spot, heel to toe | Both cameras and the angle radar | Experimental. About ±5 mm is our goal, not a tested figure |
| Impact spot, high to low | Same, using the bottom edge of the head | Experimental and less certain. Try it on driver first |
| Dynamic loft | Launch angle and attack angle | Rough until tuned |
| Low point | Attack angle and swing plane | Within 1 to 2 in, our estimate |
| Spin axis | Face angle and club path | Estimate only |
| Spin rate, when the radar misses it | Speed, launch and club type | Estimate only |
| Carry, total, height, curve, landing angle | Speed, launch, direction and spin, at standard weather | Depends mostly on spin |

The screen should mark every estimated number as "estimated".

### Not possible with these parts

- **Seeing the face directly:** both cameras are behind the club.
- **Measured spin axis:** this needs receivers spread farther apart.
- **Tracking the full flight:** this would need the long-range radar later.

## 5. How to get impact spot and face angle

**Start from OpenFlight's code.** A public test branch has [experimental impact spot code](https://github.com/open-flight/openflight/blob/integration/fusion-2026-11-17/docs/camera/impact-location.md) that finds the ball, the club head outline and the moment of impact. OpenFlight labels it unproven. It was tried on 8 shots with marked faces and couldn't read any of them, mostly because of bad light or no radar distance.

| What we keep | What we add |
| --- | --- |
| Finding the ball and the moment it leaves | A second camera |
| Club head outline, and splitting off the shaft | One 3D path from both cameras and the radar |
| Average face sizes for each club type | Our lens and camera positions |
| Refusing a shot it can't read, and giving an error range | Faster 640 × 200 pictures |

**Impact spot, step by step**

1. Before the swing, save the ball's exact position. Its known width, 42.7 mm, checks the scale.
2. In each picture before impact, find the club head's outline and leave out the shaft.
3. Mark the toe end and the bottom edge. OpenFlight measures from the toe, because the heel end blends into the shaft.
4. **Fit one 3D path using both cameras and the radar together.** This uses the stereo geometry instead of averaging two separate answers.
5. Follow that path to the moment of impact, because impact usually falls between two pictures.
6. Compare the ball with the center of the face. That gives heel or toe, and high or low.
7. Correct each club once, using foot spray on the face to show the true spot.

**Why stereo needs the radar.** Our cameras are only about 10° apart as seen from the ball, so stereo alone judges distance poorly. The radar's distance and speed fix that. This is our own simulation of one point on the club head, with made-up but reasonable errors:

| Method | Sideways error | Up/down error |
| --- | --- | --- |
| Each camera alone with radar, then averaged, 300 a second | 2.3 mm | 3.5 mm |
| Stereo without radar, 300 a second | 3.5 mm | 10 mm |
| **Both cameras and radar together, 300 a second** | **2.2 mm** | **2.5 mm** |
| **Both cameras and radar together, 500 a second** | **1.6 mm** | **1.9 mm** |

Real errors will be larger. The simulation leaves out poor outlines, bad light and not knowing the exact face center, which OpenFlight puts at 3 to 4 mm by itself. Our goal stays about ±5 mm.

**Face angle**

1. Don't read it from the outline. In one contributor's test, turning the face 5° didn't change the outline's width at all.
2. Calculate it from launch direction and club path, because the ball starts mostly where the face points.
3. Correct it with the impact spot. A driver face is curved, so a hit 10 mm toward the toe leaves from a spot that points about 2° farther out.
4. Tune it for each type of club against the TrackMan 4.

**Why our cameras have a better chance**

| | Contributor's test | Our plan |
| --- | --- | --- |
| Cameras | One, 2.8 mm lens | Two, 8 mm lenses |
| Distance to ball | 5.2 ft | 6 ft |
| One pixel at the ball | 3.4 mm | About 1.3 mm |
| Club head width | About 32 pixels | About 80 pixels |
| Pictures a second | 468 | 300 to 500 |

Light matters most. Bad light was behind most of the shots OpenFlight couldn't read.

## 6. Order to build it

1. Speed radar alone: ball and club speed.
2. Angle radar alone: trigger, launch angle and direction.
3. One camera: find the ball and club in saved pictures.
4. Line up the times using impact.
5. Second camera, with hardware sync tested at 500 pictures a second: club path and attack angle.
6. Area of interest, then camera correction of launch angle.
7. Impact spot, starting from OpenFlight's code, then the corrected face angle.
8. Tune against the TrackMan 4, with the 90° camera test as a second check.
9. Spin last, because it is the least certain.

## Sources

- [OpenFlight camera guide](https://github.com/open-flight/openflight/blob/feat/iwr-self-trigger/docs/camera/README.md) and [change log](https://github.com/open-flight/openflight/blob/feat/iwr-self-trigger/docs/changelog.md): recording, triggering, delays
- [OpenFlight launch angle tests](https://github.com/open-flight/openflight/blob/main/docs/how-it-works/launch-angle.md) and [spin tests](https://github.com/open-flight/openflight/blob/main/docs/development/spin-replay.md)
- [Impact spot and face angle report](https://github.com/HarjotDhanota/openflight/blob/feat/clubpose-fit/docs/clubface-impact-location-report.md) by an OpenFlight contributor: one camera, 21 shots, no confirmed accuracy
- [OpenFlight impact spot notes](https://github.com/open-flight/openflight/blob/integration/fusion-2026-11-17/docs/camera/impact-location.md): experimental, 0 of 8 marked shots read
- [Raspberry Pi camera sync](https://github.com/raspberrypi/documentation/blob/master/documentation/asciidoc/accessories/camera/rpicam-apps-multicam.adoc) and the [OV9281 data sheet](https://dl.dragonwake.com/download/camera/OV9281/OV9281-Preliminary-Specification-CSP5_Version-1-1_Omnivision.pdf): trigger and sync limits
- Coleman's November 7 post of work from the OpenFlight Discord: club head outlines and heel/toe offsets
- [InnoMaker camera setup](https://github.com/INNO-MAKER/CAM-OV9281RAW-V2/blob/main/readme.md): trigger mode
- FlightScope patents [US 10,338,209](https://patents.google.com/patent/US10338209B2/en) (radar and camera together) and [US 9,868,044](https://patents.google.com/patent/US9868044B2/en) (spin rate)
- Our own plan, `from-scratch-plan-dec25.md`: picture counts, simulations and estimates
