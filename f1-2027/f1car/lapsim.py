"""Quasi-steady-state lap-time simulation with 2026/2027 energy rules.

Model (deliberately small - every term is something we can later replace with
a measured or CFD/FE-derived map):
  * point mass on a curvature profile, forward/backward integration
  * grip: constant mu, friction ellipse, aero load from ClA
  * active aero: Corner Mode / Straight Mode switched on track geometry
  * propulsion: ICE (fuel-energy-flow limited) + ERS-K, rear-axle traction limit
  * energy: deployment per lap <= ES window + recharge-per-lap limit actually
    harvested under braking; excess deployment is clipped at the highest speeds
"""
from dataclasses import dataclass, replace
from pathlib import Path
import numpy as np

RHO, G = 1.2, 9.81


@dataclass(frozen=True)
class Rules:
    name: str
    ice_kw: float
    deploy_kw: float
    harvest_kw: float
    es_window_MJ: float
    recharge_MJ: float = 8.5
    taper: bool = False          # 2026 C5.2.8: P = 1800 - 5 v[kph], zero at 345 kph
    fuel_cap: tuple = (3150, 0.284, 168)   # C5.2.3 cap [MJ/h] and C5.2.4 curve (slope, offset)


RULES_2026 = Rules("2026", 400, 350, 350, 4.0, taper=True, fuel_cap=(3000, 0.27, 165))
RULES_2027 = Rules("2027", 420, 300, 375, 4.5)
VG = np.arange(8.0, 112.0, 2.0)


@dataclass(frozen=True)
class Car:
    mass: float = 772 + 5         # qualifying minimum + ~5 kg fuel
    mu: float = 1.75
    ClA_c: float = 4.6
    CdA_c: float = 1.25
    ClA_s: float = 1.9
    CdA_s: float = 0.80
    rear_load_frac: float = 0.60  # share of vertical load on driven axle in traction
    eta_drive: float = 0.94
    regen_frac: float = 0.55      # share of braking power the rear axle can send to the MGU-K
    power_scale: float = 1.0

    def limits(self, rules):
        """Point-mass limits in the same tabular form the four-wheel Vehicle model produces."""
        q = 0.5 * RHO * VG * VG
        out = {"v": VG, "mass": self.mass, "eta": self.eta_drive}
        for tag, ClA, CdA in (("c", self.ClA_c, self.CdA_c), ("s", self.ClA_s, self.CdA_s)):
            a = self.mu * (G + q * ClA / self.mass)
            out.update({f"ay_{tag}": a, f"axd_{tag}": a * self.rear_load_frac, f"axb_{tag}": a, f"CdA_{tag}": CdA})
        out["p_ice_wheel"] = np.full(len(VG), rules.ice_kw * self.power_scale * self.eta_drive)
        out["pk_cap"] = np.full(len(VG), 1e9)
        return out


@dataclass
class Track:
    name: str
    s: np.ndarray
    kappa: np.ndarray
    straight: np.ndarray
    length: float = 0.0          # official (centreline) length [m]
    xy: np.ndarray = None        # driven line


def _resample(xyw, ds):
    seg = np.hypot(*(np.roll(xyw[:, :2], -1, 0) - xyw[:, :2]).T)
    L = seg.sum()
    s0 = np.concatenate([[0], np.cumsum(seg)])
    n = int(round(L / ds))
    s = np.arange(n) * (L / n)
    c = np.vstack([xyw, xyw[:1]])
    return np.column_stack([np.interp(s, s0, c[:, k]) for k in range(c.shape[1])])


def racing_line(xyw, margin=0.3, ds=5.0):
    """Minimum-curvature line inside the track limits (bounded linear least squares).

    xyw: centreline x, y and the free width to the right / left of it [m].
    margin: how close the car centreline may get to the track edge (0.3 m = a
    wheel fully on the kerb, which is how these cars are driven).
    The path is centre + alpha * normal; summed squared second differences of the
    path are linear in alpha, so this is a sparse bounded LSQ problem.
    """
    from scipy.optimize import lsq_linear
    from scipy.sparse import diags, eye, vstack

    c = _resample(xyw, ds)
    n = len(c)
    t = np.roll(c[:, :2], -1, 0) - np.roll(c[:, :2], 1, 0)
    t /= np.hypot(*t.T)[:, None]
    nrm = np.column_stack([t[:, 1], -t[:, 0]])                # points to the right
    D = (diags([1.0], [-1], (n, n)) + diags([1.0], [1], (n, n)) - 2 * eye(n)).tolil()
    D[0, n - 1] = D[n - 1, 0] = 1.0
    D = D.tocsr()
    A = vstack([D @ diags(nrm[:, 0]), D @ diags(nrm[:, 1])]).tocsr()
    b = -np.concatenate([D @ c[:, 0], D @ c[:, 1]])
    hi = np.maximum(c[:, 2] - margin, 0.05)
    lo = -np.maximum(c[:, 3] - margin, 0.05)
    alpha = lsq_linear(A, b, bounds=(lo, hi), max_iter=60, tol=1e-8).x
    return c[:, :2] + alpha[:, None] * nrm


def load_track(path, ds=4.0, smooth_m=14.0, straight_radius=900.0, min_straight=180.0, line="racing"):
    raw = np.loadtxt(path, delimiter=",", comments="#")[:, :4]
    centre_len = np.hypot(*(np.roll(raw[:, :2], -1, 0) - raw[:, :2]).T).sum()
    if line == "racing":                      # solved once, then cached next to the map
        cache = Path(path).with_suffix(".line.npy")
        if cache.exists():
            xy = np.load(cache)
        else:
            xy = racing_line(raw)
            np.save(cache, xy)
    else:
        xy = raw[:, :2]
    xy = _resample(xy, ds)
    n = len(xy)
    L = np.hypot(*(np.roll(xy, -1, 0) - xy).T).sum()
    s = np.arange(n) * (L / n)
    x, y = xy.T
    k = max(3, int(smooth_m / (L / n)) | 1)
    ker = np.hanning(k + 2)[1:-1]; ker /= ker.sum()
    sm = lambda a: np.convolve(np.concatenate([a[-k:], a, a[:k]]), ker, "same")[k:-k]
    x, y = sm(x), sm(y)
    d = lambda a: (np.roll(a, -1) - np.roll(a, 1)) / (2 * L / n)
    dx, dy = d(x), d(y)
    kappa = sm((dx * d(dy) - dy * d(dx)) / (dx**2 + dy**2) ** 1.5)
    st = np.abs(kappa) < 1.0 / straight_radius
    # keep only runs long enough to be a real activation zone (cyclic)
    out = np.zeros(n, bool)
    start = int(np.argmin(st)) if not st.all() else 0
    i = 0
    while i < n:
        j = i
        while j < n and st[(start + j) % n]:
            j += 1
        if j > i and (j - i) * (L / n) >= min_straight:
            out[(start + np.arange(i, j)) % n] = True
        i = max(j, i + 1)
    return Track(Path(path).stem, s, kappa, out, centre_len, np.column_stack([x, y]))


def _ers_limit(v, rules):
    p = rules.deploy_kw
    if rules.taper:
        kph = v * 3.6
        p = min(p, 1800 - 5 * kph) if kph < 340 else (min(p, 6900 - 20 * kph) if kph < 345 else 0.0)
    return max(p, 0.0)


def _limits(car, rules):
    if isinstance(car, dict):
        return car
    return car.limits(rules) if isinstance(car, Car) else car.limits()


def simulate(track, car, rules, v_cut=None, detail=False):
    """One flying lap.  car: Car (point mass), dynamics.Vehicle, or a limits table.
    v_cut [m/s]: ERS deployment is switched off above this speed."""
    lim = _limits(car, rules)
    n, ds = len(track.s), track.s[1] - track.s[0]
    m, eta = lim["mass"], lim["eta"]
    vg = lim["v"]; v0, dv, ng = float(vg[0]), float(vg[1] - vg[0]), len(vg)
    st = track.straight
    ak = np.abs(track.kappa)
    CdA = np.where(st, lim["CdA_s"], lim["CdA_c"])
    # corner speed: largest v with v^2 |kappa| <= ay_max(v)
    vmax = np.empty(n)
    for tag, mask in (("c", ~st), ("s", st)):
        f = lim[f"ay_{tag}"][None, :] - vg[None, :] ** 2 * ak[mask][:, None]
        ok = f >= 0
        j = ng - 1 - np.argmax(ok[:, ::-1], axis=1)                     # last feasible grid speed
        jj = np.minimum(j, ng - 2)
        rows = np.arange(len(j))
        f0, f1 = f[rows, jj], f[rows, jj + 1]
        root = vg[jj] + dv * np.where(f0 > f1, f0 / np.maximum(f0 - f1, 1e-12), 1.0)
        vmax[mask] = np.where(j >= ng - 1, 120.0, np.where(ok.any(1), root, vg[0]))
    vmax = np.minimum(vmax, 120.0)
    i0 = int(np.argmin(vmax))
    idx = ((i0 + np.arange(n + 1)) % n).tolist()
    T = {k: (lim[k + "_c"].tolist(), lim[k + "_s"].tolist()) for k in ("ay", "axd", "axb")}
    pice, pkcap = lim["p_ice_wheel"].tolist(), lim["pk_cap"].tolist()
    stl, akl, cdl, vml = st.tolist(), ak.tolist(), CdA.tolist(), vmax.tolist()

    def tab(t, v):
        k = (v - v0) / dv
        j = 0 if k < 0 else (ng - 2 if k > ng - 2 else int(k))
        return t[j] + (t[j + 1] - t[j]) * (k - j)

    sqrt = np.sqrt
    vf = [0.0] * (n + 1); vf[0] = vml[i0]
    pk_used = [0.0] * (n + 1)
    for j in range(n):
        i = idx[j]; v = vf[j]; s_ = stl[i]
        r = v * v * akl[i] / tab(T["ay"][s_], v)
        e = sqrt(1.0 - r * r) if r < 1.0 else 0.0
        pk = min(_ers_limit(v, rules), tab(pkcap, v)) if (v_cut is None or v < v_cut) else 0.0
        Fp = (tab(pice, v) + pk * eta) * 1e3 / max(v, 5.0)
        Fg = m * tab(T["axd"][s_], v) * e
        Ft = Fp if Fp < Fg else Fg
        pk_used[j] = pk * Ft / Fp
        a = (Ft - 0.5 * RHO * cdl[i] * v * v) / m
        v2 = v * v + 2 * a * ds
        vn = sqrt(v2) if v2 > 1.0 else 1.0
        vf[j + 1] = min(vn, vml[idx[j + 1]])
    vb = [0.0] * (n + 1); vb[n] = vml[i0]
    for j in range(n, 0, -1):
        i = idx[j]; v = vb[j]; s_ = stl[i]
        r = v * v * akl[i] / tab(T["ay"][s_], v)
        e = sqrt(1.0 - r * r) if r < 1.0 else 0.0
        a = tab(T["axb"][s_], v) * e + 0.5 * RHO * cdl[i] * v * v / m
        vb[j - 1] = min(sqrt(v * v + 2 * a * ds), vml[idx[j - 1]])
    vf, vb, pk_used = np.array(vf), np.array(vb), np.array(pk_used)
    v = np.minimum(vf, vb)
    vm = 0.5 * (v[:-1] + v[1:])
    dt = ds / vm
    accel = vf[:-1] <= vb[:-1] + 1e-9                      # power/traction limited
    e_dep = float(np.sum(pk_used[:-1] * accel * dt)) / 1e3  # MJ, electrical
    ix = np.array(idx[:-1])
    dv2 = (v[1:] ** 2 - v[:-1] ** 2) / (2 * ds)
    drag = 0.5 * RHO * CdA[ix] * vm**2
    Fbrake = np.maximum(-(m * dv2) - drag, 0.0) * (~accel)
    regen_frac = getattr(car, "regen_frac", 0.55)          # share of braking power on the driven axle
    p_regen = np.minimum(Fbrake * vm * regen_frac / 1e3, rules.harvest_kw)
    e_harv = min(float(np.sum(p_regen * dt)) / 1e3 * 0.95, rules.recharge_MJ)
    res = dict(time=float(dt.sum()), e_deploy=e_dep, e_harvest=e_harv,
               e_avail=e_harv + rules.es_window_MJ, vmax_kph=float(v.max() * 3.6), vmin_kph=float(v.min() * 3.6))
    if detail:
        order = np.argsort(ix)
        res.update(s=track.s, v=vm[order], deploy_kw=(pk_used[:-1] * accel)[order],
                   ax=(dv2)[order], ay=(vm**2 * ak[ix])[order])
    return res


def lap(track, car, rules, detail=False):
    """Energy-legal qualifying lap: clip deployment at top speed until the lap balances."""
    lim = _limits(car, rules)
    r = simulate(track, lim, rules, detail=detail)
    if r["e_deploy"] <= r["e_avail"]:
        return {**r, "v_cut_kph": None}
    lo, hi = 20.0, 120.0
    for _ in range(11):
        mid = 0.5 * (lo + hi)
        r = simulate(track, lim, rules, v_cut=mid)
        if r["e_deploy"] > r["e_avail"]:
            hi = mid
        else:
            lo = mid
    r = simulate(track, lim, rules, v_cut=lo, detail=detail)
    return {**r, "v_cut_kph": lo * 3.6}


def sensitivities(track, car, rules):
    """Lap-time change [s] for standard perturbations of a point-mass Car."""
    base = lap(track, car, rules)["time"]
    d = lambda c, r=rules: lap(track, c, r)["time"] - base
    return {
        "+10 kg": d(replace(car, mass=car.mass + 10)),
        "+0.10 ClA (corner)": d(replace(car, ClA_c=car.ClA_c + 0.10)),
        "+0.05 CdA (both modes)": d(replace(car, CdA_c=car.CdA_c + 0.05, CdA_s=car.CdA_s + 0.05)),
        "+10 kW ICE": d(car, replace(rules, ice_kw=rules.ice_kw + 10)),
        "+1 % grip": d(replace(car, mu=car.mu * 1.01)),
    }
