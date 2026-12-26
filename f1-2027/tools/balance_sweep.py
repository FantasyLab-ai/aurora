"""What aero balance is worth in the lap model: our car's corner-mode front and rear axle loads varied
separately, scored as the median gap to the benchmark car.   python tools/balance_sweep.py"""
import sys, json, copy, numpy as np
sys.path.insert(0, ".")
from f1car.benchmark import qualifying, usable_tracks, calibrate, REFERENCE_AERO, RULES_2026, RULES_2027, lap
from f1car.dynamics import Vehicle

q = qualifying(2026); q = q[q.best.notna()]
tracks = usable_tracks(q)
p, veh, _ = calibrate(tracks, REFERENCE_AERO, RULES_2026)
b27 = veh(p, RULES_2027).limits()
bench = {n: lap(t, b27, RULES_2027)["time"] for n, (t, _) in tracks.items()}
v0 = Vehicle(mu0=p[0])
c0 = v0.aero["corner"]; F0, R0 = c0["ClA"] * c0["balance_front"], c0["ClA"] * (1 - c0["balance_front"])

def gap(F, R):
    v = Vehicle(mu0=p[0]); v.aero = copy.deepcopy(v0.aero)
    v.aero["corner"].update(ClA=F + R, balance_front=F / (F + R))
    lim = v.limits()
    return float(np.median([100 * (lap(t, lim, RULES_2027)["time"] / bench[n] - 1) for n, (t, _) in tracks.items()]))

rows = []
for label, F, R in [("as drawn", F0, R0), ("front -0.05", F0 - .05, R0), ("front -0.10", F0 - .10, R0), ("front -0.15", F0 - .15, R0),
                    ("front -0.20", F0 - .20, R0), ("rear +0.05", F0, R0 + .05), ("rear +0.10", F0, R0 + .10), ("rear +0.20", F0, R0 + .20),
                    ("front +0.10", F0 + .10, R0), ("same total, 45 % front", .45 * (F0 + R0), .55 * (F0 + R0))]:
    rows.append(dict(case=label, front=round(F, 3), rear=round(R, 3), total=round(F + R, 3), front_share=round(F / (F + R), 3), gap_pct=round(gap(F, R), 3)))
    print(rows[-1], flush=True)
json.dump(rows, open("results/balance_sweep.json", "w"), indent=1)
