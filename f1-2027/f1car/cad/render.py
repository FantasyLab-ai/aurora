"""Shaded renders of CAD parts without a GPU: tessellate, project, depth-sort, draw."""
import math
import numpy as np


def _tess(shape, tol=1.5):
    verts, faces = shape.tessellate(tol, 0.35)
    v = np.array([p.toTuple() for p in verts])
    return v[np.array(faces)] if len(faces) else np.zeros((0, 3, 3))


def render(parts, path, views=(("iso", -58, 22),), size=(16, 9), dpi=120, title=None, zoom_to=None):
    """parts: iterable of (shape, rgb).  views: (label, azimuth_deg, elevation_deg); the camera looks at the car
    from that direction with Z up.  Triangles are drawn back to front (painter's algorithm)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection

    tris, cols = [], []
    for shape, rgb in parts:
        t = _tess(shape)
        tris.append(t); cols.append(np.tile(np.array(rgb[:3], float), (len(t), 1)))
    tris, cols = np.concatenate(tris), np.concatenate(cols)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    fig, axes = plt.subplots(1, len(views), figsize=size, dpi=dpi, squeeze=False)
    for ax, (label, az, el) in zip(axes[0], views):
        a, e = math.radians(az), math.radians(el)
        fwd = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])   # from scene to camera
        right = np.cross([0, 0, 1.0], fwd); right /= np.linalg.norm(right)
        up = np.cross(fwd, right)
        P = np.stack([tris @ right, tris @ up], axis=2)
        depth = (tris @ fwd).mean(1)
        order = np.argsort(depth)
        light = fwd * 0.6 + up * 0.7 + right * 0.35; light /= np.linalg.norm(light)
        k = 0.38 + 0.62 * np.abs(n @ light)
        ax.add_collection(PolyCollection(P[order], facecolors=np.clip(cols * k[:, None], 0, 1)[order], edgecolors="none", antialiaseds=False))
        pts = P.reshape(-1, 2)
        lo, hi = (pts.min(0), pts.max(0)) if zoom_to is None else zoom_to
        pad = 0.03 * (hi - lo).max()
        ax.set_xlim(lo[0] - pad, hi[0] + pad); ax.set_ylim(lo[1] - pad, hi[1] + pad)
        ax.set_aspect("equal"); ax.set_axis_off(); ax.set_title(label, fontsize=11, loc="left")
    if title:
        fig.suptitle(title, fontsize=13, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, facecolor="white"); plt.close(fig)
