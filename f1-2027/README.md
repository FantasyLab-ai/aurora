# AURORA-27 - a 2027 Formula 1 car, engineered in the open

An engineering model of an F1 car built to the **FIA 2027 Technical Regulations
(Section C, Issue 05, 10 December 2026)**: regulations as data, CAD as code,
and a lap simulator calibrated on the real 2026 grid. See [PLAN.md](PLAN.md)
for the full programme and what is and is not achievable.

This folder is self-contained and unrelated to the Aurora analytics product in
the rest of the repository.

![AURORA-27 complete car](docs/img/car_exterior.png)

*319 parts generated from one car definition. Bodywork surfaces are first-pass shapes.*

## Run it

```bash
pip install -r requirements.txt
tools/fetch_data.sh                     # FIA PDF, track maps, race results (not committed)
python -m f1car.benchmark [season]      # fit a benchmark car to that season's poles, rank our car against the grid
python -m f1car.report                  # every model, rig and check -> docs/TEST_REPORT.md
python -m f1car.cad.parts               # out/aurora27_car.step + renders in docs/img/
python -m f1car.bom                     # results/bom.csv, results/joints.csv
python -m f1car.cfd setup <name>        # write an OpenFOAM case to cfd_runs/<name>; run its Allrun; then `results <name>`
python -m f1car.race                    # fuel load, brake temperatures and cooling over a race distance
python -m f1car.fe conrod               # finite-element check (needs gmsh and CalculiX)
python -m pytest tests                  # 21 physics and legality tests
```

Each model also runs on its own: `f1car.compliance`, `.massbudget`, `.powertrain`, `.engine_design`,
`.aero`, `.dynamics`, `.suspension`, `.loads`, `.rigs`, `.joints.register`, `.section`.
CFD needs OpenFOAM v1912 or later on the path; everything else is Python.

## Engineering console

A local web app to view everything and to start tests, analyses and simulations:

```
tools/fetch_ui_vendor.sh      # once: fetches three.js for the 3D view (not committed)
python -m f1car.ui.mesh       # once, and after geometry changes: builds the 3D model
python -m f1car.ui            # then open http://localhost:8027
```

Pages: overview, benchmark against the grid, aerodynamics (every CFD case with pictures and convergence), 3D car
(every CAD part, by system, with see-through and exploded views), sign-off tests, parts and bolted joints,
weak points and untested areas, and a run page that starts jobs and shows their logs. The server listens on
localhost only and can start only the jobs listed in `f1car/ui/__main__.py`.

## What is here

| Path | What it is |
|---|---|
| `regs/regs_2027.yaml` | 91 regulation limits, each with its article number |
| `tools/regs_extract.py` | strips struck-out wording from the FIA redline PDF |
| `car/car.yaml`, `car/mass_budget.yaml` | the car definition every model reads |
| `f1car/compliance.py` | 22 automated legality checks |
| `f1car/cad/` | 23 FIA Reference Volumes; 319 parts (bodywork, suspension, power unit internals, systems, positioned bolts); renderer |
| `f1car/massbudget.py`, `f1car/bom.py` | component mass budget; bill of materials from CAD |
| `f1car/joints/register.py` | every bolted joint, its sizing load and its check |
| `f1car/powertrain.py`, `f1car/engine_design.py` | engine cycle, turbo, MGU-K, gearbox; piston, rod, crank, valvetrain, cooling |
| `f1car/loads.py`, `f1car/fe.py` | six-link suspension member forces, gear tooth stresses; finite-element checks (gmsh + CalculiX) |
| `f1car/race.py` | fuel load, brake disc temperatures and cooling demand over a race distance |
| `f1car/suspension.py`, `f1car/rigs.py` | kinematics; aero platform, seven-post, brake dyno, straight line |
| `f1car/cfd.py`, `f1car/cfd_viz.py`, `f1car/section.py` | OpenFOAM case generator, force integrator, pictures, 2-D section study |
| `f1car/aero.py` | low-order aero model; CFD-anchored numbers for the vehicle model |
| `f1car/dynamics.py`, `f1car/lapsim.py`, `f1car/benchmark.py` | four-wheel vehicle model, lap simulation, grid comparison |
| `f1car/report.py` | runs everything and writes the sign-off sheet |

## Where the car stands

Full tables are in [docs/TEST_REPORT.md](docs/TEST_REPORT.md), which is generated. 54 of its 55
sign-off tests pass. The one that fails is pace.

**Pace.** A benchmark car fitted to ten 2026 pole laps (0.61 % mean error) and our car, anchored to
its latest CFD, are both run under 2027 rules. Ours is about 18 % slower: it makes ClA 0.5 where
the benchmark car needs about 5.7.

**Aero development so far** (whole car, RANS, about 2 million cells, 180 km/h):

| Geometry | What changed | ClA | CdA | Floor ClA |
|---|---|---|---|---|
| v1 | first geometry (stopped unconverged) | -0.30 | 1.31 | -0.11 |
| v2 | stepped tunnel floor, sealed body, more wing | -0.24 | 1.27 | -0.25 |
| v3 | gentler diffuser, faired keel, slim engine cover | -0.12 | 1.26 | -0.11 |
| v4 | closed wheels, floor boards and floor foot | +0.19 | 1.31 | +0.22 |
| v5 | twisted front wing (unloaded centre) | +0.37 | 1.18 | +0.24 |
| v6 | v5 at its at-speed ride height (25 / 42 mm) | +0.52 | 1.20 | +0.39 |

Component runs explained the early failures: the floor and body alone make +0.41 (floor +0.65);
adding the front wing costs the floor 0.24, adding bare wheels costs it 0.41 and the wheels lift
by about 0.5 themselves. A 2-D section of the underbody pumps hard on fine and coarse meshes, so
the floor shape and the mesh were ruled out. What still holds the car back: wheel lift (-0.55),
body lift (-0.39) and a rear wing making 0.23 in the wake of the bodywork.

**What is engineered to the bolt.** 46 joints are sized (704 fasteners, about 15 kg), each with
static reserve, joint stiffness, load factor, thread fatigue, residual clamp, engagement length and
torque; only the six harness anchors are unsized (their loads are in an FIA standard, not the
Technical Regulations). Loads come from the vehicle model at its design-target aero or from
regulation tests. The CAD holds 319 parts and 547 kg, 70 % of the running mass; most engine
ancillaries, fluids and looms are not drawn.

**Checks that changed the design.**

| Check | What it found | Change |
|---|---|---|
| Mass roll-up | 43.6 % front against a 44 % minimum | cockpit and power unit moved within the C2.3 datum ranges |
| Front kinematics | 2.7 mm ride-height change in steer against 2 mm (C10.2.6b) | caster cut to 2.7 degrees |
| Rear kinematics | lower pick-up 80 mm below the wheel centre against 40 mm (C10.3.4) | rear hardpoints redesigned |
| Gear stresses | tooth bending three times the allowable | coarser, 22 mm gears; more reduction in the final drive |
| Suspension loads | 60 kN in the front lower wishbone | M12 clevis bolts, thicker push/pull rods |
| Regulation test loads | nose and rear crash structure bolts under-sized | M16 and M12 |
| Bolt fatigue | big-end bolts at 65 MPa thread amplitude against 55 | M10 |
| Rod FE | 872-917 MPa at the small-end junction | larger shank, thicker eye |
| Race model | fuel cell 79 l against 105 l needed; front discs above 1000 C | longer fuel bay; more brake duct cooling |
| Engine design | rod buckling, radiators 15 % short, piston-pin bearing over limit | stiffer rod, larger cores, trapezoidal small end |

**Power unit.** 416 kW at 10 500 rpm at 47.6 % brake efficiency from the regulated geometry and
fuel-energy cap.

## Known limits of the models

- **CFD is coarse.** About 8 mm cells in a 40 to 60 mm ground gap, wall functions, no prism layers,
  steady RANS. Forces are pressure-only with skin friction estimated. The solver's own force
  monitors do not work in this build, so forces come from our integrator. Whole-car ClA still
  wanders by 0.1 to 0.25 between saved iterations.
- **Only Corner Mode has been run in CFD.** Straight Mode and ride-height sensitivity are scaled
  from the low-order model.
- **Engine losses are modelled, not measured**; one loss parameter is chosen for plausibility.
- **Tyres** are a load-sensitive friction coefficient calibrated on pole laps: no slip curves,
  temperature or wear.
- **Structure is hand calculation**, not finite elements: link buckling, bolt groups, Lewis and
  Hertz gear stresses; one part (the connecting rod) is verified by finite elements. Several allowables and inertial design accelerations are assumptions and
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
