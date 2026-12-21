"""Rear wing pylon foot: the second joint taken all the way to fastener level.

Each of the two pylons ends in a foot plate bolted to the rear impact structure by four screws on a rectangle.  The wing's
downforce presses the foot onto the structure; its drag, acting high above the foot, tries to peel the front pair of
screws out.  Checked here:

  1. design load: the wing at its clean-air capability (the most it can make: CFD w1, 0.81 downforce area, 0.15 drag
     area) at 340 km/h, times the structural load factor, shared by two pylons, plus a side load of 10 % of downforce;
  2. the same with any one screw missing (as the rules ask of cockpit ballast; applied here as good practice);
  3. screw tension, shear, combined reserve; joint separation at preload; thread fatigue as the flap opens and closes;
  4. pull-out of the bonded insert from the laminate; bearing of the screw on the foot; crushing under the washer.

    python -m f1car.joints.rear_wing_mount      -> table, out/rear_wing_mount.step
"""
import math
from itertools import product
from .. import load_car, ROOT
from ..fasteners import Screw
from .register import detail

RHO = 1.225
CLA, CDA = 0.81, 0.15            # clean-air rear wing, standard mesh (results/cfd_w1_rearwing_alone.json)
ARM = 450.0                      # mm, height of the wing's drag above the foot
FOOT = (110.0, 60.0, 6.0)        # foot plate length (along the car), width, thickness [mm], titanium
PATTERN = (80.0, 36.0)           # screw spacing along the car and across [mm]
INSERT = dict(dia=14.0, depth=12.0, bond_shear_MPa=20.0)     # bonded titanium insert; film adhesive design shear strength
LAMINATE_CRUSH_MPa = 250.0       # through-thickness compression allowed under a washer, quasi-isotropic carbon/epoxy
FOOT_BEARING_MPa = 1400.0        # Ti-6Al-4V bearing ultimate (e/D = 2)


def loads(car):
    lf = car["structures"]["load_factor"]
    q = 0.5 * RHO * (340 / 3.6) ** 2
    down, drag = CLA * q * lf / 2, CDA * q * lf / 2          # per pylon [N]
    return dict(down_N=down, drag_N=drag, side_N=0.1 * down, moment_Nmm=drag * ARM, load_factor=lf)


def bolt_loads(pts, L):
    """Tension and shear in each screw of the group `pts` [(x, y)] for the pylon loads L.  Rigid foot: the drag moment about
    the group's lateral axis puts the front screws in tension; downforce is carried by contact, not by the screws."""
    n = len(pts)
    cx, cy = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    ixx = sum((p[0] - cx) ** 2 for p in pts) or 1e-9
    j = sum((p[0] - cx) ** 2 + (p[1] - cy) ** 2 for p in pts)
    out = []
    for x, y in pts:
        t = max(L["moment_Nmm"] * (cx - x) / ixx, 0.0)        # front screws (smaller x) pulled
        sx = L["drag_N"] / n
        sy = L["side_N"] / n
        mz = L["side_N"] * (0 - cx)                           # side load applied at the plate centre: torsion if a screw is missing
        sx += -mz * (y - cy) / j
        sy += mz * (x - cx) / j
        out.append((t, math.hypot(sx, sy)))
    return out


def analyse(size="M6", length=22, cls="Ti-6Al-4V"):
    car = load_car()
    L = loads(car)
    screw = Screw(size, length, cls)
    a, b = PATTERN
    pts = [(sx * a / 2, sy * b / 2) for sx, sy in product((-1, 1), repeat=2)]
    cases = {"all four": pts}
    for i in range(4):
        cases[f"screw {i + 1} missing"] = [p for k, p in enumerate(pts) if k != i]
    rows, worst = [], dict(t=0.0, s=0.0)
    for name, grp in cases.items():
        bl = bolt_loads(grp, L)
        t, s = max(x[0] for x in bl), max(x[1] for x in bl)
        rf = 1 / math.sqrt((t / screw.tensile_capacity()) ** 2 + (s / screw.shear_capacity()) ** 2)
        rows.append((name, t, s, rf, screw.preload() / t if t > 1 else 99.0))
        if name != "all four":
            worst = dict(t=max(worst["t"], t), s=max(worst["s"], s))
    t0, s0 = rows[0][1], rows[0][2]
    dt = detail(screw, t0, "cfrp_insert")
    insert_cap = math.pi * INSERT["dia"] * INSERT["depth"] * INSERT["bond_shear_MPa"]
    washer_area = math.pi / 4 * ((2.0 * screw.d) ** 2 - screw.clearance ** 2)             # washer OD = 2 d
    res = dict(per_pylon=L, screw=f"4x {screw.size} x {screw.length:.0f} ISO 4762 class {screw.cls} per pylon", cases=rows,
               fatigue=dt, torque_Nm=screw.tightening_torque() / 1e3, preload_kN=screw.preload() / 1e3,
               insert_pullout_reserve=insert_cap / max(worst["t"], 1.0), insert_capacity_kN=insert_cap / 1e3,
               bearing_reserve=FOOT_BEARING_MPa * screw.d * FOOT[2] / max(worst["s"], 1.0),
               washer_crush_MPa=screw.preload() / washer_area, washer_crush_reserve=LAMINATE_CRUSH_MPa / (screw.preload() / washer_area),
               foot_contact_MPa=L["down_N"] / (FOOT[0] * FOOT[1]))
    return res, screw, pts


def passes(res):
    f = res["fatigue"]
    return min(min(r[3] for r in res["cases"]), min(r[4] for r in res["cases"]), res["insert_pullout_reserve"], res["washer_crush_reserve"]) >= 1.25 \
        and f["fatigue_reserve"] >= 1.5


def select():
    """Lightest screw that passes every check: sizes M5 to M8, titanium before steel."""
    best = None
    for size, length in (("M5", 20), ("M6", 22), ("M8", 25)):
        for cls in ("Ti-6Al-4V", "12.9"):
            res, screw, _ = analyse(size, length, cls)
            ok = passes(res)
            print(f"  {size} x {length} {cls:<10} mass {4 * screw.mass_g:5.1f} g  fatigue {res['fatigue']['fatigue_reserve']:>5}  separation {min(r[4] for r in res['cases']):5.2f}  "
                  f"washer crush {res['washer_crush_reserve']:4.2f}  insert {res['insert_pullout_reserve']:4.2f}  {'pass' if ok else 'fail'}")
            if ok and (best is None or screw.mass_g < best[1].mass_g):
                best = (res, screw)
    return best


def cad():
    import cadquery as cq
    res, screw, pts = analyse()
    L_, W_, t = FOOT
    foot = (cq.Workplane("XY").box(L_, W_, t, centered=(True, True, False)).edges("|Z").fillet(8)
            .faces(">Z").workplane().pushPoints(pts).hole(screw.clearance))
    web = cq.Workplane("XY").workplane(offset=t).rect(90, 12).extrude(60)                  # root of the pylon blade
    asm = cq.Assembly(name="rear_wing_mount")
    asm.add(foot.union(web), name="pylon_foot_Ti-6Al-4V", color=cq.Color(0.55, 0.5, 0.45))
    for i, (x, y) in enumerate(pts):
        asm.add(cq.Workplane("XY").circle(screw.d).circle(screw.clearance / 2).extrude(1.6), name=f"washer_{i + 1}",
                loc=cq.Location(cq.Vector(x, y, t)), color=cq.Color(0.7, 0.7, 0.72))
        asm.add(screw.solid(), name=f"{screw.size}x{screw.length:.0f}_ISO4762_{i + 1}", loc=cq.Location(cq.Vector(x, y, t + 1.6)), color=cq.Color(0.1, 0.1, 0.1))
        asm.add(cq.Workplane("XY").circle(INSERT["dia"] / 2).circle(screw.d / 2).extrude(-INSERT["depth"]), name=f"bonded_insert_{i + 1}",
                loc=cq.Location(cq.Vector(x, y, 0)), color=cq.Color(0.6, 0.55, 0.3))
    return asm


def main():
    print("candidates (four screws per pylon):")
    best = select()
    print("lightest passing:", best[1].size, best[1].cls if best else None, "\n")
    res, screw, _ = analyse()
    L = res["per_pylon"]
    print(f"per pylon at 340 km/h x {L['load_factor']}: downforce {L['down_N'] / 1e3:.2f} kN, drag {L['drag_N'] / 1e3:.2f} kN, side {L['side_N'] / 1e3:.2f} kN, "
          f"peeling moment {L['moment_Nmm'] / 1e3:.0f} N m")
    print(res["screw"], f"- preload {res['preload_kN']:.1f} kN, torque {res['torque_Nm']:.1f} N m")
    print(f"{'case':<18}{'tension kN':>11}{'shear kN':>10}{'reserve':>9}{'separation':>12}")
    for name, t, s, rf, sep in res["cases"]:
        print(f"{name:<18}{t / 1e3:>11.2f}{s / 1e3:>10.2f}{rf:>9.2f}{sep:>12.2f}")
    f = res["fatigue"]
    print(f"thread fatigue (flap cycle, all four): amplitude {f['stress_amplitude_MPa']} MPa, reserve {f['fatigue_reserve']}")
    print(f"bonded insert pull-out: capacity {res['insert_capacity_kN']:.1f} kN, reserve {res['insert_pullout_reserve']:.2f} (worst one-missing case)")
    print(f"screw bearing on the foot: reserve {res['bearing_reserve']:.1f}")
    print(f"laminate under the washer at preload: {res['washer_crush_MPa']:.0f} MPa, reserve {res['washer_crush_reserve']:.2f}")
    print(f"foot contact pressure from downforce: {res['foot_contact_MPa']:.2f} MPa")
    ok = passes(res)
    print("\nrear wing mount:", "PASS" if ok else "FAIL")
    out = ROOT / "out"; out.mkdir(exist_ok=True)
    cad().export(str(out / "rear_wing_mount.step"))
    print("wrote out/rear_wing_mount.step")
    return ok


if __name__ == "__main__":
    main()
