# Detail audit: how many parts are still simple shapes

Measure: a part counts as "simple" when its solid has 8 faces or fewer, i.e. it is one box, cylinder or plain loft.
Counted over the whole CAD model (f1car.cad.parts.all_parts). First table: 1 January 2027, before the detail passes.

| System | Parts | Simple shapes |
|---|---|---|
| Aero | 29 | 12 |
| Chassis | 15 | 2 |
| Suspension, wheels, brakes | 50 | 46 |
| Powertrain | 98 | 85 |
| Systems | 31 | 28 |
| Fasteners | 108 | 4 |
| **All except fasteners** | **223** | **173** |

The fasteners are drawn properly (heads, shanks, washers, nuts). Most of what they hold together is not.

## After the powertrain pass

| System | Parts | Simple shapes |
|---|---|---|
| Aero | 29 | 12 |
| Chassis | 15 | 2 |
| Suspension, wheels, brakes | 50 | 46 |
| Powertrain | 98 | 1 |
| Systems | 31 | 28 |
| **All except fasteners** | **223** | **89** |

The one simple powertrain part left is the tailpipe, which is a plain tube by regulation (C3.9.2).
Redrawn: energy store, crankcase, gear cluster, turbocharger, MGU-K and its geartrain, cylinder heads (chambers, ports, plug wells, exhaust flanges),
cam covers, exhaust manifolds (now on the outboard side of the heads, running to the turbine inlets; they were drawn inside the V before, which
contradicted the valve layout), intake plenum with runners, clutch, bevel pinion, final drive gear, differential, driveshafts with joints and boots,
valves, spark plugs, injectors, camshafts with lobes, oil pump stack, water pump, cam drive cover, pistons (ring grooves, pin bosses), gearbox shafts.

Two defects found while doing this: the crankshaft was 14 separate solids (0.5 mm gaps between pins, webs and journals) and each piston's pin
floated inside the piston. Both are now single solids.

Limits of this pass: more faces is not the same as a finished part. No part has casting draft, fillets on every edge, oil galleries or
water jackets, and gear teeth are straight-flanked. The new exhaust routing has not been checked for clearance to the bodywork or rear suspension.

## After the brakes, hubs and uprights

Suspension, wheels, brakes: 34 of 50 still simple (was 46). All except fasteners: **77 of 223** (was 173 at the start).
Redrawn on all four corners: brake discs (two rows of radial vent holes, drive scallops), calipers (two bodies, bridge with window, piston bosses,
pads, bleed nipple), hubs (hollow stub axle, bearing seats, disc bell, drive flange with six pegs), uprights (bored bearing housing, ball-joint bosses,
caliper lugs). Not touched: tyres, rims and the suspension links, because the airflow model uses those shapes and changing them would move the aero baseline.
The caliper is still visibly a block with features on it, not a machined monobloc shape.

## After the systems pass

Systems: 0 of 31 still simple (was 28). All except fasteners: **49 of 223** (was 173 at the start).
Redrawn: oil tank, hydraulic manifold, pedals with master cylinders, extinguisher, ballast, steering rack, column and wheel, rockers, dampers,
heave elements, anti-roll bars, side-impact tubes, ECU, power box, 12 V battery, charge-air cooler.
Left: 34 suspension and wheel parts (links, tyres, rims: shared with the airflow model), 12 aero parts, 2 chassis parts, the tailpipe.
The driver is two separate solids (helmet and body do not touch); left alone because the airflow model uses that shape.

## Order of work

1. Powertrain: energy store, crankcase (done); gear cluster with real teeth (done); then cylinder heads and cam covers, turbo housings, MGU-K casing, exhaust manifolds, clutch, differential, driveshafts with joints, valves, injectors, plugs.
2. Wheels and brakes: vented discs with bells, calipers with bridge and pistons, rims with spokes and wheel nut, hubs with bearings, tyres with a real carcass profile.
3. Suspension: wishbones with end fittings and flexures, rockers, dampers with springs, pushrod ends.
4. Systems: radiators with cores and tanks, side-impact structures, steering rack, electronics boxes with connectors.
5. Aero: endplates, pylons and floor parts with real edge radii and thickness.

Each part keeps its engineered dimensions, position and mass; what changes is that it is drawn as the part, not as its bounding shape.
This table is re-counted after each pass.
