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
python -m f1car.compliance             # car/car.yaml against the regulations
python -m f1car.benchmark              # calibrate on 2026 poles, compare 2027 rules, rank the grid
python -m f1car.cad.layout             # out/aurora27_layout.step + docs/img/layout.png
python -m f1car.joints.cockpit_ballast # C4.3.1 bolted-joint proof + out/cockpit_ballast.step
python -m pytest tests
```

The STEP files in `out/` open in any mechanical CAD package.

## What is here

| Path | What it is |
|---|---|
| `regs/regs_2027.yaml` | 65 regulation limits, each with its article number |
| `tools/regs_extract.py` | strips struck-out wording from the FIA redline PDF |
| `car/car.yaml` | the car definition every model reads |
| `f1car/compliance.py` | 21 automated legality checks |
| `f1car/cad/refvol.py` | 23 FIA Reference Volumes built step by step from Appendix C2 |
| `f1car/cad/layout.py` | master layout assembly (volumes, wheels, plank) |
| `f1car/lapsim.py` | quasi-steady-state lap sim: racing line, active aero, ICE + ERS energy limits |
| `f1car/benchmark.py` | calibration and comparison against 2026 qualifying |
| `f1car/fasteners.py` | ISO metric thread geometry, ISO 4762 screws, preload, torque, strip |
| `f1car/joints/cockpit_ballast.py` | first fully detailed joint |

## Results so far

**2027 rule changes read from the regulations** (2026 value in brackets): fuel
energy flow 3150 MJ/h (3000), ERS-K absolute power 375 kW (350), normal
deployment 300 kW with 350 kW kept for Overtake, energy-store window 4.5 MJ
(4.0), minimum mass 724 kg + tyres in the race and 726 kg + tyres in qualifying.

**Lap simulation against 2026 pole laps.** One car (grip 2.15, ClA 4.02,
CdA 1.27 in Corner Mode; 1.69 / 0.81 in Straight Mode) fitted across ten
circuits reproduces pole to 0.57 % on average, 1.08 % at worst.

| Circuit | 2026 pole | Sim, 2026 rules | Error | Sim, 2027 rules | Change |
|---|---|---|---|---|---|
| Shanghai | 92.06 | 91.76 | -0.33 % | 90.63 | -1.14 s |
| Suzuka | 88.78 | 88.00 | -0.88 % | 86.95 | -1.05 s |
| Spielberg | 66.11 | 66.07 | -0.07 % | 65.25 | -0.82 s |
| Silverstone | 88.11 | 88.48 | +0.42 % | 87.41 | -1.07 s |
| Budapest | 77.21 | 76.94 | -0.34 % | 76.17 | -0.78 s |
| Spa | 104.36 | 105.09 | +0.70 % | 103.69 | -1.40 s |
| Monza | 81.79 | 81.54 | -0.30 % | 80.46 | -1.08 s |
| Mexico City | 76.51 | 77.09 | +0.76 % | 76.12 | -0.98 s |
| Austin | 94.04 | 94.84 | +0.86 % | 93.92 | -0.92 s |
| Montreal | 72.58 | 71.79 | -1.08 % | 71.04 | -0.75 s |

The same car is about 0.8-1.4 s a lap quicker under the 2027 power unit rules,
from 20 kW more combustion power and electrical deployment that lasts to a
higher speed before the lap's energy budget forces it off.

**What lap time costs** (2027 rules, mean of the ten circuits):

| Change | Lap time |
|---|---|
| +10 kg | +0.22 s |
| +0.10 ClA in Corner Mode | -0.24 s |
| +0.05 CdA in both modes | +0.38 s |
| +10 kW ICE | -0.28 s |
| +1 % tyre grip | -0.29 s |

**The 2026 grid**, median qualifying gap to pole on those circuits, and the
downforce shortfall that alone would explain it in this model:

| Team | Gap to pole | Equivalent ClA |
|---|---|---|
| Mercedes | 0.00 % | 0.00 |
| Ferrari | 0.31 % | 0.11 |
| McLaren | 0.41 % | 0.14 |
| Red Bull | 0.50 % | 0.18 |
| Racing Bulls | 1.12 % | 0.40 |
| Alpine | 1.33 % | 0.47 |
| Audi | 1.38 % | 0.49 |
| Haas | 2.13 % | 0.75 |
| Williams | 2.54 % | 0.89 |
| Cadillac | 3.64 % | 1.28 |
| Aston Martin | 3.86 % | 1.36 |

So the design target is concrete: ClA of about 4.0 at CdA 1.27 matches the 2026
front row, and every 0.10 of ClA short costs roughly a quarter of a second.

**First joint to the bolt** - cockpit ballast, Article C4.3.1 (retained at
100 g in any direction with any one fixing removed): a 6 kg tungsten-alloy
block, 200 x 100 x 17.1 mm, on 4x M6 x 30 ISO 4762 class 12.9 screws at
15.7 N m. Worst case with a screw missing: 2.94 kN tension and 2.84 kN shear
per screw; reserve factors 8.2 tension, 5.1 shear, 4.3 combined.

## Known limits of the models

- The fitted grip of 2.15 is high for a tyre. It absorbs what the model leaves
  out: tyre load sensitivity, kerb riding beyond the mapped track edge, and the
  difference between a minimum-curvature line and a minimum-time line. Treat
  the fitted car as "what a pole car looks like to this model".
- Aero mode is switched on track geometry (radius above 900 m for at least
  180 m), not on the FIA's activation zones. ERS deployment is flat at the
  C5.2.8 limit because the speed-dependent curves are in a non-public FIA
  document; excess deployment is clipped at top speed. No part-throttle
  harvesting.
- Three circuits with maps are not used: Melbourne and Catalunya (maps predate
  layout changes) and Sao Paulo (2026 qualifying about 20 % off dry pace).
- Team gaps come from qualifying only, so they mix car, driver and session
  conditions.
- Reference volumes omit three edge treatments (listed in `refvol.py`) and all
  volumes the FIA defines only as CAD parts. Wheels are plain cylinders at zero
  camber. Tyre diameters and the 46 kg nominal tyre mass are assumptions,
  flagged in `regs_2027.yaml`.

## Data and licences

Third-party inputs are fetched, not committed: the FIA regulations PDF
(copyright FIA), track maps from the
[TUMFTM racetrack-database](https://github.com/TUMFTM/racetrack-database)
(LGPL-3.0) and results from [F1DB](https://github.com/f1db/f1db) (CC BY 4.0).
`results/benchmark_2026.json` is derived from the latter two.
