# Printing

Made for a QIDI Q1 Pro (245 × 245 × 240 mm bed). 46 different parts, 53 pieces.

| Folder | Use it for |
|---|---|
| [plates](plates/README.md) | **Start here.** 14 plates as 3MF, with walls and infill set. `plate-stls` has the same plates as plain STL |
| [parts](parts/README.md) | Every part as its own STL, print settings, and the **measuring list** |
| [parts/test-piece](parts/test-piece) | The thread test and the screen click test |
| [radar-test-panels](radar-test-panels/README.md) | Radar covers in other thicknesses, for comparing signal |

## Materials

| Filament | Used for | Grams, about |
|---|---|---:|
| ASA, white | Case, frame, visor, holders | 1,350 |
| Carbon fiber nylon (PA6-CF or PPA-CF), black | Legs, leg bar, couplers, thread test | 299 |
| ASA, black | Camera housings and faces | 83 |
| TPU 95A, white | Seals, foot pads, visor pads | 9 |
| ASA, green | Battery clip and latch | 8 |
| ASA, red | Buttons | 3 |

White ASA takes more than one 1 kg spool. These are calculated, not slicer results. Grams per part are in [filament.csv](../parts/filament.csv). That older estimate counts black ASA as about 105 g, so buy with room to spare.

## Order

1. Print plates 01 and 02. They need no measuring and include both test pieces.
2. Try the spring pin in the thread test and slide the click test together.
3. Measure the bought parts, using the list in [parts/README.md](parts/README.md).
4. Print the other plates. The table in [plates/README.md](plates/README.md) says what to measure for each one.

**Use only the files in this folder.** Plates 03, 06, 07, 10 and 13 from versions before 1.6 have the same names but hold different parts.

The notes in these folders were written with the design files. They name `launch-monitor/print-estimate` and `foss-launch-1.6-stls.zip`, which are not in this repository.
