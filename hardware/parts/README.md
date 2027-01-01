# Parts list, Foss Launch 1.6

| | Priced | Not priced yet |
|---|---:|---:|
| Parts and consumables | **$1,192.14** | 6 small items |
| Tools you can use again | $25.97 | 6 items, many people own them |

**The total is not complete.** Items marked "not priced" are not in it, and neither are tax, shipping, filament or the long-range radar. Prices were seen on December 31, 2026 or are estimates (est.), and they will change.

- [parts-list.csv](parts-list.csv): this list, with what each item is for. Opens in any spreadsheet.
- [screws.csv](screws.csv): every screw size, how many, and where it goes
- [filament.csv](filament.csv): grams and hours for each printed part

**Before you buy or print**

- Nothing has been built yet. No part on this list is proven in the finished unit.
- Measure the real parts before you print what holds them. The full list is in [print/parts/README.md](../print/parts/README.md).
- Of the three JST plug sizes, buy only the one that fits, after the cameras and lights arrive. The cost above counts all three.
- The screen and the angle radar usually bring cables. Try those before you buy others.

## Computer and radars

| Item | Part number | Qty | Cost | Check |
|---|---|---:|---:|---|
| [Raspberry Pi 5 kit, RasTech, 8 GB](https://www.amazon.com/s?k=RasTech+Raspberry+Pi+5+8GB+kit+64GB) | 64GB Edition kit | 1 | $239.89 | Check that it includes a cooler with a fan |
| [Speed radar, OPS243-A-CW-RP](https://www.mouser.com/en/ProductDetail/OmniPreSense/OPS243-A-CW-RP?qs=T3oQrply3y%2B5pADMfiP69Q%3D%3D) | OPS243-A-CW-RP | 1 | $224.00 | Must be the version without Wi-Fi |
| [Angle radar, TI IWR6843LEVM](https://www.mouser.com/c/?q=IWR6843LEVM) | IWR6843LEVM | 1 | $206.52 |  |
| [Tilt sensor, Adafruit LIS3DH](https://www.adafruit.com/product/2809) | Adafruit 2809 | 1 | $4.95 |  |
| [Qwiic cable kit, elechawk 12-pack](https://www.amazon.com/s?k=elechawk+Qwiic+STEMMA+QT+cable+kit+12+pack) | 12-cable kit | 1 | $9.99 | The four loose ends at the Pi must be FEMALE sockets. If the kit has only male pins there, 4 female to female jumper wires go between |

## Cameras and lights

| Item | Part number | Qty | Cost | Check |
|---|---|---:|---:|---|
| [Camera, InnoMaker OV9281](https://www.amazon.com/dp/B09WTP5GZH) | CAM-MIPIOV9281 (B09WTP5GZH) | 2 | $59.18 | Check the hole spacing (28 x 28 mm drawn), that the lens unscrews and is M12, and the plug on J3 |
| [Lens, PATIKIL 8 mm M12](https://www.amazon.com/s?k=PATIKIL+8mm+M12+CCTV+camera+lens) |  | 2 | $19.78 | No 650 nm filter inside. Measure the outside: 15.7 mm is drawn, the hole is 16.3 mm |
| [Lens filters, 850 nm, 12.5 mm, 2-pack](https://www.amazon.com/dp/B0F265W4MC) | B0F265W4MC | 1 | $17.09 | Must be the 850 nm size, never 650 nm |
| [Infrared light boards, 3 LEDs](https://www.ebay.com/sch/i.html?_nkw=3+array+IR+led+board+CCTV+5133) |  | 2 | $22.00 | Exact listing not confirmed. Check watts, plug, plus and minus, and that they are 850 nm. Measure the three lights, 16.6 mm wide and 10 mm high drawn |
| [Camera pulse driver, Adafruit 5648](https://www.adafruit.com/product/5648) | Adafruit 5648 | 1 | $3.95 | Not yet proven with two cameras at full speed |
| [Pulse driver cable, Adafruit 3894](https://www.adafruit.com/product/3894) | Adafruit 3894 | 1 | $1.25 | The red one gets cut off and goes into the 3.3 V connector |

## Screen

| Item | Part number | Qty | Cost | Check |
|---|---|---:|---:|---|
| [Eyoyo 7 in touchscreen](https://www.amazon.com/s?k=Eyoyo+7+inch+1024x600+IPS+touchscreen+Raspberry+Pi) |  | 1 | $45.99 | Measure the size and corner screw thread. Check that it turns on by itself |

## Battery and power

| Item | Part number | Qty | Cost | Check |
|---|---|---:|---:|---|
| [Battery, TalentCell 12 V, 76.65 Wh](https://www.amazon.com/dp/B0FV278YQJ) | PB030201-35 (B0FV278YQJ) | 1 | $48.99 | Check its size, heat rating, and whether it runs the box while charging |
| [Pi power module, Geekworm Pi5-5V5APD](https://geekworm.com/products/rpi5-5v5a-pd) | Pi5-5V5APD, DC5521 | 1 | $16.50 | Used without its black base. Its holder takes boards 40 to 44 mm wide, 55 mm high is drawn. Measure it |
| [Pi power cable, Conable 2-pack, T-shaped plugs](https://www.amazon.com/dp/B0CKF5GGNN) | B0CKF5GGNN, 1 ft 2-pack | 1 | $3.99 | Drawn from the seller’s picture, no plug size is listed. Fits if the plug is at most 9 mm thick, stands at most 11.5 mm out of the socket and reaches at most 18.5 mm from the middle of the socket to the cable side and 12 mm to the other side, with a cable at most 5.5 mm thick. Measure it before printing the right upper case, right foot tower, right lower back cover and power module holder |
| [USB-C panel extension, Poyiccot, 1 ft](https://www.amazon.com/dp/B0HDH335JG) | B0HDH335JG | 1 | $9.87 | Listed for 60 W. Its flange (25 x 8 mm drawn) is held by a printed holder, its own two screws aren’t used |
| [Battery leads, 18 gauge, 2-pack](https://www.amazon.com/s?k=1.6FT+18AWG+DC+5.5x2.1mm+right+angle+power+cable+male+to+male+2+pack) |  | 1 | $6.64 | Check with a multimeter that the center is positive |
| [Battery reader, Adafruit INA219](https://www.adafruit.com/product/904) | Adafruit 904 | 1 | $9.95 | The 12 V wire goes on its Vin+ screw, never on the Pi |
| [Light switch board, 5-pack](https://www.amazon.com/s?k=MOSFET+PWM+trigger+switch+module+5-36V+15A+5+pack) |  | 1 | $9.99 |  |

## Cooling

| Item | Part number | Qty | Cost | Check |
|---|---|---:|---:|---|
| [Fan, 60 mm, 2-pack](https://www.amazon.com/dp/B072MH2ZG9) | B072MH2ZG9 | 1 | $6.99 | Check the hole spacing, 50 mm drawn |
| [Fan dust filters, PDETVEO, 20-pack](https://www.amazon.com/s?k=PDETVEO+60mm+fan+dust+filter+20+pack) |  | 1 | $5.29 |  |
| Dust filter for the Pi vent, 40 mm |  | 1 | not priced | 40 x 40 mm, about 0.5 mm thick, with four corner holes. Or cut one of the spare 60 mm filters to 40 x 40 mm and buy nothing |

## Leveling feet and rear leg

| Item | Part number | Qty | Cost | Check |
|---|---|---:|---:|---|
| [Threaded rods, uxcell 80 mm, 4-pack](https://www.amazon.com/s?k=uxcell+M8+x+80mm+fully+threaded+rod+304+stainless+4+pcs) | M8 x 80 mm size | 1 | $7.85 |  |
| [Brass hex nuts, Kozelo 10-pack](https://www.amazon.com/s?k=Kozelo+M8-1.25+brass+hex+nuts+10+pack) |  | 1 | $6.29 | Measure one. 13 mm across the flats is drawn, and up to 6.8 mm thick fits |
| [Limit switches, YFUSET red, 20-pack](https://www.amazon.com/s?k=YFUSET+limit+switch+module+20+pack) |  | 1 | $10.99 | The green wire of each cable has to move into its own single plug. Replaces the upright REIFENG ones, which do not fit |
| [Spring pin, PATIKIL knob plunger](https://www.amazon.com/s?k=PATIKIL+M10x1.5+spring+plunger+knob) | M10 x 1.5 size | 1 | $9.89 | Check that it is the M10 x 1.5 one |
| [Leg magnets, countersunk, 20-pack](https://www.amazon.com/s?k=Spencer+20+pack+disc+countersunk+hole+magnets+1%2F2x1%2F8+12x3mm) |  | 1 | $10.88 | Turn each case magnet so its pair pulls together |
| [Servos, FEETECH FS90MR, 5-pack](https://www.amazon.com/dp/B0FN32FFPM) | B0FN32FFPM | 1 | $26.30 | Measure one before printing the servo holder and drive cup |
| [Thrust bearings, uxcell F8-16M, 4-pack](https://www.amazon.com/s?k=uxcell+F8-16M+thrust+bearing+4+pack) | F8-16M | 1 | $7.85 |  |

## Wiring

| Item | Part number | Qty | Cost | Check |
|---|---|---:|---:|---|
| [Camera ribbons, 50 cm, 2-pack](https://www.amazon.com/s?k=Raspberry+Pi+5+CSI+camera+cable+22+pin+to+15+pin+0.5m+2+pack) |  | 1 | $9.70 | Check the pin counts |
| [Jumper wires, EDGELEC 120-pack](https://www.amazon.com/s?k=EDGELEC+50cm+jumper+wires+120pcs) |  | 1 | $13.29 | Needed: 6 male to female for the servos, 4 female to female for the speed radar, 5 with a female plug and one end stripped. The seller doesn’t give the gauge. Wires that go into lever connectors must be 24 gauge or thicker, so check that first |
| [Lever connectors, WAGO 221, 28-piece kit](https://www.amazon.com/s?k=WAGO+221+lever+nuts+28pc+compact+splicing+connector+assortment) | P221-28 | 1 | $21.39 | Made for 24 gauge and thicker. Strip 11 mm, don’t fold the wire. Tug-test each one |
| [Plug leads, JST PH 2.0 mm, 10 pairs](https://www.amazon.com/dp/B0D9VJD2G9) | B0D9VJD2G9 | 1 | $8.00 est. | Wait until the cameras and lights are here and buy only the size that fits. Check plus and minus with the multimeter |
| [Plug leads, JST XH 2.54 mm, 10 pairs](https://www.amazon.com/dp/B087N6WB76) | B087N6WB76 | 1 | $8.00 est. |  |
| [Plug leads, micro JST 1.25 mm, 20 sets](https://www.amazon.com/dp/B07DL2FYCV) | B07DL2FYCV | 1 | $8.00 est. |  |
| [Micro-HDMI to HDMI cable, 2 ft](https://www.amazon.com/s?k=right+angle+micro+hdmi+to+hdmi+thin+cable+2ft) | Not picked yet | 1 | $10.00 est. | Wait until the screen’s box is open, it brings an HDMI cable. No exact product confirmed. 50 cm was not checked |
| [Angle radar cables, 9 in, 2-pack](https://www.amazon.com/dp/B01N5OOYE1) | B01N5OOYE1 | 1 | $9.00 est. | Wait until the radar’s box is open, it brings a cable. The USB-A end must bend left and be at most 7.5 mm thick and 16 mm long from the port. The micro-USB plug may stand at most 9.4 mm above the socket on the radar board |
| [Screen USB cable, 2 ft](https://www.amazon.com/s?k=left+angle+usb+a+to+straight+usb+c+cable+2ft+data) | Not picked yet | 1 | $10.00 est. | Wait until the screen’s box is open, it brings a USB cable. No exact product confirmed. A longer one has to be folded into the empty bay. Same USB-A size limit as the angle radar cable, a straight plug does not fit |

## Screw kits

| Item | Part number | Qty | Cost | Check |
|---|---|---:|---:|---|
| [Flat head screw kit, KOXXIAMOQ, 810 pieces](https://www.amazon.com/s?k=KOXXIAMOQ+810+pcs+M3+flat+head+screw+kit) |  | 1 | $8.97 | Measure a washer, 7 mm wide and 0.5 mm thick is drawn |
| [Pan head screw kit, HanTof, 900 pieces](https://www.amazon.com/s?k=HanTof+900+pcs+pan+head+screw+kit+M2+M2.5+M3) |  | 1 | $7.99 |  |
| [Nylon screw kit, Glarks, 360 pieces](https://www.amazon.com/s?k=Glarks+360+pcs+M3+nylon+screw+kit+white) |  | 1 | $9.99 | Measure a head, 6 mm wide and 2.4 mm high is drawn |

## Consumables

Used up or cut to size during the build.

| Item | Part number | Qty | Cost | Check |
|---|---|---:|---:|---|
| [Two-wire cable, 22 gauge, 25 ft](https://www.amazon.com/s?k=22+AWG+2+conductor+electrical+wire+25ft) |  | 1 | $8.88 |  |
| [Double-sided tape, SANKA 5952](https://www.amazon.com/s?k=SANKA+5952+double+sided+tape+heavy+duty+1%2F2+in+x+15.6ft) | 1/2 in x 15.6 ft size | 1 | $6.08 | About 1 mm thick is drawn. Check that it is rated for at least 180 °F |
| Soft foam tape, 10 mm wide, 3 mm thick |  | 2 strips, 60 mm long | not priced | Soft, sticky on one side. Test the battery plug before you stick it on |
| Soft open-cell foam, 6 mm thick |  | 1 piece, 9 x 6 mm | not priced | Must spring back after every press. Firm foam is not a substitute |
| Plastic-safe grease |  | a little | not priced | It must be safe for ASA and nylon. Some greases crack plastic |
| Blue threadlocker (optional) |  | 2 drops | not priced | Keep it off the ASA parts |
| Single-pin female plug housings, 2.54 mm |  | 4 | not priced | Housings taken off spare jumper wires may do. Not checked with the real switch cables |

## Tools

Not part of the unit. Skip what you already own.

| Item | Part number | Qty | Cost | Check |
|---|---|---:|---:|---|
| [Multimeter, AstroAI](https://www.amazon.com/s?k=AstroAI+multimeter+2000+counts) | 2000 counts | 1 | $15.99 |  |
| [Wire strippers, DOWELL, 2-piece set](https://www.amazon.com/s?k=DOWELL+wire+stripper+2+piece+set+10-22+22-30+AWG) | 10-22 and 22-30 AWG set | 1 | $9.98 |  |
| Hex key, 2 mm, L-shaped |  | 1 | in the screw kit | Comes in the flat head screw kit. A straight driver does not fit everywhere |
| Open-end wrench, 13 mm |  | 1 | not priced | Measure a nut first, 13 mm across the flats is drawn |
| Phillips screwdriver, long and thin |  | 1 | not priced | At least 100 mm long. The shaft can be at most 5 mm thick for the servo screws |
| Side cutters |  | 1 | not priced |  |
| Ruler and needle |  | 1 each | not priced |  |
| USB-C charger |  | 1 | not priced | 45 W or more is best |
| Soldering iron (only if needed) |  | 1 | not priced | Needed only if a lead is thinner than 24 gauge. Check each one first |

## Screws

All from the kits above, except the four that come with the servos. No glue, tap or inserts.

| Size | Qty | Where |
|---|---:|---|
| Nylon kit, M3 × 6, white | 8 | 4 on each radar. Hand tight. 8 mm is too long for the angle radar |
| Flat kit, M3 × 6 | 2 | Magnet cap. One also makes the threads for the nylon screws first |
| Flat kit, M3 × 8 | 28 | Low plates, low back covers, upper side covers, screen back, power module holder, battery clip, charging port holder |
| Flat kit, M3 × 10 | 23 | High plate, case sides, screen recess, leg magnets, screen lock, drive cups, rear hole of the servo holders. 7 spare |
| Flat kit, M3 × 12 | 18 | Under the foot towers, case sides into the towers, middle back cover, front hole of the servo holders |
| Flat kit, M3 × 14 | 2 | Top of the high plate |
| Flat kit, M3 × 16 | 2 | Upper case seam |
| Flat kit, M3 × 18 | 4 | 2 in the hinge of the flip-up visor, 2 leg stops |
| Flat kit, M3 × 20, plus 8 M3 nuts | 8 | The two fans, with the nuts |
| Flat kit, M3 × 30 | 8 | 6 on the leg bar from behind, 2 on the rear leg hinge |
| Flat kit, M3 washer | 2 | Battery latch |
| Pan kit, M2 × 6 | 8 | The two camera boards |
| Pan kit, M2.5 × 6 | 10 | Pi, battery reader, pulse driver |
| Pan kit, M2.5 × 8, plus 2 M2.5 nuts | 12 | 6 on the three limit switches, 4 in the screen posts (the thread is a guess), 2 on the tilt sensor |
| Pan kit, M3 × 8 | 13 | Camera housings, lower case seam, latch, power module clip. 12 spare |
| Pan kit, M3 × 16 | 1 | Power button pin |
| Servo bag screws | 4 | 2 for each servo |

## Filament

Estimates for 0.2 mm layers with supports, not slicer results. Add spare for test pieces, the radar test panels (about 70 g of white ASA) and failed prints.

| Filament | Pieces | Grams |
|---|---:|---:|
| White ASA | 26 | 1333 |
| Carbon fiber nylon (PA6-CF or PPA-CF), black | 8 | 288 |
| Black ASA | 4 | 105 |
| White TPU 95A | 11 | 9 |
| Green ASA | 2 | 8 |
| Red ASA | 2 | 3 |
