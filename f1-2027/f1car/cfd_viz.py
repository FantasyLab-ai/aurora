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

def energy(name="baseline", time=None, xs=(0.6, 1.4, 2.2, 3.0, 3.45)):
    """Cross-sections of total-pressure coefficient along the car: where the air loses its energy, and what
    reaches the floor and the rear wing. Written for every run so each one shows why, not only how much."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from .cfd import read_cells, onset
    case = ROOT / "cfd_runs" / name
    time = time or max(int(p.name) for p in (case / "processor0").iterdir() if p.name.isdigit())
    c, u, p = read_cells(case, time)
    cpt = (p + 0.5 * (u ** 2).sum(1)) / (0.5 * U * U)
    fig, ax = plt.subplots(1, len(xs), figsize=(3.4 * len(xs), 4.2), sharey=True)
    for a, x in zip(ax, xs):
        m = (abs(c[:, 0] - x) < 0.02) & (c[:, 1] < 1.1) & (c[:, 2] < 1.25)
        sc = a.scatter(c[m, 1], c[m, 2], c=np.clip(cpt[m], 0, 1), s=3, cmap="viridis", vmin=0, vmax=1, linewidths=0)
        a.set_title(f"x = {x:.2f} m"); a.set_xlabel("y [m]"); a.set_aspect("equal"); a.set_xlim(0, 1.1); a.set_ylim(0, 1.25)
        if x > 3.3:
            a.add_patch(plt.Rectangle((0, 0.79), 0.57, 0.17, fill=False, ec="red", lw=1.5)); a.text(0.02, 0.98, "rear wing", color="red", fontsize=8)
    ax[0].set_ylabel("z [m]")
    fig.colorbar(sc, ax=ax, label="energy of the air (total pressure coefficient): 1 = undisturbed, 0 = dead", shrink=0.8)
    fig.suptitle(f"AURORA-27 CFD ({name}): energy left in the air, in cross-sections along the car (front axle x = 0, rear axle 3.4)")
    out = ROOT / "docs" / "img" / f"cfd_{name}_energy_slices.png"
    fig.savefig(out, dpi=130, bbox_inches="tight"); plt.close(fig)
    o = onset(case, time, ((3.38, 3.53), (0.0, 0.56), (0.78, 0.98)))["all"]       # the air arriving at the rear wing
    print(f"wrote {out.relative_to(ROOT)}; air reaching the rear wing: speed {o['speed']:.2f} of car speed, energy {o['cp_total']:.2f}, angle {o['angle_deg']:+.1f} deg (positive = rising)")
    # energy along the car: mean total-pressure coefficient in 0.2 m slabs of the box around the car (|y| < 0.9, z < 1.1),
    # so each run records where the air loses its energy and at what angle it meets the rear wing
    import json
    edges = np.arange(-1.4, 4.01, 0.2)
    box = (c[:, 1] < 0.9) & (c[:, 2] < 1.1)
    along = [round(float(np.clip(cpt[box & (c[:, 0] >= a) & (c[:, 0] < b)], -1, 1).mean()), 3) for a, b in zip(edges[:-1], edges[1:])]
    # air arriving at the floor's mouth: mean energy and speed in two boxes just ahead of it, below Z = 0.15 m
    def mouth(y0, y1):
        m = (c[:, 0] > 0.95) & (c[:, 0] < 1.15) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] < 0.15)
        return dict(energy=round(float(np.clip(cpt[m], -0.5, 1).mean()), 3), speed=round(float(u[m, 0].mean() / U), 3)) if m.sum() else None
    fm = dict(inner=mouth(0.0, 0.35), outer=mouth(0.35, 0.80))
    print(f"air at the floor's mouth: inner energy {fm['inner']['energy']:.2f}, outer energy {fm['outer']['energy']:.2f}")
    (ROOT / "results" / f"onset_{name}.json").write_text(json.dumps(dict(rear_wing=o, floor_mouth=fm, x_edges=[round(float(e), 1) for e in edges], energy_along=along), indent=1))
    return o


if __name__ == "__main__":
    nm = sys.argv[1] if len(sys.argv) > 1 else "baseline"
    draw(nm)
    energy(nm)
