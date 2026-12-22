"""Front wing to nose: two pylons, each with a foot plate held up into the nose by four screws.

Unlike the rear wing, whose downforce presses its feet onto the structure, the front wing hangs below the nose, so its
downforce is carried by the screws in tension, every lap.  Checked here:

  1. design load: the wing at its capability at the steepest legal flaps (1.45 downforce area alone, standard mesh; drag
     area taken as 0.14, an estimate) at 340 km/h, times the load factor, shared by two pylons;
  2. an uneven case: 60 % of the load on one half of the wing (yaw, a car ahead), which loads one pylon more;
  3. any one screw missing; screw tension and shear, separation, thread fatigue;
  4. insert pull-out from the nose laminate and crushing under the washer.

    python -m f1car.joints.front_wing_mount
"""
import math
from itertools import product
from .. import load_car
from ..fasteners import Screw
from .register import detail

RHO = 1.225
CLA, CDA = 1.45, 0.14
PYLON_Y = 95.0                   # mm, each pylon from the centreline
HALF_SPAN_ARM = 330.0            # mm, centroid of one half wing's load from the centreline
DRAG_ARM = 110.0                 # mm, wing drag below the foot
PATTERN = (70.0, 30.0)
INSERT = dict(dia=14.0, depth=12.0, bond_shear_MPa=20.0)
LAMINATE_CRUSH_MPa = 250.0


def loads(car, uneven=0.6):
    lf = car["structures"]["load_factor"]
    q = 0.5 * RHO * (340 / 3.6) ** 2
    down, drag = CLA * q * lf, CDA * q * lf
    roll = (2 * uneven - 1) * down * HALF_SPAN_ARM                       # N mm, from the uneven split
    return dict(even_N=down / 2, uneven_N=down / 2 + roll / (2 * PYLON_Y), drag_N=drag / 2, load_factor=lf, total_kN=down / 1e3)


def analyse(size="M6", length=22, cls="Ti-6Al-4V"):
    car, screw = load_car(), Screw(size, length, cls)
    L = loads(car)
    a, b = PATTERN
    pts = [(sx * a / 2, sy * b / 2) for sx, sy in product((-1, 1), repeat=2)]
    rows = []
    for case, down in (("even", L["even_N"]), ("60 / 40 across the car", L["uneven_N"])):
        for miss in (None, 0):
            grp = [p for k, p in enumerate(pts) if k != miss]
            n = len(grp)
            cx = sum(p[0] for p in grp) / n
            ixx = sum((p[0] - cx) ** 2 for p in grp)
            m = L["drag_N"] * DRAG_ARM + down * (0 - cx)                # drag couple plus the offset of the load from the remaining group
            t = max(down / n + abs(m) * abs(p[0] - cx) / ixx for p in grp)
            s = L["drag_N"] / n
            rf = 1 / math.sqrt((t / screw.tensile_capacity()) ** 2 + (s / screw.shear_capacity()) ** 2)
            rows.append((f"{case}{', one screw missing' if miss is not None else ''}", t, s, rf, screw.preload() / t))
    dt = detail(screw, rows[0][1], "cfrp_insert")                        # every-lap load: the even case, all screws
    worst_t = max(r[1] for r in rows)
    cap = math.pi * INSERT["dia"] * INSERT["depth"] * INSERT["bond_shear_MPa"]
    washer = math.pi / 4 * ((2.0 * screw.d) ** 2 - screw.clearance ** 2)
    return dict(loads=L, cases=rows, fatigue=dt, torque_Nm=screw.tightening_torque() / 1e3, insert_pullout_reserve=cap / worst_t,
                washer_crush_reserve=LAMINATE_CRUSH_MPa / (screw.preload() / washer)), screw


def passes(r):
    return min(min(c[3] for c in r["cases"]), min(c[4] for c in r["cases"]), r["insert_pullout_reserve"], r["washer_crush_reserve"]) >= 1.25 and r["fatigue"]["fatigue_reserve"] >= 1.5


def select(verbose=True):
    best = None
    for size, length in (("M5", 20), ("M6", 22), ("M8", 25)):
        for cls in ("Ti-6Al-4V", "12.9"):
            r, sc = analyse(size, length, cls)
            ok = passes(r)
            if verbose:
                print(f"  {size} x {length} {cls:<10} {8 * sc.mass_g:5.1f} g  static {min(c[3] for c in r['cases']):5.2f}  separation {min(c[4] for c in r['cases']):5.2f}  "
                      f"fatigue {r['fatigue']['fatigue_reserve']:>5}  insert {r['insert_pullout_reserve']:4.2f}  washer {r['washer_crush_reserve']:4.2f}  {'pass' if ok else 'fail'}")
            if ok and (best is None or sc.mass_g < best[1].mass_g):
                best = (r, sc)
    return best


def main():
    L = loads(load_car())
    print(f"front wing design load {L['total_kN']:.1f} kN (1.45 at 340 km/h x {L['load_factor']}); per pylon {L['even_N'] / 1e3:.1f} kN even, {L['uneven_N'] / 1e3:.1f} kN with a 60 / 40 split")
    best = select()
    if not best:
        print("front wing mount: FAIL - no screw passes"); return False
    r, sc = best
    print(f"chosen: 4 x {sc.size} x {sc.length:.0f} {sc.cls} per pylon, torque {r['torque_Nm']:.1f} N m")
    for c in r["cases"]:
        print(f"  {c[0]:38s} tension {c[1] / 1e3:5.2f} kN  shear {c[2] / 1e3:4.2f} kN  static {c[3]:5.2f}  separation {c[4]:5.2f}")
    print("front wing mount: PASS")
    return True


if __name__ == "__main__":
    main()
