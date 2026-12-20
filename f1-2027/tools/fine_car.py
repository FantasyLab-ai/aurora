"""Full car on a finer mesh under the floor (floor surface and the gap under the hull at level 6: about 4 mm cells, half
the standard size), run in stages because one job here may last two hours at most.

    PYTHONPATH=. python tools/fine_car.py NAME mesh          # set up, mesh, decompose
    PYTHONPATH=. python tools/fine_car.py NAME solve END     # continue the solve to iteration END (first call: 150, upwind)
    PYTHONPATH=. python tools/fine_car.py NAME post          # forces, pictures, strips, loss map
"""
import subprocess, sys, shutil, json
from f1car import ROOT, cfd, load_car

ENV = "export WM_PROJECT_DIR=/usr/share/openfoam; "


def sh(cmd, case):
    subprocess.run(["bash", "-c", ENV + cmd], check=True, cwd=case)


def main(name, step, end=None):
    case = ROOT / "cfd_runs" / name
    if step == "mesh":
        car = load_car()
        car["wheels"]["front_ride_height"], car["wheels"]["rear_ride_height"] = 20.0, 45.0
        cfd.setup(name, car=car, iters=650, floor_level=6, hull_level=6)
        sh("blockMesh > log.blockMesh 2>&1 && snappyHexMesh -overwrite > log.snappyHexMesh 2>&1; checkMesh > log.checkMesh 2>&1 || true; "
           "decomposePar -force > log.decomposePar 2>&1; cp system/fvSchemes fvSchemes.final", case)
        print(subprocess.run("grep 'cells:' log.checkMesh", shell=True, cwd=case, capture_output=True, text=True).stdout)
    elif step == "solve":
        end = int(end)
        if end <= 150:      # first stage on upwind, as in tools/Allrun2
            sh("sed -i 's/div(phi,U) bounded Gauss linearUpwindV grad(U)/div(phi,U) bounded Gauss upwind/' system/fvSchemes; "
               "sed -i 's/p 0\\.[0-9]*;/p 0.25;/; s/U 0\\.[0-9]*;/U 0.6;/' system/fvSolution", case)
        else:
            sh("cp fvSchemes.final system/fvSchemes", case)
        every = 25 if end > 450 else 50
        sh(f"sed -i 's/endTime [0-9]*;/endTime {end};/; s/writeInterval [0-9]*;/writeInterval {every};/' system/controlDict; "
           f"mpirun --allow-run-as-root --oversubscribe -np 4 simpleFoam -parallel >> log.simpleFoam 2>&1", case)
        print(subprocess.run("grep '^Time = ' log.simpleFoam | tail -1", shell=True, cwd=case, capture_output=True, text=True).stdout)
    elif step == "post":
        subprocess.run([sys.executable, "-m", "f1car.cfd", "results", name], check=True, cwd=ROOT)
        subprocess.run([sys.executable, "-m", "f1car.cfd_viz", name], check=True, cwd=ROOT)
        sys.path.insert(0, str(ROOT / "tools"))
        import floor_strips, body_strips, loss_map
        out = {"floor": {k: [round(float(x), 4) for x in v] for k, v in floor_strips.strips(name).items()},
               "body": {k: [round(float(x), 4) for x in v] for k, v in body_strips.strips(name).items()}}
        (ROOT / "results" / f"strips_{name}.json").write_text(json.dumps(out))
        loss_map.main(name)


if __name__ == "__main__":
    main(*sys.argv[1:])
