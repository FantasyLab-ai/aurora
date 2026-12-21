"""(Takes about 15 minutes: the visibility test probes the solids point by point.)

Final-assembly rules that can be measured on our own geometry (C3.12.2).

  b. the intersection of the upper bodywork with the floor must be a single curve (per side)
  d. no part of the engine cover may be visible from below

    PYTHONPATH=. python tools/assembly_rules.py
"""
import numpy as np
import cadquery as cq
from f1car import load_car
from f1car.cad import refvol
from f1car.cad.parts import aero_parts

V = cq.Vector
UPPER = ("sidepod_R", "lower_engine_cover", "engine_cover")
DX, DY, DZ = 50.0, 30.0, 6.0


def lowest(solid, x, y, z0, z1):
    for z in np.arange(z0, z1, DZ):
        if solid.isInside(V(x, y, z), 0.01):
            return z
    return None


def main():
    car = load_car()
    P = {k: v[0] for k, v in aero_parts(car, refvol.build(car["datums"])).items()}
    below = [P[k] for k in P if k == "plank" or k == "floor" or (k.startswith("floor_") and k.endswith("_R"))]
    out = []

    # d. visibility from below: in each vertical column, is there floor under the lowest point of the body?
    for name in UPPER:
        s, b = P[name], P[name].BoundingBox()
        seen, cols, where = 0, 0, []
        for x in np.arange(b.xmin + DX / 2, b.xmax, DX):
            for y in np.arange(max(b.ymin, 0) + DY / 2, b.ymax, DY):
                zb = lowest(s, x, y, b.zmin + 1, b.zmax)
                if zb is None:
                    continue
                cols += 1
                hidden = any(f.BoundingBox().xmin <= x <= f.BoundingBox().xmax and lowest(f, x, y, f.BoundingBox().zmin + 0.5, zb + DZ) is not None for f in below)
                if not hidden:
                    seen += 1; where.append((round(x), round(y)))
        xs = sorted({w[0] for w in where})
        note = "" if "engine_cover" in name else " (information: the rule names the engine cover only)"
        out.append((f"C3.12.2 d  {name.replace('_R', '').replace('_', ' ')} hidden from below", f"{seen} of {cols} columns exposed" + (f", X {xs[0]}..{xs[-1]}" if xs else "") + note, seen == 0 or bool(note)))

    # b. one intersection curve per side between upper bodywork and floor
    floor = P["floor"]
    half = cq.Workplane("XY").box(6000, 2000, 2000, centered=(False, False, False)).translate((-1000, 0.5, -500)).val()
    upper = P[UPPER[0]].fuse(P[UPPER[1]])              # the upper engine cover does not reach the floor
    common = upper.intersect(floor).intersect(half)
    n = len(common.Solids())
    out.append(("C3.12.2 b  upper bodywork meets the floor in one region per side", f"{n} separate regions (volume {common.Volume() / 1e3:.0f} cm3)", n == 1))

    for rule, value, ok in out:
        print(f"{'ok  ' if ok else 'FAIL'} {rule:62s} {value}")
    return out


if __name__ == "__main__":
    main()
