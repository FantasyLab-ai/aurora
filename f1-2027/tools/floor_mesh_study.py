"""Floor-only mesh-resolution study: does the floor's downforce depend on how finely the ground gap is meshed?
Floor and body in clean air (no wings, no wheels), same shape each time, three resolutions.

    PYTHONPATH=. python tools/floor_mesh_study.py m5|m6|m7
"""
import shutil, subprocess, sys
from f1car import cfd, load_car, ROOT

CASES = {"m5": dict(),                                   # standard: 7.8 mm cells on the floor and in the gap
         "m6": dict(floor_level=6, hull_level=6),        # 3.9 mm on the floor and under the central hull
         "m7": dict(floor_level=6, hull_level=7),
         "clean": dict()}                                # standard mesh, current car, fields kept for strip-by-strip comparison with the full car        # 2.0 mm under the central hull


def main(key):
    name = f"fms_{key}"
    car = load_car()
    cfd.setup(name, car=car, iters=650, only=("floor", "body"), **CASES[key])
    case = ROOT / "cfd_runs" / name
    run = (ROOT / "tools" / "Allrun2").read_text()
    if key in ("m6", "m7"):         # the finer meshes diverged at the standard relaxation (12 highly skew faces): solve them more gently
        run = run.replace("p 0.25;/", "p 0.15;/").replace("U 0.6;/", "U 0.4;/")
        f = case / "system" / "fvSolution"; f.write_text(f.read_text().replace("nNonOrthogonalCorrectors 1", "nNonOrthogonalCorrectors 2"))
    (case / "Allrun2").write_text(run)
    subprocess.run(["bash", str(case / "Allrun2")], check=True)
    subprocess.run([sys.executable, "-m", "f1car.cfd", "results", name], check=True, cwd=ROOT)
    subprocess.run([sys.executable, "-m", "f1car.cfd_viz", name], check=False, cwd=ROOT)
    if key != "clean":
        subprocess.run(f"rm -rf {case}/processor* {case}/constant/polyMesh", shell=True)


if __name__ == "__main__":
    main(sys.argv[1])
