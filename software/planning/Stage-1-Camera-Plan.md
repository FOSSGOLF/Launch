# Stage 1 camera plan

**Keep both $30 InnoMaker CAM-MIPIOV9281V2 cameras.** Aim both at impact. Use the two views for club tracking and keep early ball flight in both frames. This replaces the wide camera and dedicated spin camera in the December 25 plan. Keep both radars, auto-leveling, one power cord and the 280 × 185 mm future radar bay.

## How OpenFlight got past 500 FPS

OpenFlight used a Raspberry Pi 5 and a [modified camera driver](https://github.com/open-flight/openflight/blob/main/drivers/ov9281/ov9282-high-speed.patch). It reads a shorter strip of the sensor, reducing the time needed for each frame. Cropping a full image in software after capture cannot increase the sensor rate.

| Output | [Measured on one camera](https://open-flight.github.io/openflight/camera/) | Use in this build |
|---|---:|---|
| 640 × 400 | ~288 FPS | Check focus and approach coverage |
| 640 × 200 | ~536 FPS | First dual-camera trial. Retains the wide horizontal view |
| 320 × 200 | ~576 FPS | Compare against OpenFlight's recommended 450 FPS request |

OpenFlight expects actual delivery below the requested rate in its golf setup. It tested the small crop with 7- and 9-irons. Two synchronized cameras at 500 FPS remain unverified.

## Layout and cost

1. Mount the lenses roughly **260 mm apart** across the top of the 300 mm enclosure, about 230 mm above the mat. Start 1.5 m behind the ball. Turn each camera inward about 5° and aim both at the same ball. Leave the lower radar bay clear.
2. Use the existing 8 mm M12 lens and one matching lens. Confirm both focus at 1.5 m. At 640 × 200, expect roughly **720 × 225 mm** per view at the ball, with the ball about **38 pixels** across. These are estimates from [3 µm pixels](https://www.ovt.com/products/ov9281/) and the driver's two-to-one sampling. Check the actual overlap with a ruler and a moving club.
3. Focus and calibrate both views with a printed checkerboard in the capture mode. Recheck after changing the crop or mounts. Verify the last few club positions and the first three moving ball images with wedge, iron and driver. If clipped, try 640 × 400 before changing lenses.

The December plan already includes cameras and ribbons. Adding the **$9.99** lens from the screenshot brings the original build to **$977.99 before tax and shipping**. Any upgraded lighting or synchronization hardware costs extra. Start in daylight.

## Bench setup

With the Pi off, connect one camera per CAM/DISP port using the correct 22-to-15-pin ribbons. Follow [InnoMaker's Pi 5 instructions](https://github.com/INNO-MAKER/CAM-OV9281RAW-V2/blob/main/readme.md) for both ports. Verify both appear in `rpicam-hello --list-cameras`.

From an existing [OpenFlight checkout](https://github.com/open-flight/openflight) on the Pi, follow its [driver guide](https://open-flight.github.io/openflight/camera/#high-speed-driver). The installer replaces the kernel camera module and backs up the original.

```bash
cd ~/openflight
scripts/setup/install_ov9281_high_speed_driver.sh
sudo reboot
```

After reboot, run `rpicam-hello --list-cameras` again. Confirm both cameras list 640 × 200 and 320 × 200. Rebuild the driver after kernel updates. The driver alone does not add dual-camera tracking to OpenFlight.

## Tests before finalizing the enclosure

| Test | Proposed decision rule |
|---|---|
| Speed | Test each camera alone, then both with the radars running. Start at 640 × 200 and 400 FPS, then try 450 and 500. Log actual sensor timestamps for 60 seconds per setting. Choose the fastest stable rate with no gaps around impact. |
| Sharpness | Try 20–40 µs exposures in daylight. At 50 m/s the club travels 1–2 mm during exposure and 100 mm between frames at 500 FPS. Check indoor sharpness separately. The existing IR light may be too dim. |
| Synchronization | Try [Pi software sync](https://www.raspberrypi.com/documentation/computers/camera_software.html#software-camera-synchronisation) with equal exposure and frame rates. Leave speed headroom. Check both views against a common pulsed timing light. Target ≤20 µs exposure offset for direct stereo pairing, equivalent to 1 mm of club travel. |
| If timing fails | Fit the moving club at each frame's measured time and validate the result. If that fails, evaluate supplier-fitted trigger leads or a synchronized pair. The [V2 manual](https://www.inno-maker.com/wp-content/uploads/2022/05/CAM-MIPIOV9281-V2-User-Manual-V1.2.pdf#page=5) does not establish external triggering at 500 FPS. |
| Shot capture | Add a second capture process. Keep 150 ms before and 50 ms after the event in memory. Test camera-based saving against 50 strikes and 20 practice swings. Confirm both radar buffers retain impact. A shared save command cannot align exposures. |

## Sticker-free teaching data

Start with one clean 7-iron. Measure how its back, toe and hosel relate to its face. Check known open, square and closed positions before swinging. Fit that shape to both views, use radar to constrain motion, and estimate path, face angle and first contact with the stationary ball. Start with heel, center and toe.

Compare path and face against TrackMan on held-out shots. Verify strike separately with a known-contact fixture or independent reference camera. Log missed reads. Rear cameras cannot directly see the strike surface. Withhold uncertain face, strike and spin readings. A 38-pixel ball may provide too little detail for reliable logo tracking.
