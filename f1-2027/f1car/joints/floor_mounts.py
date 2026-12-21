"""Floor to survival cell: the third joint taken to fastener level.

The floor carries the car's largest aerodynamic load, and it is front-loaded, so "total load / number of screws" (the
register's first estimate) is not a design.  Here the measured distribution of the floor's load along the car (CFD
strips of the adopted car) is scaled to the design target, and each 200 mm strip of each half of the floor is treated
as a panel on its supports:

  centre row   screws into the chassis underside 100 mm from the centreline, one every 200 mm
  side row     screws along the chassis' lower edge 380 mm out, one every 150 mm
  stays        three tension rods per side (the rules allow three, 5 mm diameter: C3.5.14) from the outer floor,
               650 mm out, up to the chassis

Inboard of the side row the panel spans between the two rows.  Outboard it is a cantilever, unless a stay is within
300 mm, in which case it spans between the side row and the stay.

    python -m f1car.joints.floor_mounts
"""
import json, math
from .. import ROOT, load_car
from ..fasteners import Screw
from .register import detail

RHO = 1.225
TARGET_CLA = 2.5                 # design target for the floor (the present floor makes about 0.96)
Y_C, Y_S, Y_STAY, Y_IN, Y_OUT = 100.0, 380.0, 650.0, 195.0, 580.0     # rows, stay line, centroids of inner and outer panel [mm]
PITCH_C, PITCH_S, STRIP = 200.0, 150.0, 200.0
STAYS_X = (1.4, 1.9, 2.4)        # m
STAY_ANGLE = math.degrees(math.atan2(300.0 - 76.0, Y_STAY - Y_S))     # from the floor up to the chassis side at Z = 300
PAD_T, PAD_SHEAR_MPa, WASHER_OD = 3.0, 50.0, 12.5                    # solid laminate pad at each screw; through-thickness shear allowable
STAY_DIA, STAY_RP = 5.0, 900.0                                        # titanium rod, C3.5.14 a.iii
E_SKIN, T_SKIN, Y_EDGE = 60e3, 10.0, 800.0                            # floor laminate (quasi-isotropic carbon) [MPa, mm]; outer edge
EDGE_LIMIT_MM = 5.0                                                   # our own limit: the edge sets the floor's seal to the road


def strips(anchor=None):
    car = load_car()
    s = json.loads((ROOT / "results" / f"strips_{anchor or car['aero_anchor']}.json").read_text())["floor"]
    n = len(s["under_in"])
    x = [0.6 + 0.2 * i + 0.1 for i in range(n)]
    tot = sum(s["under_in"]) + sum(s["under_out"]) + sum(s["top"])
    k = TARGET_CLA / tot
    inner = [k * (a + 0.5 * t) / 2 for a, t in zip(s["under_in"], s["top"])]      # per half car, ClA
    outer = [k * (a + 0.5 * t) / 2 for a, t in zip(s["under_out"], s["top"])]
    return car, x, inner, outer


def analyse(with_stays=True, screw=None):
    car, x, inner, outer = strips()
    lf = car["structures"]["load_factor"]
    q = 0.5 * RHO * (340 / 3.6) ** 2
    screw = screw or Screw("M5", 16, "Ti-6Al-4V")
    rows, stay_load, edge = [], {sx: 0.0 for sx in STAYS_X}, 0.0
    EI = E_SKIN * STRIP * T_SKIN ** 3 / 12
    for xi, ci, co in zip(x, inner, outer):
        wi, wo = max(ci, 0) * q * lf, max(co, 0) * q * lf                       # downward pull on the panel [N]; lift on a strip is carried by contact
        r_c = wi * (Y_S - Y_IN) / (Y_S - Y_C)
        r_s = wi * (Y_IN - Y_C) / (Y_S - Y_C)
        near = min(STAYS_X, key=lambda sx: abs(sx - xi)) if with_stays else None
        if near is not None and abs(near - xi) <= 0.3:
            rs = wo * (Y_OUT - Y_S) / (Y_STAY - Y_S)
            stay_load[near] += rs
            r_s += wo - rs
            a, L = Y_OUT - Y_S, Y_STAY - Y_S                                       # simply supported span; edge overhang rotates with the end slope
            d = wo * a * (L * L - a * a) / (6 * EI * L) * (Y_EDGE - Y_STAY)
        else:
            a, L = Y_OUT - Y_S, Y_EDGE - Y_S
            d = wo * a * a * (3 * L - a) / (6 * EI)                                                                      # cantilever: couple between the two rows
            r_s += wo * (Y_OUT - Y_C) / (Y_S - Y_C)
            r_c -= wo * (Y_OUT - Y_S) / (Y_S - Y_C)
        edge = max(edge, d)
        rows.append(dict(x=xi, centre_N=max(r_c, 0) / (STRIP / PITCH_C), side_N=max(r_s, 0) / (STRIP / PITCH_S)))
    t_max = max(max(r["centre_N"], r["side_N"]) for r in rows)
    worst = max(rows, key=lambda r: max(r["centre_N"], r["side_N"]))
    dt = detail(screw, t_max, "cfrp_insert")
    pull = math.pi * WASHER_OD * PAD_T * PAD_SHEAR_MPa
    stay_t = {sx: v / math.sin(math.radians(STAY_ANGLE)) for sx, v in stay_load.items()}
    stay_cap = math.pi / 4 * STAY_DIA ** 2 * STAY_RP
    n_side = round((2.9 - 0.9) * 1000 / PITCH_S) + 1
    n_centre = round((2.9 - 0.9) * 1000 / PITCH_C) + 1
    return dict(screw=screw, rows=rows, worst=worst, max_tension_N=t_max, reserve=screw.tensile_capacity() / t_max, separation=screw.preload() / t_max,
                fatigue=dt, pull_through_reserve=pull / t_max, stay_tension_N=stay_t, stay_reserve=(stay_cap / max(stay_t.values())) if with_stays and max(stay_t.values()) > 0 else None,
                fasteners=2 * (n_side + n_centre), edge_deflection_mm=edge, load_factor=lf, total_design_kN=TARGET_CLA * q * lf / 1e3)


def passes(r):
    return r["reserve"] >= 2 and r["separation"] >= 1.25 and r["fatigue"]["fatigue_reserve"] >= 1.5 and r["pull_through_reserve"] >= 2


def select(verbose=True):
    best = None
    for size, length in (("M4", 14), ("M5", 16), ("M6", 16)):        # M4 is shown but not eligible: the floor comes off every session
        for cls in ("Ti-6Al-4V", "12.9"):
            try:
                r = analyse(True, Screw(size, length, cls))
            except Exception as e:                                                 # size not in the fastener table
                if verbose: print(f"  {size} {cls}: not available ({e})")
                continue
            m = r["fasteners"] * r["screw"].mass_g
            if verbose:
                print(f"  {size} x {length} {cls:<10} {m:6.1f} g  reserve {r['reserve']:5.2f}  separation {r['separation']:5.2f}  fatigue {r['fatigue']['fatigue_reserve']:>5}  {'pass' if passes(r) else 'fail'}{' (too small for a fastener undone every session)' if size == 'M4' else ''}")
            if size != "M4" and passes(r) and (best is None or m < best[0]):
                best = (m, r)
    return best[1]


def main():
    for label, ws in (("with three stays per side", True), ("without stays", False)):
        r = analyse(ws)
        print(f"\n{label}: design load {r['total_design_kN']:.1f} kN on the whole floor (target {TARGET_CLA} at 340 km/h x {r['load_factor']}); {r['fasteners']} screws {r['screw'].size} x {r['screw'].length:.0f} {r['screw'].cls}")
        print(f"  most loaded screw: {r['max_tension_N'] / 1e3:.2f} kN at X = {r['worst']['x']:.1f} m ({'side' if r['worst']['side_N'] >= r['worst']['centre_N'] else 'centre'} row); "
              f"average would be {r['total_design_kN'] / r['fasteners']:.2f} kN")
        print(f"  screw reserve {r['reserve']:.2f}, separation {r['separation']:.2f}, thread fatigue {r['fatigue']['fatigue_reserve']}, pull-through of the floor pad {r['pull_through_reserve']:.2f}")
        print(f"  outer edge of the floor moves {r['edge_deflection_mm']:.1f} mm at the design load (our limit {EDGE_LIMIT_MM:.0f} mm; floor skin alone, no ribs)")
        if ws:
            print("  stay tensions: " + ", ".join(f"X {sx:.1f} m: {t / 1e3:.2f} kN" for sx, t in r["stay_tension_N"].items()) + f"; 5 mm titanium rod reserve {r['stay_reserve']:.2f}")
    print("\nlightest screw that passes (reserve 2, separation 1.25, fatigue 1.5, pull-through 2):")
    r = select()
    ok = r["edge_deflection_mm"] <= EDGE_LIMIT_MM and min(r["reserve"], r["separation"], r["pull_through_reserve"], r["stay_reserve"]) >= 1.25 and r["fatigue"]["fatigue_reserve"] >= 1.5
    print("\nfloor mounts (with stays):", "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    main()
