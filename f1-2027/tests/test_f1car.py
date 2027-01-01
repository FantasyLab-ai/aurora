import math
import pytest
from f1car import load_car, load_regs
from f1car import compliance
from f1car.fasteners import Screw


def test_car_is_compliant():
    assert all(c.ok for c in compliance.run())


def test_checker_catches_violations():
    car = load_car()
    car["datums"]["XR"] = 3401                  # C2.3.3
    car["datums"]["XC"] -= 150                  # cockpit and PU too far forward: < 54 % on the rear axle, C4.2
    car["datums"]["XPU"] -= 150
    bad = {c.art for c in compliance.run(car) if not c.ok}
    assert {"C2.3.3", "C4.2"} <= bad


def test_regs_2027_changes_from_2026():
    pu = load_regs()["power_unit"]
    assert pu["max_fuel_energy_flow_MJ_h"]["value"] == 3150
    assert pu["ers_k_max_abs_power"]["value"] == 375
    assert pu["es_soc_window_MJ"]["value"] == 4.5
    c = pu["fuel_flow_curve_below_10500rpm"]   # curve must meet the cap at 10500 rpm
    assert c["slope"] * 10500 + c["offset"] == pytest.approx(3150)


def test_thread_geometry_m6():
    s = Screw("M6", 30)
    assert s.As == pytest.approx(20.1, abs=0.05)      # ISO 898-1 tabulated stress area
    assert s.d2 == pytest.approx(5.350, abs=0.001)
    assert s.d3 == pytest.approx(4.773, abs=0.001)
    assert Screw("M8", 30).As == pytest.approx(36.6, abs=0.05)
    assert Screw("M10", 30).As == pytest.approx(58.0, abs=0.05)


def test_ballast_retention_c4_3_1():
    from f1car.joints.cockpit_ballast import analyse
    res, screw, _ = analyse()
    assert res["load_N"] == pytest.approx(6.0 * 9.81 * 100)
    # with one corner bolt missing the two bolts on the remaining diagonal carry F/2 each
    assert res["max_bolt_tension_N"] == pytest.approx(res["load_N"] / 2)
    assert min(res["RF_tension"], res["RF_shear"], res["RF_combined"], res["RF_thread_strip"]) > 1.5


def test_reference_volumes():
    cq = pytest.importorskip("cadquery")
    from f1car.cad.refvol import build
    d = load_car()["datums"]
    rv = build(d)
    assert all(s.isValid() and s.Volume() > 0 for s in rv.values())
    bb = lambda n: rv[n].BoundingBox()
    assert bb("RV-PLANK").zmin == pytest.approx(-10) and bb("RV-PLANK").ymax == pytest.approx(125)
    assert bb("RV-RW-PROFILES").zmax == pytest.approx(880) and bb("RV-RW-PROFILES").ymax == pytest.approx(575)
    assert bb("RV-FW-PROFILES").ymax == pytest.approx(675)
    assert bb("RV-NOSE").xmin == pytest.approx(-1300) and bb("RV-NOSE").xmax == pytest.approx(d["XA"])
    assert max(b.ymax for b in map(bb, rv)) <= 950 + 1e-6            # C2.3.1
    assert bb("RV-ROLL-HOOP").zmax == pytest.approx(970)


def test_lapsim_physics():
    import numpy as np
    from dataclasses import replace
    from f1car.lapsim import Track, Car, RULES_2026, RULES_2027, lap
    n = 400                                               # 2 km stadium: two straights, two R=100 m bends
    s = np.arange(n) * 5.0
    kappa = np.where((s % 1000) < 314.16, 1 / 100.0, 0.0)
    trk = Track("oval", s, kappa, kappa == 0, 2000.0)
    car = Car()
    base = lap(trk, car, RULES_2027)
    v_corner = math.sqrt(car.mu * car.mass * 9.81 / (car.mass / 100 - 0.5 * 1.2 * car.mu * car.ClA_c))
    # closed-form steady-state cornering speed is the ceiling; at the lateral limit there is no
    # grip left to drive against drag, so the car bleeds a little speed through a long bend
    assert 0.97 * v_corner * 3.6 <= base["vmin_kph"] <= 1.001 * v_corner * 3.6
    assert base["e_deploy"] <= base["e_avail"] + 0.05                    # lap is energy-legal
    assert lap(trk, replace(car, mass=car.mass + 10), RULES_2027)["time"] > base["time"]
    assert lap(trk, replace(car, ClA_c=car.ClA_c + 0.3), RULES_2027)["time"] < base["time"]
    assert lap(trk, replace(car, CdA_s=car.CdA_s + 0.1), RULES_2027)["time"] > base["time"]


def test_mass_budget_closes():
    from f1car.massbudget import rollup
    mb = rollup()
    assert mb["ballast_kg"] > 0
    assert 0.44 <= mb["front_fraction"] <= 0.46                       # C4.2
    assert mb["weighed"] == pytest.approx(726 + 46)
    pu = sum(i["kg"] for i in mb["items"] if i["name"] in ("ICE", "turbocharger", "MGU-K + transmission", "energy store + CU-K"))
    assert pu >= 185                                                  # C5.5.2


def test_engine_model():
    from f1car.powertrain import Engine, Gearbox, MGUK
    e = Engine()
    assert e.stroke * 1e3 == pytest.approx(52.99, abs=0.01)           # 1598 cc / 6 on an 80 mm bore
    assert e.fuel_energy_flow(10500) == pytest.approx(3150e6 / 3600)  # curve meets the cap
    assert e.fuel_energy_flow(8000) < e.fuel_energy_flow(10500) == pytest.approx(e.fuel_energy_flow(12000))
    s = e.state(10500)
    assert 400 < s["power_kW"] < 440 and 0.45 < s["bte"] < 0.50
    assert s["boost_barA"] < 5.0                                      # C5.3.2
    assert e.power(12500) < e.power(10500)                            # flat fuel flow, rising friction
    energy = s["indicated_kW"] + s["pumping_kW"] - s["friction_kW"]
    assert energy == pytest.approx(s["power_kW"])
    assert MGUK().power(3000) == pytest.approx(500 * 3000 * 2 * math.pi / 60 / 1e3)   # torque-limited, C5.2.11
    assert MGUK().power(11000) == 300
    r = Gearbox().ratios
    assert len(r) == 8 and all(a > b for a, b in zip(r, r[1:]))


def test_vlm_against_theory():
    """Flat rectangular wing, aspect ratio 4, out of ground effect: CL_alpha from lifting-surface theory."""
    import numpy as np
    from f1car.aero import element_grid, solve_vlm
    span, chord, alpha = 2000.0, 500.0, 3.0
    y = np.linspace(-span / 2, span / 2, 25)
    g = element_grid(0 * y, 0 * y + 1e6, chord, 0 * y + alpha, 0.0, y, 8)    # 1 km above the ground
    r = solve_vlm([g], 0.0)[0]
    cl = -r["CzA"] / (span * chord / 1e6)
    ar = span / chord
    helmbold = 2 * math.pi * ar / (2 + math.sqrt(ar**2 + 4)) * math.radians(alpha)
    assert cl == pytest.approx(helmbold, rel=0.05)
    # ground effect raises the load of an inverted wing
    g2 = element_grid(0 * y, 0 * y + 150.0, chord, 0 * y + alpha, 0.0, y, 8)
    assert -solve_vlm([g2], 0.0)[0]["CzA"] > -r["CzA"] * 1.1


def test_wings_are_legal():
    pytest.importorskip("cadquery")
    from f1car.aero import wing_inside_volume
    car = load_car()
    for which in ("front", "rear"):
        assert wing_inside_volume(car, which, "corner") == 1.0
    regs = load_regs()["aero"]
    assert len(car["wings"]["front"]["corner"]) <= regs["fw_max_elements"]["value"]
    assert regs["fw_slot_gap"]["min"] <= car["wings"]["front"]["gap"] <= regs["fw_slot_gap"]["max"]
    assert regs["rw_slot_gap"]["min"] <= car["wings"]["rear"]["gap"] <= regs["rw_slot_gap"]["max"]


def test_vehicle_dynamics():
    from f1car.dynamics import Vehicle
    aero = {m: dict(ClA=3.5, CdA=1.0, balance_front=0.45) for m in ("corner", "straight")}
    v = Vehicle(aero=aero)
    ay_lo, _ = v.ay_max(30.0)
    ay_hi, _ = v.ay_max(80.0)
    assert ay_hi > ay_lo > 9.81 * 1.5                                 # downforce adds grip
    assert v.ax_brake_max(60.0) > v.ax_drive_max(60.0)                # four wheels brake, two drive
    tall = Vehicle(aero=aero, cog_height=v.h + 0.10)
    assert tall.ay_max(30.0)[0] < ay_lo                               # load transfer costs grip (load sensitivity)
    fwd = Vehicle(aero={m: dict(a, balance_front=0.60) for m, a in aero.items()})
    assert fwd.ay_max(80.0)[1] == "rear"                              # too much front aero -> rear-limited


def test_suspension_kinematics():
    from f1car.suspension import Corner, kc_report
    import numpy as np
    c = Corner(load_car()["suspension"]["front"])
    p = c.pose(0.0)
    assert np.allclose(p["wc"], c.wc, atol=1e-6) and p["camber"] == pytest.approx(-3.0, abs=1e-6)
    for s in c.sweep(travel=20, n=5):                                 # links stay rigid
        assert np.linalg.norm(s["uo"] - s["lo"]) == pytest.approx(c.kp_len, abs=1e-6)
    r = kc_report()
    assert r["c10_3_1_deg_per_10mm"] <= 1.0 and r["c10_2_6b_steer_height_mm"] <= 2.0
    assert abs(r["bump_steer_deg_per_mm"]) < 0.002
    rear = kc_report(axle="rear")
    assert rear["outboard_zw_min"] >= -40 and rear["c10_3_1_deg_per_10mm"] <= 1.0      # C10.3.4, C10.3.1
    assert abs(rear["bump_steer_deg_per_mm"]) < 0.003


def test_rigs():
    from f1car import rigs
    bs = rigs.brake_stop()
    veh_ke = 0.5 * 777 * ((330 / 3.6) ** 2 - (80 / 3.6) ** 2) / 1e6
    assert sum(bs["energy_MJ"].values()) == pytest.approx(veh_ke, rel=0.03)      # energy is conserved
    sp = rigs.seven_post()
    assert all(3 < f < 7 for f in sp["body_modes"].values()) and sp["wheel_hop_front"] > 12
    assert rigs.platform(speeds=(300,))[0]["plank_clearance"] > 0
    assert rigs.platform(speeds=(350,), mode="straight")[0]["plank_clearance"] > 0


def test_engine_design():
    from f1car.engine_design import design, firing, balance
    from f1car.powertrain import Engine
    order, gaps = firing(Engine())
    assert sum(gaps) == 720 and len(order) == 6 and max(gaps) <= 150
    b = balance(Engine(), 12500)
    assert b["primary_force_N"] < 1 and b["secondary_force_N"] < 1     # a V6 with 120-degree pins has no free forces
    assert b["primary_couple_is_rotating"]
    out, checks = design()
    c = out["cooling"]
    total = c["brake_kW"] + c["coolant_kW"] + c["oil_kW"] + c["exhaust_kW"] + c["charge_air_cooler_kW"]
    assert total == pytest.approx(c["fuel_power_kW"] + out["turbocharger"]["compressor_power_kW"], rel=1e-6)   # first law
    assert out["turbocharger"]["shaft_speed_rpm"] < 150000
    assert out["conrod"]["buckling_reserve"] >= 3


def test_part_geometry():
    pytest.importorskip("cadquery")
    from f1car.cad.parts import cranktrain, wing_solids
    car, regs = load_car(), load_regs()
    P, g = cranktrain(car, regs, theta_deg=0.0)
    assert len([k for k in P if k.startswith("piston")]) == 6
    assert g["comp_h"] > 15                                          # room for a ring pack under the legal deck height
    assert all(s.isValid() and s.Volume() > 0 for s, _ in P.values())
    assert all(s.isValid() for s in wing_solids(car, "front"))


def test_suspension_link_loads():
    import numpy as np
    from f1car.loads import link_forces, LINKS, suspension, gears
    hp = load_car()["suspension"]["front"]
    wc = np.array(hp["wheel_centre"], float)
    contact, F = [wc[0], wc[1], -40.0], np.array([3000.0, -9000.0, 8000.0])
    f, _ = link_forces(hp, contact, F)
    tot, mom = F.copy(), np.cross(np.array(contact) - wc, F)            # links + road load must balance on the upright
    for (_, o, i, _), fi in zip(LINKS, f):
        po, pi = np.array(hp[o], float), np.array(hp[i], float)
        u = (pi - po) / np.linalg.norm(pi - po)
        tot += fi * u; mom += np.cross(po - wc, fi * u)
    assert np.allclose(tot, 0, atol=1e-6) and np.allclose(mom, 0, atol=1e-3)
    assert all(ok for _, ok, _ in suspension()[1])
    g, checks = gears()
    assert all(ok for _, ok, _ in checks)
    assert g["pairs"][0]["limited_by"] == "traction" and g["pairs"][-1]["limited_by"] == "power unit"


def test_joint_register():
    from f1car.joints.register import build, group
    from f1car.fasteners import Screw
    # four bolts on a square, pure moment: each carries M * r / sum(r^2)
    g = group(Screw("M10", 40), [(-50, -50), (50, -50), (-50, 50), (50, 50)], M=1.0e6)
    r = math.hypot(50, 50)
    assert g["tension_kN"] == pytest.approx(1.0e6 * r / (4 * r * r) / 1e3)
    J = build()
    sized = [j for j in J if j["status"] == "sized"]
    assert len(sized) >= 20 and all(j["ok"] and j.get("fatigue_ok", True) for j in sized)
    from f1car.joints.register import detail
    d = detail(Screw("M8", 40), 10e3, "steel")
    assert 0 < d["load_factor"] < 0.5                                     # a stiff steel joint shields the bolt
    assert detail(Screw("M8", 40), 10e3, "cfrp_insert")["load_factor"] > d["load_factor"]   # a soft laminate does not
    assert d["residual_clamp_kN"] == pytest.approx((Screw("M8", 40).preload() - (1 - d["load_factor"]) * 10e3) / 1e3, abs=0.06)
    ice = next(j for j in J if j["joint"] == "ICE to survival cell")
    assert ice["fasteners"] == 6 and "M12" in ice["fastener"]            # C5.4.17


def test_fe_conrod_matches_hand_calc():
    import shutil
    pytest.importorskip("gmsh")
    if not shutil.which("ccx"):
        pytest.skip("CalculiX not installed")
    from f1car.fe import conrod
    r = conrod(size=2.6)
    for case in ("compression", "tension"):                           # equilibrium: mean shank stress = F / A
        assert r[case]["shank_axial_stress_MPa"] == pytest.approx(r[case]["hand_calc_MPa"], rel=0.02)
    assert r["compression"]["peak_von_mises_clear_of_bores_MPa"] > abs(r["compression"]["shank_axial_stress_MPa"])


def test_race_model():
    from f1car import ROOT
    track = ROOT / "data" / "raw" / "tracks" / "Monza.csv"
    if not track.exists():
        pytest.skip("track maps not fetched")
    from f1car.race import fuel, brakes
    from f1car.dynamics import design_vehicle
    from f1car.lapsim import load_track
    from f1car.powertrain import Engine
    car, regs = load_car(), load_regs()
    t, veh, eng = load_track(track), design_vehicle(car, regs), Engine(car, regs)
    f = fuel(t, veh, eng, car)
    cap_kg_s = 3150 / 3600 / car["engine"]["fuel_lhv_MJ_kg"]
    assert 0 < f["fuel_kg_lap"] <= cap_kg_s * f["lap_time"]               # cannot burn more than the flow cap allows
    assert 0.5 < f["full_throttle_share"] < 0.9
    b = brakes(t, veh, car, regs)
    assert b["front"]["peak_C"] > b["rear"]["peak_C"] and b["front"]["peak_C"] < 1000


def test_bom_bookkeeping():
    pytest.importorskip("cadquery")
    from f1car.bom import build
    rows, mb = build()
    by = {}
    for r in rows:
        by.setdefault(r["line"], []).append(r)
    assert len(by["rims"]) == 4 and 12 < sum(r["mass_kg"] for r in by["rims"]) < 26        # four rims, near the 18 kg budgeted
    assert not any(r["method"] == "unassigned" for r in rows)
    gears = [r for r in rows if r["part"].startswith("gear_")]
    assert len(gears) == 16 and all(r["line"] == "driveline" for r in gears)
    assert sum(r["mass_kg"] for r in rows) < mb["mass_running"]                            # CAD cannot outweigh the car


def test_component_sizing():
    from f1car.components import run
    out, checks = run()
    assert all(ok for _, ok, _ in checks), [n for n, ok, _ in checks if not ok]
    tb = out["torsion_bars"]["front"]
    c = load_car()["components"]
    k = 79e9 * math.pi * (tb["diameter_mm"] / 1e3) ** 4 / 32 / (c["torsion_bar"]["length"] / 1e3)       # G J / L
    kw = k * c["motion_ratio"] ** 2 / (c["rocker_arm"] / 1e3) ** 2
    assert kw / 1e3 == pytest.approx(tb["wheel_rate_from_bar_N_mm"], rel=1e-6)                        # bar gives the wheel rate asked of it
    assert out["roll"]["front_share"] == pytest.approx(load_car()["chassis"]["roll_stiffness_front_share"], abs=0.02)


def test_bodywork_is_inside_legal_volumes():
    pytest.importorskip("cadquery")
    from f1car.cad.parts import bodywork_legality
    out = bodywork_legality()
    assert len(out) >= 12 and max(out.values()) < 0.5, {k: round(v, 2) for k, v in out.items() if v >= 0.5}


def test_engine_inside_bodywork():
    """The bodywork the airflow runs use must cover the engine: heads, cam covers, exhaust and plenum (right-hand side)."""
    import sys
    sys.path.insert(0, str(ROOT / "tools")) if "ROOT" in globals() else sys.path.insert(0, "tools")
    import packaging_check as pc
    out = pc.outside(parts=("cylinder_head", "cam_cover", "exhaust_manifold", "intake_plenum", "turbo"))
    assert out and all(v < 1.0 for v, _ in out.values()), out
