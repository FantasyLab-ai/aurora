"""Benchmark against the 2026 grid using real qualifying times (F1DB) and real
track maps (TUMFTM racetrack-database).

1. Per circuit, take each constructor's best dry-looking qualifying lap of 2026.
2. Calibrate the lap-sim's car (grip, downforce, drag) so that, under 2026 rules,
   it reproduces the 2026 pole laps -> "what the benchmark car looks like to this model".
3. Re-run the same car under 2027 rules, and express each team's gap to pole as
   an equivalent downforce / power deficit.

    python -m f1car.benchmark
"""
from dataclasses import replace
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from . import ROOT
from .lapsim import Car, RULES_2026, RULES_2027, load_track, lap, sensitivities

RAW = ROOT / "data" / "raw"
# track file -> (f1db circuitId, layout length the map must match [km])
CIRCUITS = {
    "Melbourne": "melbourne", "Shanghai": "shanghai", "Suzuka": "suzuka", "Catalunya": "catalunya",
    "Spielberg": "spielberg", "Silverstone": "silverstone", "Budapest": "hungaroring",
    "Spa": "spa-francorchamps", "Zandvoort": "zandvoort", "Monza": "monza", "MexicoCity": "mexico-city",
    "SaoPaulo": "interlagos", "YasMarina": "yas-marina", "Austin": "austin", "Montreal": "montreal",
}
# Circuits we have a map for but do not calibrate on, and why.
EXCLUDED = {
    "Melbourne": "map predates the 2022 reprofiling (chicane removed, corners opened)",
    "Catalunya": "map includes the final chicane that is no longer raced",
    "SaoPaulo": "2026 qualifying was ~20 % off dry pace, i.e. evidently wet",
}


def qualifying_2026():
    races = pd.read_csv(RAW / "f1db" / "f1db-races.csv")
    q = pd.read_csv(RAW / "f1db" / "f1db-races-qualifying-results.csv", low_memory=False)
    races = races[races.year == 2026][["id", "circuitId", "courseLength"]]
    q = q.merge(races, left_on="raceId", right_on="id")
    q["best"] = q[["q1Millis", "q2Millis", "q3Millis"]].min(axis=1) / 1000.0
    team = q.groupby(["circuitId", "constructorId"], as_index=False)["best"].min()
    team["pole"] = team.groupby("circuitId")["best"].transform("min")
    team["gap_pct"] = 100 * (team.best / team.pole - 1)
    return team.merge(races[["circuitId", "courseLength"]], on="circuitId")


def usable_tracks(q, tol=0.006):
    out = {}
    for name, cid in CIRCUITS.items():
        rows = q[q.circuitId == cid]
        if rows.empty:
            continue
        t = load_track(RAW / "tracks" / f"{name}.csv")
        official = rows.courseLength.iloc[0] * 1000
        if abs(t.length / official - 1) <= tol and name not in EXCLUDED:
            out[name] = (t, float(rows.pole.iloc[0]))
    return out


def calibrate(tracks):
    def car_from(p):
        return Car(mu=p[0], ClA_c=p[1], CdA_c=p[2], ClA_s=p[1] * 0.42, CdA_s=p[2] * 0.64)

    def resid(p):
        c = car_from(p)
        return [100 * (lap(t, c, RULES_2026)["time"] / pole - 1) for t, pole in tracks.values()]

    fit = least_squares(resid, [1.8, 4.6, 1.25], bounds=([1.4, 3.0, 0.9], [2.3, 6.5, 1.7]),
                        loss="soft_l1", f_scale=1.0, diff_step=0.02)
    return car_from(fit.x), dict(zip(tracks, resid(fit.x)))


def main():
    q = qualifying_2026()
    tracks = usable_tracks(q)
    car, res = calibrate(tracks)
    print(f"calibrated benchmark car: mu={car.mu:.3f} ClA_corner={car.ClA_c:.2f} CdA_corner={car.CdA_c:.2f} "
          f"(straight mode {car.ClA_s:.2f}/{car.CdA_s:.2f})")
    rows = []
    for name, (t, pole) in tracks.items():
        a, b = lap(t, car, RULES_2026), lap(t, car, RULES_2027)
        rows.append(dict(track=name, pole_2026=pole, sim_2026=a["time"], err_pct=res[name],
                         sim_2027=b["time"], delta_27=b["time"] - a["time"],
                         vmax26=a["vmax_kph"], vmax27=b["vmax_kph"],
                         clip26=a["v_cut_kph"], clip27=b["v_cut_kph"]))
    df = pd.DataFrame(rows)
    print(df.round(2).to_string(index=False))
    ok = df
    print(f"\nmodel error vs 2026 pole: mean |err| = {df.err_pct.abs().mean():.2f} %, worst {df.err_pct.abs().max():.2f} % "
          f"over {len(df)} circuits (excluded: {', '.join(EXCLUDED)})")

    # sensitivities averaged over the well-reproduced tracks, under 2027 rules
    sens = pd.DataFrame({n: sensitivities(tracks[n][0], car, RULES_2027) for n in ok.track}).T
    lap_mean = ok.sim_2027.mean()
    s_pct = 100 * sens.mean() / lap_mean
    print("\nmean sensitivities, 2027 rules [s / lap, % of lap]:")
    for k in sens.columns:
        print(f"  {k:<24} {sens[k].mean():+.3f} s   {s_pct[k]:+.3f} %")

    teams = q[q.circuitId.isin([CIRCUITS[n] for n in ok.track])]
    med = teams.groupby("constructorId").gap_pct.median().sort_values()
    tbl = pd.DataFrame({"median_gap_pct": med})
    tbl["equiv_ClA_deficit"] = tbl.median_gap_pct / (-s_pct["+0.10 ClA (corner)"]) * 0.10
    tbl["equiv_ICE_kW_deficit"] = tbl.median_gap_pct / (-s_pct["+10 kW ICE"]) * 10
    tbl["equiv_mass_kg"] = tbl.median_gap_pct / s_pct["+10 kg"] * 10
    print("\n2026 grid, median qualifying gap to pole and what it is worth in this model")
    print("(each column alone would explain the whole gap):")
    print(tbl.round(2).to_string())

    out = ROOT / "results" / "benchmark_2026.json"
    out.write_text(json.dumps(dict(
        source="F1DB (CC BY 4.0) qualifying results 2026; TUMFTM racetrack-database (LGPL-3.0) track maps",
        car=dict(mu=car.mu, ClA_c=car.ClA_c, CdA_c=car.CdA_c, ClA_s=car.ClA_s, CdA_s=car.CdA_s),
        tracks=df.round(3).to_dict("records"),
        sensitivities_s=sens.mean().round(4).to_dict(),
        excluded=EXCLUDED,
        teams=tbl.round(3).reset_index().to_dict("records")), indent=1))
    print(f"\nwrote {out.relative_to(ROOT)}")
    return car, df, tbl


if __name__ == "__main__":
    main()
