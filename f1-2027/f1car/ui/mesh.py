"""Tessellate every CAD part into one binary buffer for the 3D viewer (out/ui_mesh.json)."""
import base64, json
import numpy as np
from .. import ROOT


def build():
    from ..cad.parts import all_parts
    G = all_parts()
    pos, idx, parts, nv, ni = [], [], [], 0, 0
    for group, items in G.items():
        for name, (shape, colour) in items.items():
            tol = 0.5 if "wing_element" in name else (2.5 if group == "fasteners" else 1.5)
            verts, faces = shape.tessellate(tol, 0.35)
            if not faces:
                continue
            v = np.array([p.toTuple() for p in verts], dtype="<f4")
            f = np.array(faces, dtype="<u4")
            pos.append(v); idx.append(f)
            bb = shape.BoundingBox()
            parts.append(dict(name=name, group=group, colour=[round(c, 3) for c in colour], v0=nv, nv=len(v), i0=ni, ni=f.size,
                              size=[round(bb.xlen), round(bb.ylen), round(bb.zlen)], volume_cm3=round(shape.Volume() / 1e3, 1)))
            nv += len(v); ni += f.size
    P, I = np.concatenate(pos), np.concatenate(idx)
    (ROOT / "out").mkdir(exist_ok=True)
    data = base64.b64encode(P.tobytes() + I.tobytes()).decode()      # float32 xyz, then uint32 triangle indices
    (ROOT / "out" / "ui_mesh.json").write_text(json.dumps(dict(vertices=int(nv), indices=int(ni), parts=parts, data=data)))
    return nv, ni // 3, len(parts)


if __name__ == "__main__":
    print("%d vertices, %d triangles, %d parts -> out/ui_mesh.json" % build())
