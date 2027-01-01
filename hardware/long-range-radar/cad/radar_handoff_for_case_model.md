# 10.5 GHz golf radar, small version (v0.2): numbers for the case model

Calculated and simulated only. Nothing has been built or measured, and nothing should be ordered yet.
Coordinates are in mm from the antenna board's centre, seen from the front (cover side): +x right, +y up.

## Fixed
- Radar outline: 210 x 130 mm. Leave about 3 mm all round, so 216 x 136 mm inside the case, plus the cable room below
- Depth: 17 mm from the inside face of the cover to the back plate, with 12 mm standoffs. The boards also work with 17 mm standoffs, which gives the old 22 mm
- Cover: 2 mm white ASA, not part of the radar
- Air gap, cover to antenna board: 4.2 mm
- Four M2.5 mounting holes, 2.7 mm: (-85.6, 60), (100, 60), (-100, -60), (100, -60). The top left one is further in than the others, because an antenna sits in that corner
- Screw heads on the front of the antenna board: under 3 mm tall. This also goes for the 14 board screws

## Connectors and cables
- Power, 2-pin JST GH, 9 to 12.6 V: on the back at (-83, -51.6)
- Raspberry Pi, 10-pin JST GH: on the back at (-61, -51.6)
- Both plugs face down. Plugs end at about y = -62 and 11.4 mm behind the front of the antenna board. Cables leave past the bottom edge
- **Room for the cables:** keep 10 mm clear below the bottom edge from x = -90 to -50, or put the cable opening in the case there. The 3 mm margin is too small at that spot. The STEP file shows the first 6.5 mm of cable as EST_cable_keepout
- Plug backs sit 1.4 mm from the back plate at 17 mm total depth

## Heat
- About 5.7 W while tracking, 0.4 W waiting
- Hot spot centre: (34, -46), lower right seen from the front
- Aluminium block there, 62 x 28 mm, about 7.4 mm thick plus a soft thermal pad on each face. The back plate must be metal at that spot

## Files
- cad/radar_v0p2_small.step: radar only
- cad/radar_v0p2_small_with_cover_and_plate.step: with cover and plate for reference
- Part names start with FINAL_ (drawn) or EST_ (estimate)

Keep metal, screws and wiring out of the space in front of the antenna board.
