# Print files, Foss Launch 1.6

46 STL files, one per printed part, 53 pieces in all, each already lying on its best side. The material and color are at the start of each file name. All fit the Qidi Q1 Pro (245 x 245 x 240 mm). Left and right are as seen from the front. It is a concept and nothing has been printed yet: have someone qualified check the design first, and measure the bought parts before printing what holds them.

Updated Dec 31, 2026, about 1 PM Central. If a file from 1.4 is already printed, only the 9 changed parts below have to be printed again. Throw away the older files and use only these. There are no 1.5 print files, because 1.5 had the same parts as 1.4.

New in 1.6: room for the 30 cm USB-C power cable with T-shaped plugs, and a wider hole for the camera lens. 9 changed files, marked CHANGED in the list. No new file:

- eye_left, eye_right: the lens hole is 16.3 mm wide (was 15.8), for the lens listed as 15.7 mm wide.
- camera_face_left, camera_face_right: the lens hole behind the filter ring is 16.3 mm wide (was 16). The filter ring fits as before.
- light_seal: the hole round the lens collar is 18 mm wide (was 17.7).
- upper_right: wider and higher notch and a round pocket for the plug at the Raspberry Pi.
- tower_right: a notch in the upper rear corner for the plug at the power module.
- back_low_right: a gap in the top edge for the same plug.
- power_bracket: 0.5 mm lower at the top and a shorter left end, so that the plug fits and the back cover slides past it.

These parts carry load. The simulation counts on these settings, so they win over the faster ones in launch-monitor/print-estimate:

| Part | Walls | Infill |
|---|---|---|
| upper_left, upper_right | 4 | 40% |
| leg_bar, rear_leg | 6 | 50% |
| high_plate | 4 | 40% |
| back_middle | 6 | 100% |
| screen_frame | 6 | 100% |
| tower_left, tower_right | 5 | 40% |

The screws come from two kits (the KOXXIAMOQ M3 flat head kit and the HanTof M2 to M3 pan head kit), 8 white nylon M3 x 6 screws (Glarks kit) for the small radars, and 4 small screws from the servo bags. No glue, no tap. Double-sided tape holds the light switch board and the lever connectors.

PRINT FIRST: carbon-nylon_M10-thread-test-piece.stl. The hole marked 0.4 is the same as in the rear leg. If the spring pin fits better in 0.2 or 0.6, the rear leg needs a new file.

| File | Part | Material | Color | 1.6 |
|---|---|---|---|---|
| carbon-nylon_drive_cup.stl | Drive cup, PRINT 2 | Carbon fiber nylon (PA6-CF or PPA-CF) | black |  |
| carbon-nylon_leg_bar.stl | Leg bar, add a brim | Carbon fiber nylon (PA6-CF or PPA-CF) | black |  |
| carbon-nylon_leg_left.stl | Front leg and foot, left | Carbon fiber nylon (PA6-CF or PPA-CF) | black |  |
| carbon-nylon_leg_right.stl | Front leg and foot, right | Carbon fiber nylon (PA6-CF or PPA-CF) | black |  |
| carbon-nylon_rear_leg.stl | Rear leg | Carbon fiber nylon (PA6-CF or PPA-CF) | black |  |
| carbon-nylon_rod_coupler.stl | Rod coupler, PRINT 2 | Carbon fiber nylon (PA6-CF or PPA-CF) | black |  |
| black-ASA_camera_face_left.stl | Camera face, fills the opening, left | ASA | black | CHANGED |
| black-ASA_camera_face_right.stl | Camera face, fills the opening, right | ASA | black | CHANGED |
| black-ASA_eye_left.stl | Camera housing, left | ASA | black | CHANGED |
| black-ASA_eye_right.stl | Camera housing, right | ASA | black | CHANGED |
| white-TPU_camera_gasket.stl | Camera gasket, PRINT 2 | TPU 95A | white |  |
| white-TPU_filter_ring.stl | Filter ring, PRINT 2 | TPU 95A | white |  |
| white-TPU_foot_sole.stl | Foot pad, PRINT 2 | TPU 95A | white |  |
| white-TPU_light_seal.stl | Light seal, PRINT 2 | TPU 95A | white | CHANGED |
| white-TPU_vent_cap.stl | Square cap of the Pi vent | TPU 95A | white |  |
| white-TPU_visor_pad.stl | Brake pad of the visor hinge, PRINT 2 | TPU 95A | white |  |
| green-ASA_battery_clip.stl | Battery clip | ASA | green |  |
| green-ASA_cover_latch.stl | Latch of the battery cover | ASA | green |  |
| red-ASA_leg_button.stl | Button of the leg switch | ASA | red |  |
| red-ASA_power_lever.stl | Power button | ASA | red |  |
| white-ASA_angle_panel.stl | Angle radar panel, 1.4 mm | ASA | white |  |
| white-ASA_back_high_left.stl | Upper back cover, left | ASA | white |  |
| white-ASA_back_high_right.stl | Upper back cover, right | ASA | white |  |
| white-ASA_back_low_left.stl | Lower back cover, left | ASA | white |  |
| white-ASA_back_low_right.stl | Lower back cover, right, with the Pi vent | ASA | white | CHANGED |
| white-ASA_back_middle.stl | Middle back cover | ASA | white |  |
| white-ASA_battery_cover.stl | Battery cover | ASA | white |  |
| white-ASA_high_plate.stl | High inner plate | ASA | white |  |
| white-ASA_low_plate_left.stl | Low inner plate, left | ASA | white |  |
| white-ASA_low_plate_right.stl | Low inner plate, right | ASA | white |  |
| white-ASA_lower_left.stl | Lower case, left | ASA | white |  |
| white-ASA_lower_right.stl | Lower case, right | ASA | white |  |
| white-ASA_magnet_cap.stl | Magnet cap, inside the middle back cover | ASA | white |  |
| white-ASA_port_holder.stl | Charging port holder | ASA | white |  |
| white-ASA_power_bracket.stl | Power module holder | ASA | white | CHANGED |
| white-ASA_power_clip.stl | Clip of the power module holder | ASA | white |  |
| white-ASA_screen_back.stl | Screen back | ASA | white |  |
| white-ASA_screen_frame.stl | Screen frame | ASA | white |  |
| white-ASA_servo_holder_left.stl | Servo holder, left | ASA | white |  |
| white-ASA_servo_holder_right.stl | Servo holder, right | ASA | white |  |
| white-ASA_speed_panel.stl | Speed radar panel, 3.6 mm | ASA | white |  |
| white-ASA_tower_left.stl | Foot tower, left (not a mirror of the right one) | ASA | white |  |
| white-ASA_tower_right.stl | Foot tower, right | ASA | white | CHANGED |
| white-ASA_upper_left.stl | Upper case, left | ASA | white |  |
| white-ASA_upper_right.stl | Upper case, right | ASA | white | CHANGED |
| white-ASA_visor.stl | Flip-up visor | ASA | white |  |
| test-piece/carbon-nylon_M10-thread-test-piece.stl | Small test of the printed thread, print this first | Carbon fiber nylon | black | |
| test-piece/white-ASA_screen-click-test.stl | Small test of the screen's click | ASA | white | |

Measure before printing:

- both screw kits, for every folder: the washer of the M3 flat kit (drawn 7 mm wide, 0.5 mm thick) and the pan heads (drawn 5.7 mm wide on M3).
- nylon M3 x 6 screws: the head (drawn 6 mm wide and 2.4 mm high, a guess, the seller gives no size). There is room for a head up to 7 mm wide and 2.9 mm high. 8 mm long screws are too long for the angle radar.
- brass-nut-and-spring-pin: one brass M8 nut (drawn 13 mm across the flats, 6.5 mm thick, the slot takes up to 6.8 mm) and the spring pin (M10 x 1.5, 5 mm pin that sticks out 5.5 mm, 19 mm knob). After printing leg_bar, push the pin into its 5.4 mm hole by hand: it has to go in and out without force. If it is tight, open the hole with a round file or a 5.5 mm drill turned by hand.
- battery (listed 162 x 28.6 mm): size, and where the button, ports and display are. low_plate_right also holds the Raspberry Pi and the two small Adafruit boards.
- battery-and-radars: battery size, and the screw holes of each radar (speed radar: holes 82.14 x 67.14 mm apart; angle radar: 48.5 x 49 mm, the lower right one is the inner hole). Above all measure how far the parts on the back of the speed radar stick out: there is 2.95 mm of room behind the board. Also test the speed radar at the 6 ft setup first, because the ball sits at the edge of its beam.
- screen (drawn 164.9 x 102 x 15.15 mm): size, thickness, the four posts and their thread.
- servos-bearings-switches: the bearing (16 x 5 mm, 8 mm hole), the brass nut (the coupler slot takes one up to 6.8 mm thick), the servo body, its ear holes and the width of its arm (drawn 5.6 mm, a guess), its bag screws (drawn 2 x 8 mm), and one red limit switch: board 39 x 16 mm, the two holes along the lever side (drawn 19.2 mm apart, 3.4 mm wide), and how far the lever moves before it clicks. One of the three switches sits on back_middle, so back_middle, high_plate and leg_button wait for that too.
- cameras-lights-filters: camera board (drawn 32 x 32 mm, holes 28 x 28 mm apart), the outside of the lens (drawn 15.7 mm wide, its hole is 16.3 mm, so at most about 16 mm), light board (53 mm, 17 mm middle hole, plug about 5 mm out at the back, and above all the place, width and height of its three lights: drawn 16.6 mm wide and 10 mm high), filter (12.5 x 1.0 mm, it sits in a pocket 0.95 mm deep). The holes in camera_face_left, camera_face_right and light_seal depend on the three lights.
- raspberry-pi-fan: with the Active Cooler clipped onto the Pi, the height of its fan above the board (drawn 13.7 mm from the top of the board to the top of the fan). The tube of back_low_right ends 0.8 mm above the fan. If the real fan is lower, add the difference to `fan_gap`; if it is higher, the tube needs to be shorter. The 40 mm filter: the vent takes one up to 40.4 mm square and 0.5 mm thick.
- power-module-port-and-lights: power module WITHOUT its black base (drawn 55 mm high, 40 to 44 mm wide, about 20 mm from the solder side to the outside of its fan), and that its two plugs fit: round plug below, USB-C above. Charging port: flange (drawn 25 x 8 mm) and body (12.4 mm wide). Light switch board (34 x 17 x 12 mm).
- cables, for lower_right, upper_right, screen_back, tower_right, back_low_right and power_bracket: the two USB-A plugs at the Pi (at most 7.5 mm thick, 16 mm from the port), the two USB-C plugs of the Pi power cable (at most 9 mm thick, at most 11.5 mm out of the socket, at most 18.5 mm from the middle of the socket to the cable side and 12 mm to the other side, cable at most 5.5 mm thick) and the micro-HDMI plug. They are drawn from pictures.

How to print:

- rear_leg: the M10 x 1.5 thread is printed. No supports inside that hole. Print the small thread test piece first, in the same filament, lying the same way as in its file, 0.2 mm layers or finer.
- Supports: tower_left, tower_right (now under the roof of the channel that the leg slides in, about 52 mm wide, take them out from below), upper_left, upper_right, lower_left, lower_right, screen_frame, eye_left, eye_right, leg_bar, camera_face_left, camera_face_right (under the wide edge, and in the middle hole under the thin edge that the filter rests on), and the radar panels (small tongues only). A little or none on the rest.
- rear_leg: no support in the two peg pockets, they are only 8 mm wide. If the top of a pocket sags, file it until the pegs of the bar slide in.
- upper_left, upper_right: 4 walls, 40% infill, because their seats carry the rear leg.
- leg_bar is turned corner to corner so a 5 mm brim fits. Add the brim. Its two pegs need support under them and should be solid: 6 walls or more there. They carry the rear leg.
- Radar panels: 100% infill, front face down.
- leg_left, leg_right: lying on their front, as in the file. 5 walls, 50% infill.
- rod_coupler, drive_cup: 100% infill, no brim needed. The coupler stands on its wide end, the cup on its slotted side. A little support in the coupler's side slot.
- servo_holder_left, servo_holder_right: 5 walls, 100% infill, no supports.
- foot_sole: TPU 95A, 100% infill, pad down, no supports.
- screen-click-test: two small pieces with the same rails, spring arms and dents as the screen and case. ASA, 6 walls, supports. Slide the light piece into the other from the open end and feel the click. Do this before printing screen_frame, upper_left and upper_right.
- camera_face_left, camera_face_right: 100% infill, front face down, so the front comes out clean.
- filter_ring: TPU 95A, 100% infill, 0.2 mm layers or finer, no supports. It is 0.4 mm wider than its hole, so it should hold by itself.
- magnet_cap: 100% infill, flat side down, no supports.
- leg_button: lying on its flat side as in the file, 4 walls, 100% infill, no supports. It has 0.3 mm of room all round in its slide. If it sticks, sand it a little.
- visor: outside face down on the bed, as in the file, 184 x 129 mm. 6 walls, 100% infill, no supports. White, because black gets hotter in the sun.
- high_plate: 4 walls, 40% infill, because it carries the unit when you lift it by the recess. No supports.
- back_middle: 6 walls, 100% infill, because it carries the unit when you lift it by the recess. Outside face down as in the file. No supports, the ceiling of the recess is an 8 mm bridge.
- back_low_right: outside face down on the bed, as in the file, so the tube grows straight up. No supports. The tube is thin, so 3 walls or more and no brim inside it.
- vent_cap: TPU 95A, 100% infill, 0.2 mm layers, flat, no supports. Eight small ribs on its sides grip the hole. Too loose or too tight: change `width` (41 mm).
- screen_back: flat side down, with the two small blocks facing up.
- high_plate: 231.5 mm wide on the bed, so a brim of 4 mm or less. screen_frame: only 153 x 219 mm of it lies on the bed, so a brim up to 5 mm fits.
- camera_gasket and light_seal: TPU 95A, 0.2 mm layers, 100% infill, slow, no supports. The slanted lip of the gasket is one line wide and must stay soft. If a print comes out too stiff, black foam with a sticky back, 1.5 mm (1/16 in) thick, fits in the same places.
- Turn on the slicer's shrinkage setting for each filament. The nylon leg bar has to line up with the ASA case over 250 mm.
- power_bracket: back face down, as in the file. 4 walls, 40% infill, no supports.
- power_clip, port_holder: as in the file, 4 walls, no supports. power_clip 100% infill.
- visor_pad: TPU 95A, as in the file, 100% infill, 0.2 mm layers, no supports. Print 2.

Not a slicer check. Settings for every part not named above: the "faster settings" plan in launch-monitor/print-estimate. The spare radar panel thicknesses are in foss-launch-1.6-stls.zip.
