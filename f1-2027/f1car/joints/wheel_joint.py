"""Wheel to axle: the single centre-lock fastener (C10.9), taken to the same level as the other detailed joints.

Checks, front and rear, at the limit wheel loads x the structural load factor:
  1. clamp load: the wheel must not rock off its seat under the cornering moment (annular seat, gapping starts at the
     edge when M = F (ro^2 + ri^2) / (4 ro))
  2. tightening torque for that clamp load, and whether a wheel gun can deliver it
  3. the M60 x 2 thread: tension in the hollow titanium axle, thread stripping in the aluminium nut
  4. drive pegs: braking / traction torque carried by the pegs alone (seat friction ignored), peg shear and bearing on
     the magnesium wheel
  5. C10.9.4: the dual-stage retention must hold 20 kN axially with the nut off the thread and 300 N m unwinding
  6. axle bending at the outer bearing seat: static with the clamp load, and rotating-bending fatigue (the axle turns
     under a moment fixed in space, so every revolution is a full stress reversal)
  7. brake heat: the magnesium wheel centre expands more than the titanium axle, so the clamp load rises as the hub
     heats and falls if a hot wheel cools; aluminium and magnesium allowables are knocked down at temperature
  8. thread hand, pit-stop turns, C10.9.1 envelope, C10.9.5 visual indicator

    python -m f1car.joints.wheel_joint
"""
import math
from .. import load_car, load_regs
from ..loads import load_cases
from ..dynamics import design_vehicle

SEAT_RO, SEAT_RI, SEAT_OFFSET = 85.0, 48.0, 30.0          # wheel seat annulus [mm]; tyre centre plane outboard of the seat
D, PITCH, BORE, ENGAGE = 60.0, 5.0, 44.0, 22.5            # M60 x 5 coarse thread on a hollow axle: 4.5 turns to seat (a 2 mm pitch needed 14); engagement [mm]
MU = 0.08                                                 # dry-film lubricated threads and nut face
NUT_FACE_R = 40.0
AXLE_RP, NUT_RP, SEAT_BEARING = 900.0, 480.0, 200.0       # Ti-6Al-4V axle, 7075-T6 nut, forged magnesium wheel bearing allowable [MPa]
PEGS, PEG_R, PEG_D, PEG_L, PEG_SHEAR = 12, 68.0, 10.0, 9.0, 520.0   # titanium pegs on the hub face
GUN_NM = 4000.0                                           # what a pit-stop wheel gun delivers (order of magnitude, public figures 3000-4000+)
PAWLS, PAWL_W, PAWL_T, PAWL_SHEAR, PAWL_R = 3, 12.0, 6.0, 580.0, 24.0   # 17-4PH retention pawls in the axle nose
RET_AXIAL_N, RET_TORQUE_NM = 20e3, 300.0                  # C10.9.4 a, b
CLAMP_MARGIN = 1.2
NUT_OD, NUT_LEN = 96.0, 62.0                              # C10.9.1: outer diameter <= 105, axial length <= 75
BRG_OD, BRG_ARM, KT = 72.0, 55.0, 1.6                     # axle at the outer bearing seat [mm]; seat to wheel-seat distance; fillet stress concentration
TI_FATIGUE = 480.0                                        # Ti-6Al-4V fully reversed endurance, machined and shot-peened [MPa]
E_TI, E_MG, A_TI, A_MG, GRIP = 114e3, 45e3, 8.6e-6, 26e-6, 48.0   # moduli [MPa], expansion [1/K], clamped length of wheel centre [mm]
HUB_DT, HOT_AL, HOT_MG = 110.0, 0.80, 0.85                # hub rise above fitting temperature [K]; 7075 and magnesium strength kept at ~150 C
FLANGE_C = 1.4e-6                                         # dished nut flange compliance [mm/N] (0.5 mm at full clamp): without it the heat mismatch added 147 kN and a cooling wheel lost its clamp
NUT_J, PREVAIL_NM = 9e-4, 15.0                            # nut polar inertia [kg m2]; prevailing torque of the retention ratchet


def axle_bending(axle, car=None, regs=None):
    car, regs = car or load_car(), regs or load_regs()
    veh, lf = design_vehicle(car, regs), car["structures"]["load_factor"]
    r_tyre = regs["assumptions"][f"tyre_od_{axle}"]["value"] / 2
    cases = load_cases(veh, axle)
    def moment(c):                                     # at the outer bearing seat: lateral force at the contact patch, vertical and longitudinal at an arm
        return math.hypot(abs(c[1]) * r_tyre + c[2] * (SEAT_OFFSET + BRG_ARM), abs(c[0]) * (SEAT_OFFSET + BRG_ARM))
    m_lim = max(moment(c) for c in cases.values())
    z = math.pi / 32 * (BRG_OD ** 4 - BORE ** 4) / BRG_OD
    area = math.pi / 4 * (BRG_OD ** 2 - BORE ** 2)
    r = analyse(axle, car, regs)
    static = AXLE_RP / (m_lim * lf / z + r["clamp_kN"] * 1e3 / area)
    m_cyc = 0.6 * m_lim                                # a hard corner on a typical lap is ~60 % of the limit case; treated as endless life
    return dict(moment_Nm=m_lim / 1e3, bending_MPa=m_lim * lf / z, static_reserve=static, fatigue_amp_MPa=KT * m_cyc / z,
                fatigue_reserve=TI_FATIGUE / (KT * m_cyc / z))


def thermal(axle, car=None, regs=None):
    r = analyse(axle, car, regs)
    d3 = D - 1.2269 * PITCH
    a_axle = math.pi / 4 * (d3 ** 2 - BORE ** 2)
    a_seat = math.pi * (SEAT_RO ** 2 - SEAT_RI ** 2)
    k = 1 / (GRIP / (E_TI * a_axle) + GRIP / (E_MG * a_seat) + FLANGE_C)                    # axle in tension in series with the wheel centre in compression
    d_f = (A_MG - A_TI) * HUB_DT * GRIP * k                                      # clamp gained when the wheel centre heats with the hub
    hot = r["clamp_kN"] * 1e3 + d_f
    strip_area = math.pi * D * ENGAGE * 0.6
    return dict(clamp_gain_kN=d_f / 1e3, hot_clamp_kN=hot / 1e3, axle_reserve_hot=AXLE_RP * a_axle / hot,
                strip_reserve_hot=0.577 * NUT_RP * HOT_AL * strip_area / hot,
                seat_reserve_hot=SEAT_BEARING * HOT_MG * (a_seat - PEGS * math.pi / 4 * (PEG_D + 1) ** 2) / (2 * hot),
                cold_clamp_share=(r["clamp_kN"] * 1e3 - d_f) / (r["clamp_kN"] * 1e3 / CLAMP_MARGIN))   # hot wheel fitted, then cooled by HUB_DT: clamp left / clamp at which the seat opens


IND_STEP, IND_TOL, BAND_W = 0.30, 0.10, 4.0             # axial clearance between the home nut face and the pawls' inboard edge; its tolerance; width of the painted band on the axle nose [mm]


def indicator(axle, car=None, regs=None):
    """C10.9.5. A nut short of its seat stands further outboard, so it holds the pawls down and covers the band on the axle nose.
    What the fitter can see is geometry (mm of travel); what holds the wheel is clamp, which builds over the last fraction of a millimetre."""
    r = analyse(axle, car, regs)
    d3 = D - 1.2269 * PITCH
    a_axle, a_seat = math.pi / 4 * (d3 ** 2 - BORE ** 2), math.pi * (SEAT_RO ** 2 - SEAT_RI ** 2)
    c = GRIP / (E_TI * a_axle) + GRIP / (E_MG * a_seat) + FLANGE_C               # joint compliance [mm/N]
    wind = r["clamp_kN"] * 1e3 * c                                               # nut travel from first contact to full clamp [mm]
    worst = IND_STEP + IND_TOL                                                   # largest shortfall at which the pawls can still spring out
    return dict(windup_mm=wind, windup_deg=360 * wind / PITCH, detect_mm=worst, detect_deg=360 * worst / PITCH,
                clamp_share_undetected=max(0.0, 1 - worst / wind),               # clamp, as a share of design, of the loosest nut that still shows "home"
                seat_open_share=1 / CLAMP_MARGIN, band_hidden_turns=(BAND_W + IND_STEP) / PITCH)


def fitting(car=None, regs=None):
    car, regs = car or load_car(), regs or load_regs()
    veh = design_vehicle(car, regs)
    r_tyre = regs["assumptions"]["tyre_od_front"]["value"] / 2e3
    alpha = veh.ax_brake_max(300 / 3.6) / r_tyre                                 # hub angular deceleration [rad/s2]
    return dict(turns=ENGAGE / PITCH, od_ok=NUT_OD <= 105, len_ok=NUT_LEN <= 75,
                inertial_Nm=NUT_J * alpha, prevail_reserve=PREVAIL_NM / (NUT_J * alpha))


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
    for axle in ("front", "rear"):
        b, h = axle_bending(axle), thermal(axle)
        ok &= b["static_reserve"] >= 1.25 and b["fatigue_reserve"] >= 1.5 and min(h["axle_reserve_hot"], h["strip_reserve_hot"], h["seat_reserve_hot"]) >= 1.25 and h["cold_clamp_share"] >= 1.0
        print(f"{axle} axle at the bearing seat: limit moment {b['moment_Nm']:.0f} N m, static reserve with clamp {b['static_reserve']:.2f}; rotating-bending amplitude {b['fatigue_amp_MPa']:.0f} MPa, fatigue reserve {b['fatigue_reserve']:.2f}")
        print(f"  hub {HUB_DT:.0f} K hotter than at fitting: clamp +{h['clamp_gain_kN']:.0f} kN -> {h['hot_clamp_kN']:.0f} kN; axle {h['axle_reserve_hot']:.2f}, nut thread {h['strip_reserve_hot']:.2f}, seat {h['seat_reserve_hot']:.2f}; hot wheel cooling by the same amount keeps {h['cold_clamp_share']:.2f} x the seat-opening clamp")
    f = fitting()
    ok &= f["od_ok"] and f["len_ok"] and f["prevail_reserve"] >= 1.25
    print(f"fitting: {f['turns']:.1f} turns to seat; nut {NUT_OD:.0f} mm diameter x {NUT_LEN:.0f} mm long (C10.9.1 limits 105 x 75): {'OK' if f['od_ok'] and f['len_ok'] else 'FAIL'}")
    print(f"  thread hand: right-hand on the left of the car, left-hand on the right (paddock convention); nut inertia under peak braking gives {f['inertial_Nm']:.2f} N m against {PREVAIL_NM:.0f} N m ratchet prevailing torque (reserve {f['prevail_reserve']:.1f}), so hand is not what holds the nut")
    for axle in ("front", "rear"):
        i = indicator(axle)
        ok &= i["detect_mm"] < i["windup_mm"]                                     # a nut that has not reached the seat can never show "home"
        print(f"  C10.9.5 indicator, {axle}: nut travels {i['windup_mm']:.2f} mm ({i['windup_deg']:.0f} deg) from first contact to full clamp; pawls spring out and the green band clears the nut only within {i['detect_mm']:.2f} mm ({i['detect_deg']:.0f} deg) of home; "
              f"the loosest nut that still shows home holds {100 * i['clamp_share_undetected']:.0f} % of design clamp (seat opens below {100 * i['seat_open_share']:.0f} %); band fully hidden when {i['band_hidden_turns']:.1f} turns short")
    print("    so the indicator proves seating and engaged retention, not clamp: between those two figures only the gun's torque-and-angle record shows a shortfall, and the retention stage (C10.9.4) keeps the nut on. A step tight enough to prove clamp (0.12 mm) is smaller than the nut's own heat growth (0.16 mm)")
    print("wheel joint:", "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    main()
