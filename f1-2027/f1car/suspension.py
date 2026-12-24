"""Double-wishbone kinematics from hardpoints (the virtual K&C rig).

The upright is a rigid body located by the lower ball joint (on the lower wishbone
arc), the upper ball joint (on the upper wishbone arc) and the tie rod.  For each
lower-wishbone angle we solve the two closure equations and read off wheel-centre
travel, camber, toe, and the quantities Articles C10.2.6(b) and C10.3.1 limit.

    python -m f1car.suspension
"""
import math
import numpy as np
from scipy.optimize import brentq
from . import load_car, load_regs

unit = lambda v: v / np.linalg.norm(v)


def rot(p, a, b, ang):
    """Rotate point p about the axis a->b by ang (Rodrigues)."""
    k = unit(b - a); v = p - a
    return a + v * math.cos(ang) + np.cross(k, v) * math.sin(ang) + k * (k @ v) * (1 - math.cos(ang))


class Corner:
    def __init__(self, hp):
        g = lambda k: np.array(hp[k], float)
        self.lif, self.lir, self.uif, self.uir = g("lower_inner_front"), g("lower_inner_rear"), g("upper_inner_front"), g("upper_inner_rear")
        self.lo, self.uo, self.tri, self.tro, self.wc = g("lower_outer"), g("upper_outer"), g("tie_rod_inner"), g("tie_rod_outer"), g("wheel_centre")
        c = math.radians(hp["camber_deg"])
        self.axis = np.array([0.0, -math.cos(c), math.sin(c)])            # YW: towards the car centre, tilted by camber
        self.kp_len = np.linalg.norm(self.uo - self.lo)
        self.tr_len = np.linalg.norm(self.tro - self.tri)
        e3 = unit(self.uo - self.lo)
        e1 = unit((self.tro - self.lo) - ((self.tro - self.lo) @ e3) * e3)
        self.F0 = np.array([e1, np.cross(e3, e1), e3])
        self.loc = {k: self.F0 @ (p - self.lo) for k, p in (("tro", self.tro), ("wc", self.wc))}
        self.loc_axis = self.F0 @ self.axis
        self.loc_zw = self.F0 @ np.array([0.0, math.sin(c), math.cos(c)])  # ZW of the wheel coordinate system

    def _frame(self, lo, uo, psi):
        e3 = unit(uo - lo)
        r = unit(self.F0[0] - (self.F0[0] @ e3) * e3)
        e1 = r * math.cos(psi) + np.cross(e3, r) * math.sin(psi)
        return np.array([e1, np.cross(e3, e1), e3])

    def pose(self, theta, rack=0.0):
        """theta: lower wishbone rotation [rad]; rack: tie-rod inner point travel in +Y [mm]."""
        lo = rot(self.lo, self.lif, self.lir, theta)
        f = lambda phi: np.linalg.norm(rot(self.uo, self.uif, self.uir, phi) - lo) - self.kp_len
        uo = rot(self.uo, self.uif, self.uir, brentq(f, theta - 0.4, theta + 0.4))
        tri = self.tri + np.array([0, rack, 0.0])
        g = lambda psi: np.linalg.norm(lo + self._frame(lo, uo, psi).T @ self.loc["tro"] - tri) - self.tr_len
        F = self._frame(lo, uo, brentq(g, -0.9, 0.9))
        wc, ax, zw = lo + F.T @ self.loc["wc"], F.T @ self.loc_axis, F.T @ self.loc_zw
        return dict(wc=wc, lo=lo, uo=uo,
                    camber=math.degrees(math.atan2(ax[2], -ax[1])),
                    toe=math.degrees(math.atan2(ax[0], -ax[1])),            # positive = toe-in for the right wheel
                    zw_side_angle=math.degrees(math.atan2(zw[0], zw[2])))   # C10.3.1 angle (side view)

    def sweep(self, travel=25.0, n=11):
        z0 = self.pose(0.0)["wc"][2]
        th = lambda dz: brentq(lambda t: self.pose(t)["wc"][2] - z0 - dz, -0.3, 0.3)
        return [dict(travel=dz, **self.pose(th(dz))) for dz in np.linspace(-travel, travel, n)]

    def roll_centre(self, ground_z):
        """Front-view instant centre of the upright and the resulting roll-centre height above ground."""
        def line(outer, inner_f, inner_r):
            inner = 0.5 * (inner_f + inner_r)
            return outer[1:], inner[1:] - outer[1:]
        (p1, d1), (p2, d2) = line(self.uo, self.uif, self.uir), line(self.lo, self.lif, self.lir)
        t = np.linalg.solve(np.array([d1, -d2]).T, p2 - p1)
        ic = p1 + t[0] * d1
        cp = np.array([self.wc[1], ground_z])
        return float(cp[1] + (ic[1] - cp[1]) * (0 - cp[0]) / (ic[0] - cp[0]) - ground_z), ic

    def steer(self, wheel_deg):
        toe0 = self.pose(0.0)["toe"]
        rack = brentq(lambda r: self.pose(0.0, r)["toe"] - toe0 - wheel_deg, -32, 32)
        return rack, self.pose(0.0, rack)


def anti_dive_slope(car):
    """Side-view slope (tan) of the line from the front contact patch to the instant centre of the front wishbones.
    Positive = instant centre behind the axle and above the ground = anti-dive for outboard brakes.
    Anti-dive share = slope * wheelbase / CoG height * front share of brake force."""
    f = car["suspension"]["front"]
    def axis(a, b, o):                                       # wishbone inner axis slope dz/dx, carried through the outer joint
        m = (f[b][2] - f[a][2]) / (f[b][0] - f[a][0])
        return m, f[o][2] - m * f[o][0]
    (ml, cl), (mu, cu) = axis("lower_inner_front", "lower_inner_rear", "lower_outer"), axis("upper_inner_front", "upper_inner_rear", "upper_outer")
    if abs(ml - mu) < 1e-9:
        return ml
    x = (cu - cl) / (ml - mu); z = ml * x + cl
    ground = -car["wheels"]["front_ride_height"]
    return (z - ground) / (x - f["wheel_centre"][0])


def kc_report(car=None, regs=None, axle="front"):
    car, regs = car or load_car(), regs or load_regs()
    c = Corner(car["suspension"][axle])
    sw = c.sweep()
    tr = np.array([s["travel"] for s in sw])
    fit = lambda k: float(np.polyfit(tr, [s[k] for s in sw], 1)[0])
    side = np.array([s["zw_side_angle"] for s in sw])
    rc, _ = c.roll_centre(-car["wheels"][f"{axle}_ride_height"])
    z0 = c.pose(0.0)["wc"][2]
    steered = axle == "front"
    jack = max(abs(c.steer(a)[1]["wc"][2] - z0) for a in (-12, -6, 6, 12)) if steered else 0.0
    kp = unit(c.uo - c.lo)
    return dict(
        camber_gain_deg_per_mm=fit("camber"), bump_steer_deg_per_mm=fit("toe"),
        track_change_mm_per_mm=float(np.polyfit(tr, [s["wc"][1] for s in sw], 1)[0]),
        roll_centre_height_mm=rc,
        kingpin_inclination_deg=math.degrees(math.atan2(-kp[1], kp[2])), caster_deg=math.degrees(math.atan2(-kp[0], kp[2])),
        c10_3_1_deg_per_10mm=float(np.max(np.abs(np.diff(side) / np.diff(tr))) * 10),
        c10_2_6b_steer_height_mm=float(jack), rack_travel_for_12deg_mm=float(abs(c.steer(12)[0])) if steered else 0.0,
        outboard_zw_min=float(min(c.lo[2], c.uo[2], c.tro[2]) - c.wc[2]),
        outboard_y_min=float(min(c.lo[1], c.uo[1], c.tro[1])), wheel_origin_y=car["wheels"][f"{axle}_origin_y"])


def main():
    s = load_regs()["suspension"]
    rr = kc_report(axle="rear")
    print("REAR"); [print(f"{k:<30} {v:9.4f}") for k, v in rr.items()]
    print("C10.3.1 rear", "PASS" if rr["c10_3_1_deg_per_10mm"] <= 1 else "FAIL", " C10.3.4 rear", "PASS" if rr["outboard_zw_min"] >= s["rear_outboard_point_zw"]["min"] else "FAIL")
    print("FRONT")
    r = kc_report()
    for k, v in r.items():
        print(f"{k:<30} {v:9.4f}")
    print("\nC10.3.1  ZW side-view angle change  ", "PASS" if r["c10_3_1_deg_per_10mm"] <= s["max_camber_change_deg_per_10mm"]["value"] else "FAIL")
    print("C10.2.6b ride height change in steer", "PASS" if r["c10_2_6b_steer_height_mm"] <= s["max_steer_ride_height_change"]["value"] else "FAIL")
    print("C10.3.4  outboard points in the wheel", "PASS" if r["outboard_zw_min"] >= s["front_outboard_point_zw"]["min"] and r["outboard_y_min"] > r["wheel_origin_y"] else "FAIL")


if __name__ == "__main__":
    main()
