"""Sizing of the mechanical components that sit between the big models: torsion bars, anti-roll
bars, dampers, wheel bearings, driveshafts, brake hydraulics, clutch, and the clevis lugs at the
ends of every suspension link.  Loads come from the design-target vehicle (f1car.dynamics).

    python -m f1car.components
"""
import math
from . import load_car, load_regs
from .dynamics import design_vehicle, G
from .massbudget import rollup
from .loads import suspension, load_cases
from .engine_design import design as engine_design


def run(car=None, regs=None):
    car, regs = car or load_car(), regs or load_regs()
    c, ch = car["components"], car["chassis"]
    veh, mb = design_vehicle(car, regs), rollup(car, regs)
    out, checks = {}, []
    def chk(name, ok, detail):
        checks.append((name, bool(ok), detail))

    # --- torsion bars: the corner spring, twisted by the rocker --------------------------------
    tb = c["torsion_bar"]
    mr, arm = c["motion_ratio"], c["rocker_arm"] / 1e3
    out["torsion_bars"] = {}
    for axle in ("front", "rear"):
        kw = ch[f"wheel_rate_{axle}"] * tb["share_of_wheel_rate"]                  # N/m at the wheel from the bar
        k_theta = kw * arm**2 / mr**2                                              # N m / rad at the rocker
        L = tb["length"] / 1e3
        d = (32 * k_theta * L / (math.pi * tb["G_GPa"] * 1e9)) ** 0.25
        theta = mr * tb["max_wheel_travel"] / 1e3 / arm
        tau = 16 * k_theta * theta / (math.pi * d**3) / 1e6
        out["torsion_bars"][axle] = dict(wheel_rate_from_bar_N_mm=kw / 1e3, rocker_stiffness_Nm_per_deg=k_theta * math.pi / 180, diameter_mm=d * 1e3,
                                         twist_at_full_travel_deg=math.degrees(theta), shear_stress_MPa=tau)
        chk(f"{axle.capitalize()} torsion bar shear stress at full travel", tau <= tb["allowable_MPa"], f"{tau:.0f} MPa in a {d * 1e3:.1f} mm bar (allowable {tb['allowable_MPa']})")

    # --- roll stiffness and anti-roll bars -------------------------------------------------------
    ms = mb["sprung"]
    h_roll = veh.h - 0.03                                                          # sprung CoG above the roll axis (roll centres 17-45 mm)
    m_per_g = ms * G * h_roll
    kf_spr, kr_spr = ch["wheel_rate_front"] * tb["share_of_wheel_rate"] * veh.tf**2 / 2, ch["wheel_rate_rear"] * tb["share_of_wheel_rate"] * veh.tr**2 / 2
    k_target = m_per_g / math.radians(c["roll_gradient_target_deg_per_g"])
    extra = max(k_target - kf_spr - kr_spr, 0.0)
    kf_arb = max(veh.xi * (kf_spr + kr_spr + extra) - kf_spr, 0.0)
    kr_arb = max(extra - kf_arb, 0.0)
    grad = math.degrees(m_per_g / (kf_spr + kr_spr + kf_arb + kr_arb))
    out["roll"] = dict(roll_moment_Nm_per_g=m_per_g, spring_roll_stiffness_front_kNm_rad=kf_spr / 1e3, spring_roll_stiffness_rear_kNm_rad=kr_spr / 1e3,
                       front_arb_kNm_rad=kf_arb / 1e3, rear_arb_kNm_rad=kr_arb / 1e3, roll_gradient_deg_per_g=grad,
                       front_share=(kf_spr + kf_arb) / (kf_spr + kr_spr + kf_arb + kr_arb))
    chk("Roll stiffness distribution matches the vehicle model", abs(out["roll"]["front_share"] - veh.xi) < 0.02, f"{out['roll']['front_share']:.3f} front (model {veh.xi})")
    chk("Roll gradient", grad <= c["roll_gradient_target_deg_per_g"] + 0.02, f"{grad:.2f} deg/g (target {c['roll_gradient_target_deg_per_g']})")

    # --- dampers ------------------------------------------------------------------------------------
    out["dampers"] = {}
    for axle, frac in (("front", mb["front_fraction"]), ("rear", 1 - mb["front_fraction"])):
        m_corner = ms * frac / 2
        c_wheel = 2 * ch["damping_ratio"] * math.sqrt(ch[f"wheel_rate_{axle}"] * m_corner)
        c_damper = c_wheel / mr**2
        out["dampers"][axle] = dict(coefficient_at_wheel_Ns_mm=c_wheel / 1e3, coefficient_at_damper_Ns_mm=c_damper / 1e3, force_at_100mm_s_N=c_damper * 0.1,
                                    force_at_kerb_strike_1m_s_kN=c_damper * 1.0 / 1e3 * 0.45)        # digressive: high-speed slope 45 % of low-speed
    # --- wheel bearings --------------------------------------------------------------------------------
    wb = c["wheel_bearing"]
    out["wheel_bearings"] = {}
    for axle in ("front", "rear"):
        cases = load_cases(veh, axle)
        f_corner = cases["cornering 250 km/h"]
        r_tyre = regs["assumptions"][f"tyre_od_{axle}"]["value"] / 2e3
        p_corner = (abs(f_corner[1]) * r_tyre / (wb["spread"] / 1e3) + f_corner[2] / 2) / 1e3     # kN on the loaded row
        p_straight = (veh.m * G * (mb["front_fraction"] if axle == "front" else 1 - mb["front_fraction"]) / 2 + 2500) / 2 / 1e3
        s = wb["cornering_share"]
        p_eq = (s * p_corner**3 + (1 - s) * p_straight**3) ** (1 / 3)
        revs = wb["life_km"] * 1e3 / (2 * math.pi * r_tyre) / 1e6
        life = wb["reliability_factor"] * (wb["dynamic_rating_kN"] / p_eq) ** 3                  # million revolutions at 99 % reliability
        out["wheel_bearings"][axle] = dict(peak_row_load_kN=p_corner, equivalent_load_kN=p_eq, life_km=life / revs * wb["life_km"], required_km=wb["life_km"])
        chk(f"{axle.capitalize()} wheel bearing life at 99 % reliability", life >= revs, f"{life / revs * wb['life_km']:.0f} km (need {wb['life_km']})")

    # --- driveshafts ----------------------------------------------------------------------------------------
    ds = c["driveshaft"]
    rc = load_cases(veh, "rear")
    t_shaft = abs(rc["traction 100 km/h"][0]) * regs["assumptions"]["tyre_od_rear"]["value"] / 2e3 * car["structures"]["load_factor"]
    j = math.pi / 32 * ((ds["od"] / 1e3) ** 4 - ((ds["od"] - 2 * ds["wall"]) / 1e3) ** 4)
    tau = t_shaft * ds["od"] / 2e3 / j / 1e6
    out["driveshaft"] = dict(design_torque_Nm=t_shaft, shear_stress_MPa=tau, tube=f"{ds['od']} x {ds['wall']} mm steel")
    chk("Driveshaft torsional shear stress", tau <= ds["allowable_MPa"], f"{tau:.0f} MPa (allowable {ds['allowable_MPa']})")

    # --- front brake hydraulics (the rear circuit is powered, C11.6) -----------------------------------------------
    b = c["brake"]
    fc = load_cases(veh, "front")
    t_brake = fc["braking 300 km/h"][0] * regs["assumptions"]["tyre_od_front"]["value"] / 2e3
    clamp = t_brake / (2 * b["pad_mu"] * b["pad_radius"] / 1e3)
    a_pist = b["front_pistons_per_side"] * math.pi / 4 * (b["front_piston_dia"] / 1e3) ** 2
    p_line = clamp / a_pist
    pedal = p_line * math.pi / 4 * (b["master_cyl_dia"] / 1e3) ** 2 / b["pedal_ratio"]
    out["front_brakes"] = dict(peak_torque_Nm=t_brake, clamp_force_kN=clamp / 1e3, pistons=f"{2 * b['front_pistons_per_side']} x {b['front_piston_dia']} mm", line_pressure_bar=p_line / 1e5, pedal_force_N=pedal)
    chk("Front brake line pressure at peak braking", p_line / 1e5 <= b["max_line_pressure_bar"], f"{p_line / 1e5:.0f} bar (limit {b['max_line_pressure_bar']})")
    chk("Brake pedal force at peak braking", pedal <= b["max_pedal_force_N"], f"{pedal:.0f} N (limit {b['max_pedal_force_N']})")
    chk("Caliper piston pairs within C11.2.4 (at most four)", b["front_pistons_per_side"] <= 4, f"{b['front_pistons_per_side']} pairs")

    # --- clutch --------------------------------------------------------------------------------------------------------------
    cl = c["clutch"]
    ed, _ = engine_design(car, regs)
    cap = cl["friction_faces"] * cl["mu"] * cl["clamp_kN"] * 1e3 * cl["mean_radius"] / 1e3
    need = ed["crankshaft"]["peak_output_torque_Nm"] * cl["margin"]
    out["clutch"] = dict(torque_capacity_Nm=cap, required_Nm=need, friction_faces=cl["friction_faces"], clamp_kN=cl["clamp_kN"])
    chk("Clutch torque capacity", cap >= need, f"{cap:.0f} N m for {need:.0f} needed")

    # --- clevis lugs at the link ends -------------------------------------------------------------------------------------------
    lg = c["lug"]
    lrows, _ = suspension(car, regs)
    worst = max(max(r["tension_kN"], r["compression_kN"]) for r in lrows) * 1e3 / 2          # per ear (double shear)
    d_pin = float(car["structures"]["link_bolt"][1:])
    net = worst / ((lg["width"] - d_pin) * lg["thickness"])
    shear_out = worst / (2 * lg["thickness"] * (lg["edge_distance"] - d_pin / 2))
    bearing = worst / (d_pin * lg["thickness"])
    rf = min(lg["Ftu_MPa"] / (net * 1.25), 0.6 * lg["Ftu_MPa"] / shear_out, lg["Fbru_MPa"] / bearing)   # 1.25: stress concentration at the hole
    out["clevis_lug"] = dict(load_per_ear_kN=worst / 1e3, net_section_MPa=net, shear_out_MPa=shear_out, bearing_MPa=bearing, reserve=rf)
    chk("Suspension clevis lug (net section, shear-out, bearing)", rf >= 1.5, f"lowest reserve {rf:.2f}")
    return out, checks


def main():
    out, checks = run()
    for sec, v in out.items():
        print(f"\n{sec}")
        for k, x in v.items():
            if isinstance(x, dict):
                print(f"   {k}: " + ", ".join(f"{a} {b:.3g}" if isinstance(b, float) else f"{a} {b}" for a, b in x.items()))
            else:
                print(f"   {k:<38} {x:.4g}" if isinstance(x, float) else f"   {k:<38} {x}")
    print()
    for n, ok, d in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {n}: {d}")


if __name__ == "__main__":
    main()
