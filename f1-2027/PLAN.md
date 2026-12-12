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
| 1 | Performance targets | calibrated lap sim; 2026 grid benchmark; sensitivities | reproduces 2026 poles to < 1 % | **done** (0.62 % mean) |
| 2 | Architecture | FIA reference volumes in CAD; datums; wheels; mass and CoG budget | every volume valid; layout compliant; budget closes | **done** (first pass) |
| 3 | Aerodynamics | wing, floor and bodywork surfaces inside the volumes; CFD maps for both aero modes | maps feed the lap sim; meets ClA/CdA target | **low-order model done**; surfaces and CFD next |
| 4 | Structures | survival cell laminate, roll hoop, impact structures against C12/C13 load cases | FE reserve factors >= 1 on every C13 test | not started |
| 5 | Suspension and steering | kinematics to C10, uprights, wishbones, rockers, dampers | geometry rules met; loads from sim | **front kinematics done** |
| 6 | Powertrain integration | PU model, ES, cooling, 8-speed gearbox to C9, driveline | packaging inside RV-PU-*; heat rejection closes | **performance model done**; packaging and cooling next |
| 7 | Systems | brakes (C11), hydraulics, electrics (C8), fuel system (C6), safety equipment (C14) | per-article checks | brake energy model only |
| 8 | Detail design | every joint: fasteners, inserts, torques, drawings, BOM | BOM mass equals mass budget | **first joint done** |
| 9 | Virtual test | sign-off sheet from every rig; lap sim against the grid | all tests pass | **18 of 19 pass** (`docs/TEST_REPORT.md`) |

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

## Next steps, in order of lap time

The test report says the car is legal, closes on mass and is about 4 % too slow,
and that the deficit is downforce. So:

1. **Real aerodynamics.** Loft the wing elements and floor as CAD surfaces
   inside the reference volumes, mesh, and run RANS CFD (OpenFOAM) for both
   aero modes over a ride-height grid. This replaces the three assumed factors
   in `aero.py` and is the only way to know the true gap.
2. **Floor and diffuser development** against that CFD: the floor is 76 % of
   the downforce and the model says each 0.10 of ClA is worth 0.22 s.
3. **Rear axle kinematics and compliance**, then suspension loads from the lap
   simulation to size uprights, wishbones and their fasteners.
4. **Power unit packaging and cooling**: heat rejection at 416 kW and 47.6 %
   efficiency, radiator sizing, and the drag that costs.
5. **Structures**: survival cell and roll hoop against the C13 load cases in FE.
