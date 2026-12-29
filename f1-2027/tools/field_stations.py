"""Station-by-station summary of the flow under and beside the front of the floor, for comparing two runs:
   python tools/field_stations.py NAME [TIME]      (needs the run's processor directories)
For each x station and each box it prints the mean streamwise speed (fraction of car speed), the mean
sideways and vertical speed, the total-pressure coefficient and the static pressure coefficient."""
import json, sys
import numpy as np
from f1car import ROOT
from f1car.cfd import read_cells

U0 = 50.0
BOXES = {                                   # (y0, y1, z0, z1) in metres, ground frame
    "plank gap": (0.00, 0.15, 0.000, 0.030),
    "tunnel inner low": (0.15, 0.45, 0.000, 0.060),
    "tunnel outer low": (0.45, 0.80, 0.000, 0.060),
    "tunnel inner high": (0.15, 0.45, 0.060, 0.150),
    "tunnel outer high": (0.45, 0.80, 0.060, 0.150),
    "outboard of floor": (0.80, 1.00, 0.000, 0.150),
}
XS = [-0.2, 0.1, 0.4, 0.6, 0.8, 1.0, 1.2, 1.5, 1.9, 2.4, 3.0]


def stations(name, time=1250):
    c, u, p = read_cells(ROOT / "cfd_runs" / name, time)
    out = {}
    for x in XS:
        mx = np.abs(c[:, 0] - x) < 0.02
        for b, (y0, y1, z0, z1) in BOXES.items():
            m = mx & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
            if m.sum() < 5:
                continue
            uu, pp = u[m], p[m]
            cp = pp / (0.5 * U0 ** 2)
            cpt = cp + (uu ** 2).sum(1) / U0 ** 2
            out[f"{x:+.1f} {b}"] = [int(m.sum())] + [round(float(v), 3) for v in (uu[:, 0].mean() / U0, uu[:, 1].mean() / U0, uu[:, 2].mean() / U0, cpt.mean(), cp.mean())]
    return out


if __name__ == "__main__":
    n = sys.argv[1]
    s = stations(n, int(sys.argv[2]) if len(sys.argv) > 2 else 1250)
    (ROOT / "results" / f"stations_{n}.json").write_text(json.dumps(s, indent=0))
    print(f"{'station':28s} cells    ux     uy     uz    cpt     cp")
    for k, v in s.items():
        print(f"{k:28s} {v[0]:5d} " + " ".join(f"{x:6.2f}" for x in v[1:]))
