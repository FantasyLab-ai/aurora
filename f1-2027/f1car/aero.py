"""Low-order aerodynamic model of the whole car.

  * Front and rear wings: vortex-lattice method (horseshoe vortices on the camber
    surfaces of up to three elements, mirror-image ground plane).  Geometry is
    checked to lie inside RV-FW-PROFILES / RV-RW-PROFILES.
  * Underfloor: quasi-1D channel (continuity + Bernoulli, diffuser recovery
    efficiency, boundary-layer blockage), which is what makes downforce depend on
    ride height and rake.
  * Wheels, body and cooling: drag/lift coefficients from published open-wheel data.

This is concept-stage fidelity: it ranks designs and gives the right trends and
sensitivities.  It is not a substitute for RANS CFD or a wind tunnel (PLAN phase 3).

    python -m f1car.aero
"""
import math
import numpy as np
from . import load_car

RHO = 1.2


# ----------------------------------------------------------------------------- VLM
def _horseshoe(P, A, B):
    """Velocity at points P (M,3) per unit circulation of horseshoes with bound leg A->B (N,3)
    and trailing legs to +x infinity (Drela, Flight Vehicle Aerodynamics, eq. 6.33)."""
    a = P[:, None, :] - A[None]
    b = P[:, None, :] - B[None]
    na, nb = np.linalg.norm(a, axis=2), np.linalg.norm(b, axis=2)
    x = np.array([1.0, 0, 0])
    eps = 1e-9
    t1 = np.cross(a, b) / (na * nb + (a * b).sum(2) + eps)[..., None] * (1 / na + 1 / nb)[..., None]
    t2 = np.cross(a, x) / ((na - a[..., 0] + eps) * na)[..., None]
    t3 = np.cross(b, x) / ((nb - b[..., 0] + eps) * nb)[..., None]
    return (t1 + t2 - t3) / (4 * math.pi)


def element_grid(le_x, le_z, chord, inc_deg, camber, y, nc):
    """Camber surface of one element: arrays (nc+1, ns+1, 3).  Inverted wing: trailing edge up,
    camber bulging down (suction side faces the road).  le_x, le_z, inc_deg vary along the span."""
    xi = 0.5 * (1 - np.cos(np.linspace(0, math.pi, nc + 1)))[:, None]    # cosine spacing
    zc = -4 * camber * xi * (1 - xi)                                     # parabolic mean line
    a = np.radians(inc_deg)[None, :]
    X = le_x[None, :] + chord * (xi * np.cos(a) - zc * np.sin(a))
    Z = le_z[None, :] + chord * (xi * np.sin(a) + zc * np.cos(a))
    Y = np.broadcast_to(y[None, :], X.shape)
    return np.stack([X, Y, Z], axis=2)


def wing_elements(w, mode, x0, nc=6, ns=14):
    """Stack the elements of a wing: each flap starts above the previous trailing edge with the legal slot gap."""
    y = w["half_span"] * (1 - np.cos(np.linspace(0, math.pi / 2, ns + 1)))   # half span, clustered at the tip
    y = np.concatenate([-y[::-1][:-1], y])
    eta = np.abs(y) / w["half_span"]
    if "le_x_inboard" in w:                                             # front wing: swept leading edge (RS-FW-SECTION)
        le = x0 + w["le_x_inboard"] + np.maximum(np.abs(y) - 100, 0) * (225 / 600)
    else:
        le = x0 + w["le_x"] + 0 * y
    z = w["le_z"] + w.get("le_z_rise", 0.0) * eta                       # follows the floor of the legal volume
    grids = []
    for chord, inc, camber in w[mode]:
        if len(grids):                                                   # flaps: spanwise loading distribution
            root = w.get("root_incidence_scale", 1.0)                   # < 1 unloads the centre of the wing
            t = np.clip(eta / w.get("root_blend", 0.6), 0, 1)
            blend = root + (1 - root) * t * t * (3 - 2 * t)
            twist = inc * blend * (1 + (w.get("tip_incidence_scale", 1.0) - 1.0) * eta)
        else:
            twist = inc + 0 * eta
        g = element_grid(le, z, chord, twist, camber, y, nc)
        grids.append(g)
        le = g[-1, :, 0] - w["overlap"]
        z = g[-1, :, 2] + w["gap"]
    return grids


def solve_vlm(grids, ground_z, v=1.0):
    """Returns per-element force coefficients x area: (CxA drag, CzA) in m2, and moment arm data."""
    A, B, C, N, S, EID = [], [], [], [], [], []
    for k, g in enumerate(grids):
        g = g / 1e3
        q = g[:-1] + 0.25 * (g[1:] - g[:-1])                              # quarter-chord line of each panel row
        c = g[:-1] + 0.75 * (g[1:] - g[:-1])
        a, b = q[:, :-1], q[:, 1:]
        cp = 0.5 * (c[:, :-1] + c[:, 1:])
        d1, d2 = g[1:, 1:] - g[:-1, :-1], g[1:, :-1] - g[:-1, 1:]
        n = np.cross(d1, d2); area = 0.5 * np.linalg.norm(n, axis=2); n /= np.linalg.norm(n, axis=2)[..., None]
        A.append(a.reshape(-1, 3)); B.append(b.reshape(-1, 3)); C.append(cp.reshape(-1, 3)); N.append(n.reshape(-1, 3))
        S.append(area.ravel()); EID.append(np.full(area.size, k))
    A, B, C, N, S, EID = map(np.concatenate, (A, B, C, N, S, EID))
    mirror = np.array([1, 1, -1.0]); off = np.array([0, 0, 2 * ground_z / 1e3])
    Ai, Bi = A * mirror + off, B * mirror + off                           # image system: equal and opposite circulation

    def influence(P):
        return _horseshoe(P, A, B) - _horseshoe(P, Ai, Bi)

    aic = (influence(C) * N[:, None, :]).sum(2)
    gamma = np.linalg.solve(aic, -v * N[:, 0])
    mid = 0.5 * (A + B)
    vel = (influence(mid) * gamma[None, :, None]).sum(1) + np.array([v, 0, 0])
    F = RHO * np.cross(vel, B - A) * gamma[:, None]                        # Kutta-Joukowski on the bound legs
    q = 0.5 * RHO * v * v
    out = []
    for k in range(len(grids)):
        m = EID == k
        out.append(dict(CzA=F[m, 2].sum() / q, CxA_induced=F[m, 0].sum() / q, area=S[m].sum(),
                        x_cp=(F[m, 2] * mid[m, 0]).sum() / F[m, 2].sum() * 1e3))
    return out


def wing(car, which, mode, ride_height, viscous_lift=0.82, cd0=0.018):
    """Downforce area, drag area and centre of pressure of a wing.  viscous_lift: share of the
    inviscid load that survives boundary-layer decambering on a highly loaded multi-element wing."""
    w, d = car["wings"][which], car["datums"]
    x0 = 0.0 if which == "front" else d["XR"]
    grids = wing_elements(w, mode, x0)
    res = solve_vlm(grids, -ride_height)
    cza = sum(r["CzA"] for r in res) * viscous_lift                     # negative = downforce
    area = sum(r["area"] for r in res)
    cda = sum(r["CxA_induced"] for r in res) * viscous_lift**2 + cd0 * area * 2 * (1 + 0.6 * abs(cza) / area / 2)
    x_cp = sum(r["CzA"] * r["x_cp"] for r in res) / sum(r["CzA"] for r in res)
    return dict(ClA=-cza, CdA=cda, x_cp=x_cp, area=area, CL=-cza / area, grids=grids)


def wing_inside_volume(car, which, mode, margin=6.0):
    """Fraction of camber-surface points (offset +/- margin for thickness) inside the legal volume."""
    import cadquery as cq
    from .cad.refvol import build, both_sides
    rv = both_sides(build(car["datums"])["RV-FW-PROFILES" if which == "front" else "RV-RW-PROFILES"])
    x0 = 0.0 if which == "front" else car["datums"]["XR"]
    pts = np.concatenate([g.reshape(-1, 3) for g in wing_elements(car["wings"][which], mode, x0, nc=4, ns=6)])
    pts = pts[np.abs(pts[:, 1]) < car["wings"][which]["half_span"] - 1]
    inside = [rv.isInside(cq.Vector(*p)) and rv.isInside(cq.Vector(p[0], p[1], p[2] - margin)) for p in pts]
    return float(np.mean(inside))


# ----------------------------------------------------------------------------- floor
def floor(car, rh_front, rh_rear, cp_exit=-0.22, k_inlet=1.06, n=240):
    """Quasi-1D underfloor.  Returns downforce area, drag area, centre of pressure and the Cp distribution."""
    f, d = car["floor"], car["datums"]
    L = d["XR"]
    x = np.linspace(f["flat_start_x"], L + f["diffuser_exit_from_xr"], n)
    xd = L + f["diffuser_start_from_xr"]
    rh = rh_front + (rh_rear - rh_front) * x / L                          # ground clearance of the Z = 0 plane
    roof = np.where(x < xd, 0.0, f["diffuser_exit_height"] * (x - xd) / (x[-1] - xd))
    lead = f["inlet_height"] * np.clip(1 - (x - x[0]) / 250.0, 0, 1) ** 2  # floor leading-edge kick
    width = np.where(x < xd, f["width_flat"], f["width_diffuser"])
    blockage = 2.5e-3 * (x - x[0])                                        # displacement thickness on the floor (ground moves)
    h = (rh + roof + lead - blockage) / 1e3
    area = width * h
    flat = x <= xd
    a_ref = float(area[flat].mean())                                      # the diffuser pumps the whole flat floor
    ar = area[-1] / a_ref
    eta_d = float(np.clip(0.52 - 0.06 * max(ar - 3.6, 0), 0.15, 0.52))     # recovery falls once the diffuser is overloaded
    u_t2 = (1 - cp_exit) / (k_inlet - eta_d * (1 - 1 / ar**2))            # (u_floor / U)^2 at the reference section
    cp = np.empty(n)
    local = np.clip(a_ref / area[flat], 0.8, 1.2) ** 2                  # continuity, softened by flow in over the edges
    cp[flat] = 1 - k_inlet * u_t2 * local
    it = int(flat.sum()) - 1
    cp_t = 1 - k_inlet * u_t2
    s = (1 - (area[it] / area[it:]) ** 2) / (1 - (area[it] / area[-1]) ** 2)
    cp[it:] = cp_t + (cp_exit - cp_t) * s
    relief = 0.60                                                         # 3-D relief: edge inflow, tyre wakes, plank
    load = -cp * relief * width                                           # per metre, per unit q
    dx = np.gradient(x) / 1e3
    cla = float((load * dx).sum())
    x_cp = float((load * dx * x).sum() / (load * dx).sum())
    cda = 0.06 + 0.035 * cla * math.tan(math.radians(9))                  # skin friction + rearward-facing diffuser roof
    return dict(ClA=cla, CdA=cda, x_cp=x_cp, area_ratio=float(ar), eta_diffuser=eta_d, cp_min=float(cp.min()),
                throat_gap_mm=float(h[flat].min() * 1e3), x=x, cp=cp)


# ----------------------------------------------------------------------------- whole car
BLUFF = {  # CdA, ClA (positive = downforce) and x of action as a fraction of the wheelbase
    "front wheels + brake ducts": (0.22, -0.035, 0.0),
    "rear wheels": (0.24, -0.030, 1.0),
    "survival cell, halo, driver": (0.13, -0.02, 0.35),
    "sidepods, engine cover, cooling flow": (0.15, 0.05, 0.62),
    "suspension, mirrors, sundries": (0.06, 0.0, 0.5),
}


def car_aero(car=None, mode="corner", rh_front=None, rh_rear=None):
    car = car or load_car()
    w = car["wheels"]
    rf = w["front_ride_height"] if rh_front is None else rh_front
    rr = w["rear_ride_height"] if rh_rear is None else rh_rear
    L = car["datums"]["XR"]
    rh_at = lambda x: rf + (rr - rf) * x / L
    fw = wing(car, "front", mode, rh_at(-900))
    rw = wing(car, "rear", mode, rh_at(L + 400))
    fl = floor(car, rf, rr)
    if mode == "straight":                    # opening the rear flap also unloads the diffuser it helps to pump
        fl = dict(fl, ClA=fl["ClA"] * 0.90, CdA=fl["CdA"] * 0.90)
    parts = {"front wing": (fw["CdA"], fw["ClA"], fw["x_cp"] / L), "rear wing": (rw["CdA"], rw["ClA"], rw["x_cp"] / L),
             "floor + diffuser": (fl["CdA"], fl["ClA"], fl["x_cp"] / L), **BLUFF}
    cda = sum(p[0] for p in parts.values())
    cla = sum(p[1] for p in parts.values())
    rear_share = sum(p[1] * p[2] for p in parts.values()) / cla
    return dict(mode=mode, ClA=cla, CdA=cda, balance_front=1 - rear_share, efficiency=cla / cda, parts=parts,
                floor=fl, front_wing=fw, rear_wing=rw)


def cfd_anchored(car=None):
    """Aero numbers for the vehicle model: level and balance from the CFD run named in car.yaml
    (`aero_anchor`), ride-height and aero-mode trends from the low-order model.  Falls back to the
    low-order model alone when no CFD result is available."""
    import json
    from . import ROOT
    car = car or load_car()
    lo = {m: car_aero(car, m) for m in ("corner", "straight")}
    out = {m: {k: lo[m][k] for k in ("ClA", "CdA", "balance_front")} for m in lo}
    f = ROOT / "results" / f"cfd_{car.get('aero_anchor', '')}.json"
    if not f.exists():
        return out, None
    c = json.loads(f.read_text())
    t = c["components"]["total"]
    cda = t["CdA"] + c.get("skin_friction_CdA", 0.0)
    split = lambda a: (a["ClA"] * a["balance_front"], a["ClA"] * (1 - a["balance_front"]))     # front, rear axle load areas
    lf, lr = split(lo["corner"])
    kf, kr, kd = t["ClA_front_axle"] / lf, (t["ClA"] - t["ClA_front_axle"]) / lr, cda / lo["corner"]["CdA"]
    for m in out:
        f_, r_ = split(lo[m])
        f_, r_ = f_ * kf, r_ * kr
        tot = f_ + r_ if abs(f_ + r_) > 1e-6 else 1e-6
        out[m] = dict(ClA=tot, CdA=lo[m]["CdA"] * kd, balance_front=f_ / tot)
    info = dict(case=c["case"], front_scale=kf, rear_scale=kr, CdA_scale=kd)
    # Straight Mode from its own CFD run when there is one (`aero_anchor_straight`), instead of the low-order ratio
    fs = ROOT / "results" / f"cfd_{car.get('aero_anchor_straight', '')}.json"
    if fs.exists():
        s = json.loads(fs.read_text())
        ts = s["components"]["total"]
        out["straight"] = dict(ClA=ts["ClA"], CdA=ts["CdA"] + s.get("skin_friction_CdA", 0.0), balance_front=ts["ClA_front_axle"] / ts["ClA"])
        info["straight_case"] = s["case"]
    return out, info


def ride_height_map(car=None, fronts=(15, 25, 35, 45), rears=(35, 55, 75, 95)):
    car = car or load_car()
    return [(f, r, *(lambda a: (a["ClA"], a["balance_front"]))(car_aero(car, "corner", f, r))) for f in fronts for r in rears]


def main():
    car = load_car()
    for mode in ("corner", "straight"):
        a = car_aero(car, mode)
        print(f"\n{mode.upper()} MODE   ClA {a['ClA']:.2f}  CdA {a['CdA']:.2f}  L/D {a['efficiency']:.2f}  front balance {a['balance_front']:.3f}")
        for k, (cd, cl, x) in a["parts"].items():
            print(f"   {k:<38} ClA {cl:6.2f}   CdA {cd:5.2f}")
        print(f"   wings: front CL {a['front_wing']['CL']:.2f} on {a['front_wing']['area']:.2f} m2, rear CL {a['rear_wing']['CL']:.2f} on {a['rear_wing']['area']:.2f} m2")
        fl = a["floor"]
        print(f"   floor: area ratio {fl['area_ratio']:.2f}, diffuser recovery {fl['eta_diffuser']:.2f}, min Cp {fl['cp_min']:.2f}, throat gap {fl['throat_gap_mm']:.0f} mm")
    print("\nlegal-volume check (share of wing surface points inside the reference volume):")
    for which in ("front", "rear"):
        for mode in ("corner", "straight"):
            print(f"   {which} wing, {mode}: {wing_inside_volume(car, which, mode):.2f}")
    print("\nride-height map, corner mode (front rh, rear rh -> ClA, front balance):")
    for f, r, cla, bal in ride_height_map(car):
        print(f"   {f:3d} {r:3d}  {cla:5.2f}  {bal:.3f}")


if __name__ == "__main__":
    main()
