"""Where does the rear wing's tired air come from?  Streamlines are followed backwards from a grid of points just
ahead of the rear wing to ahead of the car.  For each one: the energy it arrives with, where it started, and the
place where it lost its energy (the first point, going with the flow, where the total-pressure coefficient falls
below 0.9, and where it falls below 0.7).

    PYTHONPATH=. python tools/trace_back.py CASE     -> table, results/traceback_CASE.json, docs/img/traceback_CASE.png
"""
import sys, json
import numpy as np
from scipy.spatial import cKDTree
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from f1car import cfd, ROOT

X_SEED, X_END = 3.50, -1.2


def main(name):
    case = ROOT / "cfd_runs" / name
    step = max(int(d.name) for d in (case / "processor0").iterdir() if d.name.isdigit())
    c, u, p = cfd.read_cells(case, step)
    cpt = (p + 0.5 * (u ** 2).sum(1)) / (0.5 * cfd.U ** 2)
    tree = cKDTree(c)
    ys, zs = np.arange(0.03, 0.57, 0.045), np.arange(0.755, 0.88, 0.03)
    Y, Z = np.meshgrid(ys, zs)
    P = np.column_stack([np.full(Y.size, X_SEED), Y.ravel(), Z.ravel()])
    n = len(P)
    path, en = [P.copy()], []
    alive = np.ones(n, bool)
    ds = 0.01
    for _ in range(1500):
        _, i = tree.query(P, k=4)
        v = u[i].mean(1); en.append(cpt[i].mean(1))
        sp = np.linalg.norm(v, axis=1)
        alive &= (P[:, 0] > X_END) & (sp > 0.02 * cfd.U)
        if not alive.any():
            break
        P = np.where(alive[:, None], P - ds * v / np.maximum(sp, 1e-9)[:, None], P)
        P[:, 1] = np.abs(P[:, 1]); P[:, 2] = np.maximum(P[:, 2], 0.002)
        path.append(P.copy())
    path, en = np.array(path[:len(en)]), np.array(en)            # (steps, n, 3), (steps, n): index 0 is at the wing
    rows = []
    for k in range(n):
        e, q = en[:, k], path[:, k]
        last = np.argmax(q[:, 0] <= X_END + 0.05) if (q[:, 0] <= X_END + 0.05).any() else len(q) - 1
        e, q = e[:last + 1][::-1], q[:last + 1][::-1]             # now in flow direction
        def first_below(t):
            j = np.argmax(e < t) if (e < t).any() else -1
            return None if j < 0 else [round(float(a), 2) for a in q[j]]
        rows.append(dict(seed=[round(float(a), 3) for a in path[0, k]], energy_at_wing=round(float(en[0, k]), 2), reached_front=bool(q[0, 0] <= X_END + 0.06),
                         start=[round(float(a), 2) for a in q[0]], below_0p9=first_below(0.9), below_0p7=first_below(0.7)))
    (ROOT / "results" / f"traceback_{name}.json").write_text(json.dumps(rows))
    print("seed y   z   | energy at wing | started at (x, y, z)      | first below 0.9 at     | first below 0.7 at")
    for r in rows:
        print(f"{r['seed'][1]:5.2f} {r['seed'][2]:5.2f} | {r['energy_at_wing']:5.2f} | {str(r['start']):24s} | {str(r['below_0p9']):22s} | {r['below_0p7']}")
    lost = [r for r in rows if r["below_0p9"]]
    xs = np.array([r["below_0p9"][0] for r in lost])
    print("\nWhere the loss starts (first below 0.9), share of the", len(rows), "streamlines:")
    for a, b, t in ((-9, -0.3, "front wing and ahead"), (-0.3, 0.5, "front wheels, suspension, nose"), (0.5, 1.3, "chassis sides, mirrors, floor mouth"), (1.3, 2.0, "cockpit, halo, airbox, pod inlet"),
                    (2.0, 3.0, "engine cover and sidepod tops"), (3.0, 9, "rear suspension, just ahead of the wing")):
        m = (xs >= a) & (xs < b)
        if m.any():
            sel = [r for r, mm in zip(lost, m) if mm]
            print(f"  {t:42s} {m.sum():3d}   mean y {np.mean([r['below_0p9'][1] for r in sel]):.2f}  z {np.mean([r['below_0p9'][2] for r in sel]):.2f}   energy at wing {np.mean([r['energy_at_wing'] for r in sel]):.2f}")
    print("  never below 0.9:", len(rows) - len(lost))
    fig, ax = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    for k in range(n):
        col = plt.cm.viridis(np.clip(en[0, k], 0, 1))
        ax[0].plot(path[:, k, 0], path[:, k, 2], color=col, lw=0.7); ax[1].plot(path[:, k, 0], path[:, k, 1], color=col, lw=0.7)
    ax[0].set_ylabel("height z [m]"); ax[1].set_ylabel("distance from centreline y [m]"); ax[1].set_xlabel("distance behind the front axle [m]")
    ax[0].set_title(f"AURORA-27 ({name}): air reaching the rear wing, traced back to where it came from (yellow = full energy at the wing, dark = tired)")
    fig.tight_layout(); f = ROOT / "docs" / "img" / f"traceback_{name}.png"; fig.savefig(f, dpi=130); print("wrote", f)


if __name__ == "__main__":
    main(sys.argv[1])
