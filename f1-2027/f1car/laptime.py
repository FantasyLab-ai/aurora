"""Lap-time value of a CFD case: the median gap to the benchmark car if the vehicle model were anchored to it.

    python -m f1car.laptime CASE [CASE ...]

Downforce alone is a poor score: front-to-rear balance and drag move the lap time too. This ranks full-car
cases by what the lap simulator says they are worth, using the benchmark car already fitted in
results/benchmark_2026.json (run f1car.benchmark first).
"""
import json, sys
import numpy as np
from . import ROOT, load_car


def gaps(cases):
    from .aero import cfd_anchored
    from .benchmark import qualifying, usable_tracks, RULES_2027
    from .dynamics import Vehicle
    from .lapsim import lap
    b = json.loads((ROOT / "results" / "benchmark_2026.json").read_text())
    q = qualifying(b["season"]); q = q[q.best.notna()]
    tracks = usable_tracks(q)
    bench = {t["track"]: t["bench_2027"] for t in b["tracks"]}
    out = {}
    for name in cases:
        car = load_car(); car["aero_anchor"] = name
        aero, info = cfd_anchored(car)
        if not info:
            out[name] = None; continue
        veh = Vehicle(mu0=b["benchmark_car"]["mu0"], aero=aero).limits()
        g = [100 * (lap(t, veh, RULES_2027)["time"] / bench[n] - 1) for n, (t, _) in tracks.items() if n in bench]
        c = aero["corner"]
        out[name] = dict(gap_pct=float(np.median(g)), ClA=c["ClA"], CdA=c["CdA"], balance_front=c["balance_front"])
    return out


if __name__ == "__main__":
    for k, v in gaps(sys.argv[1:]).items():
        print(k, "not a usable full-car case" if v is None else f"gap {v['gap_pct']:.2f} %  ClA {v['ClA']:.2f}  CdA {v['CdA']:.2f}  front balance {v['balance_front']:.2f}")
