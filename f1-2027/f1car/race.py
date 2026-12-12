"""Race engineering from the lap simulation: fuel load and tank volume, brake disc temperatures
through a lap, and cooling demand through a lap.  Uses the design-target car, because these size
hardware (fuel cell, discs, radiators) for the car we mean to build.

    python -m f1car.race
"""
import math
import numpy as np
from . import ROOT, load_car, load_regs
from .dynamics import design_vehicle, RHO
from .lapsim import RULES_2027, load_track, simulate, lap
from .powertrain import Engine
from .engine_design import design

RACE_KM = 305.0
SIGMA = 5.67e-8


def lap_trace(track, veh, rules=RULES_2027):
    lim = veh.limits()
    r = lap(track, lim, rules, detail=True)
    ds = track.s[1] - track.s[0]
    v = r["v"]
    dt = ds / v
    drag = 0.5 * RHO * np.where(track.straight, lim["CdA_s"], lim["CdA_c"]) * v**2
    f_long = lim["mass"] * r["ax"] + drag                              # tyre longitudinal force: + drive, - brake
    return dict(v=v, dt=dt, f_long=f_long, deploy_kw=r["deploy_kw"], time=r["time"], mass=lim["mass"], eta=lim["eta"])


def fuel(track, veh, eng, car):
    tr = lap_trace(track, veh)
    p_wheel = np.maximum(tr["f_long"], 0) * tr["v"] / 1e3              # kW at the wheels
    p_ice = np.maximum(p_wheel / tr["eta"] - tr["deploy_kw"], 0)       # crank power asked of the engine
    s = eng.state(10500)
    bte = s["bte"]
    # fuel power: brake power / efficiency, capped by the regulation flow; part load runs a little less efficient
    q = np.minimum(p_ice / (bte * 0.97), s["fuel_kW"])
    e_lap = float((q * tr["dt"]).sum()) / 1e3                          # MJ
    kg_lap = e_lap / car["engine"]["fuel_lhv_MJ_kg"]
    laps = math.ceil(RACE_KM * 1e3 / track.length)
    return dict(lap_time=tr["time"], full_throttle_share=float((tr["dt"][q >= 0.98 * s["fuel_kW"]]).sum() / tr["time"]), fuel_MJ_lap=e_lap, fuel_kg_lap=kg_lap,
                laps=laps, race_fuel_kg=kg_lap * laps * 1.02 + 1.0)   # 2 % margin + 1 kg for the FIA sample and pickup


def brakes(track, veh, car, regs, laps=4):
    """Lumped disc temperature through repeated laps: friction heat in, forced convection and radiation out."""
    from .rigs import brake_stop
    bs = brake_stop(car, regs)
    bt = car["brakes_thermal"]
    tr = lap_trace(track, veh)
    out = {}
    for axle, share in (("front", 0.62), ("rear", 0.38)):
        m = bs["disc_mass_kg"][axle]
        d_o, d_i = car["brakes"][f"{axle}_disc_dia"] / 1e3, bt[f"disc_inner_dia_{axle}"] / 1e3
        area = 2 * math.pi / 4 * (d_o**2 - d_i**2) * 3.2                # both faces plus the cooling holes
        p_brake = np.maximum(-tr["f_long"], 0) * tr["v"] * share / 2
        if axle == "rear":                                              # the MGU-K takes its share first
            p_brake = np.maximum(p_brake - RULES_2027.harvest_kw * 1e3 / 2, 0)
        T, hist = 500.0, []
        for _ in range(laps):
            for p, v, dt in zip(p_brake, tr["v"], tr["dt"]):
                h = bt[f"duct_h_{axle}"] * (v / 50.0) ** 0.8               # ducted airflow, W/m2K at 180 km/h
                q_out = h * area * (T - 35.0) + 0.8 * SIGMA * area * ((T + 273) ** 4 - 308.0**4)
                T += (p - q_out) * dt / (m * bt["disc_cp"])
                hist.append(T)
        last = np.array(hist[-len(tr["v"]):])
        out[axle] = dict(peak_C=float(last.max()), min_C=float(last.min()), mean_C=float(np.average(last, weights=tr["dt"])))
    return out


def cooling(track, veh, car, regs):
    """Share of the lap at full fuel flow and the time-averaged heat to the radiators."""
    ed, _ = design(car, regs)
    c = ed["cooling"]
    f = fuel(track, veh, Engine(car, regs), car)
    mean_rej = c["to_radiators_kW"] * (0.25 + 0.75 * f["full_throttle_share"])     # idle/overrun still rejects about a quarter
    tr = lap_trace(track, veh)
    v_mean = float(np.average(tr["v"], weights=tr["dt"]))
    cap = c["to_radiators_kW"] * car["engine_parts"]["radiator_face_m2"] / c["core_face_needed_m2"] * (v_mean / (200 / 3.6))
    return dict(mean_heat_kW=mean_rej, radiator_capacity_at_mean_speed_kW=cap, mean_speed_kph=v_mean * 3.6, margin=cap / mean_rej)


def main(tracks=("Monza", "Budapest", "Spa", "Montreal", "Silverstone")):
    car, regs = load_car(), load_regs()
    veh, eng = design_vehicle(car, regs), Engine(car, regs)
    rows = []
    for name in tracks:
        t = load_track(ROOT / "data" / "raw" / "tracks" / f"{name}.csv")
        f, b, c = fuel(t, veh, eng, car), brakes(t, veh, car, regs), cooling(t, veh, car, regs)
        rows.append(dict(track=name, **f, front_disc_peak_C=b["front"]["peak_C"], front_disc_min_C=b["front"]["min_C"], rear_disc_peak_C=b["rear"]["peak_C"],
                         rear_disc_min_C=b["rear"]["min_C"], cooling_margin=c["margin"], mean_heat_kW=c["mean_heat_kW"]))
        print(f"{name:<12} lap {f['lap_time']:6.2f} s  full throttle {100 * f['full_throttle_share']:4.1f} %  fuel {f['fuel_kg_lap']:.2f} kg/lap  race {f['race_fuel_kg']:5.1f} kg ({f['laps']} laps)  "
              f"front disc {b['front']['min_C']:.0f}-{b['front']['peak_C']:.0f} C  rear {b['rear']['min_C']:.0f}-{b['rear']['peak_C']:.0f} C  cooling margin {c['margin']:.2f}")
    worst = max(r["race_fuel_kg"] for r in rows)
    litres = worst / 0.75
    from .cad.parts import chassis_parts
    from .cad.refvol import build
    cell = chassis_parts(car, build(car["datums"]))["fuel_cell"][0].Volume() / 1e6
    print(f"\nlargest race fuel load {worst:.1f} kg = {litres:.0f} litres; fuel cell in the CAD holds {cell:.0f} litres gross")
    return rows, dict(race_fuel_kg=worst, litres=litres, cell_litres=cell)


if __name__ == "__main__":
    main()
