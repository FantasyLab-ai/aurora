"""Correlation case for ground effect: a bluff body with a 17 degree underbody diffuser and side plates, close to the
ground, at full size (the model of Senior and Zhang, 2001: 1.315 m long, 0.314 m wide, 0.324 m high).  Meshed with
exactly the settings used for the car, at ride heights similar to the car's ground gaps.

Reference behaviour, quoted from memory and to be checked against the paper: downforce coefficient (on frontal area)
about 1.0 at a ride height of 0.76 half-widths, rising to a peak of about 1.9 near 0.21 half-widths.

    PYTHONPATH=. python tools/diffuser_body.py RIDE_HEIGHT_MM
"""
import json, math, shutil, subprocess, sys
import cadquery as cq
from f1car import cfd, load_car, ROOT

L, W, H, LD, ANG, X0 = 1315.0, 314.0, 324.0, 540.0, 17.0, 1000.0


def body():
    b = cq.Workplane("XY").box(L, W, H, centered=(False, True, False)).translate((X0, 0, 0))
    b = b.faces("<X").edges().fillet(60)
    rise = LD * math.tan(math.radians(ANG))
    cut = (cq.Workplane("XZ").polyline([(X0 + L - LD, 0), (X0 + L + 1, 0), (X0 + L + 1, rise)]).close().extrude(W / 2 - 5, both=True))
    return b.cut(cut).val()


def main(h):
    name = f"diffbody_{int(h)}"
    car = load_car()
    car["wheels"]["front_ride_height"] = car["wheels"]["rear_ride_height"] = float(h)
    parts = dict(aero={}, chassis={"bluff_body": (body(), None)}, suspension={})
    cfd.setup(name, car=car, iters=650, only=("body",), parts=parts)
    case = ROOT / "cfd_runs" / name
    shutil.copy(ROOT / "tools" / "Allrun2", case / "Allrun2")
    subprocess.run(["bash", str(case / "Allrun2")], check=True)
    subprocess.run([sys.executable, "-m", "f1car.cfd", "results", name], check=True, cwd=ROOT)
    subprocess.run([sys.executable, "-m", "f1car.cfd_viz", name], check=False, cwd=ROOT)
    subprocess.run(f"rm -rf {case}/processor* {case}/constant/polyMesh", shell=True)
    f = ROOT / "results" / f"cfd_{name}.json"
    r = json.loads(f.read_text())
    A = W * H / 1e6
    t = r["components"]["total"]
    r["reference"] = dict(frontal_area_m2=A, ride_height_over_half_width=h / (W / 2), Cl=t["ClA"] / A, Cd_pressure=t["CdA"] / A,
                          published="Senior and Zhang 2001, from memory: Cl about 1.0 at 0.76, peak about 1.9 near 0.21")
    f.write_text(json.dumps(r, indent=1))
    print(name, "h/d", round(h / (W / 2), 2), "Cl", round(t["ClA"] / A, 2), "Cd", round(t["CdA"] / A, 2))


# --- second correlation case, with published numbers: Jowsey and Passmore (Loughborough, 2010), as tabulated with the
# experimental values in Ravelli's open PhD thesis (Bergamo, 2019, tables 2.3-2.5).  Body 0.8 x 0.4 x 0.31 m, front edges
# rounded to 64 mm, diffuser over the last 25 % of the length between 12.5 mm side plates.  Coefficients on frontal area.
# The experiment had a FIXED floor with a 60 mm boundary layer; our model moves the ground, which should read higher.
JP_EXP = {(7, 28): (0.69, 0.36), (10, 28): (0.87, 0.38), (13, 28): (0.99, 0.39), (7, 36): (0.64, 0.36), (10, 36): (0.80, 0.37),
          (13, 36): (0.95, 0.38), (7, 44): (0.58, 0.35), (10, 44): (0.73, 0.36), (13, 44): (0.88, 0.37)}


def body_jp(ang):
    Lj, Wj, Hj = 800.0, 400.0, 310.0
    b = cq.Workplane("XY").box(Lj, Wj, Hj, centered=(False, True, False)).translate((X0, 0, 0))
    b = b.faces("<X").edges().fillet(64)
    ld = 0.25 * Lj
    cut = (cq.Workplane("XZ").polyline([(X0 + Lj - ld, 0), (X0 + Lj + 1, 0), (X0 + Lj + 1, (ld + 1) * math.tan(math.radians(ang)))]).close().extrude(Wj / 2 - 12.5, both=True))
    return b.cut(cut).val(), Wj * Hj / 1e6


def main_jp(ang, h, model=""):
    name = f"jpbody_{int(ang)}deg_{int(h)}" + ("_sa" if model == "SA" else "")
    car = load_car()
    if model == "SA":
        car.setdefault("cfd", {})["turbulence"] = "SA"
    car["wheels"]["front_ride_height"] = car["wheels"]["rear_ride_height"] = float(h)
    shape, A = body_jp(ang)
    cfd.setup(name, car=car, iters=650, only=("body",), parts=dict(aero={}, chassis={"bluff_body": (shape, None)}, suspension={}))
    case = ROOT / "cfd_runs" / name
    shutil.copy(ROOT / "tools" / "Allrun2", case / "Allrun2")
    subprocess.run(["bash", str(case / "Allrun2")], check=True)
    subprocess.run([sys.executable, "-m", "f1car.cfd", "results", name], check=True, cwd=ROOT)
    subprocess.run(f"rm -rf {case}/processor* {case}/constant/polyMesh", shell=True)
    f = ROOT / "results" / f"cfd_{name}.json"
    r = json.loads(f.read_text())
    t = r["components"]["total"]
    cl, cd = JP_EXP[(int(ang), int(h))]
    r["reference"] = dict(frontal_area_m2=A, Cl=t["ClA"] / A, Cd_pressure=t["CdA"] / A, Cd_with_friction=(t["CdA"] + r.get("skin_friction_CdA", 0)) / A,
                          experiment=dict(Cl=cl, Cd=cd, source="Jowsey and Passmore 2010, via Ravelli 2019 tables 2.3-2.5; fixed floor"))
    f.write_text(json.dumps(r, indent=1))
    print(name, "Cl", round(t["ClA"] / A, 2), "experiment", cl, "| Cd", round((t["CdA"] + r.get("skin_friction_CdA", 0)) / A, 2), "experiment", cd, "| cells", r.get("cells"))


if __name__ == "__main__":
    if sys.argv[1] == "jp":
        main_jp(float(sys.argv[2]), float(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else "")
    else:
        main(float(sys.argv[1]))
