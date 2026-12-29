"""Run one CFD case end to end: mesh, two-stage solve, forces, pictures.

    python -m f1car.ui.cfdjob NAME [regions,comma,separated|all] [front_ride_height rear_ride_height]

run(...) also takes overrides, a dict of "dotted.path": value applied to the car definition in memory
(for example {"floor.devices_off": ["floor_board_outer"]}), and coarse=True for the screening mesh.
"""
import shutil, subprocess, sys
from .. import ROOT, cfd, load_car


def run(name, regions="all", rf=25, rr=42, overrides=None, coarse=False, hull_level=None):
    car = load_car()
    car["wheels"]["front_ride_height"], car["wheels"]["rear_ride_height"] = float(rf), float(rr)
    for path, value in (overrides or {}).items():
        node, keys = car, path.split(".")
        for k in keys[:-1]:
            node = node[k]
        node[keys[-1]] = value
    only = None if regions == "all" else tuple(regions.split(",")) if isinstance(regions, str) else tuple(regions)
    cfd.setup(name, car=car, iters=650, only=only, coarse=coarse, hull_level=hull_level)      # hull_level 6: 3.9 mm cells in the lowest 50 mm under the hull (mesh check of the ride-height cliff, v95)
    case = ROOT / "cfd_runs" / name
    shutil.copy(ROOT / "tools" / "Allrun2", case / "Allrun2")
    subprocess.run(["bash", str(case / "Allrun2")], check=True)
    subprocess.run([sys.executable, "-m", "f1car.cfd", "results", name], check=True, cwd=ROOT)
    subprocess.run([sys.executable, "-m", "f1car.cfd_viz", name], check=True, cwd=ROOT)
    try:                                                    # strip-by-strip loads of the floor and the body, kept with the results because screening runs delete their fields
        import json
        sys.path.insert(0, str(ROOT / "tools"))
        import floor_strips, body_strips
        out = {"floor": {k: [round(float(x), 4) for x in v] for k, v in floor_strips.strips(name).items()},
               "body": {k: [round(float(x), 4) for x in v] for k, v in body_strips.strips(name).items()}}
        (ROOT / "results" / f"strips_{name}.json").write_text(json.dumps(out))
        import loss_map
        loss_map.main(name)          # where along the car the air loses its energy (results/lossmap_<name>.json)
    except Exception as e:                                  # noqa: BLE001  (a diagnostic must never lose the run)
        print("strips not written:", e)
    subprocess.run(f"rm -rf {case}/processor*/[1-5][0-9][0-9] {case}/processor*/6[0-4][0-9]", shell=True)   # keep 0 and the last step
    if coarse:                                              # screening runs keep only their results and pictures: the disk filled up once
        subprocess.run(f"rm -rf {case}/processor* {case}/constant/polyMesh", shell=True)


def main(name, regions="all", rf=25, rr=42):
    run(name, regions, rf, rr)


if __name__ == "__main__":
    main(*sys.argv[1:])
