# Print plates for Foss Launch 1.6

14 plates for the QIDI Q1 Pro, one 3MF file each, with one filament each. All 53 pieces and both test pieces are on them, in the same shapes as the single STL files.

Changed since the 1.4 plates: 03 (tower right), 06 (upper right, power bracket), 07 (back low right), 10 (all four black parts) and 13 (light seals). Every part lies at the same place as before. The other 9 plates have the same parts as in 1.4. Hours, grams and pictures are still from the 1.4 plates: the changed parts are together about 1 g lighter.

Hours and grams are calculated for 0.20 mm layers, not read from a slicer. **The files were not opened in QIDI Studio or any slicer yet, and nothing has been printed.** If a file doesn't open, plate-stls has the same plates as plain STL files without settings.

| File | Filament | Hours, about | Grams, about | Measure or print first |
|---|---|---|---|---|
| 01-nylon-thread-test | Carbon nylon, black | 0.8 | 10 | Nothing, print now |
| 02-white-ASA-print-now | ASA, white | 2.9 | 130 | Nothing, print now |
| 03-white-ASA-screen-back-and-towers | ASA, white | 4.4 | 182 | Screen, cables, servos, bearings, red switches |
| 04-white-ASA-screen-frame | ASA, white | 3.6 | 174 | Click test from plate 02, screen, battery, radars |
| 05-white-ASA-visor-and-battery-cover | ASA, white | 2.3 | 114 | Screen, battery |
| 06-white-ASA-upper-right | ASA, white | 4.5 | 197 | Click test from plate 02, power module, charging port, light switch board, cables, battery |
| 07-white-ASA-upper-left | ASA, white | 4.7 | 209 | Click test from plate 02, power module, charging port, light switch board, Pi fan, cables |
| 08-white-ASA-back-middle-and-lower-right | ASA, white | 4.1 | 185 | Servos, red switches, battery, radars, cables |
| 09-white-ASA-high-plate-and-lower-left | ASA, white | 3.6 | 155 | Red switches, battery, radars |
| 10-black-ASA | ASA, black | 2.7 | 83 | Cameras, lights, filters |
| 11-green-ASA | ASA, green | 0.3 | 8 | Battery |
| 12-red-ASA | ASA, red | 0.1 | 3 | Battery, red switches |
| 13-white-TPU | TPU 95A, white | 0.8 | 9 | Cameras, lights, filters, Pi fan |
| 14-carbon-nylon-legs | Carbon nylon, black | 10.9 | 289 | Thread test (plate 01), brass nut, spring pin, battery, servos, bearings |

Each file name ends in -walls-infill. Measure both screw kits before any of plates 03 to 14. White ASA adds up to about 1.35 kg, so it takes more than one 1 kg spool.

## Open and print a plate

The files set only the wall count and infill of each part. Printer, filament, layer height, supports, brim and speeds stay as set in QIDI Studio.

1. Pick the printer, filament and print settings.
2. Open one plate file. If the app asks, pick **Open as project**. "Import geometry only" removes the walls and infill.
3. A notice can say that only geometry was loaded. It is about the missing printer and filament settings. To see the walls and infill, switch the settings panel from Global to Objects and click a part.
4. Do not use Auto arrange. Some parts lie inside others.
5. Slice and print.

Set by hand:

- **Supports:** see the table below.
- **Brim:** 3 mm fits on every plate, except plate 09, where only 1.5 mm fits beside the high plate.
- **Layer height:** 0.20 mm. The screen slides with only 0.3 mm of room on each side.
- **Shrinkage:** turn it on in the filament settings. The nylon leg bar has to line up with the ASA case.
- **Plate 13:** set the wall generator to Arachne. The lip of the camera gasket is only one line wide.

## Walls and infill in the files

| Parts | Walls | Infill | Supports |
|---|---|---|---|
| Upper left, upper right | 4 | 40% | yes |
| High plate, power bracket | 4 | 40% | no |
| Screen frame, click test | 6 | 100% | yes |
| Back middle, visor | 6 | 100% | no |
| Tower left, tower right | 5 | 40% | yes |
| Lower left, lower right | 3 | 10% | yes |
| Back high left, back high right | 2 | 15% | yes |
| Back low left, low plate left, low plate right | 2 | 15% | no |
| Back low right | 3 | 15% | no |
| Battery cover | 3 | 25% | yes |
| Screen back, magnet cap, power clip, port holder, battery clip, leg button | 4 | 100% | no |
| Cover latch, power lever | 4 | 100% | yes |
| Servo holders | 5 | 100% | no |
| Angle panel, speed panel, camera faces | 3 | 100% | yes |
| Eye left, eye right | 3 | 15% | yes |
| Leg bar | 6 | 50% | yes |
| Rear leg, thread test | 6 | 50% | no |
| Leg left, leg right | 5 | 50% | no |
| Rod couplers | 6 | 100% | yes |
| Drive cups | 6 | 100% | no |
| Camera gaskets, light seals | 2 | 100% | no |
| Filter rings, foot soles, vent cap, visor pads | 3 | 100% | no |

The pictures look straight down on the bed, with the front of the printer at the bottom. The printer can't print on the red strips at the back. The four spare radar panels are not on a plate, they are in radar-test-panels.
