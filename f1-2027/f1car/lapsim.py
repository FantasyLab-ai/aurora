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
    min_mass: float = 726 + 46 + 0.0


RULES_2026 = Rules("2026", 400, 350, 350, 4.0, taper=True)
RULES_2027 = Rules("2027", 420, 300, 375, 4.5)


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


def simulate(track, car, rules, v_cut=None, detail=False):
    """One flying lap. v_cut [m/s]: ERS deployment is switched off above this speed."""
    n, ds = len(track.s), track.s[1] - track.s[0]
    m = car.mass
    ClA = np.where(track.straight, car.ClA_s, car.ClA_c)
    CdA = np.where(track.straight, car.CdA_s, car.CdA_c)
    ak = np.abs(track.kappa)
    den = m * ak - 0.5 * RHO * car.mu * ClA
    vmax = np.where(den > 1e-9, np.sqrt(car.mu * m * G / np.maximum(den, 1e-9)), 120.0)
    vmax = np.minimum(vmax, 120.0)
    i0 = int(np.argmin(vmax))
    idx = (i0 + np.arange(n + 1)) % n

    def grip_left(v, i):
        N = m * G + 0.5 * RHO * ClA[i] * v * v
        ay = v * v * ak[i]
        r = min(1.0, m * ay / (car.mu * N))
        return N, np.sqrt(1.0 - r * r)

    def drive_force(v, i):
        pk = _ers_limit(v, rules) if (v_cut is None or v < v_cut) else 0.0
        P = (rules.ice_kw * car.power_scale + pk) * 1e3 * car.eta_drive
        return P / max(v, 5.0), pk

    vf = np.empty(n + 1); vf[0] = vmax[i0]
    pk_used = np.zeros(n + 1)
    for j in range(n):
        i = idx[j]; v = vf[j]
        N, e = grip_left(v, i)
        Fp, pk = drive_force(v, i)
        Ft = min(Fp, car.mu * N * car.rear_load_frac * e)
        pk_used[j] = pk * min(1.0, Ft / Fp)
        a = (Ft - 0.5 * RHO * CdA[i] * v * v) / m
        vf[j + 1] = min(np.sqrt(max(v * v + 2 * a * ds, 1.0)), vmax[idx[j + 1]])
    vb = np.empty(n + 1); vb[n] = vmax[i0]
    for j in range(n, 0, -1):
        i = idx[j]; v = vb[j]
        N, e = grip_left(v, i)
        a = (car.mu * N * e + 0.5 * RHO * CdA[i] * v * v) / m
        vb[j - 1] = min(np.sqrt(v * v + 2 * a * ds), vmax[idx[j - 1]])
    v = np.minimum(vf, vb)
    vm = 0.5 * (v[:-1] + v[1:])
    dt = ds / vm
    accel = vf[:-1] <= vb[:-1] + 1e-9                      # power/traction limited
    e_dep = float(np.sum(pk_used[:-1] * accel * dt)) / 1e3  # MJ, at the wheel side of the MGU-K
    # braking power available to the MGU-K
    dv2 = (v[1:] ** 2 - v[:-1] ** 2) / (2 * ds)
    drag = 0.5 * RHO * CdA[idx[:-1]] * vm**2
    Fbrake = np.maximum(-(m * dv2) - drag, 0.0) * (~accel)
    p_regen = np.minimum(Fbrake * vm * car.regen_frac / 1e3, rules.harvest_kw)
    e_harv = min(float(np.sum(p_regen * dt)) / 1e3 * 0.95, rules.recharge_MJ)
    res = dict(time=float(dt.sum()), e_deploy=e_dep, e_harvest=e_harv,
               e_avail=e_harv + rules.es_window_MJ, vmax_kph=float(v.max() * 3.6), vmin_kph=float(v.min() * 3.6))
    if detail:
        order = np.argsort(idx[:-1])
        res.update(s=track.s, v=vm[order], deploy_kw=(pk_used[:-1] * accel)[order])
    return res


def lap(track, car, rules, detail=False):
    """Energy-legal qualifying lap: clip deployment at top speed until the lap balances."""
    r = simulate(track, car, rules, detail=detail)
    if r["e_deploy"] <= r["e_avail"]:
        return {**r, "v_cut_kph": None}
    lo, hi = 20.0, 120.0
    for _ in range(14):
        mid = 0.5 * (lo + hi)
        r = simulate(track, car, rules, v_cut=mid)
        if r["e_deploy"] > r["e_avail"]:
            hi = mid
        else:
            lo = mid
    r = simulate(track, car, rules, v_cut=lo, detail=detail)
    return {**r, "v_cut_kph": lo * 3.6}


def sensitivities(track, car, rules):
    """Lap-time change [s] for standard perturbations - the currency for design trades."""
    base = lap(track, car, rules)["time"]
    d = lambda c, r=rules: lap(track, c, r)["time"] - base
    return {
        "+10 kg": d(replace(car, mass=car.mass + 10)),
        "+0.10 ClA (corner)": d(replace(car, ClA_c=car.ClA_c + 0.10)),
        "+0.05 CdA (both modes)": d(replace(car, CdA_c=car.CdA_c + 0.05, CdA_s=car.CdA_s + 0.05)),
        "+10 kW ICE": d(car, replace(rules, ice_kw=rules.ice_kw + 10)),
        "+1 % grip": d(replace(car, mu=car.mu * 1.01)),
    }
