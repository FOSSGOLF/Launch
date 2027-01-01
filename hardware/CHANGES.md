# Hardware change notes

What changed in this folder and why. Newest at the top. For changes to the design itself between versions, see [DESIGN-CHANGES.md](DESIGN-CHANGES.md).

## December 31, 2026: parts list completed after Astra's review

**What**

- Added what was missing for a first build: the 40 mm filter for the Pi vent, foam for the battery cover and the power button, plastic-safe grease, a 13 mm wrench, a long thin Phillips screwdriver and side cutters.
- Also added four things found while checking that against the build steps: single-pin plug housings for the switch wires, a ruler and needle, a USB-C charger, and optional threadlocker. A soldering iron is listed for leads that turn out too thin.
- Tools and consumables have their own sections. Items without a price are marked and counted beside the total.
- The assembly page has a checklist of the easy-to-miss items.

**Why:** the list came from a spreadsheet that left out things already on hand. Someone starting from nothing would have been stopped partway through the build.

**Not checked:** prices for the new items, and whether housings from spare jumper wires fit the switch cables. No part, print file or drawing was changed.

## December 31, 2026: first upload of Foss Launch 1.6

**What:** added the 3D model, print files, assembly guide, wiring, parts list, long-range radar files and earlier reviews.

**Why:** so the whole design is in one public place, laid out so someone else can find what to buy, print and build.

**Changed from the original files**

- Folders have new names: `cad`, `print`, `assembly`, `wiring`, `parts`, `long-range-radar`, `reviews`. The model source is unpacked so changes to it can be seen.
- The parts list is a new CSV and page made from the 1.6 spreadsheet, for someone starting from nothing. It counts two lenses.
- The warnings and corrections for 1.6 are now in the README files.
- In the reviews, a spending section and links to pictures that aren't here were taken out.
- No part, print file, STEP file, drawing or board file was changed.

**Left out:** versions before 1.6, one-off model scripts, and other companies' documents.

**Not checked:** the plates in a slicer, a real print, or a real build.
