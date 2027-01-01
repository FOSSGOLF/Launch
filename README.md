# Foss Launch

A portable golf launch monitor you can print and build yourself. It uses two short-range radars, two high-speed cameras and a Raspberry Pi 5, with a 7 inch touchscreen and front feet that level the unit by themselves.

![Foss Launch 1.6 set up, front and back](hardware/images/set-up.jpg)

> **Status: design stage, version 1.6 (December 31, 2026).** Nothing has been printed or built yet, and the software for the unit has not been written. Strength and heat are only simulated. Have someone qualified check the design before you build or use it.

## What is here

| I want to | Go to |
|---|---|
| See what to buy, and what it costs | [hardware/parts](hardware/parts/README.md) |
| Print the parts | [hardware/print](hardware/print/README.md) |
| Put it together | [hardware/assembly](hardware/assembly/README.md) |
| Wire it up | [hardware/wiring](hardware/wiring/README.md) |
| Open or change the 3D model | [hardware/cad](hardware/cad/README.md) |
| Read how the software will work, or try the screen | [software](software/README.md) |
| See the custom outdoor radar (simulated, do not order) | [hardware/long-range-radar](hardware/long-range-radar/README.md) |
| See what changed and why | [hardware/CHANGES.md](hardware/CHANGES.md), [software/CHANGES.md](software/CHANGES.md) |

## Hardware at a glance

| Part | Job |
|---|---|
| OPS243-A-CW-RP, 24 GHz radar | Ball speed, club speed, spin on some shots |
| TI IWR6843LEVM, 60 to 64 GHz radar | Launch angle and direction, club path, starts the recording |
| Two OV9281 cameras with infrared light | Ball and club position around impact |
| Raspberry Pi 5, 8 GB | Runs everything |
| 7 inch 1024 × 600 touchscreen | Shows the shots |
| Two servos, tilt sensor | Level the unit |
| 12 V, 76.65 Wh battery | Power |

It is meant to stand about 6 ft behind the ball. The case is about 2.1 in thick, and the whole unit is estimated at 7 lb.

## Build order

1. **Read** the [warnings and open points](hardware/README.md#before-you-build).
2. **Buy** the [parts](hardware/parts/README.md), but wait with the cables and plug leads marked as estimates.
3. **Test the electronics on a table** before you print the case. The two cameras at full speed on one Pi are the biggest unknown.
4. **Measure** the real parts against the [measuring list](hardware/print/parts/README.md).
5. **Print** the two test pieces first, then the [14 plates](hardware/print/README.md).
6. **Assemble** with the [71 picture steps](hardware/assembly/README.md) and the [wiring diagram](hardware/wiring/README.md).

## Built on OpenFlight

The software plan builds on [OpenFlight](https://github.com/open-flight/openflight), an open source radar launch monitor. No OpenFlight code is in this repository yet.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Software is AGPL-3.0. Hardware designs are PolyForm Noncommercial 1.0.0. See [LICENSING.md](LICENSING.md).
