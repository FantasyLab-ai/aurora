"""Finite-element checks with CalculiX: CAD solid -> gmsh second-order tets -> ccx -> stresses.

First part verified this way: the connecting rod, under the peak firing load (compression) and
the inertia load at exhaust TDC (tension), to check the hand calculation in f1car.engine_design.

    python -m f1car.fe conrod        -> results/fe_conrod.json, docs/img/fe_conrod.png
Needs gmsh (pip) and CalculiX (ccx) on the path.
"""
import json
import math
import subprocess
import sys
import numpy as np
from . import ROOT, load_car, load_regs


def conrod_solid(car):
    """Titanium rod: I-beam shank between a split big end and a bushed small end.  Rod axis along X,
    crank axis along Z, origin at the big-end centre."""
    import cadquery as cq
    e, p = car["engine"], car["engine_parts"]
    L = e["conrod_length"]
    rb, rs = e["crankpin_dia"] / 2 + 1.5, p["piston_pin_dia"] / 2 + 1.0          # bores incl. bearing shell / bush
    wb, ws = e["crankpin_width"] - 0.5, p["small_end_width"]
    area = p["rod_shank_area"]
    flange_w, flange_t, web_t = 17.0, 3.6, 4.2
    depth = (area - 2 * flange_w * flange_t) / web_t + 2 * flange_t           # so the section has the specified area
    big = cq.Workplane("XY").circle(rb + 7.5).extrude(wb / 2, both=True)
    small = cq.Workplane("XY").workplane().center(L, 0).circle(rs + 9.5).extrude(ws / 2, both=True)   # 9.5 mm eye wall: 5.5 mm gave 917 MPa at the junction
    # I-section in the YZ plane (flanges at +/-Y, i.e. in the plane of rod motion), swept along X
    h = depth / 2
    prof = [(-h, -flange_w / 2), (-h + flange_t, -flange_w / 2), (-h + flange_t, -web_t / 2), (h - flange_t, -web_t / 2), (h - flange_t, -flange_w / 2), (h, -flange_w / 2),
            (h, flange_w / 2), (h - flange_t, flange_w / 2), (h - flange_t, web_t / 2), (-h + flange_t, web_t / 2), (-h + flange_t, flange_w / 2), (-h, flange_w / 2)]
    shank = cq.Workplane("YZ").workplane(offset=rb + 2).polyline(prof).close().extrude(L - rb - rs - 4)
    rod = big.union(shank).union(small)
    rod = rod.cut(cq.Workplane("XY").circle(rb).extrude(wb, both=True)).cut(cq.Workplane("XY").center(L, 0).circle(rs).extrude(ws, both=True))
    return rod.val(), dict(L=L, rb=rb, rs=rs, area=area, depth=depth)


def mesh(solid, path_step, size):
    import gmsh
    solid.exportStep(str(path_step))
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.occ.importShapes(str(path_step)); gmsh.model.occ.synchronize()
    gmsh.option.setNumber("Mesh.CharacteristicLengthMax", size); gmsh.option.setNumber("Mesh.CharacteristicLengthMin", size * 0.4)
    gmsh.option.setNumber("Mesh.ElementOrder", 2); gmsh.option.setNumber("Mesh.Algorithm3D", 1)
    gmsh.model.mesh.generate(3)
    tags, xyz, _ = gmsh.model.mesh.getNodes()
    et, etags, enodes = gmsh.model.mesh.getElements(3)
    i = list(et).index(11)                                               # 10-node tetrahedra
    conn = np.array(enodes[i], dtype=np.int64).reshape(-1, 10)
    gmsh.finalize()
    nodes = np.zeros((int(tags.max()) + 1, 3)); nodes[tags.astype(int)] = xyz.reshape(-1, 3)
    used = np.unique(conn)
    return nodes, conn, used


def run_ccx(job, nodes, conn, used, fixed, loaded, force, E=114000.0, nu=0.34):
    """Linear static: `fixed` node ids clamped, `force` [N, 3-vector] spread over `loaded` node ids."""
    order = [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]                               # gmsh -> CalculiX C3D10 node order
    with open(job.with_suffix(".inp"), "w") as fh:
        fh.write("*NODE\n" + "".join(f"{n},{nodes[n,0]:.6f},{nodes[n,1]:.6f},{nodes[n,2]:.6f}\n" for n in used))
        fh.write("*ELEMENT, TYPE=C3D10, ELSET=ALL\n" + "".join(f"{k+1}," + ",".join(str(c[j]) for j in order) + "\n" for k, c in enumerate(conn)))
        fh.write("*NSET, NSET=FIX\n" + "".join(f"{n},\n" for n in fixed))
        fh.write(f"*MATERIAL, NAME=M\n*ELASTIC\n{E},{nu}\n*SOLID SECTION, ELSET=ALL, MATERIAL=M\n*BOUNDARY\nFIX,1,3\n*STEP\n*STATIC\n*CLOAD\n")
        for d in range(3):
            if abs(force[d]) > 0:
                fh.write("".join(f"{n},{d+1},{force[d] / len(loaded):.6f}\n" for n in loaded))
        fh.write("*EL PRINT, ELSET=ALL\nS\n*END STEP\n")
    subprocess.run(["ccx", job.name], cwd=job.parent, stdout=subprocess.DEVNULL, check=True, env={"OMP_NUM_THREADS": "2", "PATH": "/usr/bin:/bin"})
    vm = np.zeros(len(conn)); sx = np.zeros(len(conn)); cnt = np.zeros(len(conn))
    for line in open(job.with_suffix(".dat")):
        p = line.split()
        if len(p) == 8 and p[0].isdigit():
            k = int(p[0]) - 1
            s = [float(x) for x in p[2:]]
            vm[k] += math.sqrt(0.5 * ((s[0]-s[1])**2 + (s[1]-s[2])**2 + (s[2]-s[0])**2) + 3 * (s[3]**2 + s[4]**2 + s[5]**2)); sx[k] += s[0]; cnt[k] += 1
    return vm / np.maximum(cnt, 1), sx / np.maximum(cnt, 1)


def conrod(size=1.6):
    from .engine_design import design
    car, regs = load_car(), load_regs()
    ed, _ = design(car, regs)
    solid, g = conrod_solid(car)
    work = ROOT / "fe_runs"; work.mkdir(exist_ok=True)
    nodes, conn, used = mesh(solid, work / "conrod.step", size)
    xyz = nodes[used]
    r_big = np.hypot(xyz[:, 0], xyz[:, 1]); r_small = np.hypot(xyz[:, 0] - g["L"], xyz[:, 1])
    fixed = used[r_big < g["rb"] + 0.05]
    cen = nodes[conn[:, :4]].mean(1)
    shank = (cen[:, 0] > g["L"] * 0.40) & (cen[:, 0] < g["L"] * 0.60)
    f_comp = ed["piston"]["peak_gas_force_kN"] * 1e3 - 0.75 * ed["piston"]["inertia_force_kN"] * 1e3 * 0     # firing near TDC at low speed: gas load alone
    f_tens = ed["piston"]["inertia_force_kN"] * 1e3
    out = dict(elements=int(len(conn)), nodes=int(len(used)), mesh_size_mm=size, shank_area_mm2=g["area"])
    fields = {}
    for name, f, half in (("compression", -f_comp, xyz[:, 0] < g["L"]), ("tension", f_tens, xyz[:, 0] > g["L"])):
        loaded = used[(r_small < g["rs"] + 0.05) & half]                 # the pin bears on one half of the bore
        vm, sx = run_ccx(work / f"conrod_{name}", nodes, conn, used, fixed, loaded, np.array([f, 0, 0.0]))
        clear = (cen[:, 0] > g["rb"] + 14) & (cen[:, 0] < g["L"] - g["rs"] - 10)      # away from the load-introduction zones
        out[name] = dict(load_kN=f / 1e3, shank_axial_stress_MPa=float(sx[shank].mean()), hand_calc_MPa=float(f / g["area"]),
                         shank_von_mises_max_MPa=float(vm[shank].max()), peak_von_mises_clear_of_bores_MPa=float(vm[clear].max()), peak_von_mises_anywhere_MPa=float(vm.max()))
        fields[name] = vm
    amp = (abs(out["compression"]["shank_axial_stress_MPa"]) + abs(out["tension"]["shank_axial_stress_MPa"])) / 2
    out["shank_stress_amplitude_MPa"] = amp
    out["hand_calc_amplitude_MPa"] = ed["conrod"]["stress_amplitude_MPa"]
    out["allowable_MPa"] = car["engine_parts"]["allowables_MPa"]["rod_fatigue"]
    (ROOT / "results" / "fe_conrod.json").write_text(json.dumps(out, indent=1))
    # picture: element centroids coloured by von Mises, compression case
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 1, figsize=(13, 7.5), dpi=110)
    for ax, (name, title) in zip(axes, (("compression", f"Firing load: {abs(out['compression']['load_kN']):.0f} kN compression"), ("tension", f"Exhaust TDC inertia: {out['tension']['load_kN']:.0f} kN tension"))):
        o = np.argsort(np.abs(cen[:, 2]))[::-1]
        sc = ax.scatter(cen[o, 0], cen[o, 1], c=fields[name][o], s=7, cmap="turbo", vmin=0, vmax=np.percentile(fields[name], 99.5), linewidths=0)
        ax.set_aspect("equal"); ax.set_title(title, loc="left", fontsize=11); ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
        fig.colorbar(sc, ax=ax, label="von Mises stress [MPa]", fraction=0.03, pad=0.01)
    fig.suptitle(f"Connecting rod, Ti-6Al-4V, {len(conn):,} second-order tetrahedra (CalculiX)", x=0.01, ha="left", fontsize=13)
    fig.tight_layout(); fig.savefig(ROOT / "docs" / "img" / "fe_conrod.png", facecolor="white"); plt.close(fig)
    return out


if __name__ == "__main__":
    r = conrod()
    print(json.dumps(r, indent=1))
