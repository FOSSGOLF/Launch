# 10.5 GHz ball tracking radar, small version v0.2

Nothing here has been built or measured. Nothing is approved to order. **The radio board was corrected on 26 December 2026. Do not use any copy from before that: its receiver amplifiers would probably have oscillated.** The 274 x 179 mm version is kept unchanged in `../radar-10ghz/`. It has the same two faults and must not be built as it is.

| Folder | What is in it |
| --- | --- |
| `antenna_board/` | RO4350B 0.762 mm, 2 layer, 210 x 130 mm |
| `radio_board/` | RO4350B 0.508 mm, 2 layer, 178 x 116.4 mm |
| `digitizer_board/` | FR4 1.0 mm, 4 layer, 100 x 81.5 mm, stacked behind the radio board on 4 mm spacers |
| `schematics/` | KiCad schematics, PDFs, parts lists, netlists |
| `cad/` | STEP models |
| `sim/` | Leak, layout, accuracy and heat scripts. `whole_board/` has the stability run settings (`q.sh`, `q3.sh`, `q4.sh`) and solved results. `range/` has the tracking distance and distance measurement simulations, see below |

What changed from the larger version:
1. Antennas moved closer. The antennas themselves are the same, so range is the same.
2. Digitizer board sits behind the receivers instead of beside them. 4 M2.5 screws pass through all three boards.
3. Each receiver has two shield boxes with a shared wall: one for the antenna pin and amplifiers, one for the mixer.
4. The lines that cross the oscillator line do so on 8 zero-ohm links (R40 to R47). The larger version had 5.
5. Both flat cables are 50 mm, 0.5 mm pitch, contacts on the same side at both ends: one 24-way, one 16-way.
6. RX4 keeps the 6 dB pad. Its leak is the hardest to predict.

What the double-check changed on the radio board:
1. About 1,200 more ground holes, in rows along both sides of every radio line. Without them the ground around the lines resonated near 13 GHz and fed the second receiver amplifier back into the first.
2. Damping in the 5 V feed of every receiver amplifier: 4.7 ohm in series (R50, R52 ... R64) and 47 ohm + 10 nF to ground (R51, R53 ... R65 with C30, C38, C46, C54, C73 to C76). It stops the second amplifier feeding the first through the supply. The amplifiers now run at about 4.7 V.

Feed pins, seen from the front (right, up), screws 6.11 mm above and below each pin:

| Antenna | Array centre | Pin |
| --- | --- | --- |
| TX | (66.1, -20.4) | (66.1, -35.25) |
| RX1 | (-66.1, 44.6) | (-66.1, 29.75) |
| RX2 | (-25.4, -39.0) | (-25.4, -53.85) |
| RX3 | (-66.1, 2.1) | (-66.1, -12.75) |
| RX4 | (7.9, 44.6) | (7.9, 29.75) |

A two-hole flange SMA jack (Cinch 142-1701-631 or equal) still fits at every pin.

Digitizer board screws, seen from the front: (-100, 21.5), (-28, 9.6), (-100, -50), (-25.4, -36.5).

Before ordering:
1. Fit all 16 BAT15-02EL diodes with their cathode mark on pad 1. On the board, eight then point one way and eight the other. That is intended, because the two diodes in each mixer half are in series. Never turn only some of them.
2. The 12 "hole clearance" entries in the radio board's rule check are intended: printed lines that end in a ground hole.
3. The aluminium heat block and a metal back plate behind it are required.
4. Parts marked DNF are left off: R3, R12, R14, R19, R21, R26 and R28. They are in the parts list but not in the placement file.
5. Every shield lid needs about 1 mm of microwave absorber stuck to its inside, rated for 10 GHz. Laird Eccosorb BSR or MFS (rated 6 to 35 GHz, sold 1 mm thick) is a candidate. The GDS type is only rated from 18 GHz. The simulations assume typical absorber values, not measured ones for this part. Test each receiver before fitting the lids, then again with them.

Distance measurement (software only, no board change):
1. Hop the signal source between four tones at 0, 0.35, 1.6 and 4 MHz above the first, 9 to 14 ms on each, in a shuffled order. Two tones 5 MHz apart repeat every 29.979 m and cannot tell which repeat the ball is in from a cold start.
2. `sim/range/blind.py`, `flight.py`, `pairs.py` and `run_flights.py` test this. The estimator sees only the samples and the hop schedule. Truth is used only for scoring, in plain metres. Each hop loses 3.1 ms at an unknown frequency, then the loop as drawn settles.
3. `sim/range/superseded/` holds the earlier hop scripts. Their error figures hid whole 30 m mistakes. Do not quote them.
4. `e2e.py` now uses the present antenna layout (`antenna_board/best.json`) and unwraps direction only from earlier looks. `cont2.py` interpolates to first contact and lists the first miss and every gap. Printed results are in `sim/range/results/`.
5. `follow.py` holds weak echoes: a flight model fitted to the earlier looks predicts the path, then all tones and receivers are added in step over 0.5 to 1 s, searching only near the predicted speed. After 2.5 s the radar stays 36 to 48 ms on each tone. `follow_tests.py` compares it with the normal tracker. It is worth at least 8 dB on weak echoes in simulation.
6. `landing.py` predicts the landing with the same flight model. `flight_tests.py` tests it on random shots with wind, curve, dropouts, the club and sloped ground, using different flight laws from the ones the predictor assumes. The plain curve fit in `flight.py` is kept only for comparison.
7. A look is centred 0.125 s before it is reported. Printed times say which is meant. Distances are straight-line from the radar, not carry.

Whole-board runs: every result that counts now uses the final board. `LO3` and `TX3` repeat the oscillator and transmitter runs that had used `board_f.json` (`LO2`, `TX2`), and `x3` is a fine close-up of the transmitter path. The oscillator level at every mixer diode moved by 0.2 dB or less and the transmitter path did not move. `compare_lo_tx.py` prints both side by side.

Most scripts outside `sim/range/` have paths under `/tmp/w2` and `/tmp/w` written into them.
