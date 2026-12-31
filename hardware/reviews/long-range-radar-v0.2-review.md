# 10.525 GHz golf radar · v0.2 update 5

**Verdict — continue the prototype, hold the full board order.** Four frequencies make independent ranging plausible. The tracker can use a predicted path to recover weak echoes. Tracking every shot continuously until impact is unproven. The software predicts touchdown from earlier observations.

## What I reran

I used the supplied simulation and tracker, not a hardware recording. The table shows straight-line range from the radar. Last good range means the true simulated range at the center of the last accepted observation that passed the code's scoring thresholds. The tracker must estimate range within 10 m and radial speed within 1 m/s. This test does not require accurate direction or uninterrupted coverage.

| Simulated condition | Median end range | Median last good range | Within 15 m of end | Median longest gap |
|---|---:|---:|---:|---:|
| Off-line drive, standard reflection | 242.2 m | 232.1 m | 20/20 | 0.43 s |
| Same trials, doubled reflected amplitude factor | 242.2 m | 232.7 m | 20/20 | 0.46 s |
| Selected long drives, baseline | 299.3 m | 287.5 m | 15/16 | 0.44 s |
| Same long drives, 4.4 dB extra loss and 10° phase scatter | 299.3 m | 284.2 m | 10/16 | 1.02 s |

The worst stressed shot lost its last 27.5 m of range. The gap statistic includes acquisition and excludes the final gap to landing. The stressed test changes two variables together. The phase offsets stay fixed within each shot. Time-varying drift could change these results.

Reproduction notes — use sim/range/follow_tests.py with the cautious settings. Hard shots use seeds 9000–9019 and one repeated trajectory, with the reflected amplitude factor in cont2.F set to 0.5 or 1.0. Long shots are the first 16 driver seeds starting at 30000 whose generated endpoint falls within 290–315 m before resampling. Use loss 0 and then 4.4 with cal on the same seeds. The accompanying CSV identifies each run. These are deliberately selected stress cases, not field success rates.

## Before releasing the boards

1. **Check phase and receiver headroom first.** Test a known delay at all four tones after each hop. Verify the actual 3.35 ms blanking interval, phase repeatability over 0.5–1 s, and raw ADC peaks with transmitter leakage and strong nearby echoes. At 4 MHz spacing, a 10° differential phase bias alone corresponds to about 1.04 m of range bias for that tone pair. The simulation uses idealized samples without clipping. Confirm the RX4 pad and actual channel gain and phase in calibration. See [ADF5355](https://www.analog.com/media/en/technical-documentation/data-sheets/ADF5355.pdf) and [ADS131M08](https://www.ti.com/lit/ds/symlink/ads131m08.pdf).
2. **Resolve fabrication flags.** The supplied KiCad reports show zero unconnected pads. Review five antenna rear solder-mask errors from the large mask opening and twelve radio hole-clearance errors at intentional grounded stubs. Confirm the Gerbers with the fabricator. The digitizer populated pin nets matched my comparison. The radio layout merges named RF paths into shared copper nets, so the connectivity report alone cannot validate the printed dividers and mixers.
3. **Verify the assembled receiver.** The saved h1–h4 data give a worst two-stage feedback estimate near −12.5 dB using the supplied gain approximation. The electromagnetic model uses 50 Ω ports for active parts and diodes. Bench-check stability and noise with the actual shields, absorber, supply and heat block. The ZIP lacks finished shield and heat-block drawings and working Pico/Pi firmware.
4. **Prove the landing claim outdoors.** Compare real shots with independently surveyed landing locations. Log last actual detection, gaps, predicted landing error and lateral error separately. The supplied landing.txt includes a 12.2 m worst error in the forced one-second dropout group. The landing tests use the normal tracker and stop the input at touchdown. Test the combined extended tracker and landing estimator with continuous recording through bounce and roll.

Scope — I reviewed supplied netlists, board text, parts and placement data, design-rule reports, simulation source and saved results. I did not rerun the full electromagnetic solver or verify production Gerbers, regulatory compliance or hardware.
