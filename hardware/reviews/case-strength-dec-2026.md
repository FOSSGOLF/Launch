# Launch monitor • Whole-case structural review

**Keep the basic case. Support the screen frame near the lower corners, improve the front ground contact, and verify the rear lock before loading the prototype.** The shell panels showed relatively low stress in this static model. The screen mount and stand joints deserve more attention than increasing infill everywhere.

*(The viewer, stress pictures and solver files are not in this repository.)*

The viewer opens at 75% infill for both the case and stand. Select **75% case + 100% rear stand** to see the recommended build. The standalone PNG maps show 100% infill.

## What the model predicts

The latest fixed-screen STEP supplied for this review has a 7-inch display and a 5 mm rear locking plunger. The 39-page plan estimates 7.8 lb with a 0.41 kg battery. The reference case uses solid Polymaker ASA for the shell and front supports and Siraya Tech Fibreheart PPA-CF Core for the rear leg and crossbar. The following estimates include the unit's weight.

| Condition | Peak ASA tension | Peak rear stand tension | Greatest movement | Rear load |
|---|---:|---:|---:|---:|
| Standing | 2.5 MPa | 3.8 MPa | 0.28 mm | 8.1 N |
| 5 N at center of display | 9.1 MPa | 8.8 MPa | 0.78 mm | 17.0 N |
| 5 N near upper display corner | 10.1 MPa | 8.4 MPa | 0.90 mm | 18.9 N |
| Same center press with guides seated | 7.6 MPa | 8.7 MPa | 0.75 mm | 16.9 N |
| 5 N side push high on case | 3.6 MPa | 3.8 MPa | 0.28 mm | 8.1 N |
| 5 N outward on battery door | 2.4 MPa | 6.1 MPa | 0.51 mm | 11.8 N |
| Future bay with hypothetical extra 0.5 kg | 2.3 MPa | 4.9 MPa | 0.36 mm | 10.1 N |
| Three times vertical weight, static | 6.7 MPa | 11.5 MPa | 0.84 mm | 24.4 N |

These are local peak values from the refined mesh. Use them to locate areas to inspect. They do not establish a load rating or predict a drop. More precise-looking figures in the CSV files are for comparing runs.

## Changes in priority order

1. **Give the front shoes more usable ground contact.** On a flat, hard surface, only a central pad about 12 mm across on each front shoe is at ground level. The forward portion is about 3 mm above it. The estimated center of mass is just 27 mm behind the front pad centers. A horizontal push toward the screen from the upper back, about 264 mm above ground, unloads the modeled rear support at about 3.6 N. Using the forward edge of the pads as the pivot gives about 4.3 N. This is the start of rocking. The wide shoe could catch the case after it rocks, or the pads could slip. A full overturn was not simulated. A ground-contact edge moved 15 mm farther forward would raise the ideal static threshold to roughly 6.3 N. Test a longer compliant sole and recheck leveling range, stowage and front-drive side loads. This calculation uses moment balance, assuming no sliding, as described in [Engineering Statics, slipping and tipping](https://engineeringstatics.org/pdf/statics.pdf#page=333).
2. **Take up play in the screen guides.** The 0.3 mm CAD gap lets the top screws carry a disproportionate part of the press. With a 5 N center press, the predicted local tension at the upper frame screw drops from 9.1 to 1.3 MPa when the guides seat immediately. The backing plate then governs at 7.6 MPa. Try removable compliant stops on the side rails, below the screen corners. Keep hard parts away from the glass, cables and radar opening. The seated-guide comparison is an ideal limit. A real pad needs a fit test.
3. **Verify the lock, crossbar and M4 seats.** At rest the rear foot carries about 8.1 N, rising to 18.9 N in the corner-press case. Keep the crossbar and rear leg solid for the first build. Check the M8 plunger thread in the leg. The STEP shows an 8 mm smooth cylinder. Confirm how the thread is produced. Check the roughly 4.4 mm engagement of the pin in its socket after the parts are printed. The previous detailed stand analysis used a fixed mount and 17.35 N at the rear. Its local stress values differ because the full assembly allows the case to flex.
4. **Check repeatable camera aim and battery retention.** In the solid model the relative camera housing rotation is about 0.008° standing and 0.019° during the center press. These are housing rotations, not shot errors. Recheck alignment after the stand settles and after transport. A 4 N lateral load applied at the small battery clip produced 4.3 MPa local ASA tension. Verify retention using an inert battery dummy and a secondary restraint. The model assumes an engaged latch.

## Print choices

| Infill for both material groups | Movement at rest | Movement with 5 N center press | Movement with 5 N corner press |
|---|---:|---:|---:|
| 50% | 0.35 mm | 0.92 mm | 1.08 mm |
| 75% | 0.31 mm | 0.84 mm | 0.98 mm |
| 100% | 0.28 mm | 0.78 mm | 0.90 mm |
| 75% ASA with solid rear stand | 0.29 mm | 0.81 mm | 0.93 mm |

**First prototype choice** — 75% ASA with about 2 mm of solid walls and a solid PPA-CF Core stand. Make screw bosses locally solid. The last row models the mixed build, excluding any extra local boss reinforcement. Print direction and layer bonding can outweigh these small differences.

## Limits and verification

- Mechanical inputs come from [Polymaker ASA](https://polymaker.com/wp-content/tech-docs/PolyLite_ASA_PIS_EN_V1.3.pdf#page=6) and [Siraya Tech PPA-CF Core](https://siraya.tech/pages/siraya-tech-fibreheart-ppa-cf-core-tds). The reference moduli are 2.379 and 9.30 GPa, respectively, with assumed Poisson ratio 0.35. Reduced infill uses an approximate 2 mm solid shell and core stiffness multiplied by the square of the infill fraction. All comparisons retain the same total mass. A lower-stiffness sensitivity run uses 1.965 GPa ASA and 2.508 GPa for the stand, based on [wet annealed Fiberon PA6-CF20](https://fiberon.polymaker.com/wp-content/uploads/TDS_FIBERON-PA6-CF20_V1.1_EN.pdf). It estimates 1.75 mm maximum movement during the center press. This changes both moduli, so the difference cannot be attributed to one filament alone.
- The whole-assembly model uses 27 structural parts, 796,145 first-order tetrahedra and 226,026 nodes. A separate 403,610-element model predicted 0.62 mm versus 0.78 mm maximum movement at the center press. The corner-press peak ASA stress changed from 7.0 to 10.1 MPa. Thin parts can appear too stiff and local peaks remain mesh-sensitive. The solver checked force balance and the relative numerical residual was below 0.000001 in the reference run.
- The FE model includes both shell halves at both heights, covers, plates, camera holders, display support, battery latch and clip, foot towers, front legs, shoes, crossbar and rear leg. The three support patches use a 3-2-1 restraint. Screw areas and drive trains are idealized rigid connections. Pin seats share translations with independent rotations. Ten guide patches can transmit compression across the nominal gap. No strength is assigned to glass or electronic boards. Screen force is distributed through its mount positions. The battery bears on the lower shell. The 225 g display, electronics and hardware masses are estimated and residual weight is spread over the structure. Replace these estimates with three measured foot loads before finalizing the stand.
- The geometry check found one very small nominal overlap between the upper shell and tilt sensor, around 0.04 mm³. Check that the sensor sits flat. Printed tolerances, actuator thrust capacity, thread pullout, latch release, stand cycling, accidental impact, hot storage, creep, weather sealing, electrical and tracking performance remain unverified.
- Verify on a restrained prototype with dummy masses. Measure the three foot loads, rocking and screen movement. Check for permanent deformation, cracks, release of the lock or shifts in calibration. Use a qualified mechanical review before relying on strength. Never treat a simulated overload as a safe test weight.

## Files

In Results, std is the solid reference, 50 and 75 vary both materials, skin keeps the rear stand solid and uses 75% ASA, and soft is the lower-modulus sensitivity case. The details files report each printed part under each condition. The soft summary retains the default column name for the rear stand. Its stand properties are the PA6-CF20 sensitivity values above. The Solver folder contains the meshes, solver source and rerun instructions.
