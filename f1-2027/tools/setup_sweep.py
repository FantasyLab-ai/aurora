"""Mechanical setup sweep for our car in the lap model: front roll-stiffness share and front weight fraction
(legal 0.44-0.46), scored as the median gap to the benchmark car over the benchmark circuits.
The benchmark car keeps the setup it was calibrated with.   python tools/setup_sweep.py"""
import sys, json, numpy as np
sys.path.insert(0, ".")
from f1car.benchmark import qualifying, usable_tracks, calibrate, REFERENCE_AERO, RULES_2026, RULES_2027, lap
from f1car.dynamics import Vehicle

q = qualifying(2026); q = q[q.best.notna()]
tracks = usable_tracks(q)
p, veh, _ = calibrate(tracks, REFERENCE_AERO, RULES_2026)
b27 = veh(p, RULES_2027).limits()
bench = {n: lap(t, b27, RULES_2027)["time"] for n, (t, _) in tracks.items()}

def gap(xi=None, wf=None):
    v = Vehicle(mu0=p[0])
    if xi is not None: v.xi = xi
    if wf is not None: v.wf = wf
    lim = v.limits()
    g = [100 * (lap(t, lim, RULES_2027)["time"] / bench[n] - 1) for n, (t, _) in tracks.items()]
    lims = [v.ay_max(s / 3.6)[1] for s in (100, 160, 220, 280)]
    return float(np.median(g)), lims

v0 = Vehicle(mu0=p[0])
print(f"car as drawn: roll share {v0.xi}, front weight {v0.wf:.3f}, aero balance {v0.aero['corner']['balance_front']:.3f}")
rows = []
for wf in (None, 0.44, 0.46):
    for xi in (0.40, 0.48, 0.56, 0.62, 0.68, 0.74):
        g, lims = gap(xi, wf)
        rows.append(dict(front_weight=wf or round(v0.wf, 3), roll_share=xi, gap_pct=round(g, 3), limiting_axle_100_160_220_280=lims))
        print(rows[-1], flush=True)
json.dump(rows, open("results/setup_sweep.json", "w"), indent=1)
