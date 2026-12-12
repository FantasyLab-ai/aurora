"""Suspension member loads and gear tooth stresses: the numbers that size the hardware.

Each upright is held by six links (C10.3.2): two legs per wishbone, the tie rod (toe link at
the rear) and the push/pull rod.  Six links, six equilibrium equations: for a given
contact-patch force the link forces follow from one 6 x 6 solve.  Load cases come from the
four-wheel vehicle model at its grip limits.

    python -m f1car.loads
"""
import math
import numpy as np
from . import load_car, load_regs
from .dynamics import Vehicle, G, design_vehicle
from .fasteners import Screw
from .powertrain import Engine, Gearbox, MGUK

LINKS = [("lower wishbone front leg", "lower_outer", "lower_inner_front", "wishbone_tube"),
         ("lower wishbone rear leg", "lower_outer", "lower_inner_rear", "wishbone_tube"),
         ("upper wishbone front leg", "upper_outer", "upper_inner_front", "wishbone_tube"),
         ("upper wishbone rear leg", "upper_outer", "upper_inner_rear", "wishbone_tube"),
         ("tie rod / toe link", "tie_rod_outer", "tie_rod_inner", "rod_tube"),
         ("push / pull rod", "pushrod_outer", "pushrod_inner", "rod_tube")]


def link_forces(hp, contact, force):
    """Axial force in each link [N], tension positive, for a force [N] applied at the contact patch [mm]."""
    wc = np.array(hp["wheel_centre"], float)
    A = np.zeros((6, 6)); L = []
    for j, (_, o, i, _) in enumerate(LINKS):
        po, pi = np.array(hp[o], float), np.array(hp[i], float)
        u = (pi - po) / np.linalg.norm(pi - po)              # a link in tension pulls the upright towards the chassis
        A[:3, j], A[3:, j] = u, np.cross(po - wc, u)
        L.append(np.linalg.norm(pi - po))
    b = -np.concatenate([force, np.cross(np.array(contact, float) - wc, force)])
    return np.linalg.solve(A, b), np.array(L)


def load_cases(veh, axle):
    """Limit loads at one wheel [N] in the car frame (x rearwards, y to the right, z up), right-hand wheel."""
    cases, m, h = {}, veh.m, veh.h
    for kph in (120, 250):
        v = kph / 3.6
        ay, _ = veh.ay_max(v)
        wf, wr = veh.axle_loads(v, "corner")
        w, share, t, ax_i = (wf, veh.xi, veh.tf, 0) if axle == "front" else (wr, 1 - veh.xi, veh.tr, 1)
        fz = w / 2 + m * ay * h * share / t                   # outside wheel (car turning left, right wheel loaded)
        fy = veh.mu(fz, ax_i) * fz
        cases[f"cornering {kph} km/h"] = np.array([0.0, -fy, fz])      # road pushes the tyre towards the corner centre
    v = 300 / 3.6
    a = veh.ax_brake_max(v)
    wf, wr = veh.axle_loads(v, "corner")
    fz = (wf + m * a * h / veh.L) / 2 if axle == "front" else max(wr - m * a * h / veh.L, 0) / 2
    cases["braking 300 km/h"] = np.array([veh.mux * veh.mu(fz, 0 if axle == "front" else 1) * fz, 0.0, fz])
    if axle == "rear":
        v = 100 / 3.6
        ax = veh.ax_drive_max(v)
        _, wr = veh.axle_loads(v, "corner")
        fz = (wr + m * ax * h / veh.L) / 2
        cases["traction 100 km/h"] = np.array([-m * ax / 2, 0.0, fz])
    return cases


def suspension(car=None, regs=None):
    car, regs = car or load_car(), regs or load_regs()
    veh, st = design_vehicle(car, regs), car["structures"]
    lf, bolt = st["load_factor"], Screw(st["link_bolt"], 40)
    rows, checks = [], []
    for axle in ("front", "rear"):
        hp = car["suspension"][axle]
        wc = hp["wheel_centre"]
        rh = car["wheels"][f"{axle}_ride_height"]
        contact = [wc[0], wc[1], -rh]
        env = {n: [0.0, 0.0, ""] for n, *_ in LINKS}
        for cname, F in load_cases(veh, axle).items():
            f, L = link_forces(hp, contact, F * lf)
            for (n, *_), fi in zip(LINKS, f):
                if fi > env[n][0]: env[n][0] = fi
                if fi < env[n][1]: env[n][1], env[n][2] = fi, cname
        for (n, _, _, tube), Li in zip(LINKS, L):
            t = st[tube]
            area = math.pi / 4 * (t["od"] ** 2 - (t["od"] - 2 * t["wall"]) ** 2)
            inertia = math.pi / 64 * (t["od"] ** 4 - (t["od"] - 2 * t["wall"]) ** 4)
            ten, comp = env[n][0], -env[n][1]
            stress = max(ten, comp) / area
            euler = math.pi**2 * t["E_GPa"] * 1e3 * inertia / Li**2
            rf_b = euler / comp if comp > 1 else float("inf")
            rf_bolt = 2 * bolt.shear_capacity() / max(ten, comp)
            rows.append(dict(axle=axle, link=n, length_mm=Li, tension_kN=ten / 1e3, compression_kN=comp / 1e3, worst_case=env[n][2],
                             stress_MPa=stress, rf_stress=t["allowable_MPa"] / stress, rf_buckling=rf_b, rf_bolt=rf_bolt))
        worst = lambda k: min(r[k] for r in rows if r["axle"] == axle)
        checks += [(f"{axle.capitalize()} suspension links: stress reserve at {lf} x limit load", worst("rf_stress") >= 1, f"lowest {worst('rf_stress'):.2f}"),
                   (f"{axle.capitalize()} suspension links: buckling reserve", worst("rf_buckling") >= 1.5, f"lowest {worst('rf_buckling'):.2f}"),
                   (f"{axle.capitalize()} clevis bolts ({bolt.size}, double shear)", worst("rf_bolt") >= 1.5, f"lowest {worst('rf_bolt'):.2f}")]
    return rows, checks


def gears(car=None, regs=None):
    """Lewis bending and Hertz contact stress of each forward gear pair at peak input torque."""
    car, regs = car or load_car(), regs or load_regs()
    g, gs = car["gearbox"], car["structures"]["gear"]
    eng, gb, veh = Engine(car, regs), Gearbox(car), design_vehicle(car, regs)
    t_pu = max(eng.state(n)["torque_Nm"] for n in (6000, 8000, 10500)) + MGUK(regs).t_max
    m, b = g["module"], gs["face_width"]
    rows = []
    for i, (z1, z2) in enumerate(g["pairs"]):
        # the tyres cannot transmit full torque in the low gears: use the traction limit at the top of the gear
        v = gb.speed(eng.e["rev_limit"], i)
        t_trac = veh.m * veh.ax_drive_max(v, "corner") * gb.r / (gb.ratios[i] * gb.eta)
        torque = min(t_pu, t_trac) * 1.25                                # 25 % torsional ripple
        d1 = m * z1
        ft = 2 * torque * 1e3 / d1
        y = 0.484 - 2.87 / z1                                           # Lewis form factor, 20 deg full depth
        sb = ft / (b * m * y)
        ratio = z2 / z1
        sc = 191 * math.sqrt(ft / (b * d1) * (ratio + 1) / ratio / (math.sin(math.radians(20)) * math.cos(math.radians(20)) / 2))   # steel on steel
        mass = math.pi / 4 * ((m * z1) ** 2 + (m * z2) ** 2) * b * gs["density"] * 1e-9 * 0.80             # webbed blanks
        rows.append(dict(gear=i + 1, teeth=f"{z1}/{z2}", limited_by="traction" if t_trac < t_pu else "power unit", design_torque_Nm=torque,
                         tangential_kN=ft / 1e3, bending_MPa=sb, contact_MPa=sc, pair_mass_g=mass * 1e3))
    torque = t_pu * 1.25
    stack = 7 * g["pair_pitch"] + b
    tr = regs["transmission"]
    checks = [("Gear tooth bending stress", max(r["bending_MPa"] for r in rows) <= gs["allowable_bending_MPa"], f"max {max(r['bending_MPa'] for r in rows):.0f} MPa (allowable {gs['allowable_bending_MPa']})"),
              ("Gear contact stress", max(r["contact_MPa"] for r in rows) <= gs["allowable_contact_MPa"], f"max {max(r['contact_MPa'] for r in rows):.0f} MPa (allowable {gs['allowable_contact_MPa']})"),
              ("Gear pair width at least 12 mm (C9.6.3a)", b >= tr["min_gear_pair_width"]["value"], f"{b} mm"),
              ("Gear pair mass at least 600 g (C9.6.3b)", min(r["pair_mass_g"] for r in rows) >= tr["min_gear_pair_mass_g"]["value"], f"lightest {min(r['pair_mass_g'] for r in rows):.0f} g"),
              ("Gear stack length at least 175 mm (C9.5.1)", stack >= tr["min_gear_stack_length"]["value"], f"{stack:.0f} mm")]
    return dict(input_torque_Nm=torque, pairs=rows), checks


def main():
    rows, checks = suspension()
    print(f"{'axle':<6}{'link':<28}{'L mm':>6}{'tens kN':>9}{'comp kN':>9}{'MPa':>7}{'RF':>6}{'RF buck':>8}{'RF bolt':>8}  worst compression case")
    for r in rows:
        print(f"{r['axle']:<6}{r['link']:<28}{r['length_mm']:6.0f}{r['tension_kN']:9.1f}{r['compression_kN']:9.1f}{r['stress_MPa']:7.0f}{r['rf_stress']:6.2f}{min(r['rf_buckling'], 99):8.2f}{r['rf_bolt']:8.2f}  {r['worst_case']}")
    g, gchecks = gears()
    print(f"\ngearbox input torque {g['input_torque_Nm']:.0f} N m")
    for r in g["pairs"]:
        print(f"  gear {r['gear']} {r['teeth']:>6} ({r['limited_by']:<10} {r['design_torque_Nm']:5.0f} N m): Ft {r['tangential_kN']:5.1f} kN, bending {r['bending_MPa']:5.0f} MPa, contact {r['contact_MPa']:5.0f} MPa, pair {r['pair_mass_g']:5.0f} g")
    print()
    for n, ok, d in checks + gchecks:
        print(f"{'PASS' if ok else 'FAIL'}  {n}: {d}")


if __name__ == "__main__":
    main()
