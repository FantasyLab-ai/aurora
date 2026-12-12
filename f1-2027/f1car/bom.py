"""Bill of materials straight from the CAD: every part with material and mass, the fastener
schedule from the designed joints, and a reconciliation against the mass budget.

Mass method per part:
  solid   volume x density x fill   (fill < 1 where the CAD is still a solid stand-in for a hollow part)
  skin    surface area x laminate thickness x density   (bodywork, floor, wings, survival cell)
  tube    length x tube section x density               (suspension links)
  fixed   regulated or supplier mass                    (halo, pistons, rods, turbo, tyres)

    python -m f1car.bom            -> results/bom.csv, results/fasteners.csv
"""
import csv
import math
from . import ROOT, load_car, load_regs
from .massbudget import rollup
from .fasteners import Screw

CFRP, AL, TI, STEEL, MG = 1580, 2700, 4430, 7850, 1780
#  (name pattern, material, method, parameter, budget line it belongs to)
RULES = [
    ("wing_element", "CFRP", "skin", 2.2, "wing"), ("wing_endplate", "CFRP", "solid", 1.0, "wing"), ("wing_pylon", "CFRP", "solid", 0.6, "rear wing"),
    ("plank", "wood laminate", "solid", 1.0, "floor"), ("floor", "CFRP", "skin", 1.6, "floor"), ("diffuser_fence", "CFRP", "solid", 1.0, "floor"),
    ("sidepod", "CFRP", "skin", 1.1, "sidepods"), ("engine_cover", "CFRP", "skin", 1.1, "sidepods"), ("lower_engine_cover", "CFRP", "skin", 1.1, "sidepods"),
    ("nose", "CFRP", "skin", 3.2, "front impact"), ("survival_cell", "CFRP sandwich", "skin", 7.0, "survival cell"),
    ("roll_hoop", "CFRP", "skin", 5.0, "survival cell"), ("halo", "Ti-6Al-4V", "fixed", 7.0, "halo"),
    ("fuel_cell", "aramid bladder", "skin", 1.2, "fuel cell"), ("radiator", "aluminium core", "solid", 0.22, "radiators"),
    ("wishbone", "CFRP", "tube", "wishbone_tube", "wishbones"), ("tie_rod", "CFRP", "tube", "rod_tube", "wishbones"), ("toe_link", "CFRP", "tube", "rod_tube", "wishbones"),
    ("pushrod", "CFRP", "tube", "rod_tube", "wishbones"), ("pullrod", "CFRP", "tube", "rod_tube", "wishbones"),
    ("upright", "aluminium 2099", "solid", 0.45, "uprights"), ("axle_and_hub", "steel", "solid", 0.35, "uprights"),
    ("brake_disc", "carbon-carbon", "solid", 0.45 * 1750 / STEEL, "brakes"), ("brake_caliper", "aluminium-lithium", "solid", 0.5, "brakes"),
    ("tyre", "rubber", "fixed", None, "tyres"), ("rim", "magnesium AZ80", "solid", 0.20, "rims"),
    ("crankshaft", "steel", "solid", 0.85, "ICE"), ("conrod", "Ti-6Al-4V", "fixed", 0.320, "ICE"), ("piston", "aluminium 2618", "fixed", 0.350, "ICE"),
    ("cylinder_bank", "aluminium", "solid", 0.55, "ICE"), ("cylinder_head", "aluminium", "solid", 0.50, "ICE"), ("cam_cover", "CFRP", "skin", 2.0, "ICE"),
    ("crankcase", "aluminium", "solid", 0.45, "ICE"), ("intake_plenum", "CFRP", "skin", 2.5, "ICE"), ("exhaust_manifold", "Inconel", "skin", 0.9, "exhaust"),
    ("tailpipe", "Inconel", "solid", 1.0, "exhaust"), ("turbo_compressor", "assembly", "fixed", 5.0, "turbocharger"), ("turbo_turbine", "assembly", "fixed", 6.0, "turbocharger"),
    ("turbo_shaft", "steel", "fixed", 1.0, "turbocharger"), ("mgu_k_geartrain", "aluminium", "solid", 0.3, "MGU-K"), ("mgu_k", "assembly", "fixed", 16.0, "MGU-K"),
    ("energy_store", "assembly", "fixed", 35.0, "energy store"), ("gear_", "gear steel", "solid", 0.80, "driveline"), ("shaft", "steel", "solid", 0.6, "driveline"),
    ("clutch", "carbon", "solid", 0.6 * 1750 / STEEL, "driveline"), ("bevel", "steel", "solid", 0.8, "driveline"), ("final_drive", "steel", "solid", 0.55, "driveline"),
    ("differential", "assembly", "solid", 0.35, "differential"), ("driveshaft", "steel", "solid", 0.45, "differential"),
    ("rear_impact_structure", "CFRP", "skin", 4.0, "gearbox case"),
]
DENS = {"CFRP": CFRP, "CFRP sandwich": 1150, "wood laminate": 1350, "Ti-6Al-4V": TI, "aramid bladder": 1300, "aluminium core": AL, "steel": STEEL,
        "aluminium 2099": 2630, "aluminium-lithium": 2630, "carbon-carbon": STEEL, "magnesium AZ80": MG, "aluminium 2618": 2760, "aluminium": AL,
        "Inconel": 8190, "rubber": 1100, "gear steel": STEEL, "carbon": STEEL, "assembly": AL}


def build(car=None, regs=None):
    from .cad.parts import all_parts
    car, regs = car or load_car(), regs or load_regs()
    mb = rollup(car, regs)
    import yaml
    tyres = yaml.safe_load((ROOT / "car" / "mass_budget.yaml").read_text())["tyres"]
    rows = []
    for group, parts in all_parts(car, regs).items():
        for name, (shape, _) in parts.items():
            rule = next((r for r in RULES if r[0] in name), None)
            if rule is None:
                rows.append(dict(part=name, group=group, material="?", method="unassigned", mass_kg=0.0, line="unassigned")); continue
            _, mat, method, par, line = rule
            rho = DENS[mat]
            if method == "solid":
                m = shape.Volume() * 1e-9 * rho * par
            elif method == "skin":
                m = shape.Area() * 1e-6 * (par / 1e3) * rho * (0.5 if "floor" == name else 1.0)     # the floor solid is a block: one skin
            elif method == "tube":
                t = car["structures"][par]
                bb = shape.BoundingBox()
                length = shape.Volume() / (math.pi * (13 if "wishbone" in name else 10) ** 2) if False else max(bb.xlen, bb.ylen, bb.zlen)
                m = length * math.pi / 4 * (t["od"] ** 2 - (t["od"] - 2 * t["wall"]) ** 2) * 1e-9 * rho * 1.25     # +25 % end fittings
            else:
                m = par if par is not None else (tyres["front_each_kg"] if "front" in name else tyres["rear_each_kg"])
            rows.append(dict(part=name, group=group, material=mat, method=method, mass_kg=round(m, 3), line=line))
    return rows, mb


def fasteners(car=None, regs=None):
    """Every threaded fastener we have sized so far, with the calculation that sized it."""
    car = car or load_car()
    from .joints.cockpit_ballast import analyse
    from .engine_design import design
    from .loads import suspension
    _, screw, _ = analyse()
    ed, _ = design(car, regs)
    lrows, _ = suspension(car, regs)
    lb = Screw(car["structures"]["link_bolt"], 45)
    worst = max(max(r["tension_kN"], r["compression_kN"]) for r in lrows)
    return [
        dict(joint="cockpit ballast block", qty=4, fastener=f"{screw.size} x {screw.length:.0f} ISO 4762 cl. {screw.cls}", torque_Nm=round(screw.tightening_torque() / 1e3, 1),
             design_load="100 g with one fixing removed (C4.3.1)", source="f1car.joints.cockpit_ballast"),
        dict(joint="connecting-rod big end", qty=12, fastener=ed["conrod"]["big_end_bolts"].replace("2x ", "") + ", 35 long", torque_Nm=round(ed["conrod"]["bolt_torque_Nm"], 1),
             design_load=f"{ed['conrod']['bolt_load_each_kN']:.1f} kN each at exhaust TDC, rev limit", source="f1car.engine_design"),
        dict(joint="suspension link inboard clevis", qty=24, fastener=f"{lb.size} x 45 shoulder bolt cl. {lb.cls}, double shear", torque_Nm=round(lb.tightening_torque(lb.preload(0.5)) / 1e3, 1),
             design_load=f"up to {worst:.0f} kN at 1.5 x limit load", source="f1car.loads"),
        dict(joint="suspension link outboard (upright)", qty=24, fastener=f"{lb.size} x 45 shoulder bolt cl. {lb.cls}, double shear", torque_Nm=round(lb.tightening_torque(lb.preload(0.5)) / 1e3, 1),
             design_load=f"up to {worst:.0f} kN at 1.5 x limit load", source="f1car.loads"),
        dict(joint="wheel retention", qty=4, fastener="single centre-lock nut, max 105 mm OD x 75 mm (C10.9.1)", torque_Nm="",
             design_load="not yet sized", source="regulation"),
    ]


def main():
    rows, mb = build()
    out = ROOT / "results"
    with open(out / "bom.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    fs = fasteners()
    with open(out / "fasteners.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(fs[0])); w.writeheader(); w.writerows(fs)
    by = {}
    for r in rows:
        by[r["line"]] = by.get(r["line"], 0) + r["mass_kg"]
    total = sum(r["mass_kg"] for r in rows)
    print(f"{len(rows)} parts, {sum(f['qty'] for f in fs)} sized fasteners; CAD mass {total:.1f} kg")
    for k, v in sorted(by.items(), key=lambda kv: -kv[1]):
        print(f"  {k:<16} {v:7.1f} kg")
    un = [r["part"] for r in rows if r["method"] == "unassigned"]
    print("unassigned parts:", un or "none")
    print(f"mass budget (running, with tyres): {mb['mass_running']:.1f} kg  ->  CAD covers {100 * total / mb['mass_running']:.0f} % of it")
    return rows, fs, by


if __name__ == "__main__":
    main()
