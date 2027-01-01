# Launch monitor software plan
## Two short-range radars, two synchronized cameras and an optional flight radar

**Decision** — Build the launch monitor around OpenFlight. Keep both 8 mm cameras aimed at the same impact zone and expose them together. Give the TI radar first responsibility for detecting a shot, the OPS radar for speed, and the cameras for verifying contact and reconstructing club motion. Add the third radar as an independent outdoor tracker. Stage 1 must work with that board unplugged.

**Status** — Engineering plan for an unbuilt prototype. The accuracy and timing targets below are proposed acceptance tests. The custom radar has simulation results only. The goal is coaching without club stickers, with a clear reason whenever a number is missing.

[Sensors](#1-sensor-assignments) · [OpenFlight](#2-what-to-reuse-from-openflight) · [Calibration](#3-calibrate-the-assembled-unit) · [Timing](#4-synchronization-and-shot-capture) · [Fusion](#5-combine-the-measurements) · [Outdoor flight](#6-stage-2-independent-outdoor-flight) · [Metrics](#7-coaching-metrics-and-evidence) · [Tests](#8-build-sequence-and-pass-criteria)

### What the golfer should see

| When | Display | Rule |
|---|---|---|
| Before a swing | Ready, ball position, aim line, lighting and active sensors | Show which features are available before the golfer swings. |
| After contact | Ball speed, club speed, smash, vertical launch and start direction | Publish each valid field as soon as it clears its checks. Flag radial-only readings. |
| After camera processing | Path, attack angle, face-to-path, strike diagram and slow motion | Add validated fields to the same shot. Hide unverified values in coaching mode. |
| Outdoors with radar 3 | Live flight trace, last detection, gaps, carry and lateral finish | Solid points for observations, dashed line for predictions. Mark the first bounce separately. |

**The first decision to test** is whether the second camera improves club path and attack angle on the same swings. Two rear views still have limited visibility of the face. Face angle, strike height and spin axis each need a separate validation test.

## 1. Sensor assignments

Camera names follow the wiring sheet in the full plan, page 31. Confirm each by covering one lens at boot during commissioning. Bind its hardware path and calibration ID so a change in enumeration cannot swap the two views.

| Source | Primary job | Secondary job | Limits |
|---|---|---|---|
| **R1 · OPS243-A-CW-RP** · 24 GHz · UART | Save complex I/Q samples. Track the approaching club and the departing ball as separate Doppler traces. Estimate their line-of-sight speeds near contact. | Supply speed constraints for the camera fits. Search the ball signal for spin modulation. | Cannot identify lateral angle or independent distance. The strongest club reflection can move across the head. |
| **R2 · TI IWR6843LEVM** · 60–64 GHz · USB | Watch the tee region for a candidate shot. Fit the ball’s early range and elevation changes for vertical launch. | Estimate horizontal launch after azimuth calibration. Check approximate ball position, club path and shot identity. | Short capture window. Ground reflections, range ambiguity and the user’s custom mount can bias results. |
| **C1 · right OV9281** · CAM/DISP 1 | Own OpenFlight’s primary view. Locate the resting ball, detect departure, check start direction and provide a fallback event. | Track head silhouette, shaft, hosel and early ball centers. Save replay. | One view alone has weak depth information. |
| **C2 · left OV9281** · CAM/DISP 0 | Capture the same frames from the opposite side. Recover depth and reduce occlusion with C1. | Independently detect the ball and club. Check C1’s identities and provide a second replay. | If synchronization fails, keep the recording and disable moving stereo. |
| **R3 · custom 10.525 GHz v0.2 update 5** · dedicated Pico 2 → Pi | Independently acquire slant range and radial velocity outdoors. Estimate azimuth and elevation with four receivers. | Extend the measured track, constrain curvature, estimate landing and check the launch prediction. | No hardware results. A distance lock alone cannot establish 3D flight or landing. |
| **LIS3DH + motor controller** | Level roll and reach calibrated pitch. Log orientation and motion. | Invalidate setup after a bump. | Gravity gives no target-line heading. |

**Do not alternate the cameras.** At 288 fps a 50 m/s club travels about 174 mm between frames. Alternating the cameras by half a frame puts their views about 87 mm apart in the swing. Simultaneous views permit triangulation. Keep both cameras on impact until a separate spin experiment shows a measurable benefit.

## 2. What to reuse from OpenFlight

Use three pinned builds for comparison. Save the exact Git commit, firmware checksum, Pi image, camera driver and configuration with every session.

1. **Reference build.** Use [OpenFlight main](https://github.com/open-flight/openflight) for the device drivers, OPS rolling buffer, TI processing, session logs, kiosk and replay. Its [standard wiring](https://open-flight.github.io/openflight/iwr6843/wiring/) uses an impact sound detector. Use its recorded sessions as a control if no microphone is fitted.
2. **Fusion development build.** Start with [OpenFlight’s fusion integration guide](https://github.com/open-flight/openflight/blob/integration/fusion-2026-11-17/docs/development/fusion-integration.md). Run its recorded tests for calibrated aim, range, speed, fallback and full-shot replay. Reuse the one-camera solution as the baseline for C1. Replace its reference lens and enclosure files with ours. Record the actual calibration loaded and reject silent fallback to nominal optics for stereo.
3. **Microphone-free build.** [OpenFlight identifies the TI self-trigger as experimental](https://open-flight.github.io/openflight/development/help-needed/). Test the matching host and firmware from `feat/iwr-self-trigger` separately. Confirm which event freezes the OPS, what remains in the TI buffer and whether camera capture receives the same shot ID. Port the verified trigger adapter into the fusion build behind a configuration switch. Do not assume that the branches work together unchanged.

Keep one owner per hardware interface. Extend the existing capture path with a C2 worker and one event distributor. Avoid a second process opening C1, reading the same serial port or taking over the same GPIO.

| Software area | Reuse or implement |
|---|---|
| Setup and aim | Extend `unit_frame.py`, `surface_height.py` and `camera/target_line.py`. Add rig, lens-pair and per-club calibration files. |
| Capture | Keep `rolling_buffer/` and `iwr6843/`. Add a clock mapper, trigger adapter, C2 ring and capture manifest. |
| Reconstruction | Extend `camera/` with stereo matching, independent ball localization, head tracking and a contact-time fit. Keep the single-camera outputs for comparison. |
| Metrics and UI | Extend `shot_models.py` and `shot_metrics.py`. Keep one shot record for the touchscreen, phone, CSV and simulator. |
| Repeatable tests | Extend `full_shot_replay.py` and `scripts/analysis/replay_raw_fusion.py` to read both cameras, events and optional R3 samples. |
| Outdoor tracking | New isolated flight service and Pico firmware. The launch pipeline must never wait on R3. |

## 3. Calibrate the assembled unit

1. **Level and aim.** Deploy and lock the rear support. Home both feet, adjust common travel for pitch and differential travel for roll. Target the designed lean of about 10° and zero roll within ±0.2° for two seconds. Stop motor movement before arming. Measure individual radar boresights after leveling. Confirm aim with a stick on the ground and an overlay. A 1° heading error shifts a 250 m shot about 4.4 m sideways.
2. **Establish one coordinate system.** Use metres, seconds and radians internally. Place the shot origin at the resting ball center. Positive X is right looking downrange, Y is along the target, Z is up. Store the ground or mat height separately. Transform every sensor from its own physical origin into this frame. Apply target yaw once. Apply handedness only to club labels and golfer-relative interpretations.
3. **Survey the setup.** Start about 6 ft (1.83 m) behind the ball with at least 9 ft (2.74 m) from ball to net. Measure antenna-to-ball and antenna-to-net distances separately, plus heights, lateral offsets and actual ball position. The TI antenna sits off center. Follow the [TI mounting guide](https://github.com/open-flight/openflight/blob/main/docs/iwr6843/mounting.md) and calibrate azimuth with a known reflector. Do not enter ball-to-net distance as radar-to-net.
4. **Calibrate the lenses.** Start with the nominal 314 mm baseline. Use a printed checkerboard or ChArUco target across multiple depths, angles and heights through the installed windows. Save distortion, intrinsics and relative pose for each actual crop, lens, focus and resolution. Use [OpenCV stereo calibration and triangulation](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html). Validate on a separate measured grid in the strike zone. Initial goals are under 0.5 px RMS reprojection error and under 5 mm depth error for static targets. Measure moving error separately.
5. **Check scale.** If a 42.67 mm ball spans 30 pixels at 1.83 m, the image scale is about 1.42 mm/pixel. With a 314 mm baseline, one pixel of disparity error corresponds to roughly 8.3 mm depth error near the tee. This first-order estimate shows why subpixel fitting matters. Measure actual ball size, retune OpenFlight’s detector thresholds and test the upper and lower tee positions.
6. **Register each club.** Save club ID, hand, head width and height, face center, loft, hosel-to-face offset and reference silhouettes at known poses. Add curvature for woods. A club category template is a fallback for research. Keep its uncertainty visible. Validate lighting and position before each session, following the [FlightScope setup example](https://youtu.be/Jg39LTOSXqo?t=786) and [per-club adjustments](https://youtu.be/Jg39LTOSXqo?t=2883).

Repeat the calibration checks after moving a mount, changing a cover, refocusing or changing the camera mode. Recheck level, aim and ball position whenever the unit moves.

## 4. Synchronization and shot capture

**Three separate operations matter.** Synchronize camera exposures continuously, save the sensor buffers promptly, then estimate the physical instant of contact from the observations.

### Camera cadence and exposure

| Test mode | Two-camera image payload | Purpose |
|---|---:|---|
| 640 × 400 at 288 fps, 8-bit | 147.5 MB/s | First choice for detail and field of view |
| 640 × 200 at 450 fps, 8-bit | 115.2 MB/s | Test a shorter vertical crop if the full approach remains visible |
| 320 × 200 at 450 fps, 8-bit | 57.6 MB/s | Lower bandwidth test if detection and framing hold up |

These are requested test modes and packed image bytes only. [OpenFlight’s camera tests](https://github.com/open-flight/openflight/blob/main/docs/camera/README.md) report single-camera results. The [InnoMaker trigger example](https://github.com/INNO-MAKER/CAM-OV9281RAW-V2#5camera-trigger-mode) does not establish high-speed dual operation. Check the driver, sensor revision and trigger input compatibility before relying on it. Dual 500 fps is an experiment.

- Prefer a common periodic hardware pulse train to both cameras from a timing controller, with frame counters and a recorded reference edge. Verify input levels and the driver’s supported mode first. The camera trigger is continuous while armed. A shot event only selects a clip.
- Lock exposure and gain after setup. Test 20, 40 and 80 µs in daylight and indoors with both IR rings already active while armed. At 50 m/s these span 1, 2 and 4 mm of travel. Judge blur, saturation, glare and head contrast through the actual windows. A high frame rate alone cannot freeze motion.
- Use a pulsed optical timing target visible in both images. Sweep the pulse phase, compare exposure midpoints cold and warm, and repeat under full Pi load. Start with a **20 µs maximum accepted pair skew including uncertainty** for club pose. That is 1 mm at 50 m/s. Tighten to 12.5 µs for a 1 mm timing allowance at 80 m/s. Reject unmatched frames. [Pi software synchronization](https://www.raspberrypi.com/documentation/accessories/camera-software.html#software-camera-synchronisation) must pass the same test.

### Put every observation on the same clock

Use Pi boot-time nanoseconds as the session timeline. Retain device ticks, sample or frame sequence, acquisition interval, receive time, clock epoch and timing uncertainty. Fit `host_time = offset + scale × device_ticks` from repeated common events. Test on separate events, monitor drift and reset after a reconnect. A USB callback reflects transport latency.

| Stream | Time reference | Check |
|---|---|---|
| C1 and C2 | [Picamera2 SensorTimestamp](https://pip-assets.raspberrypi.com/categories/659-raspberry-pi-high-quality-camera/documents/RP-008156-DS-7-picamera2-manual.pdf#page=39), actual exposure and calibrated sensor delay | For first-pixel readout timestamps start with timestamp minus half the exposure, then verify optical offset. Pair nearest exposure centers one-to-one. |
| OPS | First sample, trigger timestamp and sample index at actual rate | Compare a known edge with the saved trigger index. Check buffer split, missing samples and re-arm. |
| TI | Frame and chirp indices, actual profile, trigger frame and device ticks when available | Calibrate USB delay separately. If time is only known to a frame, retain the interval and use a trajectory constraint. |
| R3 | ADC sample counter, clock rate, hop boundaries and hardware timing marks | Date each observation at its integration midpoint. Store publication time separately. |

For cross-sensor timing, repeatedly move a visible radar reflector through a known plane with an optical gate timestamped by the controller. Compare predicted crossing times from each sensor against the gate. Check both directions. Reject contact-level cross-sensor fits if measured timing error exceeds their motion budget. A 1 ms uncertainty represents 50 mm at club speed.

### Trigger and buffer sequence

```text
START → LEVEL → CALIBRATE → ARM → CANDIDATE → VERIFY → SOLVE → PUBLISH → REARM
                                    │            │
                                    │            └─ practice / ambiguous → log reason
                                    └─ optional R3 stream continues through landing
```

1. Keep around 300 ms of recent images in RAM per camera. Retain at least 150 ms before and 75 ms after contact when possible. At full resolution a 300 ms two-camera ring uses about 44 MB before padding, driver buffers and copies.
2. On the first TI event or a high-confidence C1 departure, allocate one shot ID and immediately request retention of **both** radar buffers and both camera clips. Merge duplicate events from that swing. Test whether the TI firmware permits an external dump in self-trigger mode. A camera fallback that can save only video has not rescued the radar shot.
3. Verify the OPS freeze path independently. [OmniPreSense AN-027](https://omnipresense.com/wp-content/uploads/2025/06/AN-027-A_Rolling-Buffer.pdf) documents a command or hardware trigger. Use a single configured trigger owner. A TI USB notification by itself does not freeze the OPS. Measure actual event-to-freeze latency before enabling this route.
4. At [30 ksample/s with a 4,096-sample OPS buffer](https://open-flight.github.io/openflight/how-it-works/rolling-buffer/), a 16/32 split retains about 68.3 ms on each side of the trigger. To keep 40 ms of approach, the freeze must occur within roughly 28 ms after contact, allowing extra margin for jitter and block boundaries. A 12/32 split leaves only about 11 ms of delay budget. Start balanced. Verify the TI window independently.
5. Check the ball was stationary, then moved along a plausible outgoing path. Temporary disappearance behind the club is insufficient. If the ball remains in place, reject the practice swing. If both cameras fail but both radars show a credible departing ball, save a radar-only shot with reduced confidence. Keep ambiguous attempts out of coaching averages.
6. Bracket contact between the last stationary and first moving evidence. Fit ball travel backward and club motion forward to refine contact time with uncertainty. Preserve the bracket if the views disagree. Verify each device has re-armed before showing Ready.

## 5. Combine the measurements

### A. Find the correct ball and club

Detect the stationary ball separately in both views. Triangulate it and compare its predicted TI slant range with an independently detected TI launch point. Record disagreement before using either result as a search constraint. A detector forced to find a ball of the predicted size cannot independently verify that size.

Use the approximate radar time, direction and speed to narrow the image search. Keep an unconstrained visual detection pass for comparison. Split the moving foreground into ball, head, shaft and debris. Require a plausible track originating at the tee. The [radar and camera reference](https://patents.google.com/patent/US10338209B2/en) describes using each sensor to identify the corresponding object in the other.

| Feature to track | How to use it |
|---|---|
| Resting ball center, rim and top cap | Localize the ball and bracket departure through partial occlusion. |
| Departing ball center and radius in each frame | Estimate 3D launch trajectory and reject reflections, debris and net rebound. |
| Head outline, toe, heel, sole and crown or topline | Fit club-specific geometry. The visible silhouette changes between views, so avoid matching arbitrary outline pixels as the same physical point. |
| Hosel, ferrule and visible shaft centerline | Constrain head orientation, shaft lean and lie when visible. The shaft alone cannot establish face rotation. |
| TI ball and club range tracks, OPS Doppler ridges | Associate the correct object, constrain speed and check angular motion. |
| R3 range, Doppler and receiver-phase direction | Continue the ball track after it leaves the impact cameras. |

### B. Solve launch

Fit a short 3D trajectory through the ball observations starting at the measured resting position. Use a robust weighted least-squares fit for the initial position, velocity and contact time. Allow gravity and, where the data support it, early deceleration. Cut the fit before net contact, clipping or rebound.

- Project each candidate trajectory into each camera at its own exposure time. Compare predicted and observed pixel centers. Use stereo points for initialization. Counting those points and the same pixels twice would overstate confidence.
- Predict each radar’s slant range and radial velocity from its own antenna position. For a stationary radar, `v_radial = dot(v, unit_vector_from_radar_to_ball)`. Compare OPS with this prediction. Use native TI range and angle observations where available. If only a solved TI launch angle is available, use that summary once.
- Weight observations by measured timing, calibration error, image quality and radar noise. Fit independent camera-only and radar-only solutions first. If they disagree by more than three combined standard deviations, log the conflict, inspect residuals and use a separately qualified fallback or withhold the affected metric.
- Return ball speed as the length of the 3D velocity vector, horizontal launch as `atan2(vx, vy)` and vertical launch as `atan2(vz, hypot(vx, vy))`. A radial speed alone is still useful under its own name. Avoid a second cosine correction if OpenFlight already corrected the speed.

### C. Solve club delivery

Fit the moving club model to both views over the last usable approach frames. Start with at least four good paired positions and a well-constrained final position close to contact. Use the OPS speed trace as a soft constraint and the independent TI club track as a check. A radar reflection can shift from heel to toe. Reject a bad association rather than forcing the head to match it.

Fit a smooth pre-impact 3D arc and differentiate it at contact. Keep post-impact motion separate because the collision changes speed and orientation. Evaluate speed, path and attack at one consistent head reference. [TrackMan’s definitions](https://www.trackman.com/blog/club-data-definitions) use the geometric center for these metrics. Measuring the toe or face center instead can create systematic differences, especially with drivers.

- **Path and attack** use the same horizontal and elevation formulas as launch, applied to club velocity. Compare against the TI estimate when available.
- **Low point** comes from a fitted arc with a credible vertical minimum. Report distance before or after impact. Withhold it when the inferred minimum moves substantially under small timing or shape changes.
- **Face angle and dynamic loft** have two independent research routes. First use a calibrated head pose and known face normal. Separately invert an impact model using launch, club motion, club type and qualified spin when available. Keep model output labeled estimated. Never feed an inferred face angle back into the same path or launch solver as independent evidence. Off-center impact, bulge, roll and friction make the inverse solution ambiguous.
- **Strike location** uses the known ball center, estimated contact time and fitted face surface. Find the first pose where the surface is one ball radius from the center. Express that contact in face coordinates, positive toward the toe and up. Propagate timing, pose, loft and club-dimension uncertainty. If only heel versus toe is reliable, display that zone and leave height blank.
- Compare with [OpenFlight’s experimental impact implementation](https://github.com/open-flight/openflight/blob/integration/fusion-2026-11-17/docs/camera/impact-location.md). FlightScope [demonstrates stickerless tracking](https://youtu.be/Jg39LTOSXqo?t=2011) and [explains the camera dependency](https://youtu.be/Jg39LTOSXqo?t=2967). That demonstration does not establish accuracy for our optics.

### D. Spin and simulated flight

Use OPS ball-only I/Q between departure and the earlier of signal loss or net impact. Track and remove the changing Doppler carrier, then test sideband spacing, harmonics and stability across subwindows. Reject unresolved half-speed and double-speed candidates. Test RCT, ordinary premium and range balls separately.

At 75 m/s downrange, 9 ft to the net provides about 37 ms. A 2,500 rpm ball turns only about 1.5 times in that window. The [OpenFlight spin replay](https://open-flight.github.io/openflight/development/spin-replay/) accepted 11 of 61 shots with one high-confidence setting. Report coverage along with error. Extra camera frames cannot extend the physical flight window.

A spin magnitude does not establish the axis. Treat a collision-model axis as estimated. Outdoors, fit effective curvature from R3 observations and compare with the predicted axis under known wind. Keep wind, aerodynamic lift and spin uncertainty separate. Never use model-generated spin to validate the model that produced it.

For Stage 1, integrate gravity, drag and lift with documented ball and atmosphere settings. Show conditional flight ranges when spin is uncertain. Suppress precise curve and carry-side predictions when axis is unknown. Save simulated and observed flight separately so Stage 2 can grade Stage 1 on the same shot.

## 6. Stage 2 independent outdoor flight

The source package is `radar_complete_v0p2.zip`, update 5. Its `sim/range/` code is a reference implementation. The Pico acquisition firmware and Pi stream reader still need to be built. The short-range system should publish a shot even if R3 never acquires it.

1. **Arm before the swing.** Verify that the antenna is clear of the display and require a working screen-position interlock before enabling R3. Log actual antenna height, pitch, cover and terrain. Replace the simulation’s 0.15 m height default with the measured phase-center height. Keep this optional service disabled indoors.
2. **Capture coherently.** A dedicated Pico 2 reads the [ADS131M08](https://www.ti.com/product/ADS131M08) as four simultaneous I/Q pairs. Start at the simulator’s 16 ksample/s per channel. Eight packed 24-bit channels require 384 kB/s before framing. Stream blocks to the Pi over one verified interface, initially SPI or USB. Include sequence, sample index, tone, valid-sample mask, timing pulse, overload, temperature and checksum. Detect packet loss.
3. **Reproduce the waveform.** Start from `blind.py` with 10.525 GHz plus offsets of 0, 0.35, 1.6 and 4 MHz. Log the actual shuffled dwell schedule. The simulator uses 9–14 ms dwell times and blanks 3.35 ms after switching. Verify settling, gain and differential phase per tone and receiver with known delays before trusting range.
4. **Prove independent distance.** Run `flight.py` in blind mode with no tee distance, launch speed, camera trajectory or known landing supplied to the solver. Resolve competing phase-distance solutions across four tones and successive looks. The first usable look can provide speed only. Keep distance null until a unique solution survives. Test wrong-interval locks with known targets across multiple distances.
5. **Associate with the launch shot.** In parallel, propagate the Stage 1 launch state with uncertainty. At the time of each R3 observation compare predicted range, radial speed and direction with available independent measurements. Require multiple consistent looks before accepting identity. Keep the blind solution and the assisted solution in separate records. Transform the simulator’s radar-relative coordinates into the surveyed ball frame before comparing. Verify the lateral sign with a known rightward shot. A launch-seeded estimate cannot prove blind ranging.
6. **Track and recover.** Begin with 250 ms windows dated to their centers, 125 ms before window end. Use `follow.py` to test 0.5–1 s integration for weak returns. Avoid treating overlapping looks as independent. Use a delayed-update filter or refit the recent trajectory at measurement time, then propagate forward. Reject spurious locks and require fresh evidence after a gap. Store independent, assisted and prediction-only intervals distinctly.
7. **Score landing.** Fit `landing.py` against the measured ground plane or surveyed slope. Continue recording through bounce. Require observed descent, a ground-consistent change of motion and a credible post-bounce track before reporting observed first contact. Otherwise publish predicted landing with uncertainty. Carry is horizontal distance from the original ball to first contact. Radar slant range, target-line advance and lateral offset are separate fields.

**Important gap** — The design simulation anticipates acquisition around 0.5–1 s after launch. The short radars may stop much earlier. Log the actual gap between the last launch observation and the first valid R3 range. Draw the gap as predicted. The local update 5 review found a median last good range of 284.2 m on selected stressed drives ending near 299.3 m, with a worst final gap of 27.5 m. Those tests scored simulated range and speed. They did not verify continuous 3D flight.

## 7. Coaching metrics and evidence

**Release order**

1. Start with speed, launch angles and replay. Save every valid raw observation.
2. Add stereo path, attack and smash after speed and direction agree on the same reference point.
3. Keep face, impact, spin and their dependent predictions in a research view until each passes its own test.
4. Add outdoor observations and independently scored landing data when R3 is available.

Each row is a capability target. Promote individual fields only after tests on this rig. Keep OpenFlight’s [metric labels and provenance](https://github.com/open-flight/openflight/blob/integration/fusion-2026-11-17/docs/reference/metric-coverage.md). A calculation inherits the limitations of its weakest required input.

| Group | Candidate fields | Evidence and release rule |
|---|---|---|
| Setup | Ball distance, side offset, tee height, roll, pitch, aim, lighting | Stereo, tape, inclinometer and aim reference. Flag entered values. |
| Speed | Ball and club radial speed, corrected ball and club speed, smash factor | R1 + validated directions. Divide matched full speeds for smash. Label a radial ratio separately. |
| Launch | Vertical launch, horizontal launch, initial velocity XYZ | R2 + C1/C2 + R1. Allow independently validated single-source fallbacks. |
| Club delivery | Club path, attack angle, low point, swing direction, vertical swing plane | Stereo + R1/R2. Plane and low point require sufficient arc. Short clips do not establish full-swing tempo. |
| Face | Face to target, face to path, dynamic loft, spin loft, dynamic lie, closure rate | Experimental pose or collision model. Face to path is the wrapped difference. Spin loft is the 3D angle between face normal and club velocity. Lie and closure need reliable orientation over time. |
| Impact | Heel/toe offset, high/low offset, strike zone, strike dispersion | Club-specific face geometry, ball and head pose at contact. Validate horizontal and vertical axes independently. |
| Spin | Total rpm, axis tilt, backspin and lateral component | R1 spin candidate. Axis needs additional evidence. Components require both rate and axis. |
| Flight | Carry, carry side, apex height and distance, hang time, curve, descent angle, landing speed | Stage 1 modeled. Stage 2 observation-supported only where track quality allows. Give each field its own evidence label. |
| Ground | First bounce, roll and total distance | R3 if independently resolved. Otherwise model with stated turf assumptions or leave blank. |
| Teaching | Shot grouping, dispersion ellipse, carry gaps, strike heatmap, path/face tendencies, consistency by club | Aggregate like-for-like evidence. Show sample count, accepted share and spread. Separate measured and estimated sessions. |

### Shot record and replay

Use one immutable capture manifest per attempt, including rejected swings. Append versioned results under the same shot ID. Store sensor configurations, raw clips, I/Q, TI dumps, timing transforms, aim, calibration hashes, club, ball, environment, device status and software versions. Make raw retention configurable on the Pi’s storage. Keep reference-monitor answers outside solver inputs.

Example of a withheld field in the proposed export

```json
{
  "metric": "impact_height_mm",
  "value": null,
  "unit": "mm",
  "status": "not_measured",
  "source": ["C1", "C2"],
  "reason": "contact_time_uncertain",
  "sigma": null,
  "frame": "club_face",
  "eligible_for_coaching": false
}
```

When capture falls behind, stop live video encoding, defer replay and reduce preview work first. Use bounded queues and record drops. Keep sensor acquisition independent of display, analysis and storage. Never replace an unknown measurement with zero or a club average.

## 8. Build sequence and pass criteria

These are proposed prototype gates. They are deliberately separate so failure of one metric does not block the rest of the device.

| Order | Deliverable | Test before moving on |
|---|---|---|
| 0 | Pinned OpenFlight replay baseline | Run the integration guide’s recorded test suite. Verify that missing inputs remain missing and repeated replay gives the same result. |
| 1 | Two radars, no microphone | Detect at least 48/50 real shots and log zero of 30 practice swings. Check every miss and actual pre-impact buffer length. Mean absolute ball-speed error ≤1 mph over 20 paired shots. Vertical launch available on ≥27/30 seven-irons with mean absolute error ≤1°. |
| 2 | C1 and setup checks | Inspect 20 swings across tee heights and lighting. Require usable ball and club evidence on ≥18. Log practice swings, shadows, waggles and multiple balls. |
| 3 | C1 + C2 and full Pi load | Run both radars, cameras, lights, fans and screen for 30 minutes. Start near 288 fps each. Verify the timing target, no missing critical impact frames, no throttling, Pi below 80 °C and ≤10% increase in radar result latency. |
| 4 | Stereo club delivery | Replay the same captures using radar only, radar + C1 and radar + stereo. Compare matched-shot error and availability. Initial targets are ≤2° mean absolute error for path and attack separately over 30 seven-irons with ≥90% coverage. Test driver and wedge separately. |
| 5 | Markerless impact and spin | Compare against independently recorded strike positions from a validation camera or temporary witness marks used only for testing. Target ≤5 mm median and ≤10 mm 90th-percentile error per axis with ≥80% availability. Initial face target ≤2° mean absolute error against an independent reference with ≥80% coverage. For spin, aim for ≥80% coverage, ≤5% median absolute percentage error on full swings and no unresolved half/double locks. Score by ball type. |
| 6 | Blind coaching test | Tune on 100 shots, freeze settings, then test 50 unseen shots across clubs. Repeat in sun and shade. Compare covers on/off and test reference-radar interference. Report bias, median, 90th-percentile error, misses and false positives per metric. |
| 7 | R3 bench and outdoor validation | Establish blind ranging first. Survey actual landing positions. Test short irons through long drives. Report first lock, last observation, longest gap, final gap, wrong locks, 3D errors and observed-landing share. Include short and failed tracks. |

**First coding task** — Build the replay harness and timing diagnostics before writing a new face or spin algorithm. For every shot, produce a combined timeline showing the radar windows, camera exposures, estimated contact interval and missed frames. That will distinguish a sensor limitation from a capture or algorithm problem.

### Project references

- `launch-monitor-full-plan.pdf`, pp. 2–3, 21, 25–31 and 34, plus `launch-monitor-now.step` for installed sensor identities. Recheck the nominal mounting measurements on the physical unit.
- `Launch-monitor-assembly-review.md` and `OpenFlight-dual/README.md` for geometry, timing and synthetic capture checks. Earlier case dimensions and camera spacing are superseded.
- `radar_complete_v0p2.zip`, especially `START_HERE.md`, `schematics/boards.py` and `sim/range/{blind,flight,follow,landing}.py`. The local `Radar-v02-update5-review.md` and companion CSV document the stressed simulations.
- [OpenFlight camera timing tests](https://github.com/open-flight/openflight/blob/integration/fusion-2026-11-17/docs/camera/timing-validation.md) and [Raspberry Pi 5 interfaces](https://www.raspberrypi.com/products/raspberry-pi-5/). Available connectors alone cannot establish throughput or synchronization.
