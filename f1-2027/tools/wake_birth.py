"""Close-up cross-sections of air energy round the cockpit and engine cover, to see which surface starts each wake.

    PYTHONPATH=. python tools/wake_birth.py CASE [TIME]     -> docs/img/wakebirth_CASE.png
"""
import sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from f1car import cfd, ROOT

XS = (0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.4, 2.8, 3.2)


def main(name, time=None):
    case = ROOT / "cfd_runs" / name
    step = int(time) if time else max(int(d.name) for d in (case / "processor0").iterdir() if d.name.isdigit())
    c, u, p = cfd.read_cells(case, step)
    cpt = np.clip((p + 0.5 * (u ** 2).sum(1)) / (0.5 * cfd.U ** 2), 0, 1)
    fig, ax = plt.subplots(2, 5, figsize=(20, 9), sharex=True, sharey=True)
    for a, x in zip(ax.ravel(), XS):
        m = (np.abs(c[:, 0] - x) < 0.012) & (np.abs(c[:, 1]) < 0.75) & (c[:, 2] > 0.3) & (c[:, 2] < 1.1)
        s = a.scatter(np.abs(c[m, 1]), c[m, 2], c=cpt[m], s=3, cmap="viridis", vmin=0, vmax=1)
        a.add_patch(plt.Rectangle((0, 0.745), 0.575, 0.135, fill=False, ec="r", lw=0.8))
        a.set_title(f"x = {x:.1f} m"); a.set_aspect("equal")
    for a in ax[1]: a.set_xlabel("y [m]")
    for a in ax[:, 0]: a.set_ylabel("z [m]")
    fig.colorbar(s, ax=ax, shrink=0.6, label="energy of the air (1 = undisturbed, 0 = dead)")
    fig.suptitle(f"AURORA-27 ({name}): where the wakes that reach the rear wing start. White = solid body. Red = the rear wing's box, for height reference")
    f = ROOT / "docs" / "img" / f"wakebirth_{name}.png"; fig.savefig(f, dpi=110, bbox_inches="tight"); print("wrote", f)


if __name__ == "__main__":
    main(*sys.argv[1:])
