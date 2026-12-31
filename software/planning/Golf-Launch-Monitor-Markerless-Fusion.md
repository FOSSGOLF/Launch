# Sticker-free golf launch monitor | Stage 1 research

**One rear enclosure. Two cameras total. One short-range radar. Motorized leveling. No stickers, marked balls, special clubs or sensors beside the tee during play.**

## Recommendation

Keep the two OV9281 cameras on a rigid 300 mm rail, with the TI radar centered between them and a removable blank for the future flight radar. Start at 2.0 m behind the ball with the existing 8 mm lenses. Run the first test outdoors in bright light. Use one ordinary cavity-back 7-iron whose shape has been measured once. Leave the face clean.

**The first engineering decision is whether the back of the club reveals enough about its front.** The second view helps measure depth. Neither camera can see through the club. The proposed solution is to fit a known club shape to both images and calculate where its moving face first touched the stationary ball. This is a geometric estimate. The system must be able to decline an individual metric when multiple explanations fit a shot.

| Teaching output | Proposed evidence | Current assessment |
|---|---|---|
| Club path and speed | Pre-contact 3D head motion from both views, constrained by radar | Best first target. Radar reflections can move around on the head. |
| Face angle | Orientation of the visible back, toe and hosel relative to a previously measured face | Plausible on a known, distinctive club. A plain reflective blade is harder. |
| Impact location | Stationary ball center and first contact with the moving 3D face, expressed in face coordinates | Try heel / center / toe first. Test vertical position separately before showing millimeters. |
| Dynamic loft, attack angle and low point | Face normal and fitted pre-contact arc | Additional validation needed. Low point can require extrapolation. |
| Unmarked ball spin and spin axis | Naturally visible ball texture or independently validated radar rotation evidence | Separate research problem. Withhold when unresolved. |
| Outdoor flight | Track only while measured. Show predicted carry separately. | Full flight remains Stage 2. |

No equipment was purchased or tested. All numerical findings below are calculations or published results from other systems.

## What the research establishes

- **FlightScope.** Its [face-to-path explanation](https://flightscope.com/pages/face-to-path) describes using radar and a camera for face and path. Its [impact-location page](https://flightscope.com/products/mevo-club-face-impact-location) specifies at least 300 lux. This is a product-specific requirement. It does not establish what light our cameras need at short exposures. [FlightScope still specifies metallic dots or RCT balls for limited-flight spin](https://flightscope.com/products/mevo-gen2-with-pro-package-and-face-impact-location). We should keep ordinary balls and flag missing spin.
- **Different radar hardware.** The [Mevo Gen2 FCC test report, p. 6](https://fccid.io/m/d180465257c032440c05971452bcc8a330d2a5d79aaeeb49b8f1435bbe575ee0.pdf#page=6) identifies 24 GHz continuous wave operation. The supplied report infers the antenna roles. The [TI IWR6843](https://www.ti.com/product/IWR6843) uses 60–64 GHz FMCW with three transmitters and four receivers. It supplies range information useful around impact. Its outdoor tracking distance needs its own tests.
- **Closest rear-view precedent.** [Rapsodo US11077351B2](https://patents.google.com/patent/US11077351B2/en) describes registering a club with a 3D scan, then using timed stereo views to reconstruct the scene. Some embodiments add structured lighting or markers. Our simpler enrollment method below is an experiment. [A related Rapsodo application](https://patents.google.com/patent/US20230070986A1/en) describes learning from both radar and camera data.
- **Visible features can stand in for the hidden face.** [TrackMan US12263393B2](https://patents.google.com/patent/US12263393B2/en) describes tracking points and lines such as the hosel and shaft, relating them to the clubface and estimating impact timing. [Golfzon US20230347209A1](https://patents.google.com/patent/US20230347209A1/en) describes comparing ball and club trajectories across two views. These are published design ideas. They do not establish accuracy or reveal FlightScope's code.
- **Markerless detection exists.** [ProTee describes](https://csc.protee-united.com/hc/en-us/articles/10191501743260-ProTee-VX-Artificial-Intelligence-A-I) detecting club type, handedness and face features in high-speed images. Its viewpoint differs. [CADDIE](https://cjung5.github.io/CADDIE/) reports 2D club keypoint detection with a five-pixel evaluation tolerance. In our 2 m setup, five pixels correspond to about 3.75 mm across the image plane. Use a detector to find the club, then refine the fit.
- **Ball direction is an imperfect check on face angle.** A [player and robot study](https://www.mdpi.com/2504-3900/2/6/249) found average horizontal launch fractions toward the face of 76% for drivers and 69% for 7-irons in filtered player data. Off-center hits and face curvature further complicate inversion. Do not use a universal launch-to-face ratio as the displayed face measurement.

## Does the planned hardware have enough resolution?

The [OV9281](https://www.ovt.com/products/ov9281/) has 3 µm pixels. For the table, both optical axes intersect at the ball. The span is an illustrative 80 mm segment across the club. The disparity column is how much the difference in stereo disparity between its endpoints changes for 1° of face rotation near square. The last column is shared horizontal coverage 600 mm before the ball, at camera height.

| Setback | Camera spacing | Lens | Ball diameter | 80 mm span | Disparity change per 1° | Shared width |
|---:|---:|---:|---:|---:|---:|---:|
| 2.44 m | 300 mm | 8 mm | 47 px | 87 px | 0.188 px | 826 mm |
| **2.00 m** | **300 mm** | **8 mm** | **57 px** | **107 px** | **0.279 px** | **598 mm** |
| 2.00 m | 300 mm | 12 mm | 85 px | 160 px | 0.419 px | 366 mm |
| 2.00 m | 450 mm | 8 mm | 57 px | 107 px | 0.419 px | 564 mm |
| 1.60 m | 300 mm | 8 mm | 71 px | 133 px | 0.436 px | 383 mm |

**Try moving closer before buying new lenses.** Provided the unit stays safely clear of swings and the radar window covers the tee, compare 2.0 m with 1.6 m. A closer unit improves sensitivity but reduces the common view. A 12 mm pair also narrows the view. Keep the 300 mm rail for the first enclosure. Test the entire swing segment at the actual mounting height, especially with wedges and longer drivers.

### What changes when the club has real depth?

I modeled a single stereo pair with six precisely known, independently visible features. Four form an 80 × 34 mm rectangle. Two interior features project toward the cameras by a depth D and 0.6 D. At 2 m, 300 mm spacing, 8 mm lenses, assuming independent 0.25 px standard deviation in each image coordinate, the ideal local yaw uncertainty after fitting all six pose variables was as follows.

| Feature depth D | Ideal yaw standard deviation | At 0.50 px image noise |
|---:|---:|---:|
| 0 mm | 1.20° | 2.40° |
| 10 mm | 0.63° | 1.26° |
| 30 mm | 0.25° | 0.50° |

This example explains why a visible hosel, cavity edges and features at different depths matter. The values exclude blur, glare, misidentification, model error, calibration drift and timing. Generic outline extrema move around the object as it rotates. Fit these with the rendered outline instead of treating them as fixed physical points.

For reproduction, focal length in pixels is lens length divided by 0.003 mm. The rectified disparity change is approximately pixel focal length × baseline × 80 mm × sin(1°) / distance², using mm throughout. For uncertainty, project the six points into both cameras, differentiate the projections with respect to pose and remove the effects of translation, pitch and roll from the yaw derivative. Divide assumed pixel noise by the length of the remaining derivative. The companion program `markerless_stereo_check.py` runs this check with standard Python.

## The timing limit

The [Innomaker mode table](https://www.inno-maker.com/wp-content/uploads/2022/05/CAM-MIPIOV9281-V2-User-Manual-V1.2.pdf#page=5) lists free-running modes separately from external trigger modes. [Innomaker's Pi 5 guide](https://github.com/INNO-MAKER/CAM-OV9281RAW-V2/blob/main/readme.md) describes camera triggering. Sustained dual-camera rates and exposure latency must be measured.

| Listed or illustrative rate | Time between frames | Travel at 50 m/s | Chance of a frame in the last 1 ms before impact |
|---|---:|---:|---:|
| 120 fps, full size | 8.33 ms | 417 mm | 12% |
| 144 fps, full size RAW8 | 6.94 ms | 347 mm | 14.4% |
| 253 fps, 640 × 400 RAW8 | 3.95 ms | 198 mm | 25.3% |
| 453 fps, 320 × 200 RAW8 | 2.21 ms | 110 mm | 45.3% |

The last column assumes evenly spaced samples with random impact phase and no dropped frames. Simultaneous stereo doubles the views at each instant. It leaves the time between samples unchanged. The manual does not list a 453 fps external trigger mode.

A 20 µs exposure limits the club’s physical travel to 1 mm. At 85 m/s the ball travels 1.7 mm. Short exposures help sharpness. They do nothing to fill the gaps between frames. For an illustrative 2 m horizontal turn radius at 50 m/s, the last two free-running 144 fps positions give a chord whose median direction lags the impact tangent by about 10°. Real swings have different curvature. Fit a curved path and evaluate the tangent at impact.

Start with a rolling stereo buffer and a separate radar ring. If the last reliable pose is too far from impact, test predictive triggering from a live approach signal. A radar dump delivered after impact cannot schedule that exposure. Verify minimum trigger spacing and recovery on both sensors. If this fails, evaluate a faster synchronized pair before claiming teaching-grade face data. Multiple flashes on one frame risk overlapping rear-view outlines.

## How to build the fusion software

### 1. Align the unit and register the clubs

Use one coordinate system with the stationary ball center as origin. Report downrange, right of target and up. Define positive path and face toward the right as viewed from behind. Use handedness only when converting to open, closed, in-to-out or out-to-in. Calibrate the camera lenses and their relative pose once with a flat target away from play. Measure the radar position relative to the cameras and independently calibrate its azimuth and elevation biases. The leveling motors remove pitch and roll. They cannot find the target line. Aim at a known target and lock the motors before capturing shots.

For enrollment, start with an existing accurate mesh or record many static views while rotating one unmodified club in a reusable bench cradle. Include the face, toe, hosel, back and sole. Measure scale, face center, groove direction and how the back relates to the face. Check the result using known square, open and closed positions. For drivers, measure local bulge and roll. A generic loft number cannot define the curved face.

Store the profile with club identity and handedness. Stop if the rear geometry cannot distinguish known orientations. A one-time scan is an assumption for the prototype. For a previously unseen student's club, offer path if reliable and omit face and strike until the club has a validated profile. Generalizing to arbitrary clubs without enrollment needs a separate training and validation effort.

### 2. Capture one synchronized shot

- Timing Pico drives both fitted J3 inputs through the camera interface. Use common hardware triggers and actual exposure timing. Test a shared light pulse at several delays to establish the integration window. Record trigger count, frame counter, exposure and gain. Detect dropped pairs. Target under 10 µs inter-camera skew, equivalent to 0.5 mm travel at 50 m/s.
- Pi 5 continuously retains short raw image buffers locally. At 1280 × 800 RAW8 and 144 fps per camera, the pair produces about 295 MB/s before overhead. A quarter second uses about 74 MB. Send selected shots to the Mac after capture. Avoid Wi-Fi timestamps, automatic exposure changes and video compression in the measurement path.
- Use an internal microphone as a **save event**. Sound reaches a sensor 2 m away about 5.8 ms after impact at 343 m/s. Measure electronic delay and jitter too. Reject neighboring strikes unless the ball actually moved. Test acoustic timing against frame and radar data. Start with manually armed buffers during development.
- The radar has its own clock. Use recorded per-frame timing, a shared event where possible and repeated trials to fit offset and drift. Check the saved interval contains both approach and launch. Estimate impact time jointly from the resting ball, its first moving observations, the approaching head and the radar transition. USB packet arrival is too late and variable for precise timing.

### 3. Recover the club trajectory

The [OpenFlight firmware guide](https://open-flight.github.io/openflight/development/firmware/) describes a 72 ms on-board buffer of complex range data. Start with 24 frames at 3 ms and compare 36 frames at 2 ms. Inspect the actual retained range bins for the selected setback. The stock TI demo does not provide the same data. [OpenFlight's reference build](https://open-flight.github.io/openflight/get-started/parts/) normally uses two radars and a sound trigger. Its [ball solver](https://open-flight.github.io/openflight/how-it-works/launch-angle/) uses speed from the second radar. Replace that input with stereo ball positions and range progression, then validate the replacement.

Remove stationary clutter. Track several plausible moving returns approaching the known tee range. Use the stereo head location to reject shaft and body reflections. Estimate radial velocity from range progression and resolve Doppler ambiguity against that track. [TI explains chirp timing limits](https://www.ti.com/lit/an/swra553a/swra553a.pdf). Keep the club and departing ball as separate tracks. A radar reflection can move from one part of the head to another. Do not force it to equal the head center.

Fit a short, smooth 3D arc using pre-impact observations only. Include a radar offset uncertainty and downweight inconsistent radial speeds. Evaluate the tangent at first contact. Report path as atan2(rightward speed, downrange speed). The [OpenFlight path work](https://open-flight.github.io/openflight/iwr6843/club-path/) describes a right-handed implementation. Its ball-launch result does not establish real-swing club-path accuracy.

### 4. Fit the visible head and infer contact

On the Mac, begin with human-annotated crops to test geometry before training a detector. Detect the lower shaft, neck junction, cavity boundaries, distinctive rear features and the visible head outline. Mask hands, grass, glare and occluded areas. A shaft alone leaves rotation about that shaft ambiguous.

Initialize the pose from known landmarks with [OpenCV camera calibration and pose tools](https://docs.opencv.org/4.13.0/d9/d0c/group__calib3d.html). Then fit one position and rotation per time to both views jointly. For outlines, compare the visible edges of the rendered 3D club with the observed contours. [DLR's M3T](https://github.com/DLR-RM/3DObjectTracking/blob/master/M3T/readme.md) provides a useful model-based tracking reference.

Use a short batch fit with robust losses. Scale each residual by measured uncertainty before combining image pixels, radar range, radial speed and directions. Compare alternative orientations and plausible clock offsets. Keep the most reliable per-metric results only. The core calculation for a first-contact estimate is as follows.

```text
B = center of the ball before it moves
r = actual ball radius, about 21.34 mm
R(t), C(t) = fitted club rotation and head origin before impact
b(t) = transpose(R(t)) × (B − C(t))         # ball in club coordinates
q(t) = closest point to b(t) on the modeled striking face
t0 = first approaching crossing of distance(b(t), q(t)) = r
strike = q(t0) relative to the calibrated face center, toe and up
n = R(t0) × local face normal at q(t0), pointing downrange
face angle = atan2(n.right, n.downrange)
face-to-path = wrapped difference of face angle and club path
```

Use the finite face surface. Reject a missing crossing, competing solutions or a first collision with the sole, edge or hosel. Do not clamp a miss onto the face. Estimate uncertainty by refitting with perturbed calibration, camera timing, landmarks, ball center and club shape. If location is uncertain, show a region or no result. If the face orientation is ambiguous, path may still be usable.

**Match definitions when comparing.** [TrackMan explains](https://www.trackman.com/blog/club-data-definitions) that path refers to the head's geometric center and face orientation is local to the strike near maximum compression. Its driver example shows about 2° of face-angle difference for a 10 mm toe strike. Our proposed output is a pre-contact estimate evaluated at first touch. Keep this distinction in the shot log.

## Test sequence and stop conditions

These are proposed engineering targets, not product specifications. Keep ordinary clubfaces and balls unmodified in every test.

| Test | Evidence to collect | Decision |
|---|---|---|
| Static observability | One 7-iron and one driver at −6°, −3°, 0°, +3°, +6° on a calibrated rotation fixture. Repeat after remounting at 1.6, 2.0 and 2.44 m. Use independent known ball offsets across and up the face. | Seek ≤0.5° median absolute static yaw error and ≤3 mm per strike coordinate before spending on faster capture. Test unseen orientations. |
| Dynamic timing | Use a controlled moving fixture and a temporary synchronized high-speed reference view in a protected position. Check the exposure midpoint, last usable pose, skew, false saves and blur. | Reject non-overlapping pairs. Measure prediction error versus time from last pose to impact. Establish the maximum usable gap empirically. |
| Pilot | 30 shots each with a wedge, 7-iron and driver, including intentional misses across the face. Compare radar only, cameras only and fused data on the same saved shots. | Continue only if fusion improves errors or usable coverage. Split results by club, speed and lighting. Do not count intended strike position as truth. |
| Blind teaching trial | Reserve new sessions, golfers and club models. Compare to TrackMan 4 for path and face. Check strike with a separately calibrated high-speed reference or a known-contact fixture. Record misses and failed reads. | Proposed targets per club class are ≥90% usable reads, ≤1° mean absolute error and ≤2° 95th-percentile absolute error for path and face. For strike, target ≤5 mm median and ≤10 mm 95th-percentile 2D error. Report vertical and lateral bias separately. |

One reference launch monitor is insufficient to establish absolute accuracy. [Leach et al.](https://doi.org/10.1016/j.measurement.2017.08.009) found greater variation in club measurements than ball measurements in a 240-shot comparison of older systems. Use identical definitions and retain raw paired data for review. Test both handedness groups before claiming coverage.

## Cost and integration

Keep the existing 24 V single-plug design, two Picos, auto-leveling feet and clear 280 × 185 mm future radar bay. A common flash remains an option for indoor testing. Check the exact refurbished light and have the camera trigger leads fitted by the supplier if necessary. Do not assume both are ready for solder-free integration.

| Change to the proposed 8 GB build | USD |
|---|---:|
| Previous proposed total | $976.93 |
| Remove external beam and its wiring and mounts | −$13.95 |
| Add one [DFRobot DFR0034](https://www.dfrobot.com/product-83.html) including analog cable | +$4.40 |
| **One-box research configuration with the strobe** | **$967.38** |
| **Daylight trial if the whole $174.38 strobe package is deferred** | **$793.00** |

The [DFR0034](https://wiki.dfrobot.com/dfr0034/) is a 3.3 V-capable analog loudness sensor. Test compatibility with the timing Pico's ADC, cable ends and response before relying on it. Keep the original calibration-supplies allowance for the fixture target. No club dots or ball marks are needed in this proposal. Prices exclude shipping, tax, additional adapters, alternate lenses, test fixtures and reference instruments. The original parts files are unchanged.

**First milestone:** recover face orientation and known ball offsets from static rear stereo views of one clean club. If that fails, improve the club model, optics or camera separation. Faster capture alone cannot recover a hidden orientation. If static results pass and moving tests fail, prioritize timing and frame rate.
