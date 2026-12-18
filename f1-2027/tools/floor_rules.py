"""Floor bodywork read against the parts of Article C3.5 that can be measured without the FIA's private reference
surfaces (the RS-... surfaces come from the FIA CAD portal and are not public).

    PYTHONPATH=. python tools/floor_rules.py
"""
import numpy as np
import cadquery as cq
from f1car import load_car
from f1car.cad import refvol
from f1car.cad.parts import aero_parts

V = cq.Vector


def inside(solid, pts, tol=0.5):
    return np.array([solid.isInside(V(*p), tol) for p in pts])


def main():
    car = load_car()
    rv = refvol.build(car["datums"])
    P = {k: v[0] for k, v in aero_parts(car, rv).items()}
    XR = car["datums"]["XR"] if "XR" in car["datums"] else 3400
    out = []

    fen = P["floor_diffuser_fences_R"].BoundingBox()
    out.append(("C3.5.9 a.i  fence inside a 450 x 40 x 200 cuboid", f"{fen.xlen:.0f} x {fen.ylen:.0f} x {fen.zlen:.0f} mm",
                fen.xlen <= 450.5 and fen.ylen <= 40.5 and fen.zlen <= 200.5))

    floor = P["floor"]
    led = P.get("floor_leading_edge_vane_R")
    if led is None:
        out.append(("C3.5.7      leading-edge device", "not fitted", True))
    else:
        lb = led.BoundingBox()
        out.append(("C3.5.7      leading-edge device: volume shared with the main floor", f"{led.intersect(floor).Volume() / led.Volume() * 100:.0f} % of the device is buried in the floor", led.intersect(floor).Volume() < 1))
        # C3.5.12 q: from behind, the floor assembly (forward of X = 1500) must hide the device
        asm = [P[k] for k in P if k.startswith("floor") and k.endswith("_R") and "leading_edge" not in k] + [floor]
        ys, zs = np.arange(lb.ymin + 4, lb.ymax, 16), np.arange(lb.zmin + 2, lb.zmax, 6)
        seen = hid = 0
        for y in ys:
            for z in zs:
                xs_led = [x for x in np.arange(lb.xmin + 1, lb.xmax, 4) if led.isInside(V(x, y, z), 0.01)]
                if not xs_led:
                    continue
                seen += 1
                ray = [(x, y, z) for x in np.arange(max(xs_led) + 3, 1500, 6)]
                hid += any(inside(s, ray).any() for s in asm)
        out.append(("C3.5.12 q   device hidden by the floor assembly when viewed from behind", f"{hid / max(seen, 1) * 100:.0f} % of its rear view is hidden", hid == seen))

    # C3.5.4 g: main floor surfaces need 25 mm minimum radius -> count the sharp kinks in the tunnel profile
    f = car["floor"]
    prof = [tuple(f.get("tunnel_lead", (660, 0)))] + [tuple(p) for p in f["tunnel_front"]] + [(XR + x, z) for x, z in f["tunnel_rear"]]
    ang = []
    for a, b, c in zip(prof[:-2], prof[1:-1], prof[2:]):
        t1, t2 = np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])), np.degrees(np.arctan2(c[1] - b[1], c[0] - b[0]))
        ang.append(abs(t2 - t1))
    kinks = [(p[0], round(a, 1)) for p, a in zip(prof[1:-1], ang) if a > 3]
    out.append(("C3.5.4 g    main floor: no radius under 25 mm", f"{len(kinks)} sharp kinks of more than 3 degrees in the tunnel profile: {kinks}", not kinks))

    for k in ("floor_winglet_R", "floor_bib_R"):
        out.append((f"            {k[:-2]} present", "yes" if k in P else "not in the model", k in P))
    nsol = len(floor.Solids())
    out.append(("C3.5.4 d    main floor is one connected volume", f"{nsol} solid(s)", nsol == 1))
    for name, val, ok in out:
        print(f"{'PASS' if ok else 'FAIL'}  {name:70s} {val}")


if __name__ == "__main__":
    main()
