# AURORA-27 - a 2027 Formula 1 car, engineered in the open

An engineering model of an F1 car built to the **FIA 2027 Technical Regulations
(Section C, Issue 05, 10 December 2026)**: regulations as data, CAD as code,
and a lap simulator calibrated on the real 2026 grid. See [PLAN.md](PLAN.md)
for the full programme and what is and is not achievable.

This folder is self-contained and unrelated to the Aurora analytics product in
the rest of the repository.

![Regulation envelope, wheels and plank](docs/img/layout.png)

*The legal bodywork envelope (FIA Reference Volumes, Appendix C2) with wheels
and plank. This is the box the car is designed inside, not yet the car's
surfaces.*

## Run it

```bash
pip install -r requirements.txt
tools/fetch_data.sh                    # FIA PDF, track maps, 2026 results (not committed)
python -m f1car.benchmark              # calibrate on 2026 poles, run the concept, rank the grid (~1 min)
python -m f1car.report                 # every model and rig -> docs/TEST_REPORT.md
python -m f1car.cad.layout             # out/aurora27_layout.step + docs/img/layout.png
python -m pytest tests                 # 14 physics and legality tests
```

Each model also runs on its own: `f1car.compliance`, `.massbudget`, `.powertrain`,
`.aero`, `.dynamics`, `.suspension`, `.rigs`, `.joints.cockpit_ballast`.
The STEP files in `out/` open in any mechanical CAD package.

## What is here

| Path | What it is |
|---|---|
| `regs/regs_2027.yaml` | 91 regulation limits, each with its article number |
| `tools/regs_extract.py` | strips struck-out wording from the FIA redline PDF |
| `car/car.yaml`, `car/mass_budget.yaml` | the car definition every model reads |
| `f1car/compliance.py` | 22 automated legality checks |
| `f1car/massbudget.py` | 37-line component budget, ballast, weight distribution, CoG, inertia |
| `f1car/powertrain.py` | engine cycle + turbo energy balance + friction, cranktrain loads, MGU-K, 8-speed gearbox |
| `f1car/aero.py` | vortex-lattice wings in ground effect, quasi-1D underfloor, both aero modes |
| `f1car/dynamics.py` | four-wheel load transfer with load-sensitive tyres |
| `f1car/suspension.py` | double-wishbone kinematics from hardpoints |
| `f1car/rigs.py` | aero platform, seven-post, brake dyno, straight-line tests |
| `f1car/lapsim.py`, `f1car/benchmark.py` | lap simulation and comparison with the 2026 grid |
| `f1car/cad/` | 23 FIA Reference Volumes and the master layout, as STEP |
| `f1car/fasteners.py`, `f1car/joints/` | screw library and the first joint detailed to the bolt |
| `f1car/report.py` | runs everything and writes the sign-off sheet |

## Where the car stands

Full tables are in [docs/TEST_REPORT.md](docs/TEST_REPORT.md), which is
generated, not typed. 18 of its 19 sign-off tests pass. The one that fails is
the one that matters most: pace.

**Pace against the grid.** A benchmark car fitted to ten 2026 pole laps (mean
error 0.62 %, worst 1.04 %) and the AURORA-27 concept are both run under 2027
rules. The concept is about 4 % slower, which would put it at the back of the
2026 grid (Aston Martin's median gap to pole was 3.86 %). The cause is
downforce: the concept's aero model gives ClA 3.46 against roughly 5.4 for the
benchmark car. This gap moved between 2.8 % and 4.0 % as the model was refined,
because tyre grip and downforce are hard to separate when fitting lap times, so
read it as "3 to 4 %".

| Design change | Lap time (2027 rules, mean of ten circuits) |
|---|---|
| +10 kg | +0.24 s |
| +0.10 ClA in Corner Mode | -0.22 s |
| +0.05 CdA in both modes | +0.35 s |
| +10 kW ICE | -0.26 s |
| +1 % tyre grip | -0.29 s |
| +2 points of front aero balance | -0.24 s |

**Power unit.** Built up from the regulated geometry (80 mm bore, 52.99 mm
stroke, 16:1) and the 3150 MJ/h fuel-energy cap, the engine model gives 416 kW
at 10 500 rpm at 47.6 % brake efficiency, on 3.25 barA of boost, with the
turbine balancing the compressor at an expansion ratio of 2.0. Power falls
above 10 500 rpm because fuel flow is flat and friction keeps rising. With
300 kW of MGU-K the car is geared to 357 km/h and reaches it; on the engine
alone it tops out at 320 km/h.

**Mass.** 37 components sum to 718 kg, leaving 8 kg of ballast to the 726 kg
limit, at 45.0 % front. The first roll-up was illegal (43.6 % front), which
drove the cockpit and power unit forward within the datum ranges of Article C2.3.

**Aerodynamics.** Corner Mode ClA 3.46, CdA 0.99, 44.5 % front; Straight Mode
ClA 2.84, CdA 0.93. Three-element front and two-element rear wings are checked
to lie inside their legal volumes in both modes. The floor makes 2.63 of the
3.46.

**Suspension, ride, brakes.** Front kinematics meet C10.2.6(b) and C10.3.1
after one correction (caster cut from 5.4 to 2.7 degrees). Springs and static
ride height were set by plank clearance under load: 3.1 mm in the worst case.
Body modes are 4.4 Hz heave and 5.1 Hz pitch. A 330 to 80 km/h stop takes
1.93 s and 98 m and heats the front discs by 395 K.

**First joint to the bolt.** Cockpit ballast (Article C4.3.1): 6 kg block on
4x M6 x 30 class 12.9 screws at 15.7 N m, lowest reserve factor 4.3 with one
screw missing at 100 g.

## Known limits of the models

- **Aero is concept-level.** The wings are an inviscid vortex-lattice solution
  with a fixed 0.82 viscous knock-down; the floor is a one-dimensional channel
  with an assumed diffuser recovery of 0.52 and a 0.60 three-dimensional relief
  factor. Those three numbers set the downforce level and are assumptions, not
  results. Wheels and body use fixed coefficients. No CFD has been run.
- **Engine losses are modelled, not measured.** One parameter (combustion loss,
  11.5 %) is chosen so the result is plausible; there is no combustion or knock
  model, and peak cylinder pressure is an estimate.
- **Tyres** are a friction coefficient that falls with load, calibrated on pole
  laps. No slip curves, temperature or wear. Launch acceleration (0-100 km/h in
  1.9 s) and peak braking (6.5 g) come out optimistic as a result.
- **Lap simulation** is quasi-steady-state on a minimum-curvature line, with
  aero mode switched on track geometry and ERS deployment flat at the C5.2.8
  limit (the speed-dependent curves are in a non-public FIA document).
- **Suspension** covers front kinematics only: no rear axle, no compliance, no
  pushrod and rocker geometry.
- **Benchmark** uses qualifying times only; three circuits are excluded
  (Melbourne and Catalunya maps predate layout changes, Sao Paulo qualifying
  was about 20 % off dry pace). Placing the concept assumes 2026 gaps carry
  into 2027.
- **CAD** is still the legal envelope, wheels and plank. Tyre diameters and the
  46 kg nominal tyre mass are assumptions.

## Data and licences

Third-party inputs are fetched, not committed: the FIA regulations PDF
(copyright FIA), track maps from the
[TUMFTM racetrack-database](https://github.com/TUMFTM/racetrack-database)
(LGPL-3.0) and results from [F1DB](https://github.com/f1db/f1db) (CC BY 4.0).
`results/benchmark_2026.json` is derived from the latter two.
