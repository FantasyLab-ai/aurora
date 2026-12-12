"""Master layout: regulation envelope + wheels + plank, exported as a STEP assembly.

    python -m f1car.cad.layout          -> out/aurora27_layout.step, docs/img/layout.png
"""
import cadquery as cq
from .. import load_car, load_regs, ROOT
from .refvol import build, both_sides

COLORS = {"FLOOR": (0.2, 0.5, 0.9), "FW": (0.9, 0.3, 0.2), "RW": (0.9, 0.3, 0.2), "NOSE": (0.9, 0.7, 0.1),
          "CH": (0.9, 0.7, 0.1), "EC": (0.3, 0.75, 0.4), "SIDEPOD": (0.3, 0.75, 0.4), "TAIL": (0.6, 0.4, 0.8),
          "PLANK": (0.5, 0.35, 0.2)}


def wheel(rim_w, rim_d, lip_d, tyre_od, y_in, x, z):
    """Tyre + rim as solids; wheel coordinate origin is the inboard rim plane on the axle."""
    tyre = cq.Solid.makeCylinder(tyre_od / 2, rim_w, cq.Vector(x, y_in, z), cq.Vector(0, 1, 0))
    bore = cq.Solid.makeCylinder(rim_d / 2, rim_w, cq.Vector(x, y_in, z), cq.Vector(0, 1, 0))
    rim = cq.Solid.makeCylinder(lip_d / 2, rim_w, cq.Vector(x, y_in, z), cq.Vector(0, 1, 0)).cut(
        cq.Solid.makeCylinder(rim_d / 2 - 12, rim_w - 30, cq.Vector(x, y_in + 30, z), cq.Vector(0, 1, 0)))
    return tyre.cut(bore), rim


def assembly():
    car, regs = load_car(), load_regs()
    d, w, wr, asm_ = car["datums"], car["wheels"], regs["wheels"], regs["assumptions"]
    asm = cq.Assembly(name=car["name"])
    for name, solid in build(d).items():
        key = next((k for k in COLORS if k in name), None)
        rgb = COLORS.get(key, (0.6, 0.6, 0.6))
        asm.add(both_sides(solid), name=name, color=cq.Color(*rgb, 1.0 if name == "RV-PLANK" else 0.35))
    corners = [("front", 0.0, w["front_origin_y"], wr["front_rim_overall_width"]["value"], asm_["tyre_od_front"]["value"], w["front_ride_height"]),
               ("rear", d["XR"], w["rear_origin_y"], wr["rear_rim_overall_width"]["value"], asm_["tyre_od_rear"]["value"], w["rear_ride_height"])]
    for axle, x, y, width, od, rh in corners:
        tyre, rim = wheel(width, wr["rim_diameter"]["value"], wr["rim_lip_external_dia"]["value"], od, y, x, od / 2 - rh)
        for side, s in (("R", tyre), ("L", tyre.mirror("XZ"))):
            asm.add(s, name=f"tyre_{axle}_{side}", color=cq.Color(0.08, 0.08, 0.08))
        for side, s in (("R", rim), ("L", rim.mirror("XZ"))):
            asm.add(s, name=f"rim_{axle}_{side}", color=cq.Color(0.7, 0.7, 0.72))
    return asm


def render(asm, path):
    """Shaded three-view drawing (matplotlib) of every named solid in the assembly."""
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    tris, cols = [], []
    for child in asm.children:
        shape = child.obj if isinstance(child.obj, cq.Shape) else child.obj.val()
        verts, faces = shape.tessellate(2.0, 0.3)
        v = np.array([p.toTuple() for p in verts])
        rgba = child.color.toTuple() if child.color else (0.6, 0.6, 0.6, 1)
        for f in faces:
            tris.append(v[list(f)]); cols.append(rgba[:3])
    tris, cols = np.array(tris), np.array(cols)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)

    def shade(light):
        k = 0.45 + 0.55 * np.abs(n @ (np.array(light) / np.linalg.norm(light)))
        return np.clip(cols * k[:, None], 0, 1)

    fig = plt.figure(figsize=(15, 11), dpi=110)
    ax = fig.add_axes([0.0, 0.40, 1.0, 0.62], projection="3d")
    ax.add_collection3d(Poly3DCollection(tris, facecolors=shade((-0.4, 0.5, 0.8)), edgecolors="none"))
    lo, hi = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0)
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(hi - lo, zoom=1.12); ax.view_init(elev=24, azim=-58); ax.set_axis_off()
    for rect, (i, j, depth, sign, title) in zip(
            ([0.04, 0.27, 0.92, 0.16], [0.04, 0.02, 0.92, 0.21]),
            ((0, 2, 1, -1, "side view (from the right), mm"), (0, 1, 2, 1, "plan view, mm"))):
        a2 = fig.add_axes(rect)
        order = np.argsort(sign * tris[:, :, depth].mean(1))
        light = (0.3, 1, 0.4) if depth == 1 else (0.3, 0.3, 1)
        a2.add_collection(PolyCollection(tris[order][:, :, [i, j]], facecolors=shade(light)[order], edgecolors="none"))
        a2.set_xlim(lo[i] - 60, hi[i] + 60); a2.set_ylim(lo[j] - 40, hi[j] + 40)
        a2.set_aspect("equal"); a2.set_title(title, fontsize=10, loc="left"); a2.tick_params(labelsize=8)
        a2.grid(True, lw=0.3, alpha=0.5)
    fig.savefig(path, facecolor="white"); plt.close(fig)


def main():
    out, img = ROOT / "out", ROOT / "docs" / "img"
    out.mkdir(exist_ok=True); img.mkdir(parents=True, exist_ok=True)
    asm = assembly()
    asm.export(str(out / "aurora27_layout.step"))
    bb = asm.toCompound().BoundingBox()
    print(f"overall: length {bb.xlen:.0f} mm (x {bb.xmin:.0f}..{bb.xmax:.0f}), width {bb.ylen:.0f} mm, top z {bb.zmax:.0f} mm")
    render(asm, img / "layout.png")
    print("wrote out/aurora27_layout.step and docs/img/layout.png")


if __name__ == "__main__":
    main()
