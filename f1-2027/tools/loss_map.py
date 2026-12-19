"""Where does the air lose its energy?  Total-pressure deficit carried through cross-sections of the flow, sampled on a
uniform grid (so mesh refinement does not bias it):  D(x) = integral of (1 - Cpt) * ux / U over the half car [m2].
The rise of D from one station to the next is the loss made in between; it is split into four zones.

    PYTHONPATH=. python tools/loss_map.py CASE      -> table, results/lossmap_CASE.json, docs/img/lossmap_CASE.png
"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from f1car import cfd, ROOT

XS = np.arange(-1.6, 4.61, 0.2)
ZONES = {"low inboard (z<0.35, y<0.5)": ((0, 0.5), (0, 0.35)), "low outboard (z<0.35, y>0.5)": ((0.5, 1.2), (0, 0.35)),
         "mid (0.35<z<0.75)": ((0, 1.2), (0.35, 0.75)), "high (z>0.75)": ((0, 1.2), (0.75, 1.4))}


def main(name):
    case = ROOT / "cfd_runs" / name
    step = max(int(d.name) for d in (case / "processor0").iterdir() if d.name.isdigit())
    c, u, p = cfd.read_cells(case, step)
    cpt = np.clip((p + 0.5 * (u ** 2).sum(1)) / (0.5 * cfd.U ** 2), -0.5, 1.0)
    h = 0.02
    yy, zz = np.meshgrid(np.arange(h / 2, 1.2, h), np.arange(h / 2, 1.4, h))
    out = {k: [] for k in ZONES}
    for x in XS:
        m = abs(c[:, 0] - x) < 0.06
        tree = cKDTree(c[m])
        d, i = tree.query(np.c_[np.full(yy.size, x), yy.ravel(), zz.ravel()])
        ok = d < 0.05                                             # farther than that = inside a solid
        q = np.where(ok, (1 - cpt[m][i]) * u[m][i, 0] / cfd.U, 0.0) * h * h
        for k, ((y0, y1), (z0, z1)) in ZONES.items():
            sel = (yy.ravel() >= y0) & (yy.ravel() < y1) & (zz.ravel() >= z0) & (zz.ravel() < z1)
            out[k].append(float(q[sel].sum()))
    tot = np.sum([out[k] for k in ZONES], axis=0)
    print(f"{name}: deficit flux D [m2, half car] and its rise per 0.2 m")
    print("   x    " + "  ".join(f"{k.split(' (')[0]:>12s}" for k in ZONES) + "     total   rise")
    for j, x in enumerate(XS):
        print(f"{x:5.1f}  " + "  ".join(f"{out[k][j]:12.3f}" for k in ZONES) + f"  {tot[j]:8.3f}  {tot[j] - tot[j - 1] if j else 0:+.3f}")
    (ROOT / "results" / f"lossmap_{name}.json").write_text(json.dumps(dict(x=[round(float(x), 1) for x in XS], zones=out, total=[float(t) for t in tot]), indent=1))
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.stackplot(XS, [out[k] for k in ZONES], labels=list(ZONES))
    for xv, lab in ((-1.1, "front wing"), (0, "front axle"), (1.3, "sidepod start"), (3.4, "rear axle")):
        ax.axvline(xv, color="k", lw=0.6, ls=":"); ax.text(xv + 0.02, ax.get_ylim()[1] * 0.02, lab, rotation=90, fontsize=8, va="bottom")
    ax.set_xlabel("x [m]"); ax.set_ylabel("energy deficit carried by the air [m2, half car]"); ax.legend(loc="upper left", fontsize=8)
    ax.set_title(f"AURORA-27 ({name}): where the air loses its energy. A steep rise = a part making loss there")
    fig.savefig(ROOT / "docs" / "img" / f"lossmap_{name}.png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    # side views: energy of the air and its direction on three vertical planes along the car
    fig, ax = plt.subplots(3, 1, figsize=(13, 10))
    xx, zz = np.meshgrid(np.arange(-1.5, 4.6, 0.02), np.arange(0.01, 1.4, 0.02))
    e = np.clip(cpt, 0, 1)
    for a_, y in zip(ax, (0.05, 0.30, 0.50)):
        m = abs(c[:, 1] - y) < 0.05
        d, i = cKDTree(c[m]).query(np.c_[xx.ravel(), np.full(xx.size, y), zz.ravel()])
        ok = (d < 0.04).reshape(xx.shape)
        im = a_.pcolormesh(xx, zz, np.where(ok, e[m][i].reshape(xx.shape), np.nan), vmin=0, vmax=1, cmap="viridis")
        sl = (slice(None, None, 6), slice(None, None, 10))
        a_.quiver(xx[sl], zz[sl], np.where(ok, u[m][i, 0].reshape(xx.shape), np.nan)[sl], np.where(ok, u[m][i, 2].reshape(xx.shape), np.nan)[sl], color="w", scale=1800, width=0.0012)
        a_.add_patch(plt.Rectangle((3.38, 0.78), 0.6, 0.2, fill=False, ec="red")); a_.set_aspect("equal"); a_.set_ylabel("z [m]")
        a_.set_title(f"{name}: side view {y * 1000:.0f} mm from the centreline. Colour = energy of the air, arrows = its direction, red box = rear wing")
    ax[-1].set_xlabel("x [m]"); fig.colorbar(im, ax=ax, shrink=0.6, label="energy: 1 = undisturbed, 0 = dead")
    fig.savefig(ROOT / "docs" / "img" / f"side_{name}.png", dpi=110, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    main(sys.argv[1])
