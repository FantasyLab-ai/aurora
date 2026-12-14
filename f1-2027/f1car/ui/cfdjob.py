"""Run one CFD case end to end: mesh, two-stage solve, forces, pictures.

    python -m f1car.ui.cfdjob NAME [regions,comma,separated|all] [front_ride_height rear_ride_height]
"""
import shutil, subprocess, sys
from .. import ROOT, cfd, load_car


def main(name, regions="all", rf=25, rr=42):
    car = load_car()
    car["wheels"]["front_ride_height"], car["wheels"]["rear_ride_height"] = float(rf), float(rr)
    only = None if regions == "all" else tuple(regions.split(","))
    cfd.setup(name, car=car, iters=650, only=only)
    case = ROOT / "cfd_runs" / name
    shutil.copy(ROOT / "tools" / "Allrun2", case / "Allrun2")
    subprocess.run(["bash", str(case / "Allrun2")], check=True)
    subprocess.run([sys.executable, "-m", "f1car.cfd", "results", name], check=True, cwd=ROOT)
    subprocess.run([sys.executable, "-m", "f1car.cfd_viz", name], check=True, cwd=ROOT)
    subprocess.run(f"rm -rf {case}/processor*/[1-5][0-9][0-9] {case}/processor*/6[0-4][0-9]", shell=True)   # keep 0 and the last step


if __name__ == "__main__":
    main(*sys.argv[1:])
