"""Underbody section study: a clean 2-D-like profile of the car (nose, cockpit, engine cover,
floor and diffuser) between two symmetry planes, on a mesh fine enough to resolve the ground gap.
Used to learn what the underbody shape can do before spending 40 minutes on a whole-car run.

    python -m f1car.section setup <name> [ride_height_mm] [diffuser_exit_mm] [throat_x_m]
    python -m f1car.section read <name>
"""
import sys
import numpy as np
from . import ROOT
from .cfd import setup, read_boundary, U


def profile(rh=0.045, exit_h=0.17, x_throat=2.0, inlet_h=0.10):
    """Closed [x, z] outline, metres, ground at z = 0.  rh: gap under the flat floor."""
    under = [(0.70, rh + inlet_h), (0.85, rh + 0.035), (1.05, rh + 0.006), (1.30, rh), (x_throat, rh),
             (2.80, rh + 0.35 * exit_h), (3.70, rh + exit_h)]
    top = [(3.72, rh + exit_h + 0.03), (3.40, 0.45), (2.85, 0.62), (2.05, 0.98), (1.85, 0.97), (1.80, 0.68), (0.95, 0.64),
           (-0.10, 0.47), (-1.25, 0.23), (-1.27, 0.20), (-0.10, 0.26), (0.66, 0.27)]
    return under + top


def read(name, last=4):
    case = ROOT / "cfd_runs" / name
    q, w = 0.5 * U * U, 0.05
    ts = sorted(int(p.name) for p in (case / "processor0").iterdir() if p.name.isdigit() and int(p.name) > 0)[-last:]
    rows = []
    for t in ts:
        b = read_boundary(case, t)
        d = b["car_body"]; S = d["S"]
        nz = S[:, 2] / np.maximum(np.linalg.norm(S, axis=1), 1e-15)
        cp = d["p"] / q
        low = (nz > 0.3) & (d["c"][:, 2] < 0.35) & (d["c"][:, 0] > 0.7)       # underside of floor and diffuser
        g = b["ground"]; k = (g["c"][:, 0] > 1.3) & (g["c"][:, 0] < 2.0)
        rows.append(dict(t=t, underside_cp=float(np.average(cp[low], weights=np.abs(S[low, 2]))),
                         underside_cp_min=float(cp[low].min()),
                         downforce_per_m=float(-(d["p"] * S[:, 2]).sum() / q / w),
                         drag_per_m=float((d["p"] * S[:, 0]).sum() / q / w),
                         throat_speed=float(np.linalg.norm(g["U"][k], axis=1).mean() / U)))
    return rows


if __name__ == "__main__":
    cmd, name = sys.argv[1], sys.argv[2]
    if cmd == "setup":
        a = [float(x) for x in sys.argv[3:]]
        kw = dict(zip(("rh", "exit_h", "x_throat"), [a[0] / 1e3, a[1] / 1e3, a[2]][:len(a)])) if a else {}
        setup(name, iters=600, slab=(0.20, 0.25), gap_level=4, profile=profile(**kw), robust=True)
    else:
        for r in read(name):
            print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
