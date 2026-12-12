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
| 1 | Performance targets | calibrated lap sim; 2026 grid benchmark; sensitivities | reproduces 2026 poles to < 1 % | **done** (0.57 % mean) |
| 2 | Architecture | FIA reference volumes in CAD; datums; wheels; mass and CoG budget | every volume valid; layout compliant | **volumes + layout done**, mass budget next |
| 3 | Aerodynamics | wing, floor and bodywork surfaces inside the volumes; CFD maps for both aero modes | maps feed the lap sim; meets ClA/CdA target | not started |
| 4 | Structures | survival cell laminate, roll hoop, impact structures against C12/C13 load cases | FE reserve factors >= 1 on every C13 test | not started |
| 5 | Suspension and steering | kinematics to C10, uprights, wishbones, rockers, dampers | geometry rules met; loads from sim | not started |
| 6 | Powertrain integration | PU, ES, cooling, 8-speed gearbox to C9, driveline | packaging inside RV-PU-*; heat rejection closes | not started |
| 7 | Systems | brakes (C11), hydraulics, electrics (C8), fuel system (C6), safety equipment (C14) | per-article checks | not started |
| 8 | Detail design | every joint: fasteners, inserts, torques, drawings, BOM | BOM mass equals mass budget | **first joint done** |
| 9 | Virtual test | full-car lap sim with CFD and FE-derived maps; race sim; setup sweeps | position against the grid | continuous |

## Regulation coverage

Source: *2027 Formula 1 Regulations - Section C [Technical]*, Issue 05,
10 December 2026 (285 pages). The FIA publishes redlines; `tools/regs_extract.py`
drops struck-out glyphs so only wording in force is read.

Encoded so far (`regs/regs_2027.yaml`, 65 limits): C2 fundamental
dimensions, C4 mass, C5.2 energy flow and ERS, C5 headline PU limits, C9 gearbox
layout, C10 rims and track, C11 discs, C3.6 plank, C13 headline test loads.
Built as CAD (`f1car/cad/refvol.py`, 23 volumes): Appendix C2 §4-§12, §14,
§16-§17, §19-§23, §30-§32.

Not yet encoded: most of C3 (the detailed bodywork rules that reference those
volumes), C6-C8, C12 cockpit geometry, C13 test procedures in full, C14-C18.
Sections A, B, D, E, F (general, sporting, financial, operational) are out of
scope except where Section C points at them.

## Next three steps

1. **Mass and CoG budget** - a component table (survival cell, PU 185 kg min,
   ES, gearbox >= 22 kg driveline, wheels, ...) rolled up against 726 kg and
   the 44 % / 54 % axle limits, so ballast mass and position fall out.
2. **First aero surfaces** - front and rear wing elements inside
   RV-FW-PROFILES / RV-RW-PROFILES in both Corner and Straight mode, with an
   automated inside-the-volume check, then a first OpenFOAM run.
3. **Suspension hardpoints** - front and rear geometry to C10.2-C10.3 with a
   kinematics solver, giving the loads the uprights and wishbone bolts are
   sized to.
