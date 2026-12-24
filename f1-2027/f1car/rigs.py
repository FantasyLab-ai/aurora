"""Virtual test rigs: the checks a team runs on rigs before the car turns a wheel.

  platform()   aero platform: ride heights the car actually runs at speed (springs and
               tyres compress under downforce, which changes the downforce) and plank clearance
  seven_post() ride model: heave/pitch natural frequencies, damping, and how much the
               contact-patch load and ride height move over a rough road
  brake_stop() brake dyno: energy split and disc temperature rise for the biggest stop
  straight()   straight-line: top speed, 0-100-200-300 km/h, and where power runs out

    python -m f1car.rigs
"""
import math
import numpy as np
from . import load_car, load_regs
from .massbudget import rollup
from .aero import car_aero, cfd_anchored
from .dynamics import Vehicle, RHO, G
from .suspension import anti_dive_slope


def front_travel(force, ch):
    """Front wheel travel [m] from the static position under an added per-wheel load [N]. Linear at the wheel rate
    until the heave bump stop engages (chassis.front_heave_stop: engage_mm of travel, then rate added), if fitted."""
    k1, stop = ch["wheel_rate_front"], ch.get("front_heave_stop")
    if not stop or force <= k1 * stop["engage_mm"] / 1e3:
        return force / k1
    return stop["engage_mm"] / 1e3 + (force - k1 * stop["engage_mm"] / 1e3) / (k1 + stop["rate"])


def platform(car=None, speeds=(100, 150, 200, 250, 300, 330), mode="corner"):
    car = car or load_car()
    mb, ch, ty, w = rollup(car), car["chassis"], car["tyres"], car["wheels"]
    _, anchor = cfd_anchored(car)                                        # CFD level, low-order ride-height trend
    kf, kr = (anchor["front_scale"], anchor["rear_scale"]) if anchor else (1.0, 1.0)
    rows = []
    for kph in speeds:
        q = 0.5 * RHO * (kph / 3.6) ** 2
        rf, rr = w["front_ride_height"], w["rear_ride_height"]
        for _ in range(40):                                              # fixed point: ride height <-> downforce
            a = car_aero(car, mode, rf, rr)
            af, ar = a["ClA"] * a["balance_front"] * kf, a["ClA"] * (1 - a["balance_front"]) * kr
            a = dict(ClA=af + ar, balance_front=af / (af + ar) if abs(af + ar) > 1e-6 else 0.0)
            down = q * a["ClA"]
            ff, fr = q * af / 2, q * ar / 2                                      # per wheel
            nf = w["front_ride_height"] - 1e3 * (front_travel(ff, ch) + ff / ty["vertical_stiffness_front"])
            nr = w["rear_ride_height"] - 1e3 * fr * (1 / ch["wheel_rate_rear"] + 1 / ty["vertical_stiffness_rear"])
            if abs(nf - rf) + abs(nr - rr) < 0.02:
                break
            rf, rr = 0.5 * (rf + nf), 0.5 * (rr + nr)
        rows.append(dict(kph=kph, front_aero_per_wheel_N=ff, rh_front=rf, rh_rear=rr, ClA=a["ClA"], balance=a["balance_front"], downforce_N=down,
                         plank_clearance=rf + (rr - rf) * 730.0 / car["datums"]["XR"] - 10.0))   # plank underside is 10 mm below Z = 0 (C3.6.1); its lowest point is its front end, 730 mm behind the front axle
    return rows


def seven_post(car=None):
    """Pitch-plane ride model: sprung heave + pitch, front and rear unsprung masses."""
    car = car or load_car()
    mb, ch, ty = rollup(car), car["chassis"], car["tyres"]
    ms, muf, mur = mb["sprung"], mb["unsprung_front"], mb["unsprung_rear"]
    L = mb["wheelbase"] / 1e3
    a = L * (1 - mb["front_fraction"]); b = L - a                        # CoG to front / rear axle (whole car, close enough)
    iyy = ms * a * b * 0.85                                              # pitch inertia, dynamic index 0.85
    kf, kr = 2 * ch["wheel_rate_front"], 2 * ch["wheel_rate_rear"]
    ktf, ktr = 2 * ty["vertical_stiffness_front"], 2 * ty["vertical_stiffness_rear"]
    z = ch["damping_ratio"]
    cf, cr = 2 * z * math.sqrt(kf * ms * b / L), 2 * z * math.sqrt(kr * ms * a / L)
    # states: z (heave), th (pitch), zf, zr ; front body point = z - a th, rear = z + b th
    M = np.diag([ms, iyy, muf, mur])
    def assemble(k1, k2):
        return np.array([[k1 + k2, -a * k1 + b * k2, -k1, -k2],
                         [-a * k1 + b * k2, a * a * k1 + b * b * k2, a * k1, -b * k2],
                         [-k1, a * k1, k1, 0], [-k2, -b * k2, 0, k2]], float)
    K = assemble(kf, kr) + np.diag([0, 0, ktf, ktr])
    C = assemble(cf, cr)
    w2, vec = np.linalg.eig(np.linalg.solve(M, K))
    order = np.argsort(w2.real)
    freqs = np.sqrt(w2.real[order]) / (2 * math.pi)
    names = []
    for i in order[:2]:
        v = vec[:, i].real
        names.append("heave" if abs(v[0]) > abs(v[1]) * math.sqrt(a * b) else "pitch")
    # frequency response to 1 mm in-phase road input at both axles
    f = np.logspace(-0.3, 1.7, 220)
    load_f, load_r, rh = [], [], []
    for fi in f:
        s = 2j * math.pi * fi
        x = np.linalg.solve(M * s * s + C * s + K, np.array([0, 0, ktf, ktr], complex) * 1e-3)
        load_f.append(abs(ktf * (1e-3 - x[2]))); load_r.append(abs(ktr * (1e-3 - x[3])))
        rh.append(abs((x[0] - a * x[1]) - 1e-3) * 1e3)
    return dict(body_modes={n: float(fr) for n, fr in zip(names, freqs[:2])}, wheel_hop_front=float(freqs[2]) if freqs[2] < freqs[3] else float(freqs[3]),
                wheel_hop_rear=float(freqs[3]) if freqs[2] < freqs[3] else float(freqs[2]),
                damping_ratio=z, peak_load_variation_front_N_per_mm=float(max(load_f)), peak_load_variation_rear_N_per_mm=float(max(load_r)),
                peak_front_ride_height_gain=float(max(rh)), freq_of_peak_Hz=float(f[int(np.argmax(rh))]),
                static_front_load_N=mb["mass_running"] * G * mb["front_fraction"])


def brake_stop(car=None, regs=None, v0_kph=330, v1_kph=80):
    car, regs = car or load_car(), regs or load_regs()
    veh = Vehicle(car, regs)
    bt, br = car["brakes_thermal"], car["brakes"]
    v, t, e_drag, e_regen, e_f, e_r, dist, peak = v0_kph / 3.6, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    dt = 0.002
    p_h = regs["power_unit"]["ers_k_max_abs_power"]["value"] * 1e3
    while v > v1_kph / 3.6:
        a = veh.ax_brake_max(v)
        drag = 0.5 * RHO * veh.aero["corner"]["CdA"] * v * v
        f_tyre = veh.m * a
        wf, wr = veh.axle_loads(v, "corner")
        ff, fr = wf + veh.m * a * veh.h / veh.L, wr - veh.m * a * veh.h / veh.L
        share_f = ff / (ff + fr)
        p_rear = f_tyre * (1 - share_f) * v
        regen = min(p_rear, p_h / 0.95)                                  # MGU-K takes what the rear axle offers, up to its limit
        e_regen += regen * dt; e_f += f_tyre * share_f * v * dt; e_r += (p_rear - regen) * dt; e_drag += drag * v * dt
        peak = max(peak, (a + drag / veh.m) / G)
        v -= (a + drag / veh.m) * dt; dist += v * dt; t += dt
    def disc(d_out, d_in):
        vol = math.pi / 4 * ((d_out / 1e3) ** 2 - (d_in / 1e3) ** 2) * br["disc_thickness"] / 1e3 * (1 - bt["vent_fraction"])
        return vol * bt["disc_density"]
    mf, mr = disc(br["front_disc_dia"], bt["disc_inner_dia_front"]), disc(br["rear_disc_dia"], bt["disc_inner_dia_rear"])
    return dict(v0_kph=v0_kph, v1_kph=v1_kph, time_s=t, distance_m=dist, peak_decel_g=peak,
                energy_MJ=dict(front_discs=e_f / 1e6, rear_discs=e_r / 1e6, mgu_k=e_regen / 1e6, aero_drag=e_drag / 1e6),
                disc_mass_kg=dict(front=mf, rear=mr),
                temp_rise_K=dict(front=e_f / 2 / (mf * bt["disc_cp"]), rear=e_r / 2 / (mr * bt["disc_cp"])))


def braking_dive(car=None, regs=None, speeds=(330, 300, 250, 200, 150, 100), static=None, anti_dive=None):
    """Plank clearance at peak braking, quasi-static: aero load plus longitudinal load transfer on springs and tyres.
    anti_dive is the share of the transferred load the front links carry directly, which removes that share of the
    spring travel but none of the tyre squash; by default it comes from the wishbone hardpoints. Damper transient overshoot is not modelled (optimistic)."""
    car, regs = car or load_car(), regs or load_regs()
    if static:
        car = dict(car, wheels=dict(car["wheels"], front_ride_height=static[0], rear_ride_height=static[1]))
    veh = Vehicle(car, regs)
    ch, ty, w = car["chassis"], car["tyres"], car["wheels"]
    cf = 1 / ch["wheel_rate_front"] + 1 / ty["vertical_stiffness_front"]
    cr = 1 / ch["wheel_rate_rear"] + 1 / ty["vertical_stiffness_rear"]
    rows = []
    for kph in speeds:
        v = kph / 3.6
        base = platform(car, speeds=(kph,))[0]
        a = veh.ax_brake_max(v) + 0.5 * RHO * veh.aero["corner"]["CdA"] * v * v / veh.m
        dfz = veh.m * a * veh.h / veh.L                                   # axle load moved rear to front
        if anti_dive is None:
            wf, wr = veh.axle_loads(v, "corner")
            share = (wf + dfz) / (wf + wr)                                # ideal brake balance at this stop
            anti_dive = max(0.0, anti_dive_slope(car) * veh.L / veh.h * share)
        f0 = base["front_aero_per_wheel_N"]                               # springs see aero + the part of the transfer the links do not carry
        rf = base["rh_front"] - 1e3 * (front_travel(f0 + dfz / 2 * (1 - anti_dive), ch) - front_travel(f0, ch)
                                       + dfz / 2 / ty["vertical_stiffness_front"])
        rr = base["rh_rear"] + 1e3 * dfz / 2 * cr
        rows.append(dict(kph=kph, decel_g=a / G, anti_dive=anti_dive, rh_front=rf, rh_rear=rr,
                         plank_clearance=rf + (rr - rf) * 730.0 / car["datums"]["XR"] - 10.0))
    return rows


def straight(car=None, regs=None, ers_kw=300):
    veh = Vehicle(car, regs)
    lim = veh.limits()
    v, t, x, marks, out = 0.5, 0.0, 0.0, [100, 200, 300], {}
    dt = 0.005
    while t < 40 and marks:
        p, gear, pk = veh.pt.wheel_power(v, ers_kw if v * 3.6 >= 50 else 0)   # C5.2.12: no MGU-K below 50 km/h at the start
        mode = "straight" if v > 60 else "corner"
        f = min(p * 1e3 / max(v, 3.0), veh.m * veh.ax_drive_max(v, mode))
        v += (f - 0.5 * RHO * veh.aero[mode]["CdA"] * v * v) / veh.m * dt; x += v * dt; t += dt
        if v * 3.6 >= marks[0]:
            out[f"0-{marks.pop(0)} km/h [s]"] = t
    # top speed: power = drag in straight mode, with and without ERS
    def vtop(ers):
        for kph in np.arange(250, 400, 0.5):
            vv = kph / 3.6
            if veh.pt.wheel_power(vv, ers)[0] * 1e3 < 0.5 * RHO * veh.aero["straight"]["CdA"] * vv**3:
                return float(kph)
        return float("nan")
    out["top speed with ERS [km/h]"] = vtop(ers_kw)
    out["top speed ICE only [km/h]"] = vtop(0)
    out["geared top speed [km/h]"] = veh.pt.top_speed_geared * 3.6
    return out


def main():
    print("AERO PLATFORM (corner mode)")
    for r in platform():
        print(f"  {r['kph']:3d} km/h  rh {r['rh_front']:5.1f}/{r['rh_rear']:5.1f} mm  ClA {r['ClA']:.2f}  balance {r['balance']:.3f}  "
              f"downforce {r['downforce_N'] / 1e3:5.1f} kN  plank clearance {r['plank_clearance']:5.1f} mm")
    print("\nBRAKING DIVE (peak braking, static 18.5/48 = the CFD attitude at 180 km/h)")
    for r in braking_dive(static=(18.5, 48.0), speeds=(330, 250, 180)):
        print(f"  {r['kph']:3d} km/h  {r['decel_g']:.2f} g  anti-dive {r['anti_dive'] * 100:.0f} %  rh {r['rh_front']:5.1f}/{r['rh_rear']:5.1f} mm  plank clearance {r['plank_clearance']:5.1f} mm")
    print("\nSEVEN-POST"); [print(f"  {k}: {v}") for k, v in seven_post().items()]
    print("\nBRAKE STOP"); [print(f"  {k}: {v}") for k, v in brake_stop().items()]
    print("\nSTRAIGHT LINE"); [print(f"  {k}: {v:.2f}") for k, v in straight().items()]


if __name__ == "__main__":
    main()
