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
    car["mass"]["front_fraction"] = 0.47        # leaves < 54 % on the rear axle, C4.2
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
