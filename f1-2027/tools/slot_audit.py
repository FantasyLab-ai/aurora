"""Geometry audit: bodywork hanging under the floor or leaving a thin slot above it.

Probes the floor on a 40 mm grid for its underside and top, then tests every other part in the airstream:
  under  = part surface more than 1 mm below the floor's underside (inside the tunnel)
  slot   = part surface 1-8 mm above the floor's top (a gap the mesh fills with one cell)
Written after v67 / v68 blew up in such a slot.    python tools/slot_audit.py
"""
import json, sys
import numpy as np, cadquery as cq
from f1car import load_car, load_regs, ROOT
from f1car.cad.parts import all_parts

EXPECTED_UNDER = ("plank", "floor_", "diffuser", "wheel", "tyre", "brake", "upright", "front_wing", "nose", "skid")

def main():
    car, regs = load_car(), load_regs()
    G = all_parts(car, regs)
    fl = G["aero"]["floor"][0]
    bb = fl.BoundingBox()
    xs, ys = np.arange(bb.xmin + 20, bb.xmax, 40.0), np.arange(20.0, bb.ymax, 40.0)
    lo, hi = np.full((len(xs), len(ys)), np.nan), np.full((len(xs), len(ys)), np.nan)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            r = fl.intersect(cq.Solid.makeBox(2, 2, 600, cq.Vector(x - 1, y - 1, -100)))
            ss = r.Solids()
            if ss:
                lo[i, j] = min(s.BoundingBox().zmin for s in ss); hi[i, j] = max(s.BoundingBox().zmax for s in ss)
    out = {}
    for grp in ("aero", "chassis", "suspension"):
        for name, (shape, _) in G[grp].items():
            if name == "floor" or name.endswith("_L"):
                continue
            vs, fs = shape.tessellate(1.0, 0.25)
            if not vs:
                continue
            v = np.array([p.toTuple() for p in vs]); t = v[np.array([list(f) for f in fs])]
            c = np.concatenate([t.mean(1), v]); c = c[c[:, 1] > 0]
            i = np.clip(np.round((c[:, 0] - xs[0]) / 40).astype(int), 0, len(xs) - 1)
            j = np.clip(np.round((c[:, 1] - ys[0]) / 40).astype(int), 0, len(ys) - 1)
            ok = (c[:, 0] > xs[0] - 20) & (c[:, 0] < xs[-1] + 20) & (c[:, 1] < ys[-1] + 20) & ~np.isnan(lo[i, j])
            under = ok & (c[:, 2] < lo[i, j] - 1.0)
            slot = ok & (c[:, 2] > hi[i, j] + 1.0) & (c[:, 2] < hi[i, j] + 8.0)
            if under.sum() or slot.sum():
                d = dict(under=int(under.sum()), slot=int(slot.sum()), expected=any(k in name for k in EXPECTED_UNDER))
                if under.sum():
                    d["under_x"] = [round(float(c[under, 0].min())), round(float(c[under, 0].max()))]
                    d["under_y"] = [round(float(c[under, 1].min())), round(float(c[under, 1].max()))]
                    d["under_depth_mm"] = round(float((lo[i, j] - c[:, 2])[under].max()), 1)
                if slot.sum():
                    d["slot_x"] = [round(float(c[slot, 0].min())), round(float(c[slot, 0].max()))]
                    d["slot_y"] = [round(float(c[slot, 1].min())), round(float(c[slot, 1].max()))]
                out[name] = d
    (ROOT / "results" / "slot_audit.json").write_text(json.dumps(out, indent=1))
    for k, d in sorted(out.items(), key=lambda kv: -kv[1]["under"]):
        print(f"{k:34s} {d}")

if __name__ == "__main__":
    main()
