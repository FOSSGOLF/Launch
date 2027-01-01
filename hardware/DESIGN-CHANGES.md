# Foss Launch, what changed in each version

Newest at the end. C is the 3D model folder of the project; some files named here are not in this zip.

## Foss Launch 1.1 (Dec 29, about 3 PM Central)

The owner sent pictures and sizes of the real parts, and several did not fit version 1.0. This version is drawn around the real sizes. 46 STL files, 53 pieces (1.0: 42 and 48).

What changed, and what was picked:

- Pi power module: its old place was 40.5 mm wide, the maker says 44. It now stands in its own holder (power_bracket) beside the Raspberry Pi, with a sliding clip (power_clip) for boards 40 to 44 mm wide. It goes in from behind in one piece with both plugs in, 3 M3 x 8 flat. It no longer sits beside the right servo.
- Red limit switches (39 x 16 mm, lever on the long side): new seats on both foot towers and behind the middle back cover, 2 M2.5 x 8 pan each. The switch can't be mirrored, so the left tower is its own part now and holds the switch turned round. The leg stop screws are M3 x 18 flat, 11 mm out.
- Charging port: held from inside by port_holder, 2 M3 x 8 flat. Its own screws are not used and none shows beside the opening.
- Light switch board and the 11 WAGO connectors: double-sided tape. The board and the two 12 V connectors sit in the right wing.
- Screw terminal board: gone. Female jumpers go straight onto the Pi's pins, shared pins go through a lever connector.
- Pi cooler: drawn 13.7 mm high, was 11.5. The tube of the vent is shorter by that much.
- Vent: square, for a whole 40 mm fan filter. The two fans take whole 60 mm filters, nothing gets cut.
- Visor: holds at any angle up to 106 degrees, braked by two soft pads (visor_pad, TPU). The two click tongues are gone. It still snaps shut over the screen.
- Leg bar: the tips of two screws end inside plastic now, not beside the camera ribbons, and the ribbons sit 0.8 mm farther away.
- Gaps of 0.1 mm between printed parts are 0.2 mm now: upper back covers, cover latch, radar panels.
- Every cable is in the model with its real plugs, also the camera triggers, the pulse driver and the battery reader's 12 V wire.
- Screen picture cable: in the Pi's second micro-HDMI socket (farther from USB-C), because the angled USB-C plug covers the first one.

Screws: M3 x 6 flat 2 (was 4), M3 x 8 flat 28 (25), M3 x 18 flat 4 (2), M3 x 20 flat 8 (10), M2.5 x 8 pan 12 (6), M3 x 8 pan 13 (18). All from the two kits.

Changed prints: angle_panel, speed_panel, back_high_left, back_high_right, back_low_right, back_middle, cover_latch, high_plate, leg_bar, leg_button, low_plate_left, low_plate_right, lower_left, lower_right, screen_frame, tower_left, tower_right, upper_left, upper_right, vent_cap, visor. The spare radar panels changed too. The other 21 are the same as in 1.0.

Checked in the model: nothing overlaps except soft or springy parts drawn into each other on purpose, also with feet, leg and visor moving. Every part goes in in the order of the guide. All cables have room at their real plug sizes. The new parts print without supports. Both foot towers hold the stalled servo by the same factor as before, 2.05, in a simulation with a good print.

Not checked: a print, the real parts (measuring list), the temperature with the square vent, how the visor hinge feels, tape in the heat, the plug of the cameras' trigger socket.

Version 1.0 is in older/foss-launch-1.0.

## Foss Launch 1.2 (Dec 29, about 11 PM Central)

A check of all wiring and an outside review of 1.1 showed plugs that had no way in. This version gives every cable room at its real plug size. 46 STL files, 53 pieces, all screws as in 1.1.

What changed (9 prints):

- screen_back: the opening is wider, to the right. Both screen cables go in from behind, after the screen is in.
- screen_frame: the old cable slot is gone.
- upper_right: a notch in the rib that holds the leg bar. The power cable of the Raspberry Pi leaves upward through it.
- upper_left: a notch above the wire plug of the speed radar.
- lower_right: a pocket 2.5 mm deep in the floor for the two USB-A plugs of the Raspberry Pi. The foot of the power module moved by 9 mm. One post of the angle radar moved to the board's inner hole, because it pressed on two chips.
- lower_left: the posts of the speed radar are 82.14 x 67.14 mm apart, as in the maker's drawing.
- low_plate_left: an opening behind the speed radar, 2.95 mm of room up to the battery.
- low_plate_right: a notch for the USB cable of the angle radar.
- power_bracket: its foot moved by 9 mm.

Cables: the thick ones were drawn again with bends of 9.6 mm radius or more. The model shows only what is built now (`later` = 0).

In the texts: new order for the Raspberry Pi and its power plug, the battery comes out by tipping it, lever connectors take 24 AWG and thicker with 11 mm stripped and not folded, the green wire of each red switch gets its own plug, both feet run together with 250 ms between the starts.

Checked in the model: nothing overlaps except soft or springy parts drawn into each other on purpose, also with feet, leg and visor moving. The changed plugs were moved in together with the parts. Smallest gaps of thick cables: 0.13 to 0.23 mm in three places.

Weak spot, in 1.1 as well: the rib in upper_right that holds the leg bar. In a rough simulation with 22 lb on the unit it reaches 0.8 times its limit at room temperature and 0.5 times at 140 °F, the target is 2. The notch costs a few percent of that. Not fixed in 1.2.

Not checked: a print, the real plugs, how thick the speed radar is behind its board, the left rib, both servos on the 5 V supply at the same time.

Version 1.1 is in older/foss-launch-1.1.

## Foss Launch 1.3 (Dec 30, about 8 AM Central)

The points of the outside review of 1.2 that were true are fixed, plus a few weak places found while checking them. 46 STL files, 53 pieces. Screws: 21 instead of 24 M3 x 10 flat, 2 new M3 x 14 flat (in the same kit, 20 there), all others as in 1.2.

What changed (9 prints):

- upper_right, upper_left: the thin ribs that held the leg bar are now broad seats, 4 walls and 40% infill (was 3 and 15%). Two thick pads for the top of the high plate. The holes for the side screws into the towers sit 4 mm higher, because they were too close to the lower edge.
- leg_bar: lies flat on the two seats. Its 6 M3 x 30 screws come from behind, with sunk heads. Before, they went in from the front side.
- high_plate: the ledge that carries the recess has no gap any more. Two M3 x 14 screws at the top, 7 M3 x 10 below (was 10 M3 x 10).
- back_middle: thicker roof over the carry recess, finger pocket about 7 mm deep instead of 8. 6 walls, 100% infill (was 4 and 30%).
- screen_frame: the groove at the slot above the screen is 3.4 instead of 3.6 mm deep.
- tower_right, tower_left: holes for the side screws of the upper case 4 mm higher.
- lower_right: pocket for the two USB plugs 0.5 mm wider on each side of the plugs, posts of the angle radar 4.33 mm.
- Also in upper_right: 0.44 mm of room round the charging port (was 0.03), a chamfer for the screen cable. In upper_left: more room for the tilt sensor's cable.

Wires: the thin wires of the left servo have a new way and no longer cross the way of the battery plug. The camera ribbons run about 1 mm clear of the fan frames.

In the texts: the Raspberry Pi goes straight in (no more holding it 1 mm to the left), leg bar screws from behind, two new screws in the high plate.

Strength, simulated with typical print values. Load, breaking load and factor are separate numbers:

| Place | Load | Breaks at about, 73 F / 140 F | Factor, 73 F / 140 F | 1.2 at 140 F |
|---|---|---|---|---|
| Right seat for the leg bar | 5.7 lb on the rear leg | 19 / 12 lb | 3.37 / 2.15 | 0.52 |
| Left seat | its own, smaller share | | 9.1 / 5.8 | 0.95 |
| Leg bar | 5.7 lb on the rear leg | 21 / 12 lb | 3.68 / 2.11 | 1.95 |
| Rear leg (not changed) | 5.7 lb | 21 / 12 lb | 3.76 / 2.15 | 2.15 |
| Carry recess, high plate | 18 lb on one side | 57 / 36 lb | 3.16 / 2.02 | 0.93 to 1.16 |
| Carry recess, back cover | 18 lb on one side | 66 / 42 lb | 3.69 / 2.35 | |
| Slot above the screen | 18 lb on one side | 62 / 39 lb | 3.47 / 2.15 | 1.94 |
| Side screws of the upper case, rough | 18 lb on one side | not run / 34 lb | not run / 1.9 | 0.78 |
| Upper case, both halves, rough | 18 lb on one side | 50 / 32 lb | 2.78 / 1.8 | |

Target: factor 2. The last two are just under it at 140 F. 5.7 lb on the rear leg is the unit standing plus a 2 lb push at the top of the screen, about like 22 lb pressing on the whole unit. 18 lb is about 2.5 times the weight of the unit.

Checked in the model: nothing overlaps except soft or springy parts drawn into each other on purpose, also with feet, leg, visor and button moving. The changed parts, their screws, the Raspberry Pi and the plugs were moved in one at a time.

Not checked: a print, the real plugs, how thick the speed radar is behind its board (measure it before printing low_plate_left), the click point of the switches, the version with the later radar.

Version 1.2 is in older/foss-launch-1.2.

## Foss Launch 1.4 (Dec 30, about 10:30 AM Central)

Corrections from a check of all wires, screws and small parts of 1.3. 46 STL files, 53 pieces, as before. Screws: 23 instead of 21 M3 x 10 flat, 18 instead of 20 M3 x 12 flat, all others as in 1.3. Lever connectors: 13 instead of 11 (two more 2-way), so a second 12-piece kit is needed.

What changed in the model (3 prints):

- leg_bar: the hole that the spring pin of the rear leg snaps into is 5.4 instead of 5.2 mm wide and has a sloped rim. The pin is 5 mm, and printed holes usually come out a little too small. The open leg can rock by about 1.5 degrees when the unit is lifted (1.3: about 0.7).
- tower_right, tower_left: the rear screw of each servo holder is an M3 x 10 in a hole 2 mm shorter. The old M3 x 12 hole passed 0.8 mm beside the end of a side screw hole. Now 1.2 mm of plastic is between them, and the screw ends above the side screw.
- Left fan: two 2-way lever connectors in the left wing, beside those of the left light. They join the fan's own short lead to a 45 cm extension.
- 12 V minus connector: the battery lead and the light switch now use the two holes next to the side wall, the fans use the inner ones, because the right servo covers the levers of the outer two later.

What changed in the texts:

- Build guide: new steps for the battery lead into the two 12 V connectors, the signal wires of the light switch (pins 16 and 14) and the camera ribbons (left camera CAM/DISP 0, right camera CAM/DISP 1). Order of the holes in the 12 V minus connector.
- Pi power cable: 20 to 30 cm (8 to 12 in). A 15 cm one is too short.
- Lever connectors take 24 AWG and thicker. How thick the jumper wires and the leads of the fans, lights and camera triggers are is not known, so each one has to be checked first.
- Screwdriver for the servo screws: shaft at most 5 mm thick, not 8.

Checked in the model: nothing overlaps except soft or springy parts drawn into each other on purpose, also with the front feet moving. All 151 screws bite as before. Leg bar, simulated with typical print values: 5.7 lb on the rear leg, meant to break at about 12 lb at 140 F (factor 2.17, 1.3: 2.11) and at about 22 lb at 73 F (3.79, 1.3: 3.68). Target: factor 2.

Not checked: a print, the real parts, the fit of the pin in a printed hole. The open points of 1.3 stay open (speed radar depth, plug sizes, click point of the switches).

Text corrections, Dec 30, 2026, about 11:10 AM Central, after an outside review. No part and no 3D file changed.

- Build guide, step 15 and taking the battery out: tip the battery about 4 mm (5/32 in), not 5. At 5 mm its corner can touch the right low plate by 0.1 to 0.2 mm. At 4 mm the plug clears the battery reader by about 1.4 mm in the model.
- Build guide, step 4: the pad doesn't have to be level when the switch clicks. Turn on until it is level and note the turns for the software. At least half a turn has to be left between the click and the stop, as before.
- New limit: the micro-USB plug of the angle radar cable may stand at most 9.4 mm above the socket on the board.

Version 1.3 is in older/foss-launch-1.3.

## Foss Launch 1.6 (Dec 31, about 1 PM Central). Newest

Room for the 30 cm (1 ft) USB-C power cable with T-shaped plugs, more room for the camera lens, and a check of how the rear cover goes on with these plugs in. 46 STL files, 53 pieces, same screws and connectors as in 1.4. (1.5 was only a new complete zip, with the parts of 1.4.)

What an outside audit found in 1.4, repeated with a 9 mm plug:

- Plug at the Raspberry Pi: it overlapped the rib of the right upper case (0.3 mm) and the battery cable that runs to the lights and fans (1.2 mm). The battery cable to the power module was in the way too (2.0 mm).
- Plug at the power module: it overlapped the cable of the charging port (1.8 mm) and the right foot tower (2.2 mm).
- Right low back cover: it overlapped the same plug (0.3 mm).
- Found on top of that, and already wrong in 1.4 without the new plugs: while the right low back cover slides up into place, the foot of its vent tube hit the holder of the power module, the screen's USB cable and the cable of the camera pulse driver.

What changed in the texts: the build order now also says that the black wire of the rear leg switch gets its own plug, which way the fans blow, and when the foam strips and the two front panels go in.

What changed in the model (9 prints):

- eye_left, eye_right: lens hole 16.3 mm (was 15.8). A shop lists the PATIKIL 8 mm lens as 17 mm long and 15.7 mm wide.
- camera_face_left, camera_face_right: lens hole 16.3 mm behind the filter ring (was 16), collar 17.9 mm (was 17.6), so its wall stays 0.8 mm. The filter ring fits as before.
- light_seal: hole 18 mm (was 17.7).
- upper_right: wider and higher cable notch in the rib, and a round pocket 10.4 mm wide for the plug at the Pi.
- tower_right: a notch in the upper rear corner for the plug at the module.
- back_low_right: a gap in the top edge for the same plug.
- power_bracket: top 0.5 mm lower, left end 3.6 mm shorter.
- Cables with new ways: Pi power (one loop in the right wing in front of the right fan), HDMI, screen USB, both battery leads, charging port and camera pulse driver.

Checked in the model:

- No part or cable runs into another one, also with the front feet moving. Soft and springy parts are drawn into each other on purpose, as before.
- Plugs and cables with a 9 mm plug: every one has room, at least 0.05 mm beside the soft cables.
- Rear covers: all go on with both plugs and all cables in place. The right low cover was moved in 2, 3 and 4 mm low and slid up.
- Power module: goes in from behind with its holder and both plugs, straight and level, not more than 1 mm low.
- Pi plug: goes in 9 to 13 mm to the right of the socket and 8 to 12 mm below it, then up and left.
- Camera: the picture area that is used (27 x 17 degrees) stays clear with the lens tip from 1.8 mm further forward to 4 mm further back than drawn.
- Strength, simulated with typical print values, target factor 2: right upper case at 140 F 2.25 (1.4: 2.15), right foot tower with a servo against its stop at 73 F 2.09 (1.4: 2.10). The same tower at 140 F: 1.38, under the target but it holds the load, the same in 1.4.

Not checked, guesses:

- The real plugs. No size is listed. From the seller's picture the barrel is about 7 to 8.4 mm thick, drawn are 9 mm; 18.5 mm from the middle of the socket to the cable side, 12 mm to the other side, 11.5 mm out of the socket, cable 5.5 mm.
- The bend of the cable right after the plug at the power module is about 10 mm (3/8 in) in radius. A stiff cable may not do that.
- The real lens: width, length and how far its tip stands off the camera board (25.5 mm drawn).
- The airflow with the cable loop in front of the right fan. A print, and everything else on the open list of 1.4.

Build steps corrected (December 31, 2026, 2 PM Eastern, text only, no part changed). Astra's audit of 1.5 named four steps; each was checked again in the 1.6 model:

- Step 13, foot switch test: the leg was left resting against its stop. The step now ends with turning the cup back until the switch clicks off, then one full turn more.
- Step 31, servos: right. At 4 mm above its seat the servo just scrapes the top of its holder (about 0.01 mm² in the model), from 4.25 mm on it is free. The step now says 5 mm.
- Step 34, focus: right. It needs a live picture, and nothing is connected at that point. The step now has a loose hookup on the table with the unit's own parts, and the focus comes before the light board goes in, because the lens is easier to reach then.
- Step 65, right low cover: the fault was real in 1.4 and 1.5 and is gone in 1.6, because three parts and the cables have changed. With everything of that step in the case the cover goes straight in 2 to 3 mm low and slides up without touching anything, also 1 mm to either side. At 3.5 to 4 mm it just brushes two soft cables, at 5 mm it hits the holder of the power module. The step's "3 mm low, not more than 4" stays.

Version 1.4 is in older/foss-launch-1.4.
