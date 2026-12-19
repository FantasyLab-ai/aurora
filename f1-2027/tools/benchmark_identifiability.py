"""How firmly do the 2026 pole laps pin down the benchmark car's downforce?  The calibration fits tyre grip, downforce
and drag together; grip and downforce can stand in for each other.  For each fixed downforce level, refit grip and
drag, and report the fit error and where our car would sit against that benchmark.

    PYTHONPATH=. python tools/benchmark_identifiability.py
"""
import json
import numpy as np
from scipy.optimize import least_squares
from f1car import ROOT
from f1car.benchmark import qualifying, usable_tracks, scaled_aero, REFERENCE_AERO
from f1car.lapsim import RULES_2026, RULES_2027, lap
from f1car.dynamics import Vehicle

tracks = usable_tracks(qualifying(2026))
concept = Vehicle().aero
rows = []
for cla in (3.0, 3.5, 4.0, 4.5, 5.0, 5.35, 6.0):
    def veh(p, rules):
        return Vehicle(mu0=p[0], aero=scaled_aero(REFERENCE_AERO, cla, p[1]), fuel_cap=rules.fuel_cap)
    def resid(p):
        lim = veh(p, RULES_2026).limits()
        return [100 * (lap(t, lim, RULES_2026)["time"] / pole - 1) for t, pole in tracks.values()]
    fit = least_squares(resid, [2.0, 1.1], bounds=([1.4, 0.7], [2.8, 1.8]), loss="soft_l1", f_scale=1.0, diff_step=0.02)
    r = np.array(resid(fit.x))
    bench = veh(fit.x, RULES_2027).limits(); ours = Vehicle(mu0=fit.x[0], aero=concept).limits()
    gap = np.mean([100 * (lap(t, ours, RULES_2027)["time"] / lap(t, bench, RULES_2027)["time"] - 1) for t, _ in tracks.values()])
    rows.append(dict(ClA=cla, mu0=round(float(fit.x[0]), 3), CdA=round(float(fit.x[1]), 3), rms_pct=round(float(np.sqrt((r ** 2).mean())), 3),
                     worst_pct=round(float(np.abs(r).max()), 2), our_gap_pct=round(float(gap), 2)))
    print(rows[-1], flush=True)
(ROOT / "results" / "benchmark_identifiability.json").write_text(json.dumps(rows, indent=1))
