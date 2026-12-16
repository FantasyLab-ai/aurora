"""Where along the floor is the downforce made or lost?  Downforce of the floor per 200 mm strip along the car,
split into the underside inboard (central hull, |y| < 0.39 m), the underside outboard, and the upper surface.

    PYTHONPATH=. python tools/floor_strips.py CASE [CASE2]     -> table, and docs/img/floor_strips_CASE[_vs_CASE2].png
"""
import sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from f1car import cfd, ROOT

EDGES = np.arange(0.6, 3.81, 0.2)


def strips(name):
    case = ROOT / "cfd_runs" / name
    step = max(int(d.name) for d in (case / "processor0").iterdir() if d.name.isdigit())
    b = cfd.read_boundary(case, step, want={"floor", "car_floor"})
    d = next(iter(b.values()))
    q = 0.5 * cfd.U ** 2
    cl = -2 * d["p"] * d["S"][:, 2] / q                      # full-car ClA contribution of each face
    x, y, up = d["c"][:, 0], np.abs(d["c"][:, 1]), d["S"][:, 2] > 0     # out-of-fluid normal pointing up = underside
    out = {}
    for key, m in (("under_in", up & (y < 0.39)), ("under_out", up & (y >= 0.39)), ("top", ~up)):
        out[key] = np.array([cl[m & (x >= a) & (x < b_)].sum() for a, b_ in zip(EDGES[:-1], EDGES[1:])])
    return out


def main(a, b=None):
    data = {n: strips(n) for n in (a, b) if n}
    mid = (EDGES[:-1] + EDGES[1:]) / 2
    print("x [m]   " + "   ".join(f"{n:>26}" for n in data)); print("        " + "   ".join("  in    out    top   sum" for _ in data))
    for i, xm in enumerate(mid):
        print(f"{xm:5.1f}   " + "   ".join("".join(f"{s[k][i]:6.2f}" for k in ("under_in", "under_out", "top")) + f"{sum(s[k][i] for k in s):6.2f}" for s in data.values()))
    print("total   " + "   ".join("".join(f"{s[k].sum():6.2f}" for k in ("under_in", "under_out", "top")) + f"{sum(s[k].sum() for k in s):6.2f}" for s in data.values()))
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.6), sharey=True)
    for j, (k, t) in enumerate((("under_in", "Underside, central hull"), ("under_out", "Underside, outer floor"), ("top", "Upper surface"))):
        for n, s in data.items():
            ax[j].step(mid, s[k], where="mid", label=n)
        ax[j].axhline(0, color="k", lw=0.5); ax[j].set_title(t); ax[j].set_xlabel("distance behind the front axle [m]")
    ax[0].set_ylabel("downforce per 200 mm strip [ClA, m2]"); ax[0].legend()
    f = ROOT / "docs" / "img" / f"floor_strips_{a}{'_vs_' + b if b else ''}.png"
    fig.tight_layout(); fig.savefig(f, dpi=130); print("wrote", f)


if __name__ == "__main__":
    main(*sys.argv[1:])
