"""Check of the tool: a NACA 0012 wing section in free air, nose down (so it pushes down, like the car's wings).

Standard published values for this section at Reynolds numbers of a few million (lift-curve slope about 0.11 per
degree up to about 10 degrees): lift coefficient about 0.55 at 5 degrees and about 1.07 at 10 degrees. Our forces are
pressure-only (the wall-function mesh does not resolve skin friction), so only lift is compared; drag here is
pressure drag alone and is reported for information.

    PYTHONPATH=. python tools/wing_check.py ANGLE_DEG [CHORD_M]
"""
import json, math, shutil, subprocess, sys
import numpy as np
from f1car import cfd, ROOT

REF = {5.0: 0.55, 10.0: 1.07}
SPAN = 0.10                                     # slab width between the two symmetry planes, m


def naca0012(n=80):
    x = 0.5 * (1 - np.cos(np.linspace(0, math.pi, n)))
    t = 0.6 * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)   # closed trailing edge
    return np.concatenate([np.column_stack([x, t]), np.column_stack([x[-2:0:-1], -t[-2:0:-1]])])


def main(angle, chord=0.5):
    angle, chord = float(angle), float(chord)
    name = f"naca0012_a{angle:g}" + ("" if chord == 0.5 else f"_c{chord:g}")
    a = math.radians(angle)                     # nose down: rotate the section clockwise seen from the left side (x rearwards, z up)
    P = naca0012() - [0.25, 0.0]
    P = np.column_stack([P[:, 0] * math.cos(a) - P[:, 1] * math.sin(a), -P[:, 0] * math.sin(a) - P[:, 1] * math.cos(a)]) * chord
    P = P + [0.0, 2.0]                          # mid-height of the 4 m tall section-study domain: four chords from the ground and the roof
    cfd.setup(name, iters=650, slab=(0.0, SPAN), profile=P.tolist())
    case = ROOT / "cfd_runs" / name
    shutil.copy(ROOT / "tools" / "Allrun2", case / "Allrun2")
    subprocess.run(["bash", str(case / "Allrun2")], check=True)
    subprocess.run([sys.executable, "-m", "f1car.cfd", "results", name], check=True, cwd=ROOT)
    f = ROOT / "results" / f"cfd_{name}.json"
    r = json.loads(f.read_text())
    w = r["components"]["body"]
    area = SPAN * chord                         # the solver output is doubled for the car's half model; here the slab is the whole wing
    cl, cd = w["ClA"] / 2 / area, w["CdA"] / 2 / area
    r["reference"] = dict(source="NACA 0012 in free air, standard published lift curve (values from memory of the standard data)", angle_deg=angle,
                          Cl=REF.get(angle), Cl_ours=round(cl, 3), Cd_pressure_ours=round(cd, 4), chord_m=chord, cells_per_chord=round(chord / 0.003125))
    f.write_text(json.dumps(r, indent=1))
    print(name, r["reference"], "cells", r.get("cells"), "std", round(r.get("ClA_std", 0) / 2 / area, 3))
    subprocess.run(f"rm -rf {case}/processor* {case}/constant/polyMesh", shell=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
