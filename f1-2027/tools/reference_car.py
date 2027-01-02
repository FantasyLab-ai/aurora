"""Run an external reference car (a binary STL, car frame X rearwards, Y right, Z up) through this pipeline unchanged:
same domain, mesh levels, solver and force integration as every AURORA run. Used to check the method against a car
whose loads are published.

    python -I tools/reference_car.py NAME STL SCALE_TO_MM [setup|run] [WHEELS_JSON]

WHEELS_JSON (optional, mm, in the STL's frame after scaling) replaces the automatic tyre fit, which needs a finely
faceted tyre: {"front": {"x", "z", "r", "z_low", "y_in"}, "rear": {...}}.

The STL is read only (never copied into the repository). The right half is kept. Triangles are sorted into regions by
position: wheels (inside a cylinder round each axle, outboard of the tyre's inner face), front wing (ahead of the front
tyres), rear wing (behind the rear axle line and high), body (the rest, floor included). The ground is the plane through
the lowest point of each tyre; only the tyres' contact flats are pushed 8 mm into it, the car keeps its height.
"""
import json, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def load(stl, scale):
    b = Path(stl).read_bytes()
    n = int.from_bytes(b[80:84], "little")
    a = np.frombuffer(b, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
    return a["v"].astype(float) * scale            # (n, 3, 3) mm


def circle(x, z):
    A = np.column_stack([2 * x, 2 * z, np.ones(len(x))])
    (xc, zc, c), *_ = np.linalg.lstsq(A, x * x + z * z, rcond=None)
    return xc, zc, float(np.sqrt(c + xc * xc + zc * zc))


def classify(t, wheels=None):
    c = t.mean(1)
    ymax = np.abs(t[:, :, 1]).max()
    out_b = c[:, 1] > ymax - 90                                   # outboard band that only the tyres reach
    xs = c[out_b, 0]; split = (xs.min() + xs.max()) / 2
    given, wheels = wheels, {}
    for key, m in (() if given else (("front", out_b & (c[:, 0] < split)), ("rear", out_b & (c[:, 0] > split)))):
        x0 = np.median(c[m, 0])
        tread = (np.abs(c[:, 0] - x0) < 420) & (c[:, 1] > ymax - 200) & (c[:, 1] < ymax - 100)   # mid-width of the tyre
        v = t[tread].reshape(-1, 3)
        rim = np.hypot(v[:, 0] - x0, v[:, 2] - np.median(v[:, 2]))
        v = v[rim > 0.9 * np.percentile(rim, 95)]                 # the tread, not the wheel face inside it
        top = v[:, 2] > np.percentile(v[:, 2], 30)                # fit the round part, not the contact flat
        xc, zc, r = circle(v[top, 0], v[top, 2])
        near = (np.hypot(c[:, 0] - xc, c[:, 2] - zc) < r + 8) & (c[:, 1] > ymax - 330)
        wheels[key] = dict(x=float(xc), z=float(zc), r=r, z_low=float(t[near][:, :, 2].min()), y_in=float(t[near][:, :, 1].min()))
    wheels = given or wheels
    reg = np.full(len(t), "body", dtype=object)
    for key, name in (("front", "frontWheel"), ("rear", "rearWheel")):
        w = wheels[key]
        reg[(np.hypot(c[:, 0] - w["x"], c[:, 2] - w["z"]) < w["r"] + 8) & (c[:, 1] > w["y_in"] - 5)] = name
    f, r = wheels["front"], wheels["rear"]
    reg[(reg == "body") & (c[:, 0] < f["x"] - f["r"] - 20)] = "frontWing"       # includes the nose tip ahead of the tyres
    reg[(reg == "body") & (c[:, 0] > r["x"] - 100) & (c[:, 2] > r["z"] + r["r"] - 60)] = "rearWing"
    return reg, wheels


def main(name, stl, scale, what="run", wheels=None):
    from f1car import cfd, load_car, load_regs
    t = load(stl, float(scale))
    t = t[t[:, :, 1].max(1) > -2.0]                               # right half (and anything touching the centre plane)
    reg, w = classify(t, json.loads(wheels) if wheels else None)
    f, r = w["front"], w["rear"]
    L = r["x"] - f["x"]
    rise = lambda x: -f["z_low"] + (f["z_low"] - r["z_low"]) * (x - f["x"]) / L       # lifts each tyre's lowest point to the ground
    g = t.copy(); g[:, :, 0] -= f["x"]; g[:, :, 2] += rise(t[:, :, 0]); g /= 1e3
    wh = (reg == "frontWheel") | (reg == "rearWheel")               # press each tyre's contact flat 8 mm into the ground (as on our cars):
    low = wh[:, None] & (g[:, :, 2] < 0.012)                        # a flat lying 1 mm above the ground plane leaves sliver cells and the solve diverges
    g[:, :, 2] = np.where(low, g[:, :, 2] - cfd.SINK, g[:, :, 2])
    zc_f, zc_r = (f["z"] + rise(f["x"])) / 1e3, (r["z"] + rise(r["x"])) / 1e3
    info = dict(wheelbase_m=L / 1e3, front=f, rear=r, wheel_centre_z_m=[zc_f, zc_r], triangles={k: int((reg == k).sum()) for k in set(reg)},
                bounds_m=[g.reshape(-1, 3).min(0).round(3).tolist(), g.reshape(-1, 3).max(0).round(3).tolist()])
    print(json.dumps(info, indent=1))

    def write_stl(car, regs, path, parts=None, only=None):
        n = 0
        with open(path, "w") as fh:
            for k in cfd.REGIONS:
                tt = g[reg == k]
                if not len(tt):
                    continue
                fh.write(f"solid {k}\n")
                for tri in tt:
                    nn = np.cross(tri[1] - tri[0], tri[2] - tri[0]); ln = np.linalg.norm(nn)
                    if ln < 1e-14:
                        continue
                    nn /= ln; n += 1
                    fh.write(f"facet normal {nn[0]:.6e} {nn[1]:.6e} {nn[2]:.6e}\n outer loop\n" +
                             "".join(f"  vertex {p[0]:.6e} {p[1]:.6e} {p[2]:.6e}\n" for p in tri) + " endloop\nendfacet\n")
                fh.write(f"endsolid {k}\n")
        write_stl.cool = None
        write_stl.empty = [k for k in cfd.REGIONS if not (reg == k).any()]
        return n

    regs0 = load_regs()

    def regs_ref():                                               # wheel rotation centres and speeds from the reference car's own tyres
        import copy; rg = copy.deepcopy(regs0)
        rg["assumptions"]["tyre_od_front"]["value"] = 2e3 * (zc_f + cfd.SINK)
        rg["assumptions"]["tyre_od_rear"]["value"] = 2e3 * (zc_r + cfd.SINK)
        return rg

    cfd.write_stl, cfd.load_regs = write_stl, regs_ref
    car = load_car(); car["datums"]["XR"] = L
    opts = json.loads(os.environ.get("REF_SETUP", "{}"))         # mesh options for cfd.setup, e.g. '{"gap_level": 6}'
    cfd.setup(name, car=car, iters=650, **opts)
    case = ROOT / "cfd_runs" / name
    info["setup_options"] = opts
    # plates thinner than a cell (strakes, vanes) leave a few bad cells that blow up the solve; cap the local speed at 3.5 U
    (case / "system" / "fvOptions").write_text(
        "FoamFile { version 2.0; format ascii; class dictionary; object fvOptions; }\n"
        "limitU { type limitVelocity; active yes; selectionMode all; max 175; }\n")
    (case / "reference.json").write_text(json.dumps(info, indent=1))
    if what == "setup":
        return
    shutil.copy(ROOT / "tools" / "Allrun2", case / "Allrun2")
    subprocess.run(["bash", str(case / "Allrun2")], check=True)
    subprocess.run([sys.executable, "-m", "f1car.cfd", "results", name], check=True, cwd=ROOT)
    subprocess.run([sys.executable, "-m", "f1car.cfd_viz", name], check=False, cwd=ROOT)
    subprocess.run(f"rm -rf {case}/processor*/[1-5][0-9][0-9] {case}/processor*/6[0-4][0-9]", shell=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
