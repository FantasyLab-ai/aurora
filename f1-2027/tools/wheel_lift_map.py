"""Where on the tyres does the lift come from?  Splits each wheel's lift (pressure only, as in the force totals)
by position round the wheel and by surface (tread, inner side, outer side).

    PYTHONPATH=. python tools/wheel_lift_map.py CASE     -> table and results/wheel_lift_CASE.json

Angle is measured round the axle from the contact patch (0 deg), positive towards the front of the car:
90 = leading face, 180 = top, -90 = trailing face.
"""
import sys, json
import numpy as np
from f1car import cfd, ROOT

BINS = [(-15, 15, "contact patch +-15"), (15, 45, "front lower wedge 15..45"), (45, 135, "leading face 45..135"),
        (135, 225, "top 135..225"), (225, 315, "trailing face -135..-45"), (315, 345, "rear lower wedge -45..-15")]


def wheel(d):
    c, S, p = d["c"], d["S"], d["p"]
    q = 0.5 * cfd.U ** 2
    cl = -2 * p * S[:, 2] / q                      # downforce contribution, full car (both sides)
    cd = 2 * p * S[:, 0] / q
    x0 = 0.5 * (c[:, 0].min() + c[:, 0].max()); z0 = 0.5 * (c[:, 2].min() + c[:, 2].max())
    R = 0.5 * (c[:, 0].max() - c[:, 0].min())
    r = np.hypot(c[:, 0] - x0, c[:, 2] - z0)
    ang = np.degrees(np.arctan2(-(c[:, 0] - x0), -(c[:, 2] - z0))) % 360     # 0 at bottom, 90 at the front
    ang = np.where(ang >= 345, ang - 360, ang)
    n = S / np.linalg.norm(S, axis=1)[:, None]
    ymid = 0.5 * (np.abs(c[:, 1]).min() + np.abs(c[:, 1]).max())
    side = np.abs(n[:, 1]) > 0.7
    surf = {"tread": ~side & (r > 0.8 * R), "inner side": side & (np.abs(c[:, 1]) < ymid), "outer side": side & (np.abs(c[:, 1]) >= ymid),
            "rim/other": ~side & (r <= 0.8 * R)}
    out = {"radius_m": round(float(R), 3), "total_ClA": round(float(cl.sum()), 3), "total_CdA": round(float(cd.sum()), 3), "by_angle": {}, "by_surface": {}}
    for a, b, t in BINS:
        m = (ang >= a) & (ang < b)
        out["by_angle"][t] = {"ClA": round(float(cl[m].sum()), 3), "CdA": round(float(cd[m].sum()), 3),
                              "cp_min": round(float(p[m].min() / q), 2), "cp_max": round(float(p[m].max() / q), 2)}
    for t, m in surf.items():
        out["by_surface"][t] = {"ClA": round(float(cl[m].sum()), 3), "CdA": round(float(cd[m].sum()), 3)}
    # tread only, 10 degree steps round the lower half, to see the wedge either side of the contact patch
    out["tread_10deg"] = {str(a): round(float(cl[surf["tread"] & (ang >= a) & (ang < a + 10)].sum()), 3) for a in range(-15, 345, 10)}
    return out


def main(name):
    case = ROOT / "cfd_runs" / name
    step = max(int(d.name) for d in (case / "processor0").iterdir() if d.name.isdigit())
    b = cfd.read_boundary(case, step)
    res = {"iteration": step}
    for k, d in b.items():
        if "heel" in k:
            res[k] = wheel(d)
            print(f"\n{k}: radius {res[k]['radius_m']} m, downforce {res[k]['total_ClA']} (negative = lift), drag {res[k]['total_CdA']}")
            for t, v in res[k]["by_angle"].items():
                print(f"   {t:28s} ClA {v['ClA']:7.3f}  CdA {v['CdA']:7.3f}  Cp {v['cp_min']:6.2f} .. {v['cp_max']:5.2f}")
            for t, v in res[k]["by_surface"].items():
                print(f"   {t:28s} ClA {v['ClA']:7.3f}  CdA {v['CdA']:7.3f}")
            print("   tread per 10 deg:", res[k]["tread_10deg"])
    (ROOT / "results" / f"wheel_lift_{name}.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
