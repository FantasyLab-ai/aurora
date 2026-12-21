"""Wheel to axle: the single centre-lock fastener (C10.9), taken to the same level as the other detailed joints.

Checks, front and rear, at the limit wheel loads x the structural load factor:
  1. clamp load: the wheel must not rock off its seat under the cornering moment (annular seat, gapping starts at the
     edge when M = F (ro^2 + ri^2) / (4 ro))
  2. tightening torque for that clamp load, and whether a wheel gun can deliver it
  3. the M60 x 2 thread: tension in the hollow titanium axle, thread stripping in the aluminium nut
  4. drive pegs: braking / traction torque carried by the pegs alone (seat friction ignored), peg shear and bearing on
     the magnesium wheel
  5. C10.9.4: the dual-stage retention must hold 20 kN axially with the nut off the thread and 300 N m unwinding

    python -m f1car.joints.wheel_joint
"""
import math
from .. import load_car, load_regs
from ..loads import load_cases
from ..dynamics import design_vehicle

SEAT_RO, SEAT_RI, SEAT_OFFSET = 85.0, 48.0, 30.0          # wheel seat annulus [mm]; tyre centre plane outboard of the seat
D, PITCH, BORE, ENGAGE = 60.0, 2.0, 46.0, 28.0            # M60 x 2 on a hollow axle; thread engagement [mm]
MU = 0.08                                                 # dry-film lubricated threads and nut face
NUT_FACE_R = 40.0
AXLE_RP, NUT_RP, SEAT_BEARING = 900.0, 480.0, 200.0       # Ti-6Al-4V axle, 7075-T6 nut, forged magnesium wheel bearing allowable [MPa]
PEGS, PEG_R, PEG_D, PEG_L, PEG_SHEAR = 12, 68.0, 10.0, 9.0, 520.0   # titanium pegs on the hub face
GUN_NM = 4000.0                                           # what a pit-stop wheel gun delivers (order of magnitude, public figures 3000-4000+)
PAWLS, PAWL_W, PAWL_T, PAWL_SHEAR, PAWL_R = 3, 12.0, 6.0, 580.0, 24.0   # 17-4PH retention pawls in the axle nose
RET_AXIAL_N, RET_TORQUE_NM = 20e3, 300.0                  # C10.9.4 a, b
CLAMP_MARGIN = 1.2


def analyse(axle, car=None, regs=None):
    car, regs = car or load_car(), regs or load_regs()
    veh, lf = design_vehicle(car, regs), car["structures"]["load_factor"]
    r_tyre = regs["assumptions"][f"tyre_od_{axle}"]["value"] / 2
    cases = load_cases(veh, axle)
    m_rock = max(abs(c[1]) * r_tyre + c[2] * SEAT_OFFSET for c in cases.values()) * lf            # N mm
    torque = max(abs(c[0]) * r_tyre for c in cases.values()) * lf
    f_sep = 4 * m_rock * SEAT_RO / (SEAT_RO ** 2 + SEAT_RI ** 2)
    clamp = CLAMP_MARGIN * f_sep
    d2, d3 = D - 0.6495 * PITCH, D - 1.2269 * PITCH
    t_nm = clamp * (PITCH / (2 * math.pi) + MU * d2 / (2 * math.cos(math.radians(30))) + MU * NUT_FACE_R) / 1e3
    axle_area = math.pi / 4 * (d3 ** 2 - BORE ** 2)
    strip_area = math.pi * D * ENGAGE * 0.6                                                       # nut thread shear area, 60 % effective
    seat_area = math.pi * (SEAT_RO ** 2 - SEAT_RI ** 2) - PEGS * math.pi / 4 * (PEG_D + 1) ** 2
    f_peg = torque / PEG_R / (PEGS / 2)                                                           # half the pegs share the load (tolerances)
    return dict(axle=axle, rocking_moment_Nm=m_rock / 1e3, torque_Nm=torque / 1e3, clamp_kN=clamp / 1e3, tightening_Nm=t_nm,
                gun_reserve=GUN_NM / t_nm,
                axle_reserve=AXLE_RP * axle_area / clamp, strip_reserve=0.577 * NUT_RP * strip_area / clamp,
                seat_reserve=SEAT_BEARING * seat_area / (2 * clamp),                              # edge pressure about twice the mean at the design moment
                friction_torque_share=MU * clamp * (SEAT_RO + SEAT_RI) / 2 / torque,
                peg_shear_reserve=PEG_SHEAR * math.pi / 4 * PEG_D ** 2 / f_peg, peg_bearing_reserve=SEAT_BEARING * 1.5 * PEG_D * PEG_L / f_peg)


def retention():
    shear = PAWLS * PAWL_W * PAWL_T * PAWL_SHEAR
    bearing = PAWLS * PAWL_W * 4.0 * 0.9 * NUT_RP                       # 4 mm radial overlap on the aluminium nut
    f_t = RET_TORQUE_NM * 1e3 / PAWL_R
    return dict(axial_reserve=min(shear, bearing) / RET_AXIAL_N, governs="pawl shear" if shear < bearing else "bearing on the nut",
                torque_reserve=(PAWLS - 1) * PAWL_T * 5.0 * PAWL_SHEAR / f_t)   # ratchet teeth 5 mm long, one pawl assumed between teeth


def passes(r):
    return all(r[k] >= 1.25 for k in ("gun_reserve", "axle_reserve", "strip_reserve", "seat_reserve", "peg_shear_reserve", "peg_bearing_reserve"))


def main():
    ok = True
    for axle in ("front", "rear"):
        r = analyse(axle)
        ok &= passes(r)
        print(f"{axle} wheel: rocking moment {r['rocking_moment_Nm']:.0f} N m, brake/drive torque {r['torque_Nm']:.0f} N m (both x load factor)")
        print(f"  clamp load {r['clamp_kN']:.0f} kN ({CLAMP_MARGIN} x the load at which the seat edge would open) -> tighten to {r['tightening_Nm']:.0f} N m; wheel gun reserve {r['gun_reserve']:.2f}")
        print(f"  axle thread section {r['axle_reserve']:.2f}, nut thread stripping {r['strip_reserve']:.2f}, seat pressure on the magnesium {r['seat_reserve']:.2f}")
        print(f"  {PEGS} pegs: shear {r['peg_shear_reserve']:.2f}, bearing on the wheel {r['peg_bearing_reserve']:.2f}; seat friction alone would carry {100 * r['friction_torque_share']:.0f} % of the torque")
    t = retention()
    ok &= t["axial_reserve"] >= 1.25 and t["torque_reserve"] >= 1.25
    print(f"dual-stage retention (C10.9.4): 20 kN axial reserve {t['axial_reserve']:.2f} ({t['governs']}), 300 N m unwinding reserve {t['torque_reserve']:.2f}")
    print("wheel joint:", "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    main()
