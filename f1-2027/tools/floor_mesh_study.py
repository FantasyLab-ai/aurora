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


# clean-air floor shape tests (standard mesh, fields kept): the strip diagnostic showed the diffuser stalled, with
# the passage under the car opening out about 8 times in area from its narrowest point to the exit
FLOORS = {"t1": dict(tunnel_rear=[[-600, 15], [-350, 35], [295, 70]]),                       # low throat kept, exit lowered: area ratio about 3.5
          "t2": dict(tunnel_front=[[1105, 60], [1400, 50], [1750, 50], [2000, 50]],           # throat raised to 50 mm across the full width,
                     tunnel_rear=[[-600, 50], [-300, 105], [295, 240]])}                      # diffuser to the legal roof: area ratio about 3.4
FLOORS["t3"] = dict(keel=[[705, 30, 24], [1150, 110, 120], [1600, 250, 212]])    # keel under the nose stretched from 180 mm to 900 mm long: the short one widens at about 50 deg and sheds a wake under the floor
FLOORS["t4"] = dict(keel=[])                                                     # no keel
def _parabola(z_exit, x0=2000.0, x1=3695.0, xr=3400.0):
    """Diffuser roof with no kinks: z rises as the square of the distance from x0, reaching z_exit at the exit."""
    return [[round(x - xr), round(z_exit * ((x - x0) / (x1 - x0)) ** 2, 1)] for x in (2200, 2400, 2600, 2800, 2950, 3100, 3250, 3400, 3550, 3695) if x > x0 + 50]


FLOORS["t5"] = dict(tunnel_front=[[1105, 60], [1400, 20], [1750, 0], [2000, 0]], tunnel_rear=_parabola(240))   # smooth roof to the same exit height: the current roof has sharp 18 and 9 degree kinks where the flow reverses
FLOORS["t6"] = dict(tunnel_front=[[1105, 60], [1400, 20], [1750, 0], [2000, 0]], tunnel_rear=_parabola(170))   # smooth roof, lower exit
_smooth = dict(tunnel_front=[[1105, 60], [1400, 20], [1750, 0], [2000, 0]], tunnel_rear=_parabola(240))
FLOORS["t7"] = dict(_smooth, seal=[900, 2850, 400, 180])   # close the 50-100 mm open channel between the floor's upper face and the chassis above it
# ride-height sanity sweep: a ground-effect floor must gain strongly as it gets closer to the ground; reference is 25 / 42 mm
FLOORS["h_low"] = dict(_smooth, _ride=(12, 25))
FLOORS["h_high"] = dict(_smooth, _ride=(45, 65))
# high rake: the whole flat floor becomes a diffuser, as on the flat-floor cars before 2022 (rear ride height 110-150 mm)
FLOORS["r80"] = dict(_smooth, _ride=(20, 80))
FLOORS["r110"] = dict(_smooth, _ride=(20, 110))
FLOORS["r140"] = dict(_smooth, _ride=(20, 140))
# inlet: the roof has started at ground level (a 20 mm slit) and then opened up, so the narrowest point was the leading edge.
# A venturi wants the opposite: a tall mouth narrowing to a throat further back.
FLOORS["i1"] = dict(_smooth, keel=[], tunnel_lead=[660, 80])                                                     # leading edge lifted only
FLOORS["i2"] = dict(_smooth, keel=[], tunnel_lead=[660, 150], tunnel_front=[[1105, 120], [1400, 55], [1750, 0], [2000, 0]])   # tall mouth, steady contraction to the throat
FLOORS["i3"] = dict(FLOORS["i2"], _ride=(20, 80))                                                                # tall mouth with rake
# the tall mouth (i2) gave real suction at the throat (Cp about -1) but only over 0.6 m: shorten the mouth and lengthen the low section
FLOORS["i4"] = dict(_smooth, keel=[], tunnel_lead=[660, 100], tunnel_front=[[900, 40], [1150, 0], [2000, 0]])          # throat from 1150 to 2000
FLOORS["i5"] = dict(FLOORS["i4"], _ride=(15, 30))                                                                         # same, lower: does ride height matter now?
FLOORS["i6"] = dict(FLOORS["i4"], tunnel_front=[[900, 40], [1150, 0], [2300, 0]], tunnel_rear=_parabola(240, x0=2300.0))  # throat to 2300, shorter steeper diffuser
FLOORS["i7"] = dict(FLOORS["i4"], _ride=(20, 35))                 # lowest ride height that still leaves the plank 10 mm clear at the front
FLOORS["i8"] = dict(FLOORS["i4"], seal=[900, 2850, 400, 180])     # long throat plus the closed channel above the floor
for _k in FLOORS:
    CASES[_k] = dict()


def main(key):
    name = f"fms_{key}"
    car = load_car()
    fl = dict(FLOORS.get(key, {}))
    car.setdefault("cfd", {})["skip"] = list(car.get("cfd", {}).get("skip", [])) + fl.pop("_skip", [])
    if "_ride" in fl:
        car["wheels"]["front_ride_height"], car["wheels"]["rear_ride_height"] = map(float, fl.pop("_ride"))
    car["floor"].update(fl)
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
    if key != "clean" and key not in FLOORS:
        subprocess.run(f"rm -rf {case}/processor* {case}/constant/polyMesh", shell=True)


if __name__ == "__main__":
    main(sys.argv[1])
