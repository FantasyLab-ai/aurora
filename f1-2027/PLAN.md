# AURORA-27 programme plan

Goal: engineer a Formula 1 car to the FIA 2027 Technical Regulations in real
engineering software, detailed down to individual fasteners, and judge it by
simulation against the pace of the real grid.

## What "real" means here

A works F1 car is roughly 15 000 designed parts and several hundred engineers
for a year, and three things are outside any outsider's reach:

- **The power unit.** It is designed and homologated by a registered PU
  manufacturer (Article C5, Appendix C5). Like every customer team, we package
  a supplied PU; we model its performance, mass and volume, not its internals.
- **FIA-only inputs.** Several legality volumes exist only as CAD parts on the
  FIA portal (Appendix C2 §2.1), and several limits live in FIA documents that
  are not public (e.g. FIA-F1-DOC-111 for ERS power-vs-speed curves).
- **Physical validation.** Crash tests, wind tunnel, tyre data and track running.

Everything else is engineering that can be done properly, and the plan is to do
it in the order a real team does: requirements, then performance targets, then
architecture, then detail. Detail before targets is how you end up with a
beautifully bolted slow car.

## Toolchain (all open, all scriptable)

| Job | Tool | Output |
|---|---|---|
| Regulations | `tools/regs_extract.py` (pdfplumber) | as-amended text, `regs/regs_2027.yaml` |
| CAD | CadQuery (OpenCascade kernel) | STEP - opens in CATIA, NX, SolidWorks, Fusion, FreeCAD |
| Lap time | `f1car/lapsim.py` | lap time, energy use, sensitivities |
| Competitor data | F1DB results, TUMFTM track maps | `results/benchmark_2026.json` |
| CFD (phase 3) | OpenFOAM + snappyHexMesh | ClA / CdA / balance maps |
| FEA (phase 4) | CalculiX + gmsh | stress, stiffness, reserve factors |
| Fasteners | `f1car/fasteners.py` | sizing, torque, CAD of every screw |

The single source of truth is `car/car.yaml`. CAD, compliance and simulation
all read it, so a change to a hardpoint or a mass shows up everywhere.

## Phases

| # | Phase | Deliverable | Exit test | Status |
|---|---|---|---|---|
| 0 | Regulations | machine-readable limits with article references; compliance checker | checker catches seeded violations | **done** (subset, see below) |
| 1 | Performance targets | calibrated lap sim; grid benchmark by season; sensitivities | reproduces poles to < 1 % | **done** for 2026 (0.59 % mean); 2027 path waits for data |
| 2 | Architecture | reference volumes, datums, mass and CoG budget | layout compliant; budget closes | **done** (first pass) |
| 3 | Aerodynamics | surfaces inside the volumes; CFD for both aero modes | car makes target downforce | **CFD loop working; car makes none yet** - cause isolated to the front end starving the floor |
| 4 | Structures | survival cell, roll hoop, impact structures against C12/C13 | FE reserve factors >= 1 on every C13 test | joints to the C13 test loads only; no FE yet |
| 5 | Suspension and steering | kinematics, member loads, uprights, dampers | geometry rules met; members sized | front kinematics, all link loads and bolts **done**; rear kinematics not signed off |
| 6 | Powertrain | PU model, component design, cooling, gearbox | every component check passes | **done to hand-calc level**; piston pin open |
| 7 | Systems | brakes, hydraulics, electrics, fuel, safety equipment | per-article checks | brake energy and mounts only |
| 8 | Detail design | every joint, BOM, drawings | all known fasteners sized; BOM mass equals budget | **68 % of fasteners sized; CAD holds 47 % of mass** |
| 9 | Virtual test | sign-off sheet; lap sim against the grid each race | all tests pass | **43 of 46** (`docs/TEST_REPORT.md`) |

## Regulation coverage

Source: *2027 Formula 1 Regulations - Section C [Technical]*, Issue 05,
10 December 2026 (285 pages). The FIA publishes redlines; `tools/regs_extract.py`
drops struck-out glyphs so only wording in force is read.

Encoded so far (`regs/regs_2027.yaml`, 91 limits): C2 fundamental
dimensions, C4 mass, C5.2 energy flow and ERS, C5 engine geometry and component
masses, C9 gearbox layout, C10 rims, track and suspension geometry, C11 discs,
C3.6 plank, C3.10/C3.11 wing elements, C13 headline test loads.
Built as CAD (`f1car/cad/refvol.py`, 23 volumes): Appendix C2 §4-§12, §14,
§16-§17, §19-§23, §30-§32.

Not yet encoded: most of C3 (the detailed bodywork rules that reference those
volumes), C6-C8, C12 cockpit geometry, C13 test procedures in full, C14-C18.
Sections A, B, D, E, F (general, sporting, financial, operational) are out of
scope except where Section C points at them.

## Next steps

1. **Make the floor work on the whole car.** Finish the component runs (floor + body + front wing;
   floor + body + wheels), then redesign the front end so it stops starving the floor inlet.
2. **Straight Mode and a ride-height sweep in CFD**, so the vehicle model no longer borrows trends
   from the low-order model.
3. **Finish the joint register**: tether and harness anchors, gearbox covers, ancillaries, fuel cell.
4. **Draw what the BOM is missing**: gearbox casing, engine ancillaries, electronics, driver cell,
   until CAD mass equals the mass budget.
5. **Finite-element checks** of the survival cell and roll structures against the C13 tests (CalculiX).
6. **Rear axle kinematics sign-off**, dampers and anti-roll bars.
7. **2027 season**: re-run the benchmark after each race once results are published.
