"""Front heave bump stop: the part behind chassis.front_heave_stop, sized to the bolt.

A stack of disc springs (DIN 2093 series A, 31.5 x 16.3 x 1.75; 7 sets of 3) on a guide pin inside the front heave element. The
stack is clear of its seat until the front wheels have moved engage_mm; from there it adds its rate.

Checks:
  1. disc spring force from the Almen-Laszlo formula, stack rate against the rate the car file asks for
  2. working load at peak braking from 330 km/h, and a bump case at 3 x that; share of the travel to flat
  3. disc stress at the working load (upper inner edge, the static limit point)
  4. guide pin clearance and buckling of the stack (length / diameter)
  (a shoulder on the pin stops the discs at 85 % of flat)
  5. the cap that the stack pushes on: 4 x M5 class 12.9 into the heave element body, joint separation and thread strip

    python -m f1car.joints.heave_stop
"""
import math
from .. import load_car, load_regs
from ..dynamics import Vehicle, RHO

DE, DI, T, H0 = 31.5, 16.3, 1.75, 0.70                    # disc outer / inner diameter, thickness, free cone height [mm]
E, NU = 206000.0, 0.3                                     # 51CrV4 spring steel
PARALLEL, SERIES = 3, 7                                   # 3 discs nested, 7 such sets alternated (was 2 x 5: with the v69 aero level the 3 x bump load reached the 85 % shoulder)
SOLID_STOP = 0.85                                         # a shoulder on the guide pin stops each disc at 85 % of flat, so the discs never go flat
MOTION_RATIO = 0.6                                        # heave element travel per mm of wheel travel (both wheels together)
BUMP_FACTOR = 3.0                                         # kerb / bump load over the quasi-static braking load
PIN_D = 16.0                                              # guide pin, 0.3 mm diametral clearance in the 16.3 bore
BOLTS, BOLT_D, BOLT_AS, BOLT_RP, PRELOAD_SHARE = 4, 5.0, 14.2, 1100.0, 0.70   # M5 class 12.9, stress area [mm2], proof [MPa]
BODY_SHEAR, ENGAGE_THREAD = 290.0, 10.0                   # 7075-T6 heave element body shear allowable [MPa], 2 d engagement [mm]
SIGMA_STATIC = 2600.0                                     # allowable calculated edge stress for rare static loading [MPa]; catalogue order of magnitude, NOT taken from the standard itself


def disc(s):
    """Force [N] and upper-inner-edge stress [MPa] of one disc at deflection s [mm] (Almen-Laszlo)."""
    d = DE / DI
    k1 = ((d - 1) / d) ** 2 / (math.pi * ((d + 1) / (d - 1) - 2 / math.log(d)))
    k2 = 6 * ((d - 1) / math.log(d) - 1) / (math.pi * math.log(d))
    k3 = 3 * (d - 1) / (math.pi * math.log(d))
    c = 4 * E / (1 - NU ** 2) / (k1 * DE ** 2)
    f = c * T ** 4 * (s / T) * ((H0 / T - s / T) * (H0 / T - s / (2 * T)) + 1)
    sig = -c * T ** 2 * (s / T) * (k2 * (H0 / T - s / (2 * T)) + k3)
    return f, abs(sig)


def analyse(car=None, regs=None):
    car, regs = car or load_car(), regs or load_regs()
    ch, stop = car["chassis"], car["chassis"]["front_heave_stop"]
    veh = Vehicle(car, regs)
    # quasi-static working load: from rigs.braking_dive at 330 km/h (aero 1532 N per wheel, 46 % anti-dive)
    v = 330 / 3.6
    a = veh.ax_brake_max(v) + 0.5 * RHO * veh.aero["corner"]["CdA"] * v * v / veh.m
    from ..suspension import anti_dive_slope
    wf, wr = veh.axle_loads(v, "corner")
    dfz = veh.m * a * veh.h / veh.L
    ad = max(0.0, anti_dive_slope(car) * veh.L / veh.h * (wf + dfz) / (wf + wr))
    aero_wheel = 1532.0                                                   # N, platform rig at 330 km/h (rigs.platform)
    spring_load = aero_wheel + dfz / 2 * (1 - ad)
    engage_load = ch["wheel_rate_front"] * stop["engage_mm"] / 1e3
    past = max(0.0, spring_load - engage_load) / (ch["wheel_rate_front"] + stop["rate"]) * 1e3      # wheel travel past engagement [mm]
    work = 2 * stop["rate"] * past / 1e3 / MOTION_RATIO                   # force in the stack [N]
    need_rate = 2 * stop["rate"] / 1e3 / MOTION_RATIO ** 2                # N/mm at the element
    s_lin = 0.25 * H0
    rate = PARALLEL * disc(s_lin)[0] / s_lin / SERIES
    flat = PARALLEL * disc(H0)[0]
    def defl(force):                                                      # stack deflection for a force, by bisection on one disc
        lo, hi = 0.0, H0
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if PARALLEL * disc(mid)[0] < force else (lo, mid)
        return lo
    s_work, s_bump = defl(work), defl(min(BUMP_FACTOR * work, flat))
    sig_work, sig_flat = disc(s_work)[1], disc(SOLID_STOP * H0)[1]
    stack_len = SERIES * (H0 + T + (PARALLEL - 1) * T)
    bump = BUMP_FACTOR * work
    preload = PRELOAD_SHARE * BOLT_RP * BOLT_AS
    strip = math.pi * BOLT_D * 0.8 * ENGAGE_THREAD * 0.5 * BODY_SHEAR     # internal thread in aluminium, half the flank area effective
    r = dict(anti_dive=ad, working_force_N=work, bump_force_N=bump, rate_needed_N_mm=need_rate, rate_stack_N_mm=rate,
             wheel_rate_added_N_mm=rate * MOTION_RATIO ** 2 / 2, flat_force_N=flat, travel_work_share=s_work / H0,
             travel_bump_share=s_bump / H0, stress_work_MPa=sig_work, stress_at_solid_stop_MPa=sig_flat, stack_length_mm=stack_len,
             slenderness=stack_len / DE, pin_clearance_mm=DI - PIN_D, bolt_preload_N=preload,
             separation_reserve=BOLTS * preload / bump, bolt_reserve=BOLTS * BOLT_RP * BOLT_AS / (BOLTS * preload + 0.2 * bump),
             strip_reserve=strip / (preload + 0.2 * bump / BOLTS))
    r["checks"] = {
        "stack rate within 15 % of the car file": abs(rate / need_rate - 1) < 0.15,
        "working load uses under 75 % of travel": r["travel_work_share"] < 0.75,
        "bump load is carried before the solid stop": r["travel_bump_share"] < SOLID_STOP,
        "disc stress at the solid stop under the static limit": sig_flat < SIGMA_STATIC,
        "stack needs no extra guidance (length / diameter < 3)": r["slenderness"] < 3,
        "cap does not lift at the bump load (reserve >= 1.25)": r["separation_reserve"] >= 1.25,
        "bolt below proof (reserve >= 1.25)": r["bolt_reserve"] >= 1.25,
        "thread does not strip in the body (reserve >= 1.25)": r["strip_reserve"] >= 1.25}
    return r


def main():
    r = analyse()
    print(f"FRONT HEAVE BUMP STOP: {PARALLEL} parallel x {SERIES} series, DIN 2093 A {DE} x {DI} x {T}")
    for k, v in r.items():
        if k != "checks":
            print(f"  {k:28s}{v:10.2f}")
    for k, ok in r["checks"].items():
        print(f"  {'PASS' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
