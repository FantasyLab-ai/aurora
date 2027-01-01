# Detail audit: how many parts are still simple shapes

Measure: a part counts as "simple" when its solid has 8 faces or fewer, i.e. it is one box, cylinder or plain loft.
Counted over the whole CAD model (f1car.cad.parts.all_parts), 1 January 2027, before this pass.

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

## Order of work

1. Powertrain: energy store, crankcase (done); gear cluster with real teeth (done); then cylinder heads and cam covers, turbo housings, MGU-K casing, exhaust manifolds, clutch, differential, driveshafts with joints, valves, injectors, plugs.
2. Wheels and brakes: vented discs with bells, calipers with bridge and pistons, rims with spokes and wheel nut, hubs with bearings, tyres with a real carcass profile.
3. Suspension: wishbones with end fittings and flexures, rockers, dampers with springs, pushrod ends.
4. Systems: radiators with cores and tanks, side-impact structures, steering rack, electronics boxes with connectors.
5. Aero: endplates, pylons and floor parts with real edge radii and thickness.

Each part keeps its engineered dimensions, position and mass; what changes is that it is drawn as the part, not as its bounding shape.
This table is re-counted after each pass.
