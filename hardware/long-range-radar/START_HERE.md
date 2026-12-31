# 10.5 GHz ball tracking radar, 210 x 130 mm: review set, update 5

Saved 26 December 2026, after the double-check. Simulated only. Nothing built or measured. Nothing is approved to order.
This replaces radar_review_v0p2_update4.zip and everything before it.

Read in this order:
1. schematics/rf_frontend.pdf and schematics/digitizer.pdf
2. radio_board/radio_board_parts_side.png and radio_board_back_side.png
3. radio_board/radio_board.kicad_pcb, antenna_board/, digitizer_board/ (KiCad 7 or later)
4. README.md for what changed and what must be right before ordering

Best places to look for mistakes:
- The feed and grounding around the receiver amplifiers (U5 to U12)
- The mixers: diode directions D1 to D16 and the printed rings
- The transmit chain from U1 to ANT0, and the oscillator split through R9 to R11
- The supplies and the two flat cables, J1 and J4

Updated later on 26 December 2026: seven leave-off resistors removed from the radio board placement file, diode note in README.md corrected, stability results added in sim/whole_board/, range and two-tone hop simulations added in sim/range/. Board layouts, Gerbers and schematics are unchanged.

Update 3, 26 December 2026, answers the second outside review. Only sim/range/, README.md and this file changed.
- The review was right that the old hop scores hid errors of whole 29.979 m intervals and used the true speed. Those scripts are now in sim/range/superseded/.
- New blind test: sim/range/blind.py, pairs.py, flight.py, run_flights.py, fresh_shots.py. Printed output is in sim/range/results/.
- Two tones alone fail from a cold start. Spacings of 0.35 and 5 MHz rarely decide on weak echoes. Spacings of 0.35, 1.6 and 4 MHz gave no wrong interval in 300 cold starts and 384 flights.
- e2e.py uses the present antenna layout and unwraps direction only from earlier looks. cont2.py interpolates to first contact and lists the first miss and every gap.

Update 4: the oscillator and transmitter runs were repeated on the final board (LO3, TX3, x3 in sim/whole_board/results/). Diode levels moved by 0.2 dB or less, the transmitter path did not move. Run compare_lo_tx.py to see both. Board files are unchanged.

Update 5, 26 December 2026, answers the third outside review. Only sim/range/, README.md and this file changed.
- The goal is now to follow the ball as far as possible. Losing it close to landing is acceptable to the owner.
- The review was right: the old landing fit gave nothing on 48 of 384 flights, and each look describes the ball 0.125 s before it is reported. landing.py replaces the fit and gave a landing on 96 of 96 new flights. Times are now labelled.
- Random launch timing and club echoes showed a fault the earlier flights hid: the first distance could be badly wrong. flight.py now rejects looks that do not behave like one steady echo.
- follow.py holds weak echoes along the predicted path. Results are in sim/range/results/follow.txt.
- Still open: chip settling, receiver phase drift, oscillator noise over 0.5 to 1 s looks, amplifier stability, real ball echo and turf. All need hardware.

This complete set is update 5 plus two folders:
- cad/: STEP models and notes for the case
- fcc_reference/: published FCC data on other launch monitors

Not in this set, because it does not exist yet: the real Pico and Raspberry Pi software (sim/ is simulation code only), a step-by-step bench test plan, drawings for the shield boxes and heat block, and one shopping list for the shields, absorber, heat block, flat cables and test connectors.
