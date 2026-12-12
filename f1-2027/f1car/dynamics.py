"""Four-wheel steady-state vehicle model: what the car can do at each speed.

Per-wheel vertical load = static + aero (with balance) +/- lateral and longitudinal
load transfer; tyre friction falls with load (load sensitivity), so load transfer
costs grip - which is why CoG height, track, roll-stiffness split and aero balance
all matter here, unlike in a point-mass model.

    python -m f1car.dynamics
"""
from dataclasses import dataclass, field
import numpy as np
from . import load_car, load_regs
from .massbudget import rollup
from .powertrain import Powertrain

RHO, G = 1.2, 9.81
VGRID = np.arange(8.0, 112.0, 2.0)


@dataclass
class Vehicle:
    car: dict = None
    regs: dict = None
    aero: dict = None            # {"corner": {ClA, CdA, balance_front}, "straight": {...}}; default: f1car.aero
    mu0: float = None
    fuel_cap: tuple = None       # (MJ/h cap, slope, offset) to model another season's fuel rule
    mass: float = None
    cog_height: float = None     # m, override

    def __post_init__(self):
        self.car, self.regs = self.car or load_car(), self.regs or load_regs()
        mb = rollup(self.car, self.regs)
        self.m = self.mass or mb["mass_running"]
        self.h = self.cog_height or mb["cog_height"] / 1e3
        self.L = mb["wheelbase"] / 1e3
        self.wf = mb["front_fraction"]
        w, rim = self.car["wheels"], self.regs["wheels"]
        self.tf = 2 * (w["front_origin_y"] + rim["front_rim_overall_width"]["value"] / 2) / 1e3
        self.tr = 2 * (w["rear_origin_y"] + rim["rear_rim_overall_width"]["value"] / 2) / 1e3
        t = self.car["tyres"]
        self.mu0 = self.mu0 or t["mu0"]
        self.ks, self.fz0 = t["load_sensitivity"], (t["fz0_front"], t["fz0_rear"])
        self.mux = t["mu_x_over_mu_y"]
        self.xi = self.car["chassis"]["roll_stiffness_front_share"]
        self.brake_eff = self.car["chassis"]["brake_efficiency"]
        if self.aero is None:
            from .aero import cfd_anchored
            self.aero, self.aero_source = cfd_anchored(self.car)
        regs = self.regs
        if self.fuel_cap:
            import copy
            regs = copy.deepcopy(regs)
            regs["power_unit"]["max_fuel_energy_flow_MJ_h"]["value"] = self.fuel_cap[0]
            regs["power_unit"]["fuel_flow_curve_below_10500rpm"].update(slope=self.fuel_cap[1], offset=self.fuel_cap[2])
        self.pt = Powertrain(self.car, regs)

    # --- tyres ---------------------------------------------------------------
    def mu(self, fz, axle):
        return self.mu0 * np.clip(1 - self.ks * (fz / self.fz0[axle] - 1), 0.55, 1.25)

    def axle_loads(self, v, mode):
        a = self.aero[mode]
        down = 0.5 * RHO * a["ClA"] * v * v
        return self.m * G * self.wf + down * a["balance_front"], self.m * G * (1 - self.wf) + down * (1 - a["balance_front"])

    def _lat_capacity(self, v, ay, mode):
        wf, wr = self.axle_loads(v, mode)
        moment = self.m * ay * self.h
        df, dr = moment * self.xi / self.tf, moment * (1 - self.xi) / self.tr
        if df > wf / 2:                                  # inside front wheel lifts: the rear axle takes the rest
            dr += (df - wf / 2) * self.tf / self.tr; df = wf / 2
        elif dr > wr / 2:
            df += (dr - wr / 2) * self.tr / self.tf; dr = wr / 2
        cap = []
        for w, d, ax in ((wf, df, 0), (wr, dr, 1)):
            fo, fi = w / 2 + d, max(w / 2 - d, 0.0)
            cap.append(self.mu(fo, ax) * fo + self.mu(fi, ax) * fi)
        return cap[0] / (self.m * self.wf), cap[1] / (self.m * (1 - self.wf))      # ay each axle can support

    def ay_max(self, v, mode="corner"):
        lo, hi = 0.0, 90.0
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            f, r = self._lat_capacity(v, mid, mode)
            lo, hi = (mid, hi) if min(f, r) >= mid else (lo, mid)
        f, r = self._lat_capacity(v, lo, mode)
        return lo, ("front" if f < r else "rear")

    def ax_drive_max(self, v, mode="corner"):
        _, wr = self.axle_loads(v, mode)
        ax = 10.0
        for _ in range(25):
            fz = wr + self.m * ax * self.h / self.L
            ax = self.mux * self.mu(fz / 2, 1) * fz / self.m
        return ax

    def ax_brake_max(self, v, mode="corner"):
        wf, wr = self.axle_loads(v, mode)
        a = 20.0
        for _ in range(25):
            ff, fr = wf + self.m * a * self.h / self.L, max(wr - self.m * a * self.h / self.L, 0.0)
            a = self.brake_eff * self.mux * (self.mu(ff / 2, 0) * ff + self.mu(fr / 2, 1) * fr) / self.m
        return a

    # --- tables for the lap simulator -------------------------------------------
    def limits(self):
        out = {"v": VGRID, "mass": self.m}
        for mode, tag in (("corner", "c"), ("straight", "s")):
            out[f"ay_{tag}"] = np.array([self.ay_max(v, mode)[0] for v in VGRID])
            out[f"axd_{tag}"] = np.array([self.ax_drive_max(v, mode) for v in VGRID])
            out[f"axb_{tag}"] = np.array([self.ax_brake_max(v, mode) for v in VGRID])
            out[f"CdA_{tag}"] = self.aero[mode]["CdA"]
        wp = [self.pt.wheel_power(v, 1e9) for v in VGRID]
        ice = [self.pt.wheel_power(v, 0)[0] for v in VGRID]
        out["p_ice_wheel"] = np.array(ice)                               # kW at the wheels, ICE only, best gear
        out["pk_cap"] = np.array([w[2] for w in wp])                     # MGU-K power its torque limit allows [kW]
        out["eta"] = self.pt.gearbox.eta
        return out


def design_vehicle(car=None, regs=None):
    """The car at its design-target aero: the envelope that sizes structure, gears and fasteners."""
    car = car or load_car()
    return Vehicle(car, regs, aero={m: dict(a) for m, a in car["design_target_aero"].items()})


def main():
    veh = Vehicle()
    print(f"mass {veh.m:.0f} kg, CoG height {veh.h * 1e3:.0f} mm, front weight {veh.wf:.3f}, tracks {veh.tf:.3f}/{veh.tr:.3f} m")
    print("aero:", {m: {k: round(x, 3) for k, x in a.items()} for m, a in veh.aero.items()})
    print(f"{'km/h':>5} {'ay max [g]':>10} {'limit':>6} {'drive [g]':>9} {'brake [g]':>9}")
    for kph in (80, 120, 160, 200, 250, 300):
        v = kph / 3.6
        ay, lim = veh.ay_max(v)
        print(f"{kph:5d} {ay / G:10.2f} {lim:>6} {veh.ax_drive_max(v) / G:9.2f} {veh.ax_brake_max(v) / G:9.2f}")


if __name__ == "__main__":
    main()
