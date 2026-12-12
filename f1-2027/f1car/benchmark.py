"""Benchmark against the 2026 grid using real qualifying times (F1DB) and real
track maps (TUMFTM racetrack-database).

1. Per circuit, take each constructor's best dry-looking qualifying lap of 2026.
2. Calibrate a benchmark car (tyre grip, downforce, drag) in the four-wheel model
   so that, under 2026 rules, it reproduces the 2026 pole laps.
3. Run that car and the AURORA-27 concept (its own aero model, mass budget and
   power unit) under 2027 rules, and place the concept in the 2026 grid order.

    python -m f1car.benchmark
"""
from dataclasses import replace
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from . import ROOT
from .lapsim import RULES_2026, RULES_2027, load_track, lap
from .dynamics import Vehicle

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


def qualifying(season=2026):
    """Best qualifying lap of each constructor at each circuit of a season, with gap to pole."""
    races = pd.read_csv(RAW / "f1db" / "f1db-races.csv")
    q = pd.read_csv(RAW / "f1db" / "f1db-races-qualifying-results.csv", low_memory=False)
    races = races[races.year == season][["id", "circuitId", "courseLength"]]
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


# Shape of the benchmark car's aero: how Straight Mode relates to Corner Mode, and the balance.
# Fixed here so the benchmark does not move when our own car's aero changes.
REFERENCE_AERO = {"corner": dict(ClA=1.0, CdA=1.0, balance_front=0.445), "straight": dict(ClA=0.72, CdA=0.90, balance_front=0.467)}


def scaled_aero(base, ClA_c, CdA_c):
    """An aero set with the concept's mode ratios and balance but a different level."""
    c, st = base["corner"], base["straight"]
    return {"corner": dict(ClA=ClA_c, CdA=CdA_c, balance_front=c["balance_front"]),
            "straight": dict(ClA=ClA_c * st["ClA"] / c["ClA"], CdA=CdA_c * st["CdA"] / c["CdA"], balance_front=st["balance_front"])}


def calibrate(tracks, base_aero, RULES_2026=RULES_2026):
    """Find the tyre grip and aero level with which the four-wheel model reproduces a season's pole laps
    (the rules argument is that season's rule set)."""
    def veh(p, rules):
        return Vehicle(mu0=p[0], aero=scaled_aero(base_aero, p[1], p[2]), fuel_cap=rules.fuel_cap)

    def resid(p):
        lim = veh(p, RULES_2026).limits()
        return [100 * (lap(t, lim, RULES_2026)["time"] / pole - 1) for t, pole in tracks.values()]

    fit = least_squares(resid, [2.0, 4.0, 1.2], bounds=([1.4, 2.5, 0.8], [2.6, 6.5, 1.7]),
                        loss="soft_l1", f_scale=1.0, diff_step=0.02)
    return fit.x, veh, dict(zip(tracks, resid(fit.x)))


def concept_sensitivities(tracks, mu0, base_aero):
    """Lap-time value of design changes to the AURORA-27 concept under 2027 rules [s], mean over circuits."""
    import copy

    def mean_time(**kw):
        lim = Vehicle(mu0=kw.pop("mu0", mu0), aero=kw.pop("aero", base_aero), **kw).limits()
        dp = mean_time.dp
        if dp:
            lim = dict(lim, p_ice_wheel=lim["p_ice_wheel"] + dp * lim["eta"])
        return float(np.mean([lap(t, lim, RULES_2027)["time"] for t, _ in tracks.values()]))

    mean_time.dp = 0.0
    base = mean_time()
    c = base_aero["corner"]
    out = {}
    v0 = Vehicle(mu0=mu0, aero=base_aero)
    out["+10 kg"] = mean_time(mass=v0.m + 10) - base
    a1 = copy.deepcopy(base_aero)
    f_, r_ = c["ClA"] * c["balance_front"] + 0.045, c["ClA"] * (1 - c["balance_front"]) + 0.055
    a1["corner"].update(ClA=f_ + r_, balance_front=f_ / (f_ + r_))
    out["+0.10 ClA (corner)"] = mean_time(aero=a1) - base
    a2 = copy.deepcopy(base_aero)
    for m in a2: a2[m]["CdA"] += 0.05
    out["+0.05 CdA (both modes)"] = mean_time(aero=a2) - base
    mean_time.dp = 10.0
    out["+10 kW ICE"] = mean_time() - base
    mean_time.dp = 0.0
    out["+1 % grip"] = mean_time(mu0=mu0 * 1.01) - base
    return base, out


SEASON_RULES = {2026: RULES_2026, 2027: RULES_2027}


def main(season=2026):
    """season: which year's qualifying to benchmark against.  The benchmark car is fitted under that
    season's rules; our car always runs under 2027 rules.  Re-run tools/fetch_data.sh to pull new races."""
    q = qualifying(season)
    q = q[q.best.notna()]
    if q.empty:
        print(f"No {season} qualifying results in the results database yet - re-run tools/fetch_data.sh after the first race.")
        return None
    tracks = usable_tracks(q)
    season_rules = SEASON_RULES[season]
    print(f"season {season}: {q.circuitId.nunique()} races with qualifying data, {len(tracks)} usable circuits")
    concept_aero = Vehicle().aero
    p, veh, res = calibrate(tracks, REFERENCE_AERO, season_rules)
    print(f"benchmark ({season} pole) car in the four-wheel model: tyre mu0 = {p[0]:.3f}, ClA = {p[1]:.2f}, CdA = {p[2]:.2f} in Corner Mode")
    print(f"AURORA-27 concept aero model:                      ClA = {concept_aero['corner']['ClA']:.2f}, "
          f"CdA = {concept_aero['corner']['CdA']:.2f}")
    b26, b27 = veh(p, season_rules).limits(), veh(p, RULES_2027).limits()
    ours = Vehicle(mu0=p[0], aero=concept_aero).limits()
    rows = []
    for name, (t, pole) in tracks.items():
        a, b, c = lap(t, b26, season_rules), lap(t, b27, RULES_2027), lap(t, ours, RULES_2027)
        rows.append(dict(track=name, pole_2026=pole, sim_2026=a["time"], err_pct=res[name], bench_2027=b["time"],
                         aurora_2027=c["time"], gap_pct=100 * (c["time"] / b["time"] - 1),
                         vmax_bench=b["vmax_kph"], vmax_aurora=c["vmax_kph"]))
    df = pd.DataFrame(rows)
    print(df.round(2).to_string(index=False))
    print(f"\nmodel error vs {season} pole: mean |err| = {df.err_pct.abs().mean():.2f} %, worst {df.err_pct.abs().max():.2f} % "
          f"over {len(df)} circuits (excluded: {', '.join(EXCLUDED)})")
    our_gap = float(df.gap_pct.median())

    base, sens = concept_sensitivities(tracks, p[0], concept_aero)
    print(f"\nAURORA-27 sensitivities, 2027 rules (mean lap {base:.2f} s):")
    for k, v in sens.items():
        print(f"  {k:<26} {v:+.3f} s   {100 * v / base:+.3f} %")

    teams = q[q.circuitId.isin([CIRCUITS[n] for n in df.track])]
    med = teams.groupby("constructorId").gap_pct.median()
    med["AURORA-27 (concept)"] = our_gap
    tbl = pd.DataFrame({"median_gap_pct": med.sort_values()})
    tbl["equiv_ClA_deficit"] = tbl.median_gap_pct / (-100 * sens["+0.10 ClA (corner)"] / base) * 0.10
    print("\nGrid order: 2026 teams by median qualifying gap to pole, with the concept placed by its")
    print("simulated gap to the benchmark car under 2027 rules (assumes the 2026 gaps carry over):")
    print(tbl.round(2).to_string())

    out = ROOT / "results" / f"benchmark_{season}.json"
    out.write_text(json.dumps(dict(
        source=f"F1DB (CC BY 4.0) qualifying results {season}; TUMFTM racetrack-database (LGPL-3.0) track maps",
        season=season, benchmark_car=dict(mu0=p[0], ClA_corner=p[1], CdA_corner=p[2]),
        concept_aero={m: {k: float(x) for k, x in a.items()} for m, a in concept_aero.items()},
        tracks=df.round(3).to_dict("records"), sensitivities_s={k: round(v, 4) for k, v in sens.items()},
        mean_lap_s=base, excluded=EXCLUDED, teams=tbl.round(3).reset_index().to_dict("records")), indent=1))
    print(f"\nwrote {out.relative_to(ROOT)}")
    return df, tbl, sens


if __name__ == "__main__":
    import sys
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2026)
