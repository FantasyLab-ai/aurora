"""Check car/car.yaml against the 2027 regulation database.

    python -m f1car.compliance
"""
from dataclasses import dataclass
from . import load_car, load_regs


@dataclass
class Check:
    art: str
    what: str
    value: float
    limit: str
    ok: bool


def _rng(name, art, v, lo=None, hi=None):
    ok = (lo is None or v >= lo - 1e-9) and (hi is None or v <= hi + 1e-9)
    lim = f"{'' if lo is None else lo} .. {'' if hi is None else hi}"
    return Check(art, name, v, lim, ok)


def run(car=None, regs=None):
    car, regs = car or load_car(), regs or load_regs()
    d, R = car["datums"], regs
    dim, mass, pu, tr, br = R["dimensions"], R["mass"], R["power_unit"], R["transmission"], R["brakes"]
    tyres = R["assumptions"]["nominal_tyre_mass"]["value"]
    out = []
    out.append(_rng("wheelbase XR-XF", "C2.3.3", d["XR"], hi=dim["max_wheelbase"]["value"]))
    out.append(_rng("front axle behind XA", "C2.3.4", -d["XA"], dim["xf_minus_xa"]["min"], dim["xf_minus_xa"]["max"]))
    out.append(_rng("XA to XC", "C2.3.5", d["XC"] - d["XA"], dim["xa_to_xc"]["min"], dim["xa_to_xc"]["max"]))
    out.append(_rng("XC to XPU", "C2.3.6", d["XPU"] - d["XC"], lo=dim["xc_to_xpu"]["min"]))
    out.append(_rng("final drive X rel. XR", "C9.5.1", d["XDIF"] - d["XR"], -60, 60))
    out.append(_rng("final drive Z", "C9.5.1", d["final_drive_z"], 260, 280))
    w = car["wheels"]
    out.append(_rng("front wheel origin Y", "C10.10.1", w["front_origin_y"], hi=dim["front_wheel_origin_y"]["max"]))
    out.append(_rng("rear wheel origin Y", "C10.10.1", w["rear_origin_y"], hi=dim["rear_wheel_origin_y"]["max"]))
    m = car["mass"]
    q_min = mass["min_mass_excl_tyres_quali"]["value"]
    out.append(_rng("car mass excl. tyres (qualifying)", "C4.1", m["car_excl_tyres_kg"], lo=q_min))
    total, min_total = m["car_excl_tyres_kg"] + tyres, q_min + tyres
    from .massbudget import rollup
    mb = rollup(car, regs)
    ff = mb["front_fraction"]                      # from the component roll-up, not the target
    out.append(_rng("ballast available [kg]", "C4.1", round(mb["ballast_kg"], 1), lo=0))
    out.append(_rng("front axle mass [kg]", "C4.2", round(total * ff, 1), lo=round(min_total * mass["min_front_fraction"]["value"], 1)))
    out.append(_rng("rear axle mass [kg]", "C4.2", round(total * (1 - ff), 1), lo=round(min_total * mass["min_rear_fraction"]["value"], 1)))
    out.append(_rng("driver + ballast", "C4.5.2", m["driver_plus_ballast_kg"], lo=mass["min_driver_plus_ballast"]["value"]))
    p = car["power_unit"]
    out.append(_rng("ERS-K deployment (normal)", "C5.2.8", p["ers_deploy_kw"], hi=pu["ers_k_deploy_normal"]["value"]))
    out.append(_rng("ERS-K absolute power", "C5.2.7", p["ers_harvest_kw"], hi=pu["ers_k_max_abs_power"]["value"]))
    out.append(_rng("ES state-of-charge window", "C5.2.9", p["es_window_MJ"], hi=pu["es_soc_window_MJ"]["value"]))
    out.append(_rng("PU mass", "C5.5.2", p["pu_mass_kg"], lo=pu["min_pu_mass"]["value"]))
    t = car["transmission"]
    out.append(_rng("forward ratios", "C9.6.1", t["forward_ratios"], 8, 8))
    out.append(_rng("gearbox shaft centre distance", "C9.5.1", t["shaft_centre_distance"], 90, 110))
    b = car["brakes"]
    out.append(_rng("front disc diameter", "C11.3.3", b["front_disc_dia"], br["front_disc_dia"]["min"], br["front_disc_dia"]["max"]))
    out.append(_rng("rear disc diameter", "C11.3.3", b["rear_disc_dia"], br["rear_disc_dia"]["min"], br["rear_disc_dia"]["max"]))
    out.append(_rng("disc thickness", "C11.3.2", b["disc_thickness"], hi=br["max_disc_thickness"]["value"]))
    return out


def main():
    checks = run()
    for c in checks:
        print(f"{'PASS' if c.ok else 'FAIL'}  {c.art:<9} {c.what:<36} {c.value:>8}   [{c.limit}]")
    bad = [c for c in checks if not c.ok]
    print(f"\n{len(checks) - len(bad)}/{len(checks)} checks pass")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
