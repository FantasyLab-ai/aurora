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
| 3 | Aerodynamics | surfaces inside the volumes; CFD for both aero modes | car makes target downforce | **CFD loop working; six iterations; ClA 0.5** against a target near 5 |
| 4 | Structures | survival cell, roll hoop, impact structures against C12/C13 | FE reserve factors >= 1 on every C13 test | joints to the C13 test loads; FE pipeline working (connecting rod); chassis FE not started |
| 5 | Suspension and steering | kinematics, member loads, uprights, dampers | geometry rules met; members sized | front and rear kinematics, all link loads and bolts **done** |
| 6 | Powertrain | PU model, component design, cooling, gearbox | every component check passes | **done to hand-calc level**, rod verified by FE; race fuel, brake and cooling model |
| 7 | Systems | brakes, hydraulics, electrics, fuel, safety equipment | per-article checks | brake energy and mounts only |
| 8 | Detail design | every joint, BOM, drawings | all known fasteners sized; BOM mass equals budget | **99 % of known fasteners sized with fatigue check; CAD holds 70 % of mass** |
| 9 | Virtual test | sign-off sheet; lap sim against the grid each race | all tests pass | **54 of 55** (`docs/TEST_REPORT.md`) |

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

1. **Downforce.** Wheel lift, body lift and a starved rear wing are what is left. Next CFD runs:
   lower ride height with a taller diffuser, wheel bodywork, body top-surface shaping, and Straight
   Mode. The mesh needs prism layers and a finer ground gap before the absolute numbers can be trusted.
2. **Draw the remaining 30 % of the mass**: engine ancillaries, fluids, looms, wheel bodywork.
3. **Finite-element checks** of the uprights, wishbone ends and the survival cell against C13.
4. **Harness anchors** once the FIA 8853 loads are in hand; redraw the big end for M10 bolts.
5. **2027 season**: re-run the benchmark after each race once results are published.

## Moonshot backlog (start once the car is within 2 % of the benchmark)

Requested by the owner on 2026-12-12; all six are to be built, after the car's performance is at par.

1. **Closed-loop design agent** - state a goal ("find 0.3 s at Suzuka, stay legal"); the system proposes geometry changes, runs CFD and structures, and keeps only what passes every check.
2. **Lap time per part** - every bolt, bracket and wing element shows its cost or gain in seconds through mass, drag and stiffness.
3. **Regulation diff** - on a new FIA revision, show which parts become illegal and what the fix costs in lap time.
4. **Live season twin** - refit every team's car from timing after each race weekend (2027 data as it appears).
5. **Plain-language engineering** - questions such as "why did the floor lose load in v9?" answered with the plots and numbers behind them.
6. **Straight to manufacture** - drawings, torque sheets and assembly order generated from the model that passed the checks.

Commercial directions noted alongside: Formula Student and club-racing subscriptions first; rules-as-code for series organisers; audit trail for low-volume makers; physics licence for sim racing; team-performance data feed; pay-per-run compute.

Also after parity (owner, 2026-12-15): carry the same system logic (rules as code, parametric CAD, queued simulation with predictions, sign-off checks) over to the design of other complex products. Not before the car is at par.
