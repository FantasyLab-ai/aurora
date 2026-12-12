"""Power unit and transmission model, built up from the regulated geometry.

Engine: 1.6 l 90-degree V6, bore 80 mm (C5.4.1), single turbo (C5.3.1), no MGU-H.
Because fuel ENERGY flow is capped (C5.2.3/4), power = fuel power x brake efficiency;
the model therefore builds brake efficiency from an ideal cycle, combustion losses,
the turbocharger energy balance (pumping work) and mechanical friction.

    python -m f1car.powertrain
"""
from dataclasses import dataclass
from functools import cached_property
import math
import numpy as np
from . import load_car, load_regs

R_AIR, CP_AIR, CP_EXH, G_AIR, G_EXH = 287.0, 1005.0, 1150.0, 1.40, 1.33
P_AMB, T_AMB = 1.0e5, 298.0


class Engine:
    def __init__(self, car=None, regs=None):
        car, regs = car or load_car(), regs or load_regs()
        self.e, self.pu = car["engine"], regs["power_unit"]
        self.bore = self.pu["bore"]["value"] / 1e3
        self.vd = self.e["displacement_cc"] * 1e-6
        self.stroke = self.vd / 6 / (math.pi / 4 * self.bore**2)
        self.rod = self.e["conrod_length"] / 1e3
        self.cr = self.e["compression_ratio"]

    # --- fuel and air -------------------------------------------------------
    def fuel_energy_flow(self, rpm):
        c = self.pu["fuel_flow_curve_below_10500rpm"]
        return min(self.pu["max_fuel_energy_flow_MJ_h"]["value"], c["slope"] * rpm + c["offset"]) * 1e6 / 3600   # W

    def state(self, rpm):
        """Full-load operating point at a given crank speed."""
        e = self.e
        q = self.fuel_energy_flow(rpm)
        mf = q / (e["fuel_lhv_MJ_kg"] * 1e6)
        ma = mf * e["lambda"] * e["stoich_afr"]
        cycles = rpm / 120.0                                            # per cylinder set, per second
        rho_man = ma / (e["vol_eff"] * self.vd * cycles)
        p_man = rho_man * R_AIR * e["charge_temp_K"]
        pr = p_man / (P_AMB * 0.98) * 1.04                              # intake loss, charge-cooler loss
        w_c = ma * CP_AIR * T_AMB * (pr ** ((G_AIR - 1) / G_AIR) - 1) / e["eta_compressor"]
        # turbine expansion ratio that balances the compressor (single shaft, C5.3.1)
        k = w_c / 0.98 / ((ma + mf) * CP_EXH * e["exhaust_temp_K"] * e["eta_turbine"])
        er = (1 - k) ** (-G_EXH / (G_EXH - 1)) if k < 1 else float("inf")
        p_exh = er * P_AMB * 1.05
        # efficiencies
        gamma = 1.40 - 0.085 / e["lambda"] - 0.04                      # lean mixtures keep gamma up
        eta_ideal = 1 - self.cr ** (1 - gamma)
        w_ind = q * eta_ideal * (1 - e["combustion_loss"])
        w_pump = (p_man - p_exh) * self.vd * cycles                    # positive when boost exceeds back-pressure
        sp = 2 * self.stroke * rpm / 60                                 # mean piston speed
        p_comp = p_man * self.cr**1.32
        p_max = p_comp * 1.9                                            # lean, knock-limited phasing
        fmep = (0.55 + 0.004 * p_max / 1e5 + 0.055 * sp + 0.0012 * sp**2) * 1e5   # Chen-Flynn form
        w_fric = fmep * self.vd * cycles
        p_b = w_ind + w_pump - w_fric
        return dict(rpm=rpm, fuel_kW=q / 1e3, fuel_kg_h=mf * 3600, air_kg_s=ma, boost_barA=p_man / 1e5, pr=pr,
                    compressor_kW=w_c / 1e3, turbine_er=er, exhaust_barA=p_exh / 1e5, eta_ideal=eta_ideal,
                    indicated_kW=w_ind / 1e3, pumping_kW=w_pump / 1e3, friction_kW=w_fric / 1e3, power_kW=p_b / 1e3,
                    bte=p_b / q, torque_Nm=p_b / (rpm * 2 * math.pi / 60), bmep_bar=p_b / (self.vd * cycles) / 1e5,
                    piston_speed=sp, p_max_bar=p_max / 1e5)

    def power(self, rpm):
        return self.state(rpm)["power_kW"]

    # --- cranktrain loads ----------------------------------------------------
    def cranktrain(self, rpm):
        e = self.e
        r, w = self.stroke / 2, rpm * 2 * math.pi / 60
        a_tdc = r * w * w * (1 + r / self.rod)
        m_rec = (e["piston_mass_g"] + e["conrod_mass_g"] / 3) / 1e3
        f_inertia = m_rec * a_tdc
        area = math.pi / 4 * self.bore**2
        f_gas = self.state(rpm)["p_max_bar"] * 1e5 * area
        proj = e["crankpin_dia"] * e["crankpin_width"] / 1e6
        return dict(rod_ratio=self.rod / r / 2, piston_accel_g=a_tdc / 9.81, inertia_kN=f_inertia / 1e3, gas_kN=f_gas / 1e3,
                    pin_load_firing_kN=(f_gas - f_inertia) / 1e3, pin_load_exhaust_tdc_kN=f_inertia / 1e3,
                    crankpin_pressure_MPa=(f_gas - f_inertia) / proj / 1e6)


class MGUK:
    def __init__(self, regs=None):
        pu = (regs or load_regs())["power_unit"]
        self.t_max, self.p_deploy, self.p_harvest = pu["mgu_k_max_torque_Nm"]["value"], pu["ers_k_deploy_normal"]["value"], pu["ers_k_max_abs_power"]["value"]

    def power(self, rpm, limit_kw=None):
        return min(limit_kw or self.p_deploy, self.t_max * rpm * 2 * math.pi / 60 / 1e3)   # C5.2.11 torque cap


class Gearbox:
    def __init__(self, car=None):
        g = (car or load_car())["gearbox"]
        self.g = g
        back = math.prod(b / a for a, b in g["bevel_and_final"])
        self.ratios = [b / a * back for a, b in g["pairs"]]
        self.r, self.eta = g["tyre_radius_loaded"], g["efficiency"]

    def checks(self):
        g = self.g
        a = [0.5 * g["module"] * (z1 + z2) for z1, z2 in g["pairs"]]
        fd = g["bevel_and_final"][1]
        return dict(n_ratios=len(self.ratios), centre_distances=a, final_drive_tip_dia=g["final_drive_module"] * (fd[1] + 2),
                    steps=[self.ratios[i] / self.ratios[i + 1] for i in range(7)])

    def speed(self, rpm, gear):
        return rpm * 2 * math.pi / 60 / self.ratios[gear] * self.r


class Powertrain:
    """ICE + MGU-K through the gearbox: what the rear wheels can be given at each road speed."""

    def __init__(self, car=None, regs=None, fuel_scale=1.0):
        self.engine, self.mguk, self.gearbox = Engine(car, regs), MGUK(regs), Gearbox(car)
        self.rev_limit = self.engine.e["rev_limit"]
        self._rpm = np.arange(4000, self.rev_limit + 1, 100.0)
        self._pice = np.array([self.engine.power(n) for n in self._rpm]) * fuel_scale

    def wheel_power(self, v, ers_kw):
        """Best-gear wheel power [kW] at speed v [m/s] with a given ERS allowance; also the gear and the ICE share."""
        best = (0.0, 0, 0.0)
        for gi, ratio in enumerate(self.gearbox.ratios):
            rpm = v / self.gearbox.r * ratio * 60 / (2 * math.pi)
            if rpm > self.rev_limit:
                continue
            rpm_c = max(rpm, self._rpm[0])                               # clutch slip / launch below the map
            p_ice = float(np.interp(rpm_c, self._rpm, self._pice))
            p_k = self.mguk.power(rpm_c, ers_kw) if ers_kw > 0 else 0.0
            p = (p_ice + p_k) * self.gearbox.eta
            if p > best[0]:
                best = (p, gi + 1, p_k)
        return best

    @cached_property
    def top_speed_geared(self):
        return self.gearbox.speed(self.rev_limit, 7)


def main():
    eng, gb = Engine(), Gearbox()
    print(f"bore x stroke {eng.bore * 1e3:.1f} x {eng.stroke * 1e3:.2f} mm, rod {eng.rod * 1e3:.0f} mm, CR {eng.cr}")
    print(f"{'rpm':>6} {'fuel kW':>8} {'boost':>6} {'ER':>5} {'ind':>6} {'pump':>6} {'fric':>6} {'kW':>6} {'BTE':>6} {'Nm':>5} {'BMEP':>5} {'Sp':>5}")
    for n in (6000, 8000, 9500, 10500, 11500, 12500):
        s = eng.state(n)
        print(f"{n:6d} {s['fuel_kW']:8.0f} {s['boost_barA']:6.2f} {s['turbine_er']:5.2f} {s['indicated_kW']:6.0f} {s['pumping_kW']:6.1f} "
              f"{s['friction_kW']:6.1f} {s['power_kW']:6.0f} {s['bte']:6.3f} {s['torque_Nm']:5.0f} {s['bmep_bar']:5.1f} {s['piston_speed']:5.1f}")
    c = eng.cranktrain(12500)
    print("cranktrain at 12500 rpm:", {k: round(v, 1) for k, v in c.items()})
    print("overall ratios:", [round(r, 2) for r in gb.ratios])
    print("speed at rev limit [km/h]:", [round(gb.speed(eng.e['rev_limit'], g) * 3.6) for g in range(8)])
    print("gearbox:", {k: (round(v, 1) if isinstance(v, float) else [round(x, 3) for x in v] if isinstance(v, list) else v) for k, v in gb.checks().items()})
    pt = Powertrain()
    for kph in (60, 100, 150, 200, 250, 300, 340):
        p, g, pk = pt.wheel_power(kph / 3.6, 300)
        print(f"  {kph:3d} km/h: gear {g}, wheel power {p:5.0f} kW (ERS {pk:3.0f})")


if __name__ == "__main__":
    main()
