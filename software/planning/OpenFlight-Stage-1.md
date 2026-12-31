# LM 01 · Auto-leveling OpenFlight

**Build the first working unit around [OpenFlight](https://github.com/open-flight/openflight).** Keep its tracking software, calibration, replay and browser interface. Add automatic leveling before capture and keep the center bay empty for a future off-the-shelf flight radar.

This is the integration plan for the next revision. Revision F (not in this repository) remains the packaging reference. Its CAD has not been changed or tested on hardware.

## Stage 1 hardware

| Function | Build decision |
| --- | --- |
| Tracking | Keep the 8 GB Pi 5, non-Wi-Fi OPS243-A for speed and spin estimation, and TI IWR6843LEVM for launch angles and club tracking. Use [OpenFlight Layout A](https://github.com/open-flight/openflight/blob/main/docs/get-started/parts.md) with OPS on UART and TI on USB. Flash [OpenFlight's TI firmware](https://github.com/open-flight/openflight/blob/main/docs/iwr6843/index.md). |
| Impact | Add the [SparkFun SEN-14262](https://github.com/open-flight/openflight/blob/main/docs/build/sound-trigger.md). Its gate triggers both OPS HOST_INT and Pi BCM17. This replaces the proposed camera-only trigger. For a solder-free build, source the board with headers and the R17 resistor fitted. Availability is unconfirmed. |
| Cameras | Keep both OV9281 positions and removable IR rings. Start with one active camera on the TI side using the [OpenFlight camera driver and alignment preview](https://github.com/open-flight/openflight/blob/main/docs/camera/README.md). Add synchronized stereo as a separate test after the baseline works. |
| Leveling | Replace the ADXL345 with the [LIS3DH STEMMA QT breakout](https://github.com/open-flight/openflight/blob/main/docs/build/inclinometer.md). Mount it flat on the base with +Y toward the ball. OpenFlight corrects pitch and records roll. The two front feet will physically correct both axes. |
| Enclosure | Keep the folding rear support, separate electronics and battery cooling, one external power inlet, future battery space and golfer-facing display recess. Use the browser first. Recheck display fit and connections before choosing a panel. |

## Changes to Revision F

1. **Keep the radars low and together.** Adapt the [open radar front](https://github.com/open-flight/openflight-enclosure/blob/main/docs/parts/radar.md) and [sound detector mount](https://github.com/open-flight/openflight-enclosure/blob/main/docs/parts/camera.md). Remove the solid panel over the antennas. Allow access to TI boot and reset. Start near 10° upward with TI transmit antennas above the receivers. Check available depth with cables fitted.
2. **Aim through the TI antenna center.** Add an alignment mark there. Rev F centers the OPS on the case. Measure the [TI antenna height, physical tilt, ball height and distances to ball and net](https://github.com/open-flight/openflight/blob/main/docs/iwr6843/mounting.md) after leveling. Recheck height whenever the feet change position. Leveling cannot correct aim left or right.
3. **Keep the camera outside the future radar bay.** Use the nearest side mount and enter its measured signed lens-to-TI offset with `--camera-capture-lateral-offset-m`. Check aim separately. Reframe for the new target line and verify that the approach, strike and early flight stay visible. Test in daylight before evaluating the IR rings.
4. **Protect the 280 × 185 × 40 mm center bay.** Keep a removable blank, clear sightline and separate routing space for future power, data and timing cables. Keep the motor controller and wiring outside this volume. Radar selection, fit, power, interference and outdoor range remain open.

## Automatic leveling sequence

1. Deploy and brace the fixed rear leg. A Pi startup service reads the LIS3DH using OpenFlight's orientation and calibration tools. Establish both pitch and roll zero on a level reference.
2. Have one Pico 2 W over USB drive two ULN2003 boards and 28BYJ-48 screw feet. Home each foot against its switch, then move near mid-travel. Limit each move and stop on timeout, missing readings or failed homing.
3. Move both feet together for pitch and differentially for roll. Remeasure after each adjustment. Verify travel, torque and back-driving under the expected battery and radar load.
4. Stop stepping and check that the case holds position with cooling running. Initial test target is within ±0.2° on both axes for two seconds. If it fails, keep capture disarmed.
5. Release the sensor to OpenFlight and start capture with `--iwr6843`, `--inclinometer` and `--camera-capture` plus measured geometry. Lock out motor commands until capture stops.

## What to prove first

Run the standard tracking setup on a level bench. Repeat the same tests after automatic leveling on sloped ground. Compare trigger misses, false shots with fans running, dropped frames, launch angles and club path against a reference monitor. Check wedge, iron and driver separately.

Keep the second camera available for the club-tracking work. Dual-camera throughput, markerless face angle and strike location remain unverified. Stage 1 models downrange flight. The $1,000 parts target needs a fresh total including the trigger, controller, cooling and mounting changes.
