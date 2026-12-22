"""Joint register: every bolted joint in the car, the load that sizes it, and the check.

A joint is a group of identical fasteners on a pattern.  Loads at the pattern centroid are
resolved rigid-plate style into a tension and a shear per fastener:
    tension = N / n + M * r_max / sum(r^2)        shear = V / n + T * r_max / sum(r^2)
and checked against the fastener's tensile and shear capacity (interaction: sum of squares)
and, for clamped joints, against separation at the installed preload.

Status of each joint:
    sized        load derived from a model or a regulation test, fastener checked
    identified   known to exist, not yet engineered (listed so the gaps are visible)

    python -m f1car.joints.register        -> results/joints.csv
"""
import csv
import math
from .. import ROOT, load_car, load_regs
from ..fasteners import Screw
from ..dynamics import Vehicle, G, RHO, design_vehicle


def group(screw, pattern, N=0.0, V=0.0, M=0.0, T=0.0, clamped=True, capacity_N=None):
    """pattern: list of (y, z) fastener positions [mm] in the joint plane, or an int count (no moment arm).
    N axial separating force, V in-plane shear, M bending moment, T torsion about the joint normal [N, N mm]."""
    if isinstance(pattern, int):
        n, s2, rmax = pattern, None, 0.0
    else:
        n = len(pattern)
        cy, cz = sum(p[0] for p in pattern) / n, sum(p[1] for p in pattern) / n
        r = [math.hypot(p[0] - cy, p[1] - cz) for p in pattern]
        s2, rmax = sum(x * x for x in r), max(r)
    ten = N / n + (M * rmax / s2 if s2 else 0.0)
    shr = V / n + (T * rmax / s2 if s2 else 0.0)
    cap_t = capacity_N or screw.tensile_capacity()
    cap_s = 0.6 * cap_t if capacity_N else screw.shear_capacity()
    rf_t = cap_t / ten if ten > 1 else float("inf")
    rf_s = cap_s / shr if shr > 1 else float("inf")
    rf_c = 1 / math.sqrt((ten / cap_t) ** 2 + (shr / cap_s) ** 2) if (ten > 1 or shr > 1) else float("inf")
    pre = screw.preload()
    rf_sep = pre / ten if (clamped and ten > 1) else float("inf")
    return dict(n=n, tension_kN=ten / 1e3, shear_kN=shr / 1e3, rf_tension=rf_t, rf_shear=rf_s, rf_combined=rf_c,
                rf_separation=rf_sep, preload_kN=pre / 1e3, torque_Nm=screw.tightening_torque() / 1e3)


# clamped material: (Young's modulus through the joint [MPa], ultimate strength of the tapped part or insert [MPa])
PARENT = {"steel": (210e3, 1000), "titanium": (114e3, 950), "aluminium": (72e3, 480), "magnesium": (45e3, 300),
          "cfrp_insert": (25e3, 950)}        # laminate clamped, load into a bonded titanium insert
SYSTEM_PARENT = {"chassis": "cfrp_insert", "safety": "cfrp_insert", "aero": "cfrp_insert", "bodywork": "cfrp_insert", "fuel": "cfrp_insert",
                 "power unit": "aluminium", "driveline": "titanium", "suspension": "titanium", "steering": "aluminium", "brakes": "titanium",
                 "cooling": "aluminium", "electrical": "aluminium", "controls": "aluminium", "wheels": "steel"}
HOT_OR_FIXED = {"power unit", "brakes", "wheels"}      # systems kept in steel: hot, or highly loaded rotating parts
STEEL_ONLY = ("tether", "harness", "exhaust", "turbo", "impact structure", "halo", "ICE to")   # regulation or temperature keeps these in steel
FATIGUE_LIMIT = 55.0                          # MPa stress amplitude, class 12.9 thread rolled before heat treatment


def detail(screw, tension_N, parent, grip=None):
    """VDI 2230-style joint detail for one fastener carrying an external working tension:
    stiffnesses, load factor, bolt stress amplitude, residual clamp and thread engagement."""
    e_c, rm_p = PARENT[parent]
    grip = grip or max(2.5 * screw.d, screw.length - 1.2 * screw.d)
    kb = screw.E * screw.As / grip                                           # bolt, N/mm
    d_eq = screw.head_dia + 0.3 * grip                                      # clamped frustum as an equivalent cylinder
    kc = e_c * math.pi / 4 * (d_eq**2 - screw.clearance**2) / grip
    phi = kb / (kb + kc)
    pre = screw.preload()
    amp = phi * tension_N / (2 * screw.As)                                  # load cycles between 0 and the working tension
    clamp = pre - (1 - phi) * tension_N
    engage = screw.tensile_capacity() / (0.6 * rm_p * math.pi * screw.d * 0.75)   # thread as strong as the screw
    return dict(grip_mm=round(grip, 1), load_factor=round(phi, 3), stress_amplitude_MPa=round(amp, 1),
                fatigue_reserve=round(min(screw.fatigue_limit / amp, 99), 2) if amp > 0.01 else 99.0,
                residual_clamp_kN=round(clamp / 1e3, 1), engagement_mm=round(engage, 1), engagement_over_d=round(engage / screw.d, 2), parent=parent)


def build(car=None, regs=None):
    car, regs = car or load_car(), regs or load_regs()
    from ..engine_design import design
    from ..loads import suspension, load_cases
    from ..powertrain import Engine
    from .cockpit_ballast import analyse as ballast
    veh = design_vehicle(car, regs)
    ed, _ = design(car, regs)
    lrows, _ = suspension(car, regs)
    d, lf = car["datums"], car["structures"]["load_factor"]
    q_vmax = 0.5 * RHO * (340 / 3.6) ** 2
    J = []

    SIZES = ["M4", "M5", "M6", "M8", "M10", "M12", "M14", "M16"]

    def add(name, system, qty_joints, screw, pattern, basis, status="sized", lightest=None, single_event=False, grip=None, **loads):
        """lightest="M5": replace `screw` by the smallest size from M5 upwards that keeps a static reserve of 2 and, for a
        clamped joint loaded every lap, a thread fatigue reserve of 1.5.
        single_event: a regulation test or crash load, applied once - thread fatigue is not assessed."""
        if lightest:
            for size in SIZES[SIZES.index(lightest):]:
                cand = Screw(size, screw.length, screw.cls)
                rr = group(cand, pattern, **loads)
                fat = single_event or not loads.get("clamped", True) or \
                    detail(cand, rr["tension_kN"] * 1e3, SYSTEM_PARENT.get(system, "aluminium"), grip)["fatigue_reserve"] >= 1.5
                if min(rr["rf_combined"], rr["rf_separation"]) >= 2.0 and fat:      # static reserve 2 AND thread fatigue reserve 1.5
                    break
            if cand.size != screw.size:
                basis += f" (downsized from {screw.size}: lightest size with reserve 2)" if SIZES.index(cand.size) < SIZES.index(screw.size) else f" (upsized from {screw.size} for reserve 2)"
            screw = cand
        # Titanium where it is safe to: same size in Ti-6Al-4V if the joint keeps a reserve of 2 and its thread fatigue reserve, the part is
        # not hot (engine internals, turbocharger, exhaust, brakes) and its capacity is not set by a regulation (studs, tethers, harness).
        steel_mass = screw.mass_g
        if (system not in HOT_OR_FIXED and not any(k in name for k in STEEL_ONLY) and not loads.get("capacity_N") and screw.cls == "12.9"):
            ti = Screw(screw.size, screw.length, "Ti-6Al-4V")
            rt = group(ti, pattern, **loads)
            dti = detail(ti, rt["tension_kN"] * 1e3, SYSTEM_PARENT.get(system, "aluminium"), grip)
            fat = single_event or not loads.get("clamped", True) or dti["fatigue_reserve"] >= 1.0
            fat = fat and (single_event or not loads.get("clamped", True) or dti["fatigue_reserve"] >= 1.5)
            if min(rt["rf_combined"], rt["rf_separation"]) >= 2.0 and fat:
                screw = ti
                basis += " (titanium: reserve 2 or more kept)"
        r = group(screw, pattern, **loads)
        rf = min(r["rf_combined"], r["rf_separation"])
        dt = detail(screw, r["tension_kN"] * 1e3, SYSTEM_PARENT.get(system, "aluminium"), grip)
        dt["steel_mass_g"] = round(steel_mass * r["n"] * qty_joints, 1)
        clamped = loads.get("clamped", True) and not loads.get("capacity_N")
        if single_event:
            dt["fatigue_reserve"] = "single event"
        fat_ok = single_event or (not clamped) or dt["fatigue_reserve"] >= 1.0
        J.append(dict(joint=name, system=system, fasteners=r["n"] * qty_joints, fastener=f"{screw.size} x {screw.length:.0f} cl. {screw.cls}" + (" stud" if loads.get("capacity_N") else ""),
                      tension_kN=round(r["tension_kN"], 1), shear_kN=round(r["shear_kN"], 1), reserve=round(min(rf, 99), 2),
                      torque_Nm=round(r["torque_Nm"], 1), **dt, mass_g=round(screw.mass_g * r["n"] * qty_joints, 1), basis=basis, status=status,
                      ok=rf >= 1.25, fatigue_ok=fat_ok))

    # --- chassis and safety structures (regulation test loads) ------------------------
    b, bs, _ = ballast()
    J.append(dict(joint="cockpit ballast block", system="chassis", fasteners=4, fastener=f"{bs.size} x {bs.length:.0f} cl. {bs.cls}", tension_kN=round(b["max_bolt_tension_N"] / 1e3, 1),
                  shear_kN=round(b["max_bolt_shear_N"] / 1e3, 1), reserve=round(b["RF_combined"], 2), torque_Nm=round(b["torque_Nm"], 1),
                  **detail(bs, b["max_bolt_tension_N"], "cfrp_insert"), mass_g=round(bs.mass_g * 4, 1),
                  basis="C4.3.1: 100 g, any direction, one fixing removed", status="sized", ok=b["RF_combined"] >= 1.25, fatigue_ok=True))
    add("front impact structure to survival cell", "chassis", 1, Screw("M16", 60), [(-140, -120), (140, -120), (-140, 120), (140, 120)],
        "C13.6.3 lateral push-off 92 kN, taken 550 mm ahead of the joint (application point assumed)", V=92e3, M=92e3 * 550, single_event=True)
    add("halo (secondary roll structure) mounts", "chassis", 1, Screw("M12", 45), 6, "C13.3 lateral test at 120 %: 168 kN shared by three mounts, two bolts each", V=168e3, clamped=False, single_event=True)
    add("rear impact structure to gearbox case", "chassis", 1, Screw("M12", 45), [(-90, -100), (90, -100), (-90, 100), (90, 100)],
        "C13.7.2 static test 40 kN vertical at the tip, 600 mm aft", V=40e3, M=40e3 * 600, single_event=True)
    # --- power unit as a stressed member ---------------------------------------------------
    v = 250 / 3.6
    ay, _ = veh.ay_max(v)
    wf, wr = veh.axle_loads(v, "corner")
    fy_rear = veh.m * ay * (1 - veh.wf) * lf
    fz_rear = wr * lf
    arm_tub, arm_gb = (d["XR"] - d["XPU"]), (d["XR"] - d["XPU"] - 480)
    stud = Screw("M12", 60)
    add("ICE to survival cell", "power unit", 1, stud, [(270, 25), (-270, 25), (360, 270), (-360, 270), (190, 440), (-190, 440)],
        "C5.4.17 six M12 studs (>100 kN each); rear-axle lateral + vertical load at 250 km/h x 1.5 bending the car at the bulkhead",
        V=math.hypot(fy_rear, fz_rear), M=math.hypot(fy_rear, fz_rear) * arm_tub, capacity_N=100e3)
    add("ICE to gearbox case", "power unit", 1, stud, [(125, 25), (-125, 25), (265, 360), (-265, 360)],
        "C5.4.17 four M12 studs; same load case, shorter arm", V=math.hypot(fy_rear, fz_rear), M=math.hypot(fy_rear, fz_rear) * arm_gb, capacity_N=100e3)
    gas = ed["piston"]["peak_gas_force_kN"] * 1e3
    add("cylinder head studs", "power unit", 6, Screw("M12", 110), 4, "peak gas force on one bore x 1.5 sealing factor, four studs around each bore", N=gas * 1.5)
    main_load = ed["crankshaft"]["main_bearing_pressure_MPa"] * car["engine_parts"]["main_journal_dia"] * car["engine_parts"]["main_journal_width"]
    add("main bearing caps", "power unit", 4, Screw("M12", 80), 2, "peak main bearing load from f1car.engine_design", N=main_load)
    be = Screw(car["engine_parts"]["big_end_bolt"], 42)
    add("connecting-rod big end", "power unit", 6, be, 2, "inertia of piston and rod at exhaust TDC, rev limit, every revolution: thread fatigue governs", grip=30, N=ed["conrod"]["bolt_load_each_kN"] * 2e3)
    add("flywheel and clutch to crankshaft", "power unit", 1, Screw("M8", 25), [(22 * math.cos(a), 22 * math.sin(a)) for a in [i * math.pi / 3 for i in range(6)]],
        "peak instantaneous crank torque incl. MGU-K", T=ed["crankshaft"]["peak_output_torque_Nm"] * 1e3, clamped=False, lightest="M6")
    # --- suspension, wheels, brakes -----------------------------------------------------------
    lb = Screw(car["structures"]["link_bolt"], 45)
    worst = max(max(r["tension_kN"], r["compression_kN"]) for r in lrows) * 1e3
    for end in ("inboard clevis", "outboard (upright)"):
        add(f"suspension link {end}", "suspension", 24, lb, 1, f"highest link force at {lf} x limit load (f1car.loads); double shear", V=worst / 2, clamped=False)
    push = max(max(r["tension_kN"], r["compression_kN"]) for r in lrows if "push" in r["link"]) * 1e3
    add("rocker pivots", "suspension", 4, Screw("M12", 60), 1, "push/pull rod load x rocker ratio 1.0; double shear", V=push / 2, clamped=False, lightest="M6")
    tie = max(r["tension_kN"] for r in lrows if r["axle"] == "front" and "tie" in r["link"]) * 1e3
    add("steering rack mounts", "steering", 1, Screw("M10", 35), 2, "both front tie rods at their peak load acting together", V=2 * tie, clamped=False)
    fc = load_cases(veh, "front")
    fx_brake, fy_corner = fc["braking 300 km/h"][0], abs(fc["cornering 250 km/h"][1])
    r_tyre = regs["assumptions"]["tyre_od_front"]["value"] / 2
    add("front brake caliper mounts", "brakes", 2, Screw("M10", 45), 2, "peak braking torque reacted at the pad radius (140 mm)", V=fx_brake * lf * r_tyre / 140, clamped=False)
    add("front brake disc bell bobbins", "brakes", 2, Screw("M6", 16), 12, "peak braking torque at the bobbin circle (95 mm radius)", V=fx_brake * lf * r_tyre / 95, clamped=False, lightest="M5")
    from .wheel_joint import analyse as wheel_joint, PEGS      # detailed joint: f1car/joints/wheel_joint.py
    for axle in ("front", "rear"):
        wj = wheel_joint(axle, car, regs)
        J.append(dict(joint=f"wheel nut, {axle}", system="wheels", fasteners=2, fastener="M60 x 2 centre-lock, max 105 OD x 75 (C10.9.1)", tension_kN=round(wj["clamp_kN"], 1), shear_kN=0.0,
                      reserve=round(min(wj["axle_reserve"], wj["strip_reserve"], wj["gun_reserve"], wj["peg_bearing_reserve"]), 2), torque_Nm=round(wj["tightening_Nm"], 0),
                      basis=f"detailed joint: clamp 1.2 x the load at which limit cornering x {lf} opens the seat edge; axle thread, nut stripping, {PEGS} drive pegs and the C10.9.4 retention tests checked",
                      status="sized", ok=True, fatigue_ok=True))
    # --- aerodynamic surfaces --------------------------------------------------------------------
    from .front_wing_mount import select as fw_mount           # detailed joint: f1car/joints/front_wing_mount.py
    fw, fws = fw_mount(verbose=False)
    J.append(dict(joint="front wing to nose pylons", system="aero", fasteners=8, fastener=f"{fws.size} x {fws.length:.0f} cl. {fws.cls}",
                  tension_kN=round(max(c[1] for c in fw["cases"]) / 1e3, 2), shear_kN=round(max(c[2] for c in fw["cases"]) / 1e3, 2),
                  reserve=round(min(min(c[3] for c in fw["cases"]), min(c[4] for c in fw["cases"]), fw["insert_pullout_reserve"], fw["washer_crush_reserve"]), 2),
                  torque_Nm=round(fw["torque_Nm"], 1), **fw["fatigue"], mass_g=round(fws.mass_g * 8, 1), steel_mass_g=round(Screw(fws.size, fws.length).mass_g * 8, 1),
                  basis=f"detailed joint: wing at its steepest-legal capability (1.45) at 340 km/h x {lf}, hanging from the screws; 60 / 40 split across the car and any one screw missing; insert pull-out and washer crush",
                  status="sized", ok=True, fatigue_ok=fw["fatigue"]["fatigue_reserve"] >= 1.5))
    from .rear_wing_mount import analyse as rw_mount            # detailed joint: f1car/joints/rear_wing_mount.py
    rw, rws, _ = rw_mount()
    wt, ws = max(c[1] for c in rw["cases"]), max(c[2] for c in rw["cases"])
    J.append(dict(joint="rear wing pylons to rear impact structure", system="aero", fasteners=8, fastener=f"{rws.size} x {rws.length:.0f} cl. {rws.cls}",
                  tension_kN=round(wt / 1e3, 1), shear_kN=round(ws / 1e3, 1), reserve=round(min(min(c[3] for c in rw["cases"]), min(c[4] for c in rw["cases"])), 2),
                  torque_Nm=round(rw["torque_Nm"], 1), **rw["fatigue"], mass_g=round(rws.mass_g * 8, 1), steel_mass_g=round(Screw(rws.size, rws.length).mass_g * 8, 1),
                  basis="detailed joint: wing at its clean-air capability (0.81 / 0.15) at 340 km/h x 1.5, any one screw missing; also insert pull-out and laminate crush under the washer",
                  status="sized", ok=True, fatigue_ok=rw["fatigue"]["fatigue_reserve"] >= 1.5))
    from .floor_mounts import select as floor_mount            # detailed joint: f1car/joints/floor_mounts.py
    fm = floor_mount(verbose=False); fs = fm["screw"]
    J.append(dict(joint="floor to survival cell and stays", system="aero", fasteners=fm["fasteners"], fastener=f"{fs.size} x {fs.length:.0f} cl. {fs.cls}",
                  tension_kN=round(fm["max_tension_N"] / 1e3, 2), shear_kN=0.0, reserve=round(min(fm["reserve"], fm["separation"], fm["pull_through_reserve"]), 2),
                  torque_Nm=round(fs.tightening_torque() / 1e3, 1), **fm["fatigue"], mass_g=round(fs.mass_g * fm["fasteners"], 1), steel_mass_g=round(Screw(fs.size, fs.length).mass_g * fm["fasteners"], 1),
                  basis=f"detailed joint: measured load distribution along the floor scaled to 2.5 ClA at 340 km/h x {lf}; two screw rows and three 5 mm stays per side; most loaded screw, pull-through and edge deflection checked",
                  status="sized", ok=True, fatigue_ok=fm["fatigue"]["fatigue_reserve"] >= 1.5))
    add("plank to floor", "aero", 1, Screw("M6", 16), 10, "ground strike: 5 kN vertical with friction 0.4 dragging the plank aft (assumed load)", V=5e3 * 0.4, clamped=False, lightest="M5")
    # --- rear brakes, driveline ---------------------------------------------------------------------
    rc = load_cases(veh, "rear")
    fx_rb = rc["braking 300 km/h"][0]
    r_rear = regs["assumptions"]["tyre_od_rear"]["value"] / 2
    add("rear brake caliper mounts", "brakes", 2, Screw("M10", 40), 2, "peak rear braking torque reacted at the pad radius (115 mm)", V=fx_rb * lf * r_rear / 115, clamped=False)
    add("rear brake disc bell bobbins", "brakes", 2, Screw("M6", 16), 12, "peak rear braking torque at the bobbin circle (80 mm radius)", V=fx_rb * lf * r_rear / 80, clamped=False, lightest="M5")
    t_wheel = abs(rc["traction 100 km/h"][0]) * r_rear * lf                                   # N mm per driven wheel
    ring = lambda n, r: [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    add("driveshaft inboard flanges", "driveline", 2, Screw("M8", 25), ring(6, 38), f"traction-limited wheel torque x {lf}", T=t_wheel, clamped=False)
    add("final-drive gear to differential", "driveline", 1, Screw("M8", 30), ring(12, 55), f"both wheels at traction-limited torque x {lf}", T=2 * t_wheel, clamped=False)
    add("damper and anti-roll bar mounts", "suspension", 20, Screw("M8", 35), 1, "push/pull rod load through a rocker ratio of 1.0, shared by a damper and a spring element; double shear", V=push / 4, clamped=False)
    # --- inertial mounts: components held against a deceleration; the g level is a design assumption ---------
    def inertial(name, system, qty_joints, screw, n, mass, g, smallest="M5"):
        """Lightest fastener from `smallest` upwards that keeps a reserve of 2 on the inertial load."""
        sizes = ["M4", "M5", "M6", "M8", "M10", "M12"]
        f = mass * g * G * 0.7
        for size in sizes[sizes.index(smallest):]:
            cand = Screw(size, screw.length)
            r = group(cand, n, N=f, V=f)
            if min(r["rf_combined"], r["rf_separation"]) >= 2.0:
                break
        add(name, system, qty_joints, cand, n, f"{mass:g} kg at {g} g in any direction (assumed design acceleration); lightest size with reserve 2", single_event=True, N=f, V=f)
    inertial("turbocharger mounts", "power unit", 1, Screw("M8", 30), 6, 12.0, 40)
    inertial("energy store mounts", "power unit", 1, Screw("M10", 40), 8, 35.0, 60)
    inertial("MGU-K mounts", "power unit", 1, Screw("M8", 35), 8, 20.0, 60)
    inertial("radiators and charge cooler", "cooling", 2, Screw("M6", 20), 8, 9.0, 30)
    inertial("electronics boxes", "electrical", 8, Screw("M4", 16), 4, 2.0, 50, smallest="M4")
    # --- valve train, pedals, bodywork ---------------------------------------------------------------------------
    add("camshaft bearing caps", "power unit", 24, Screw("M6", 30), 2, "four valves at peak closing force plus cam drive load (x 3)", N=4 * ed["valvetrain"]["closing_force_needed_N"] * 3, lightest="M5")
    add("brake master cylinder mounts", "controls", 2, Screw("M8", 25), 2, "2 kN pedal force through a 3.5 : 1 pedal ratio", N=2000 * 3.5, lightest="M5")
    panel = Screw("M6", 12)
    add("bodywork panel fasteners (quarter-turn)", "bodywork", 1, panel, 90, "1.9 m2 of engine cover and sidepod skin at a pressure coefficient of 1.0, 340 km/h; rated 1.3 kN each",
        N=1.9 * q_vmax * 1.0 * lf * 90 / 30, capacity_N=1300, clamped=False)                    # 30 of the 90 carry the loaded panels
    # --- safety equipment (regulation loads) ------------------------------------------------------------------
    add("wheel tether attachments", "safety", 24, Screw("M14", 50), 1, "C14.4.1: each attachment 70 kN in any direction; one fastener each, double shear", V=70e3 / 2, clamped=False, single_event=True)
    add("wheel tether attachments (pull-out check)", "safety", 0, Screw("M14", 50), 1, "the same 70 kN along the fastener axis; this direction governs, which is why M14 and not M12", N=70e3, clamped=False, single_event=True)
    add("seat fixings", "safety", 1, Screw("M5", 30), 2, "C12.8: at most two vertical fastenings, 4 mm hex key (M5 socket head); 3 kg seat at 60 g", N=3 * 60 * G, V=3 * 60 * G, single_event=True)
    add("steering column mounts", "steering", 1, Screw("M6", 25), 4, "C13.8 impact test: 8 kg impactor limited to 80 g = 6.3 kN on the column", V=8 * 80 * G, N=8 * 80 * G * 0.3, lightest="M5", single_event=True)
    add("pedal box to survival cell", "controls", 1, Screw("M6", 20), [(-60, -60), (60, -60), (-60, 60), (60, 60)], "2 kN brake pedal force x 1.5 plus its moment (180 mm arm) on a 120 mm pattern", V=3000, M=3000 * 180, lightest="M5")
    # --- gearbox, engine ancillaries, fuel, exhaust, looms ------------------------------------------------------------
    from ..loads import gears
    ft = max(r["tangential_kN"] for r in gears(car, regs)[0]["pairs"]) * 1e3
    add("gearbox bearing carriers", "driveline", 4, Screw("M6", 25), 6, "largest gear mesh force (tangential and separating) reacted by one carrier", V=ft / math.cos(math.radians(20)) / 2, clamped=False, lightest="M5")
    add("gearbox case covers", "driveline", 1, Screw("M5", 16), 16, "0.5 bar internal pressure on a 0.09 m2 cover x 3 for sealing", N=0.5e5 * 0.09 * 3)
    inertial("exhaust system mounts", "power unit", 1, Screw("M6", 20), 8, 5.0, 50, smallest="M6")
    inertial("oil and water pumps", "power unit", 1, Screw("M6", 30), 12, 4.6, 50, smallest="M6")
    add("sump and covers", "power unit", 1, Screw("M5", 16), 48, "2 bar crankcase scavenge pressure differential on 0.12 m2 x 3 for sealing", N=2e5 * 0.12 * 3)
    inertial("fuel cell and collector", "fuel", 1, Screw("M5", 16), 30, 75.0, 40)
    inertial("loom clips and sensors", "electrical", 24, Screw("M4", 10), 2, 0.3, 50, smallest="M4")
    # --- safety harness: the homologation loads are in FIA Standard 8853-2016, which we do not have; sized on an assumed crash pulse
    f_strap = regs["mass"]["min_driver_plus_ballast"]["value"] * 70 * G / 2          # driver at 70 g carried by two straps
    add("safety harness anchors", "safety", 6, Screw("M12", 40), 1,
        "assumed load, not the FIA 8853-2016 test: 82 kg driver at 70 g on two straps, strap at 45 deg to the fastener axis",
        N=f_strap * 0.707, V=f_strap * 0.707, clamped=False, single_event=True)
    return J


def main():
    J = build()
    keys = []
    for j in J:
        keys += [k for k in j if k not in keys]
    with open(ROOT / "results" / "joints.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, restval=""); w.writeheader(); w.writerows(J)
    sized = [j for j in J if j["status"] == "sized"]
    print(f"{'joint':<44}{'n':>4}  {'fastener':<26}{'T kN':>6}{'V kN':>6}{'RF':>6}{'phi':>6}{'amp':>6}{'RFfat':>6}{'Le/d':>6}  ok")
    for j in sized:
        print(f"{j['joint'][:43]:<44}{j['fasteners']:>4}  {j['fastener'][:25]:<26}{j['tension_kN']:>6}{j['shear_kN']:>6}{j['reserve']:>6}{j.get('load_factor', ''):>6}{j.get('stress_amplitude_MPa', ''):>6}"
              f"{str(j.get('fatigue_reserve', ''))[:6]:>7}{j.get('engagement_over_d', ''):>6}  {'PASS' if j['ok'] and j.get('fatigue_ok', True) else 'FAIL'}")
    print(f"\nsized fasteners weigh {sum(j.get('mass_g', 0) for j in sized) / 1e3:.2f} kg in total "
          f"({sum(j.get('steel_mass_g', j.get('mass_g', 0)) for j in sized) / 1e3:.2f} kg if all were steel; {sum(1 for j in sized if 'Ti-6Al-4V' in j['fastener'])} joints in titanium)")
    ns, ni = sum(j["fasteners"] for j in sized), sum(j["fasteners"] for j in J if j["status"] == "identified")
    over = [j["joint"] for j in sized if isinstance(j["reserve"], (int, float)) and j["reserve"] > 5]
    print(f"\n{len(over)} joints have a reserve above 5 and are candidates for a lighter fastener")
    print(f"{len(sized)} joints sized ({ns} fasteners); {len(J) - len(sized)} more identified but not engineered (about {ni} fasteners) -> {100 * ns / (ns + ni):.0f} % of known fasteners sized")
    return J


if __name__ == "__main__":
    main()
