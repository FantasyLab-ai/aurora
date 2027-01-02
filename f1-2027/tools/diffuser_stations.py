"""Flow down the diffuser channel and into the space behind it:   python tools/diffuser_stations.py NAME [TIME]
(needs the run's processor directories). Per x station and box: cells, mean streamwise speed (fraction of car
speed), total-pressure coefficient, static pressure coefficient, and the share of the box flowing backwards."""
import json, sys
import numpy as np
from f1car import ROOT
from f1car.cfd import read_cells

U0 = 50.0
BOXES = {"channel inner": (0.15, 0.32, 0.0, 0.30), "channel outer": (0.32, 0.49, 0.0, 0.30),
         "beside tyre inner face": (0.49, 0.56, 0.0, 0.30), "behind tyre": (0.56, 0.92, 0.0, 0.45),
         "above diffuser": (0.0, 0.49, 0.30, 0.55)}
XS = [2.2, 2.5, 2.8, 3.0, 3.2, 3.4, 3.6, 3.75, 3.9, 4.1, 4.4, 4.8]


def stations(name, time=1250):
    c, u, p = read_cells(ROOT / "cfd_runs" / name, time)
    out = {}
    for x in XS:
        mx = np.abs(c[:, 0] - x) < 0.025
        for b, (y0, y1, z0, z1) in BOXES.items():
            m = mx & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
            if m.sum() < 5:
                continue
            uu = u[m]; cp = p[m] / (0.5 * U0 ** 2)
            out[f"{x:.2f} {b}"] = [int(m.sum())] + [round(float(v), 3) for v in (uu[:, 0].mean() / U0, (cp + (uu ** 2).sum(1) / U0 ** 2).mean(), cp.mean(), (uu[:, 0] < 0).mean())]
    return out


if __name__ == "__main__":
    n = sys.argv[1]
    s = stations(n, int(sys.argv[2]) if len(sys.argv) > 2 else 1250)
    (ROOT / "results" / f"diffuser_{n}.json").write_text(json.dumps(s, indent=0))
    print(f"{'station':30s} cells    ux    cpt     cp   back")
    for k, v in s.items():
        print(f"{k:30s} {v[0]:5d} " + " ".join(f"{x:6.2f}" for x in v[1:]))
