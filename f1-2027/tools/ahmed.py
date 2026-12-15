"""Correlation case: the Ahmed reference body (Ahmed, Ramm and Faltin 1984) at four times scale, so it is
car-sized and meshed with exactly the settings used for the car.  Published drag coefficients, from the
original paper: about 0.285 with the 25 degree rear slant and 0.260 with the 35 degree slant.

    python tools/ahmed.py 25        -> case cfd_runs/ahmed25, results/cfd_ahmed25.json
"""
import math, shutil, subprocess, sys, json, pathlib
import cadquery as cq
from f1car import cfd, load_car, ROOT

S = 4.0
L, W, H, G, R, SL = 1044 * S, 389 * S, 288 * S, 50 * S, 100 * S, 222 * S


def body(angle):
    b = cq.Workplane("XY").box(L, W, H, centered=(False, True, False)).translate((0, 0, G))
    b = b.faces("<X").edges().fillet(R)
    a = math.radians(angle)
    dx, dz = SL * math.cos(a), SL * math.sin(a)
    cut = (cq.Workplane("XZ").polyline([(L - dx, G + H), (L + 1, G + H), (L + 1, G + H - dz - math.tan(a))]).close()
           .extrude(W, both=True))
    return b.cut(cut).val()


def main(angle):
    name = f"ahmed{angle}"
    car = load_car()
    car["wheels"]["front_ride_height"] = car["wheels"]["rear_ride_height"] = 0.0
    parts = dict(aero={}, chassis={"ahmed_body": (body(float(angle)), None)}, suspension={})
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
    r["reference"] = dict(frontal_area_m2=A, Cd_pressure=r["components"]["total"]["CdA"] / A if "components" in r else None,
                          Cd_published={"25": 0.285, "35": 0.260}.get(str(angle)), note="published value includes skin friction (about 0.05) and the four stilts")
    f.write_text(json.dumps(r, indent=1))
    print(name, r["reference"])


if __name__ == "__main__":
    main(sys.argv[1])
