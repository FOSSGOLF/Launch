# Slide-out radar panels (Dec 27, 2026)

For testing each radar open, closed and behind other thicknesses, without reprinting the case. Concept, nothing printed or tested yet. Have someone qualified check the design before it is used.

| Radar | Panels (mm of ASA in front) | Tuned by math |
|---|---|---|
| Speed radar (OPS243, 24 GHz), left from the front | 3.6, 2.4, 1.2 | 3.6 |
| Angle radar (IWR6843, 60 GHz), right from the front | 1.4, 2.8, 0.8 | 1.4 |

Open is the fourth setting: no panel in.

- Swap: put a fingernail in the notch behind the lower edge, from below, and pull down. The panel clicks loose, slides 10 mm down and comes out to the front. To put one in, hook it in 10 mm low and push it up until it clicks.
- Print: white ASA, solid (3 walls, 100% infill), front face down, supports only under the two small tongues. The thickness is cut into the back of each panel.
- Case parts that change: lower front left and lower front right. Nothing else does. Both need supports under the ledge of the opening.
- The stl folder has each panel alone. All six fit on one 245 mm bed, about 107 g.
- Another thickness, 0.4 to 3.8 mm: change `t` and the label in speed_panel or angle_panel (tools/panels.py in the model's source).
- lower-front-left and lower-front-right were remade on Dec 27, 15:05 Central (assembly fixes: seam and lip screws moved). Everything here was remade on Dec 27, about 22:00 Central: the lip below the case is gone and a fingernail notch in the case replaces it, so don't mix older panels or lower fronts with these.
- Dec 28, about 4:45 PM Central: lower-front-left.stl and lower-front-right.stl are the current lower_left and lower_right, with the nylon screw holes for the radars and the change for flush front feet. The two older .3mf files were out of date and are gone. The panels did not change.

- Dec 29, about 3 PM Central, Foss Launch 1.1: all six panels are 3.9 mm thick at the edge (were 4), for a 0.2 mm gap, and lower-front-left/right are the 1.1 lower case halves. Don't mix them with older ones.

Expected loss there and back, flat-sheet math for solid ASA, straight on: 24 GHz 3.6 mm 0.4 dB, 2.4 mm 2.1 dB, 1.2 mm 1.9 dB. 62 GHz 1.4 mm 0.4 dB, 2.8 mm 0.8 dB, 0.8 mm 2.4 dB. Air pockets in the print and the bending of the angle radar's view are not in this math.
