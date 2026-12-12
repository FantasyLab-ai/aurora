# AURORA-27 - a 2027 Formula 1 car, engineered in the open

An engineering model of an F1 car built to the **FIA 2027 Technical Regulations
(Section C, Issue 05, 10 December 2026)**: regulations as data, CAD as code,
and a lap simulator calibrated on the real 2026 grid. See [PLAN.md](PLAN.md)
for the full programme and what is and is not achievable.

This folder is self-contained and unrelated to the Aurora analytics product in
the rest of the repository.

![AURORA-27 complete car](docs/img/car_exterior.png)

*189 parts generated from one car definition. Bodywork surfaces are first-pass shapes.*

## Run it

```bash
pip install -r requirements.txt
tools/fetch_data.sh                     # FIA PDF, track maps, race results (not committed)
python -m f1car.benchmark [season]      # fit a benchmark car to that season's poles, rank our car against the grid
python -m f1car.report                  # every model, rig and check -> docs/TEST_REPORT.md
python -m f1car.cad.parts               # out/aurora27_car.step + renders in docs/img/
python -m f1car.bom                     # results/bom.csv, results/joints.csv
python -m f1car.cfd setup <name>        # write an OpenFOAM case to cfd_runs/<name>; run its Allrun; then `results <name>`
python -m pytest tests                  # 18 physics and legality tests
```

Each model also runs on its own: `f1car.compliance`, `.massbudget`, `.powertrain`, `.engine_design`,
`.aero`, `.dynamics`, `.suspension`, `.loads`, `.rigs`, `.joints.register`, `.section`.
CFD needs OpenFOAM v1912 or later on the path; everything else is Python.

## What is here

| Path | What it is |
|---|---|
| `regs/regs_2027.yaml` | 91 regulation limits, each with its article number |
| `tools/regs_extract.py` | strips struck-out wording from the FIA redline PDF |
| `car/car.yaml`, `car/mass_budget.yaml` | the car definition every model reads |
| `f1car/compliance.py` | 22 automated legality checks |
| `f1car/cad/` | 23 FIA Reference Volumes; 189 parts (bodywork, suspension, power unit internals, positioned bolts); renderer |
| `f1car/massbudget.py`, `f1car/bom.py` | component mass budget; bill of materials from CAD |
| `f1car/joints/register.py` | every bolted joint, its sizing load and its check |
| `f1car/powertrain.py`, `f1car/engine_design.py` | engine cycle, turbo, MGU-K, gearbox; piston, rod, crank, valvetrain, cooling |
| `f1car/loads.py` | six-link suspension member forces; gear tooth stresses |
| `f1car/suspension.py`, `f1car/rigs.py` | kinematics; aero platform, seven-post, brake dyno, straight line |
| `f1car/cfd.py`, `f1car/cfd_viz.py`, `f1car/section.py` | OpenFOAM case generator, force integrator, pictures, 2-D section study |
| `f1car/aero.py` | low-order aero model; CFD-anchored numbers for the vehicle model |
| `f1car/dynamics.py`, `f1car/lapsim.py`, `f1car/benchmark.py` | four-wheel vehicle model, lap simulation, grid comparison |
| `f1car/report.py` | runs everything and writes the sign-off sheet |

## Where the car stands

Full tables are in [docs/TEST_REPORT.md](docs/TEST_REPORT.md), which is generated. 43 of its 46
sign-off tests pass. The three that fail are the ones that matter:

1. **The car makes no downforce.** RANS CFD of the whole car (2.0 million cells) gives ClA -0.12
   at CdA 1.26 for geometry v3. The wings work (front 0.71, rear 0.24) but the bare wheels lift
   (-0.60 together) and the floor makes nothing.
2. **It is about 21 % off pole.** A benchmark car fitted to ten 2026 pole laps (0.59 % mean error)
   and our car anchored to that CFD are both run under 2027 rules.
3. **Piston-pin bearing pressure** is 258 MPa against an assumed 200 MPa allowable; the rules cap
   the pin at 19 mm.

**Why the floor is dead, and what was ruled out.** A component study found it:

| Case | Floor ClA | Underside mean Cp |
|---|---|---|
| Whole car, v3 | -0.11 | -0.08 |
| Floor and body only, same geometry | +0.8 | -0.42 |

A 2-D section of the underbody pumps hard on both a fine and a coarse mesh, so neither the floor
shape nor the mesh is the cause. Something upstream, the front wing's upwash or the front wheels'
wake, is starving the floor inlet. Runs that separate those two are the next step.

The earlier low-order aero model predicted ClA 3.5 for this car. CFD showed that was wrong by more
than the whole answer; the vehicle model now takes its aero level from CFD.

**What is engineered to the bolt.** 34 joints are sized (484 fasteners), which is 68 % of the
fasteners identified so far; 10 more joints are listed but not engineered. Loads come from the
vehicle model at its design-target aero, or from regulation tests (nose push-off 92 kN, halo
168 kN, rear crash structure 40 kN, the six prescribed M12 engine studs). The CAD carries 363 kg
of parts, 47 % of the car's running mass; the driver, ballast, fluids, electronics, gearbox casing
and most engine ancillaries are not drawn yet.

**Power unit.** 416 kW at 10 500 rpm at 47.6 % brake efficiency from the regulated geometry and
fuel-energy cap; 8-speed gearbox with 22 mm gears sized by contact stress, lower gears sized by
tyre traction.

## Known limits of the models

- **CFD is coarse.** About 8 mm cells in a 40 to 60 mm ground gap, wall functions, no prism layers,
  steady RANS. Forces are pressure-only with skin friction estimated. The solver's own force
  monitors do not work in this build, so forces come from our integrator. Whole-car ClA still
  wanders by about 0.2 between saved iterations. The floor-and-body number above is from iteration
  200 of 500.
- **Only Corner Mode has been run in CFD.** Straight Mode and ride-height sensitivity are scaled
  from the low-order model.
- **Engine losses are modelled, not measured**; one loss parameter is chosen for plausibility.
- **Tyres** are a load-sensitive friction coefficient calibrated on pole laps: no slip curves,
  temperature or wear.
- **Structure is hand calculation**, not finite elements: link buckling, bolt groups, Lewis and
  Hertz gear stresses. Several allowables and inertial design accelerations are assumptions and
  are labelled as such in the joint register.
- **Bodywork is first-pass**: lofted shapes, no radii, no wheel bodywork, no cooling flow.
- **Benchmark** uses qualifying times only and three circuits are excluded. The 2027 path of the
  benchmark is untested until 2027 results exist.

## Data and licences

Third-party inputs are fetched, not committed: the FIA regulations PDF
(copyright FIA), track maps from the
[TUMFTM racetrack-database](https://github.com/TUMFTM/racetrack-database)
(LGPL-3.0) and results from [F1DB](https://github.com/f1db/f1db) (CC BY 4.0).
`results/benchmark_2026.json` is derived from the latter two.
