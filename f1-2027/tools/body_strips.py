"""Where does the bodywork lift?  Body downforce per 200 mm strip along the car, split into surfaces facing up
(suction there lifts the car) and surfaces facing down, and into the centre (|y| < 0.25 m: nose, cockpit, engine
cover) and the sides (sidepods, suspension links).

    PYTHONPATH=. python tools/body_strips.py CASE     -> table, and docs/img/body_strips_CASE.png
"""
import sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from f1car import cfd, ROOT

EDGES = np.arange(-1.4, 4.01, 0.2)
KEYS = (("top_centre", "Facing up, centre"), ("top_side", "Facing up, sides"), ("under_centre", "Facing down, centre"), ("under_side", "Facing down, sides"))


def strips(name):
    case = ROOT / "cfd_runs" / name
    step = max(int(d.name) for d in (case / "processor0").iterdir() if d.name.isdigit())
    b = cfd.read_boundary(case, step, want={"body", "car_body"})
    d = next(iter(b.values()))
    cl = -2 * d["p"] * d["S"][:, 2] / (0.5 * cfd.U ** 2)                # full-car ClA contribution of each face
    x, y, under = d["c"][:, 0], np.abs(d["c"][:, 1]), d["S"][:, 2] > 0   # out-of-fluid normal pointing up = underside
    masks = {"top_centre": ~under & (y < 0.25), "top_side": ~under & (y >= 0.25), "under_centre": under & (y < 0.25), "under_side": under & (y >= 0.25)}
    return {k: np.array([cl[m & (x >= a) & (x < b_)].sum() for a, b_ in zip(EDGES[:-1], EDGES[1:])]) for k, m in masks.items()}


def main(name):
    s = strips(name)
    mid = (EDGES[:-1] + EDGES[1:]) / 2
    print("x [m]   " + "".join(f"{t:>22}" for _, t in KEYS) + "     sum")
    for i, xm in enumerate(mid):
        print(f"{xm:5.1f}   " + "".join(f"{s[k][i]:22.3f}" for k, _ in KEYS) + f"{sum(s[k][i] for k in s):8.3f}")
    print("total   " + "".join(f"{s[k].sum():22.3f}" for k, _ in KEYS) + f"{sum(s[k].sum() for k in s):8.3f}")
    fig, ax = plt.subplots(1, 4, figsize=(16, 3.6), sharey=True)
    for j, (k, t) in enumerate(KEYS):
        ax[j].step(mid, s[k], where="mid"); ax[j].axhline(0, color="k", lw=0.5); ax[j].set_title(t); ax[j].set_xlabel("distance behind the front axle [m]")
    ax[0].set_ylabel("downforce per 200 mm strip [ClA, m2]")
    f = ROOT / "docs" / "img" / f"body_strips_{name}.png"
    fig.suptitle(f"AURORA-27 ({name}): where the bodywork lifts (below zero = lift)"); fig.tight_layout(); fig.savefig(f, dpi=130); print("wrote", f)


if __name__ == "__main__":
    main(sys.argv[1])
