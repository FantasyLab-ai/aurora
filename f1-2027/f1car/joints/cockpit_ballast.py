"""Cockpit ballast block: the first joint taken all the way to fastener level.

Requirement (2027 Section C, Article C4.3.1): "F1 Teams must show by calculation
that any ballast fitted within the Cockpit would be retained in place if any one
of its fixings were removed and it were subjected to a 100g acceleration in any
direction."  This module is that calculation, plus the CAD.

    python -m f1car.joints.cockpit_ballast
"""
import math
from itertools import product
from .. import load_car, load_regs, ROOT
from ..fasteners import Screw

G = 9.81


def geometry(spec):
    L, W, m, rho = spec["length"], spec["width"], spec["mass_kg"], spec["density"]
    t = m / rho * 1e9 / (L * W)                       # plate thickness [mm]
    a, b = spec["pattern"]
    bolts = [(sx * a / 2, sy * b / 2) for sx, sy in product((-1, 1), repeat=2)]
    return L, W, t, bolts


def analyse(spec=None, g_load=None, insert_Rm=950.0, engagement_factor=1.5):
    car, regs = load_car(), load_regs()
    spec = spec or car["ballast"]["cockpit_block"]
    g_load = g_load or regs["mass"]["cockpit_ballast_retention_g"]["value"]
    L, W, t, bolts = geometry(spec)
    screw = Screw(spec["bolt"], length=math.ceil((t + engagement_factor * float(spec["bolt"][1:])) / 5) * 5)
    F = spec["mass_kg"] * G * g_load                  # inertial load [N], acts at the block centroid (0, 0)

    worst_t = worst_s = 0.0
    for removed in range(len(bolts)):
        rem = [p for i, p in enumerate(bolts) if i != removed]
        # axial (pull-off) case: rigid plate on three tension points, load at the origin.
        # Solve  sum(T)=F, sum(T x)=0, sum(T y)=0.
        (x1, y1), (x2, y2), (x3, y3) = rem
        det = x1 * (y2 - y3) - x2 * (y1 - y3) + x3 * (y1 - y2)
        T = [F * (x2 * y3 - x3 * y2) / det, F * (x3 * y1 - x1 * y3) / det, F * (x1 * y2 - x2 * y1) / det]
        worst_t = max(worst_t, max(T))
        # in-plane case: direct shear F/3 plus torsion about the centroid of the remaining group,
        # scanned over load direction.
        cx, cy = sum(p[0] for p in rem) / 3, sum(p[1] for p in rem) / 3
        J = sum((x - cx) ** 2 + (y - cy) ** 2 for x, y in rem)
        for k in range(360):
            th = math.radians(k)
            fx, fy = F * math.cos(th), F * math.sin(th)
            Mz = (0 - cx) * fy - (0 - cy) * fx
            for x, y in rem:
                sx = fx / 3 - Mz * (y - cy) / J
                sy = fy / 3 + Mz * (x - cx) / J
                worst_s = max(worst_s, math.hypot(sx, sy))
    eng = engagement_factor * screw.d
    res = {
        "block": f"{L:.0f} x {W:.0f} x {t:.1f} mm, {spec['mass_kg']} kg at {spec['density']} kg/m3",
        "screw": f"4x {screw.size} x {screw.length:.0f} ISO 4762 class {screw.cls}",
        "load_N": F,
        "max_bolt_tension_N": worst_t, "RF_tension": screw.tensile_capacity() / worst_t,
        "max_bolt_shear_N": worst_s, "RF_shear": screw.shear_capacity() / worst_s,
        "RF_combined": 1 / math.sqrt((worst_t / screw.tensile_capacity()) ** 2 + (worst_s / screw.shear_capacity()) ** 2),
        "RF_thread_strip": screw.strip_capacity(eng, insert_Rm) / worst_t,
        "bearing_stress_MPa": worst_s / (screw.d * t),
        "preload_N": screw.preload(), "torque_Nm": screw.tightening_torque() / 1000,
        "thread_engagement_mm": eng,
    }
    return res, screw, (L, W, t, bolts)


def cad():
    import cadquery as cq
    res, screw, (L, W, t, bolts) = analyse()
    plate = (cq.Workplane("XY").box(L, W, t, centered=(True, True, False)).edges("|Z").fillet(6)
             .faces(">Z").workplane().pushPoints(bolts)
             .cboreHole(screw.clearance, screw.head_dia + 1.0, screw.head_h + 0.5))
    asm = cq.Assembly(name="cockpit_ballast")
    asm.add(plate, name="ballast_block_W-Ni-Fe", color=cq.Color(0.45, 0.45, 0.5))
    seat = t - screw.head_h - 0.5
    for i, (x, y) in enumerate(bolts):
        asm.add(screw.solid(), name=f"{screw.size}x{screw.length:.0f}_ISO4762_{i + 1}",
                loc=cq.Location(cq.Vector(x, y, seat)), color=cq.Color(0.1, 0.1, 0.1))
    return asm


def main():
    res, *_ = analyse()
    for k, v in res.items():
        print(f"{k:<24} {v:.2f}" if isinstance(v, float) else f"{k:<24} {v}")
    ok = min(res["RF_tension"], res["RF_shear"], res["RF_combined"], res["RF_thread_strip"]) >= 1.0
    print("\nC4.3.1 retention with any one fixing removed at 100 g:", "SHOWN" if ok else "NOT SHOWN")
    out = ROOT / "out"; out.mkdir(exist_ok=True)
    cad().export(str(out / "cockpit_ballast.step"))
    print("wrote out/cockpit_ballast.step")


if __name__ == "__main__":
    main()
