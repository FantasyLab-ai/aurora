"""Mass, centre-of-gravity and inertia roll-up, with ballast solved to hit the
regulation minimum (C4.1) and the target weight distribution (C4.2).

    python -m f1car.massbudget
"""
import yaml
from . import ROOT, load_car, load_regs


def rollup(car=None, regs=None, fuel_kg=None):
    car, regs = car or load_car(), regs or load_regs()
    mb = yaml.safe_load((ROOT / "car" / "mass_budget.yaml").read_text())
    d0 = car["datums"]
    items = [dict(i, x=i["x"] + d0.get(i.get("ref", "XF"), 0)) for i in mb["items"]]
    if fuel_kg is not None:
        next(i for i in items if i["name"].startswith("fuel ("))["kg"] = fuel_kg
    L = car["datums"]["XR"]
    w = car["wheels"]
    tf, tr = mb["tyres"]["front_each_kg"], mb["tyres"]["rear_each_kg"]
    od = regs["assumptions"]
    tyres = [dict(name="front tyres", kg=2 * tf, x=0, z=od["tyre_od_front"]["value"] / 2 - w["front_ride_height"], unsprung="front"),
             dict(name="rear tyres", kg=2 * tr, x=L, z=od["tyre_od_rear"]["value"] / 2 - w["rear_ride_height"], unsprung="rear")]
    dry = sum(i["kg"] for i in items)                                    # car as weighed, without tyres
    fuel = next(i for i in items if i["name"].startswith("fuel ("))["kg"]
    limit = regs["mass"]["min_mass_excl_tyres_quali"]["value"]
    ballast = limit - (dry - fuel)                                       # C4.1 is checked without fuel
    target_ff = car["mass"]["front_fraction"]
    total = limit + 2 * (tf + tr)                                        # what the scales see (no fuel)
    weigh = [i for i in items if not i["name"].startswith("fuel (")] + tyres
    mx = sum(i["kg"] * i["x"] for i in weigh)
    x_b = (total * (1 - target_ff) * L - mx) / ballast if ballast > 0 else float("nan")
    lo, hi = mb["ballast"]["x_range"]
    x_b_used = min(max(x_b, lo), hi)
    allp = items + tyres + [dict(name="ballast", kg=ballast, x=x_b_used, z=mb["ballast"]["z"])]
    m = sum(i["kg"] for i in allp)
    xg = sum(i["kg"] * i["x"] for i in allp) / m
    zg = sum(i["kg"] * i["z"] for i in allp) / m
    ground = -0.5 * (w["front_ride_height"] + w["rear_ride_height"])
    izz = sum(i["kg"] * ((i["x"] - xg) / 1e3) ** 2 for i in allp) * 1.12   # +12 % for component extent and width
    uns_f = sum(i["kg"] for i in allp if i.get("unsprung") == "front")
    uns_r = sum(i["kg"] for i in allp if i.get("unsprung") == "rear")
    return dict(items=allp, dry_without_ballast=dry - fuel, ballast_kg=ballast, ballast_x=x_b, ballast_x_used=x_b_used,
                mass_running=m, weighed=total, front_fraction=1 - xg / L, cog_x=xg, cog_z=zg, cog_height=zg - ground,
                yaw_inertia=izz, unsprung_front=uns_f, unsprung_rear=uns_r, sprung=m - uns_f - uns_r, wheelbase=L)


def main():
    r = rollup()
    for i in sorted(r["items"], key=lambda i: -i["kg"])[:12]:
        print(f"  {i['name']:<40} {i['kg']:6.1f} kg")
    print(f"  ... {len(r['items'])} line items")
    print(f"\ncar without ballast, fuel, tyres : {r['dry_without_ballast']:.1f} kg")
    print(f"ballast to reach 726 kg           : {r['ballast_kg']:.1f} kg at x = {r['ballast_x_used']:.0f} mm (ideal {r['ballast_x']:.0f})")
    print(f"weighed (with tyres, no fuel)     : {r['weighed']:.1f} kg")
    print(f"running mass (5 kg fuel)          : {r['mass_running']:.1f} kg")
    print(f"front weight fraction             : {r['front_fraction']:.3f}")
    print(f"CoG height above ground           : {r['cog_height']:.0f} mm")
    print(f"yaw inertia                       : {r['yaw_inertia']:.0f} kg m2")
    print(f"unsprung front / rear             : {r['unsprung_front']:.1f} / {r['unsprung_rear']:.1f} kg")


if __name__ == "__main__":
    main()
