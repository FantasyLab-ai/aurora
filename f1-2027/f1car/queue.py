"""Unattended run queue: works through results/queue.json one CFD case at a time, so the machine never idles.

    python -m f1car.queue            # run every case still marked "queued"

Each entry: {"name", "regions" ("all" or a list), "rf", "rr", "overrides" {dotted.path: value}, "coarse" bool,
"why" (the hypothesis and predicted effect, written before the run), "status"}.
The queue file is re-read before each case, so cases can be added while it runs.
"""
import json, time, traceback
from . import ROOT

Q = ROOT / "results" / "queue.json"


def load():
    return json.loads(Q.read_text()) if Q.exists() else []


def save(q):
    Q.write_text(json.dumps(q, indent=1))


def add(name, regions="all", why="", overrides=None, coarse=False, rf=16, rr=51, hull_level=None):      # 16 / 51 mm: reference ride height since v98 (15 / 51 from v88, 15 / 52 from v60, 15 / 45 from v48, 20 / 45 from v30)
    q = load()
    q.append(dict(name=name, regions=regions, rf=rf, rr=rr, overrides=overrides or {}, coarse=coarse, hull_level=hull_level, why=why, status="queued"))
    save(q)


def illegal(overrides):
    """Parts of the overridden car lying outside their legal reference volume, {part: cm3}; empty when legal."""
    if not overrides:
        return {}
    from . import load_car
    from .cad.parts import bodywork_legality
    car = load_car()
    for path, value in overrides.items():
        node, keys = car, path.split(".")
        for k in keys[:-1]:
            node = node[k]
        node[keys[-1]] = value
    bad = {k: round(v, 1) for k, v in bodywork_legality(car).items() if v > 1.0}
    from .aero import wing_inside_volume                    # the sign-off report's stricter check (surface points with a thickness margin):
    for w in ("front", "rear"):                             # the solid-overlap test above passed a 28 deg rear flap that this one fails
        for m in ("corner", "straight"):
            frac = wing_inside_volume(car, w, m)
            if frac < 1.0:
                bad[f"{w}_wing_profiles_{m}"] = f"{100 * (1 - frac):.0f} % of surface points outside"
    return bad


def main():
    from .ui.cfdjob import run
    while True:
        q = load()
        job = next((j for j in q if j["status"] == "queued"), None)
        if not job:
            return print("queue empty")
        job["status"], job["started"] = "running", time.time(); save(q)
        try:
            bad = illegal(job.get("overrides"))
            if bad:                                         # gate: nothing outside its legal volume is ever run
                raise ValueError(f"outside the legal volumes: {bad}")
            run(job["name"], ",".join(job["regions"]) if isinstance(job["regions"], list) else job["regions"], job.get("rf", 25), job.get("rr", 42),
                job.get("overrides"), job.get("coarse", False), job.get("hull_level"))
            status = "done"
        except ValueError as e:
            print(e); status = "illegal"
        except Exception:                                   # noqa: BLE001  (one failed case must not stop the queue)
            traceback.print_exc(); status = "failed"
        q = load()
        for j in q:
            if j["name"] == job["name"] and j["status"] == "running":
                j["status"], j["ended"] = status, time.time()
                if status == "done":
                    r = json.loads((ROOT / "results" / f"cfd_{j['name']}.json").read_text())
                    j["result"] = {k: round(v["ClA"], 3) for k, v in r["components"].items()}
                    j["ClA_std"] = round(r.get("ClA_std", 0), 3)
                    blew = any(abs(v["ClA"]) > 20 for k, v in r.get("history", {}).items() if int(k) >= 200)   # blew up mid-run and "recovered": still not a result to trust
                    if abs(j["result"]["total"]) > 20 or j["ClA_std"] > 0.3 or blew:   # the solve blew up: numbers are meaningless
                        j["status"] = "diverged"
                        save(q)
                        continue
                    if j["regions"] == "all":               # full car: score it by lap time, not by downforce alone
                        try:
                            from .laptime import gaps
                            g = gaps([j["name"]])[j["name"]]
                            j["gap_pct"], j["balance_front"] = round(g["gap_pct"], 2), round(g["balance_front"], 2)
                        except Exception:                   # noqa: BLE001  (the score is extra; never lose the run for it)
                            traceback.print_exc()
        save(q)


if __name__ == "__main__":
    main()
