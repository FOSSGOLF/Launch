# Rear stand stress review

**Prototype the leg and crossbar in Siraya Tech Fibreheart PPA-CF Core at 100% infill if your printer can produce well-bonded layers.** For a lighter version, try 75% with solid regions around both pivots, the locking pin and the four mounting screws. The localized solid regions are a proposed improvement. The table below uses uniform core settings. Keep Polymaker ASA for the enclosure. Verify the attachment to the ASA case separately.

The analysis uses the re-uploaded launch-monitor-now.step and 39-page plan, especially pp. 7, 15, 22, 23 and 27. This version uses a 5 mm Winco plunger. The earlier 3 mm slide-lock concept and its 7.7× estimate do not apply.

## Fix the plunger mount first

The STEP shows a smooth Ø8.0 mm cylinder through 16 mm of the leg where the plunger body needs an **M8 × 1.25 thread**. If that is a simplified thread representation, make sure the manufacturing model or drawing supplies the actual thread. Printing an 8 mm smooth bore leaves no material to tap to M8. The nominal cutting-tap drill is 6.8 mm. Calibrate with a same-orientation test piece and check the thread after processing. Verify the thread specification and plunger engagement before loading. [Winco part dimensions](https://www.globalindustrial.com/p/indexing-plunger-w-knob-zinc-5-0-24-0n-pressure-m8-1-25-thread-5-5mm-pin) · [Tap drill reference](https://www.olympusmachining.com/downloads/olympus-tap-drill-chart.pdf#page=2)

The Ø5 mm pin projects 5 mm across a 0.6 mm gap, giving about **4.4 mm engagement** in a Ø5.2 mm socket. There is about 2.4 mm of plastic at the thin outer edge of the socket. Add material around that boss if clearance allows. Check the folding path before enlarging it. A sleeve would require a larger boss. Check the M5 pivot screw bearing surfaces and thread retention too.

## Estimated vertical foot movement

The plan estimates 7.8 lb including battery. The model applies **17.35 N** vertically at the rear foot, half the estimated weight. The actual rear reaction depends on balance and leveling. Values below are movement relative to the case mounts, with free horizontal slip. They exclude play between parts.

| Core infill | PPA-CF Core, unannealed | PA6-CF20, dry and annealed | PA6-CF20, wet and annealed | Leg peak tension | Bar peak tension |
|---|---:|---:|---:|---:|---:|
| 50% | 0.24 mm | 0.26 mm | 0.91 mm | 4.64 MPa | 7.48 MPa |
| 75% | 0.21 mm | 0.23 mm | 0.78 mm | 4.29 MPa | 7.18 MPa |
| 100% | 0.19 mm | 0.20 mm | 0.69 mm | 4.02 MPa | 7.20 MPa |

At 100% the rearward component is approximately 0.41 mm for PPA, 0.45 mm for dry PA6 and 1.54 mm for wet PA6. The socket is the highest-stress location for 75% and 100%. At 50%, the highest local reading moves to the crossbar near the case mount on the locking side. The 0.02 MPa difference between the 75% and 100% bar peaks is below model resolution.

At **twice the assumed rear load**, the solid bar peak scales to 14.4 MPa. At **three times the assumed rear load** it scales to 21.6 MPa. The latter approaches the published 25.5 MPa wet PA6-CF20 through-layer coupon tensile strength. This comparison cannot establish a safety factor. A coupon does not capture the local bearing load, layer orientation, thread roots, wear, creep, heat or impact.

*(The stress picture is not in this repository.)*

## Load path and case

The rear contact sits about 55.4 mm horizontally from the pivot. The locking pin sits 10.0 mm from the pivot axis. If the pin alone reacts the closing torque, the tangential force is about **96 N** at 17.35 N on the foot. Average projected bearing pressure is about 4.4 MPa. Friction, clearance, edge contact and any stop engagement change the distribution.

A separate reaction check on the coarser solid model gave a maximum resultant of about 88 N at one M4 station. Dividing its transverse component by a 4 × 13.2 mm projected area gives about 1.6 MPa nominal bearing pressure for full contact at the ASA mounting ear. This is a rough check. The ASA shell, screw threads and mounting-ear flex were excluded from the solid mesh. Check pull-through, layer splitting and permanent motion there under load. [Polymaker ASA reference](https://polymaker.com/wp-content/uploads/lana-downloads/PolyLite_ASA_TDS_EN_V5.4.pdf)

## Method and limits

- Gmsh 4.15 and CalculiX 2.23. Linear 3D static analysis of the STEP rear leg and crossbar. The refined mesh used 127,955 ten-node tetrahedra and 206,501 mesh nodes. The coarser mesh used 54,278 tetrahedra. Solid-case vertical motion changed by about 1% and the peak bar stress by about 15% with refinement. Local peaks are approximate.
- The two M5 pivot seats and one locking seat use ideal rigid bearing patches connected by common translation points with independent rotations. The four mounting bores are fixed. A vertical force is distributed over the foot contact strip. A coarse offset-load trial on the locking side gave 0.68 mm vertical motion for wet solid PA6. This is a static model without joint slip, screw preload, gravity on individual parts or contact nonlinearities.
- Assumed 2 mm solid shell, including around holes. Each core uses its solid modulus times the square of the infill fraction, with Poisson ratio 0.35 throughout. A coarser sensitivity run changed that exponent from 2 to 1. Estimated wet PA6 vertical movement at 50% changed from 0.96 to 0.82 mm. Actual slicer paths were unavailable. The model cannot distinguish infill patterns, voids or weak layers.
- Both parts use the same material in each comparison. Under force control and uniform stiffness scaling the stress field stays the same. Displacement scales inversely with modulus. The CSV contains the solved load cases and analytically scaled results. It does not represent 81 independent physical tests.
- [Polymaker Fiberon PA6-CF20 data](https://fiberon.polymaker.com/wp-content/uploads/TDS_FIBERON-PA6-CF20_V1.1_EN.pdf) are the assumed PA6 grade. The in-plane moduli are 8.64 GPa dry and 2.51 GPa wet after annealing. The wet condition used water immersion and is a sensitivity case. Ordinary outdoor humidity may give different results. [Siraya Tech Fibreheart PPA-CF Core data](https://siraya.tech/pages/siraya-tech-fibreheart-ppa-cf-core-tds) give 9.30 GPa unannealed. The published data do not establish printed through-layer strength for this hinge. The comparison estimates stiffness only.

## Before using the monitor

Print and fit a spare hinge and lock section first. After conditioning, verify full pin travel, positive engagement and retention. Measure rear support weight with all three contact points at equal height. Test a restrained stand and case with dummy weights and a secondary support, away from people and electronics. Check movement after settling, repeated locking, warm exposure and moisture. Reject cracking, pin disengagement, hole growth or residual deformation. Establish an allowable load with a qualified mechanical reviewer before relying on it. No safe maximum, lifetime or proof load has been established.
