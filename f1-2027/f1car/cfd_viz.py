"""Pictures from a CFD run: surface pressure coefficient and the centre-plane flow field.

    python -m f1car.cfd_viz [name]     -> docs/img/cfd_<name>_*.png
Reads the solver's binary output directly (f1car.cfd.read_boundary).
"""
import sys
import numpy as np
from . import ROOT
from .cfd import U, REGIONS, read_boundary


def draw(name="baseline", time=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    case = ROOT / "cfd_runs" / name
    time = time or max(int(p.name) for p in (case / "processor0").iterdir() if p.name.isdigit())
    b = read_boundary(case, time)
    q, img = 0.5 * U * U, ROOT / "docs" / "img"
    car = [v for k, v in b.items() if k.replace("car_", "") in REGIONS]
    c = np.concatenate([d["c"] for d in car]); S = np.concatenate([d["S"] for d in car]); cp = np.concatenate([d["p"] for d in car]) / q
    nz = S[:, 2] / np.maximum(np.linalg.norm(S, axis=1), 1e-12)          # out-of-fluid normal: +z means the face looks down
    fig, axes = plt.subplots(2, 1, figsize=(15, 10.5), dpi=110)
    for ax, (title, mask, order) in zip(axes, (("Underside, seen from below", nz > 0.2, np.argsort(-c[:, 2])), ("Upper surfaces, seen from above", nz < -0.2, np.argsort(c[:, 2])))):
        o = order[mask[order]]
        for sgn in (1, -1):
            sc = ax.scatter(c[o, 0], sgn * c[o, 1], c=cp[o], s=1.6, cmap="RdBu_r", vmin=-2.5, vmax=1.0, linewidths=0, rasterized=True)
        ax.set_aspect("equal"); ax.set_title(title, loc="left", fontsize=11); ax.set_xlabel("x [m]"); ax.set_ylabel("y [m]")
        fig.colorbar(sc, ax=ax, label="pressure coefficient Cp", fraction=0.02, pad=0.01)
    fig.suptitle(f"AURORA-27 CFD ({name}, iteration {time}): surface pressure at {U * 3.6:.0f} km/h. Blue = suction.", x=0.01, ha="left", fontsize=13)
    fig.tight_layout(); fig.savefig(img / f"cfd_{name}_surface_cp.png", facecolor="white"); plt.close(fig)
    cen = b["centre"]
    keep = (cen["c"][:, 0] > -2.2) & (cen["c"][:, 0] < 7.5) & (cen["c"][:, 2] < 1.8)
    speed = np.linalg.norm(cen["U"], axis=1) / U
    fig, ax = plt.subplots(figsize=(15, 4.4), dpi=110)
    sc = ax.scatter(cen["c"][keep, 0], cen["c"][keep, 2], c=speed[keep], s=2.2, cmap="viridis", vmin=0, vmax=1.6, linewidths=0, rasterized=True)
    ax.set_aspect("equal"); ax.set_xlabel("x [m]"); ax.set_ylabel("z [m]")
    ax.set_title(f"AURORA-27 CFD ({name}): air speed on the centre plane, as a multiple of car speed", loc="left", fontsize=12)
    fig.colorbar(sc, ax=ax, label="|U| / U_inf", fraction=0.02, pad=0.01)
    fig.tight_layout(); fig.savefig(img / f"cfd_{name}_centre_plane.png", facecolor="white"); plt.close(fig)
    print(f"wrote docs/img/cfd_{name}_surface_cp.png and cfd_{name}_centre_plane.png")


if __name__ == "__main__":
    draw(sys.argv[1] if len(sys.argv) > 1 else "baseline")
