"""Packaging check: how much of each power-unit part (right-hand side) lies outside the bodywork that has to cover it.

    python tools/packaging_check.py ['{"body": {...}}']      optional car overrides as JSON

Prints, per part, the volume [cm3] outside the union of engine cover, lower engine cover, sidepod and survival cell, and the
bounding box of what sticks out.  The airflow runs use the bodywork; this guards against bodywork tighter than the engine.
"""
import json, sys
import cadquery as cq
import f1car
from f1car import load_car
from f1car.cad import parts as p

PARTS = ("cylinder_head", "cam_cover", "exhaust_manifold", "intake_plenum", "turbo", "compressor", "turbine", "mgu_k", "gearbox_case", "crankcase", "cylinder_block")
SHELLS = ("floor", "engine_cover", "lower_engine_cover", "sidepod_R", "survival_cell", "roll_hoop_and_airbox")


def merge(a, b):
    for k, v in b.items():
        a[k] = merge(a.get(k, {}), v) if isinstance(v, dict) else v
    return a


def outside(car=None, regs=None, parts=PARTS):
    car, regs = car or load_car(), regs or f1car.load_regs()
    rv = p.build_rv(car["datums"])
    B = {**p.aero_parts(car, rv), **p.chassis_parts(car, rv)}
    shell = None
    for k in SHELLS:
        for n in B:
            if n == k or (k == "floor" and n.startswith("floor")):
                shell = B[n][0] if shell is None else shell.fuse(B[n][0])
    half = cq.Solid.makeBox(6000, 2000, 2000, cq.Vector(-500, 0, -200))       # right-hand half only
    out = {}
    for k, (s, _) in p.powertrain_parts(car, regs).items():
        if not any(t in k for t in parts):
            continue
        try:
            s = s.intersect(half)
            if s.Volume() < 1:
                continue
            o = s.cut(shell)
            v = o.Volume() / 1e3
            bb = o.BoundingBox() if v > 0.05 else None
        except Exception:                                                     # nothing left after the cut: fully inside
            v, bb = 0.0, None
        out[k] = (round(v, 1), [round(x) for x in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)] if bb else None)
    return out


if __name__ == "__main__":
    car = load_car()
    if len(sys.argv) > 1:
        merge(car, json.loads(sys.argv[1]))
    tot = 0.0
    for k, (v, bb) in outside(car).items():
        tot += v
        print(f"{k:28s} {v:8.1f} cm3  {bb or ''}")
    print(f"{'total outside':28s} {tot:8.1f} cm3")
