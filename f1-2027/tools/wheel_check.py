"""Check of the tool: the two front wheels alone in clean air, at a chosen surface refinement.

Published wind-tunnel reference for an isolated rotating wheel on a moving ground (Fackrell): lift coefficient about
0.44 and drag coefficient about 0.58 on the wheel's frontal area.

    PYTHONPATH=. python tools/wheel_check.py LEVEL_MIN LEVEL_MAX [SHOULDER_RADIUS_MM] [WALL_LAYERS]     (the car runs use 4 5, radius 45, no layers)
"""
import json, shutil, subprocess, sys
from f1car import cfd, ROOT, load_car, load_regs


def main(lo, hi, shoulder=0, layers=0):
    name = f"wheel_{lo}{hi}" + (f"_r{shoulder}" if float(shoulder) else "") + (f"_L{layers}" if int(layers) else "")
    if int(layers):
        cfd.LAYERS["frontWheel"] = int(layers)
    cfd.LEVELS["frontWheel"] = (int(lo), int(hi))
    car = load_car()
    car["wheels"]["tyre_shoulder"] = float(shoulder)         # mm, rounded tyre shoulders
    cfd.setup(name, car=car, iters=650, only=("frontWheel",))
    case = ROOT / "cfd_runs" / name
    shutil.copy(ROOT / "tools" / "Allrun2", case / "Allrun2")
    subprocess.run(["bash", str(case / "Allrun2")], check=True)
    subprocess.run([sys.executable, "-m", "f1car.cfd", "results", name], check=True, cwd=ROOT)
    f = ROOT / "results" / f"cfd_{name}.json"
    r = json.loads(f.read_text())
    regs = load_regs()
    area = 2 * regs["assumptions"]["tyre_od_front"]["value"] * regs["wheels"]["front_rim_overall_width"]["value"] / 1e6
    w = r["components"]["frontWheel"]
    r["reference"] = dict(source="Fackrell, isolated rotating wheel on a moving ground (from memory of the published values)", Cl=0.44, Cd=0.58,
                          frontal_area_m2=round(area, 3), Cl_ours=round(-w["ClA"] / area, 3), Cd_ours=round(w["CdA"] / area, 3), surface_levels=[int(lo), int(hi)], tyre_shoulder_mm=float(shoulder))
    f.write_text(json.dumps(r, indent=1))
    print(name, r["reference"])
    subprocess.run(f"rm -rf {case}/processor* {case}/constant/polyMesh", shell=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
