# Hardware, Foss Launch 1.6

![Exploded view](images/exploded.jpg)

| Folder | What is in it |
|---|---|
| [parts](parts/README.md) | Parts list with prices and links, screws, filament |
| [print](print/README.md) | 14 ready plates, single STL files, test pieces, radar test panels |
| [assembly](assembly/README.md) | 71 picture steps, the short build order, exploded views |
| [wiring](wiring/README.md) | Wiring diagram, cable routes, power plan |
| [cad](cad/README.md) | STEP files and the editable model |
| [long-range-radar](long-range-radar/README.md) | Custom 10.5 GHz board set for later. Simulated only, **do not order** |
| [reviews](reviews/README.md) | Outside checks of earlier versions |

[CHANGES.md](CHANGES.md) has the notes for changes made here. [DESIGN-CHANGES.md](DESIGN-CHANGES.md) has the history of the design from 1.1 to 1.6.

## Before you build

**Not confirmed**

- **The Pi power cable's plug size.** The seller lists none, so it is scaled from a picture. Measure the cable before you print `upper_right`, `tower_right`, `back_low_right` and `power_bracket`. At most: plug 9 mm thick, 11.5 mm out of the socket, 18.5 mm from the middle of the socket to the cable side, 12 mm to the other side, cable 5.5 mm thick.
- **The speed radar's depth.** Measure how far parts stick out of its back before you print `low_plate_left`. There is 2.95 mm of room.
- **The infrared light boards.** Which exact board is right isn't confirmed.
- **The plates.** The 3MF files haven't been opened in a slicer yet.

**Strength is only simulated.** The target is a factor of 2. These are under it:

| Where | Factor |
|---|---:|
| Right foot tower at 140 °F, servo running against its stop (about 2.1 at 73 °F) | about 1.4 |
| Side screws of the upper case at 140 °F, 18 lb on one side of the carry recess | about 1.9 |
| Whole upper case, same load | about 1.8 |

The heat simulation is from 1.4 and doesn't include the new cable loop in front of the right fan.

## License

PolyForm Noncommercial 1.0.0. See [LICENSE.md](LICENSE.md) and [NOTICE](NOTICE).
