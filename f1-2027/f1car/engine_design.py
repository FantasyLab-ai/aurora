"""Detail engineering of the power unit's mechanical parts.

Each section takes the operating point from f1car.powertrain and sizes or checks a
component against a stated design allowable: balance of the 90-degree V6, piston and
pin, connecting rod and big-end bolts, crankshaft, valvetrain breathing and dynamics,
turbocharger, and the heat the cooling system has to reject.

    python -m f1car.engine_design
"""
import math
import numpy as np
from . import load_car, load_regs
from .powertrain import Engine, MGUK
from .fasteners import Screw


def balance(eng, rpm, n=720):
    """Shaking force and moment of the reciprocating masses over one revolution, by harmonic order.
    Rotating masses are taken as balanced by the counterweights."""
    e = eng.e
    r, l = eng.stroke / 2, eng.rod
    w = rpm * 2 * math.pi / 60
    m = (e["piston_mass_g"] + e["conrod_mass_g"] / 3) / 1e3
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    F, M = np.zeros((n, 3)), np.zeros((n, 3))
    for k in range(3):
        for sgn in (1, -1):
            axis = np.array([0, sgn * math.sqrt(0.5), math.sqrt(0.5)])
            bank = sgn * math.pi / 4
            a = th + math.radians(120 * k) - bank                       # crank angle from this cylinder's axis
            acc = -r * w * w * (np.cos(a) + (r / l) * np.cos(2 * a))    # piston acceleration along the axis
            f = (-m * acc)[:, None] * axis[None, :]
            x = (k - 1) * 0.101 + sgn * e["crankpin_width"] / 2e3
            F += f
            M += np.cross(np.array([x, 0, 0]), f)
    def harmonic(v, order):
        c = np.fft.rfft(v, axis=0)[order] * 2 / n
        mag = np.linalg.norm(np.real(c[None, :] * np.exp(1j * order * th[:, None])), axis=1)
        return float(mag.max()), float(mag.min())
    (pf, _), (sf, _), (pc, pc_min), (sc, _) = harmonic(F, 1), harmonic(F, 2), harmonic(M, 1), harmonic(M, 2)
    return {"primary_force_N": round(pf, 3), "secondary_force_N": round(sf, 3), "primary_couple_Nm": pc,
            "primary_couple_is_rotating": pc_min > 0.98 * pc,          # constant magnitude -> counterweights cancel it
            "secondary_couple_Nm": sc}


def firing(eng):
    """Most even firing sequence of a 90-degree V6 with three 120-degree crank pins (C5.1.6).
    Each cylinder reaches TDC once per revolution; we choose which of the two revolutions it fires on."""
    from itertools import product
    tdc = [((120 * k + (0 if sgn > 0 else 90)) % 360, f"{k + 1}{'R' if sgn > 0 else 'L'}") for k in range(3) for sgn in (1, -1)]
    best = None
    for revs in product((0, 360), repeat=5):
        ev = sorted((a + r, n) for (a, n), r in zip(tdc, (0,) + revs))
        ang = [a for a, _ in ev]
        gaps = [(b - a) for a, b in zip(ang, ang[1:] + [ang[0] + 720])]
        if best is None or max(gaps) - min(gaps) < max(best[1]) - min(best[1]):
            best = ([n for _, n in ev], gaps)
    return best


def design(car=None, regs=None):
    car, regs = car or load_car(), regs or load_regs()
    eng = Engine(car, regs)
    e, p, pu = eng.e, car["engine_parts"], regs["power_unit"]
    al = p["allowables_MPa"]
    rev = e["rev_limit"]
    s_pk, s_rev = eng.state(10500), eng.state(rev)
    ct = eng.cranktrain(rev)
    r, l, bore = eng.stroke / 2, eng.rod, eng.bore
    area = math.pi / 4 * bore**2
    out, checks = {}, []
    def chk(name, value, limit, unit, less=True):
        checks.append((name, (value <= limit) if less else (value >= limit), f"{value:.3g} {unit} (limit {limit:g})"))

    # --- firing and balance
    order, gaps = firing(eng)
    out["firing_order"], out["firing_intervals_deg"] = order, gaps
    out["balance_at_rev_limit"] = balance(eng, rev)

    # --- piston and pin
    f_gas = max(eng.state(n)["p_max_bar"] for n in (6000, 10500)) * 1e5 * area
    f_in = ct["inertia_kN"] * 1e3
    pin_p = (f_gas - f_in * 0.3) / (p["piston_pin_dia"] * p.get("small_end_width_loaded", p["small_end_width"]))     # MPa, gas-loaded side of a trapezoidal small end
    phi = math.asin(r / l)
    out["piston"] = dict(peak_gas_force_kN=f_gas / 1e3, inertia_force_kN=f_in / 1e3, pin_bearing_MPa=pin_p,
                         max_side_thrust_kN=f_gas * math.tan(phi) * 0.6 / 1e3, mean_speed_m_s=s_rev["piston_speed"],
                         compression_height_mm=pu["min_deck_height"]["value"] + 0.1 - (r + l) * 1e3)
    chk("Piston-pin bearing pressure", pin_p, al["pin_bearing"], "MPa")
    chk("Mean piston speed at the rev limit", s_rev["piston_speed"], 26, "m/s")

    # --- connecting rod
    comp = f_gas / p["rod_shank_area"]
    tens = f_in / p["rod_shank_area"]
    euler = math.pi**2 * 114e3 * p["rod_shank_inertia"] / (l * 1e3) ** 2                    # N, titanium E = 114 GPa
    bolt = Screw(p["big_end_bolt"], 35)
    m_cap = (e["piston_mass_g"] + 0.85 * e["conrod_mass_g"]) / 1e3
    f_bolts = m_cap * ct["piston_accel_g"] * 9.81                                          # exhaust TDC: nothing but the cap holds the piston
    out["conrod"] = dict(compressive_stress_MPa=comp, tensile_stress_MPa=tens, stress_amplitude_MPa=(comp + tens) / 2,
                         buckling_reserve=euler / f_gas, big_end_bolts=f"2x {bolt.size} class {bolt.cls}",
                         bolt_load_each_kN=f_bolts / 2e3, bolt_preload_kN=bolt.preload() / 1e3,
                         bolt_reserve=bolt.preload() / (f_bolts / 2), bolt_torque_Nm=bolt.tightening_torque() / 1e3)
    chk("Connecting-rod stress amplitude", (comp + tens) / 2, al["rod_fatigue"], "MPa")
    chk("Connecting-rod buckling reserve", euler / f_gas, 3.0, "x", less=False)
    chk("Big-end bolt preload over separating load", bolt.preload() / (f_bolts / 2), 1.5, "x", less=False)

    # --- crankshaft
    main_load = (f_gas - f_in) * 0.75                                                      # adjacent cylinders share a main
    main_p = main_load / (p["main_journal_dia"] * p["main_journal_width"])
    t_peak = s_pk["torque_Nm"] * 2.6 + MGUK(regs).t_max                                     # instantaneous ICE torque + MGU-K
    tau = 16 * t_peak / (math.pi * (p["output_shaft_dia"] / 1e3) ** 3) / 1e6
    out["crankshaft"] = dict(crankpin_pressure_MPa=ct["crankpin_pressure_MPa"], main_bearing_pressure_MPa=main_p,
                             journal_surface_speed_m_s=math.pi * p["main_journal_dia"] / 1e3 * rev / 60,
                             peak_output_torque_Nm=t_peak, output_shaft_shear_MPa=tau)
    chk("Crank-pin bearing pressure", ct["crankpin_pressure_MPa"], al["journal_bearing"], "MPa")
    chk("Main bearing pressure", main_p, al["journal_bearing"], "MPa")
    chk("Output shaft shear stress", tau, al["shaft_shear"], "MPa")
    chk("Main journal diameter (C5.4.6)", p["main_journal_dia"], pu["min_main_journal_dia"]["value"], "mm", less=False)

    # --- valvetrain
    di, dx, lift = p["intake_valve_dia"] / 1e3, p["exhaust_valve_dia"] / 1e3, p["valve_lift"] / 1e3
    curtain = 2 * math.pi * di * lift
    c_snd = math.sqrt(1.4 * 287 * e["charge_temp_K"])
    mach_index = (bore / di) ** 2 * s_rev["piston_speed"] / (2 * 0.38 * c_snd)             # Taylor's inlet Mach index, mean Cd 0.38
    dur = math.radians(p["cam_duration_deg"]) / 2                                           # cam radians
    w_cam = rev * 2 * math.pi / 60 / 2
    a_valve = lift * (math.pi / dur) ** 2 * w_cam**2 / 2 * 1.6                             # peak of a harmonic lift curve, x1.6 for a real profile
    f_spring = p["valve_mass_g"] / 1e3 * a_valve
    out["valvetrain"] = dict(intake_curtain_area_mm2=curtain * 1e6, lift_over_diameter=lift / di, inlet_mach_index=mach_index,
                             peak_valve_accel_g=a_valve / 9.81, closing_force_needed_N=f_spring,
                             pneumatic_pressure_bar=f_spring / (math.pi / 4 * 0.024**2) / 1e5)
    chk("Inlet Mach index at the rev limit", mach_index, 0.6, "")
    chk("Intake valve head diameter (C5.4.13)", p["intake_valve_dia"], pu["intake_valve_head_dia"]["max"], "mm")
    chk("Exhaust valve head diameter (C5.4.14)", p["exhaust_valve_dia"], pu["exhaust_valve_head_dia"]["max"], "mm")

    # --- turbocharger
    dh = 1005 * 298 * (s_pk["pr"] ** 0.2857 - 1) / e["eta_compressor"]
    u_tip = math.sqrt(dh / 0.72)                                                            # work coefficient 0.72 (backswept wheel)
    n_tc = u_tip / (math.pi * p["compressor_exducer_dia"] / 1e3) * 60
    out["turbocharger"] = dict(pressure_ratio=s_pk["pr"], air_flow_kg_s=s_pk["air_kg_s"], compressor_power_kW=s_pk["compressor_kW"],
                               tip_speed_m_s=u_tip, shaft_speed_rpm=n_tc, turbine_expansion_ratio=s_pk["turbine_er"],
                               charge_temp_after_compressor_C=298 + dh / 1005 - 273)
    chk("Turbocharger shaft speed (C5.3.6)", n_tc, pu["max_turbo_rpm"]["value"], "rpm")
    chk("Compressor tip speed", u_tip, 560, "m/s")

    # --- heat rejection and cooling
    q = s_pk["fuel_kW"]
    q_coolant = q * s_pk["eta_ideal"] * e["combustion_loss"] * 1.6 + 0.35 * s_pk["friction_kW"]   # wall heat incl. exhaust-port share
    q_oil = 0.65 * s_pk["friction_kW"] + 12                                                 # friction + piston cooling jets
    q_cac = s_pk["air_kg_s"] * 1.005 * (298 + dh / 1005 - e["charge_temp_K"])
    q_ers = 300 * 0.05 + 300 * 0.03                                                         # MGU-K + inverter, energy store
    q_exh = q - s_pk["power_kW"] - q_coolant - q_oil + s_pk["compressor_kW"] - q_cac        # leaves through the tailpipe
    q_rad = q_coolant + q_oil + q_cac + q_ers
    dt_air = 0.62 * (p["coolant_temp_C"] - 25)
    m_air = q_rad / (1.005 * dt_air)
    v_car = 200 / 3.6
    face = m_air / (1.2 * p["core_velocity_ratio"] * v_car)
    out["cooling"] = dict(fuel_power_kW=q, brake_kW=s_pk["power_kW"], coolant_kW=q_coolant, oil_kW=q_oil, charge_air_cooler_kW=q_cac,
                          ers_kW=q_ers, exhaust_kW=q_exh, to_radiators_kW=q_rad, cooling_air_kg_s=m_air,
                          core_face_needed_m2=face, core_face_fitted_m2=p["radiator_face_m2"],
                          cooling_drag_CdA=m_air * v_car * 0.30 / (0.5 * 1.2 * v_car**2))
    chk("Radiator core face area for full power at 200 km/h, 25 C", p["radiator_face_m2"], face, "m2", less=False)
    return out, checks


def main():
    out, checks = design()
    for sec, v in out.items():
        print(f"\n{sec}")
        if isinstance(v, dict):
            for k, x in v.items():
                print(f"   {k:<34} {x:.4g}" if isinstance(x, float) else f"   {k:<34} {x}")
        else:
            print("  ", v)
    print()
    for n, ok, d in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {n}: {d}")


if __name__ == "__main__":
    main()
