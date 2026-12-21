"""Designed experiment on the adopted car (coarse mesh): four factors changed together in a half-fraction of a
two-level factorial (8 runs, D = ABC) plus one centre point, so main effects AND the interactions that one-at-a-time
screening hides can be estimated.  F1 aero departments map a car this way rather than one change at a time.

  A  throat height under the central hull      0 / 20 mm   (centre 10)
  B  diffuser exit height                     180 / 240 mm (centre 210)
  C  rear ride height                          45 / 60 mm  (centre 52)
  D  front flaps (middle / tip)              2-3 / 5-8 deg (centre 3.5-5.5)

    PYTHONPATH=. python tools/doe_floor.py queue      -> adds the 9 runs to the queue
    PYTHONPATH=. python tools/doe_floor.py analyse    -> effects table, results/doe_floor.json
"""
import sys, json, itertools
import numpy as np
from f1car import ROOT
from f1car import queue as Q

XR, X0, X1 = 3400.0, 2200.0, 3695.0


def rear(zt, ze):
    # NOTE: re-basing the parabola at X = 2200 lowers the roof near X = 3.15 m to a few mm under the lower engine cover; the
    # standard mesh resolves that slit and the solve diverges (v39). Fine on the coarse mesh; do not take these floors to the standard mesh as they are.
    return [[round(x - XR), round(zt + (ze - zt) * ((x - X0) / (X1 - X0)) ** 2, 1)] for x in (2300, 2400, 2600, 2800, 2950, 3100, 3250, 3400, 3550, 3695)]


def front(zt):
    return [[900, 40 + zt], [1150, zt], [2000, zt], [2200, zt]]


def flaps(lo):
    return [[240, 1.0, 0.05], [140, 2.0, 0.06], [100, 3.0, 0.06]] if lo == 0 else \
           [[240, 1.0, 0.05], [140, 5.0, 0.06], [100, 8.0, 0.06]] if lo == 1 else [[240, 1.0, 0.05], [140, 3.5, 0.06], [100, 5.5, 0.06]]


LEVELS = dict(A=(0, 20, 10), B=(180, 240, 210), C=(45, 60, 52))


def runs():
    out = []
    for a, b, c in itertools.product((-1, 1), repeat=3):
        out.append((a, b, c, a * b * c))
    out.append((0, 0, 0, 0))
    return out


def overrides(a, b, c, d):
    pick = lambda k, s: LEVELS[k][2] if s == 0 else LEVELS[k][0 if s < 0 else 1]
    zt, ze, rr = pick("A", a), pick("B", b), pick("C", c)
    ov = {"suspension.link_aspect": 2.0, "floor.tunnel_front": front(zt), "floor.tunnel_rear": rear(zt, ze),
          "wings.front.corner": flaps(2 if d == 0 else (0 if d < 0 else 1))}
    return ov, rr


def name(a, b, c, d):
    s = lambda v: "0" if v == 0 else ("p" if v > 0 else "m")
    return f"doe_{s(a)}{s(b)}{s(c)}{s(d)}"


def queue():
    for r in runs():
        ov, rr = overrides(*r)
        bad = Q.illegal(ov)
        if bad:
            print(name(*r), "ILLEGAL", bad); continue
        Q.add(name(*r), coarse=True, rr=rr, overrides=ov,
              why=f"DESIGNED EXPERIMENT (half-fraction 2^4-1 + centre): throat {'+' if r[0] > 0 else '-' if r[0] < 0 else '0'}, diffuser exit {'+' if r[1] > 0 else '-' if r[1] < 0 else '0'}, "
                  f"rear ride {'+' if r[2] > 0 else '-' if r[2] < 0 else '0'}, front flaps {'+' if r[3] > 0 else '-' if r[3] < 0 else '0'}. No single-run prediction: the effects come from the set.")
        print("queued", name(*r))


def analyse():
    rows = []
    for r in runs():
        f = ROOT / "results" / f"cfd_{name(*r)}.json"
        if not f.exists():
            continue
        c = json.loads(f.read_text())["components"]
        rows.append((r, {k: v["ClA"] for k, v in c.items()}, c["total"]["CdA"], c["total"]["balance_front"]))
    fac = [r for r, *_ in rows if any(r)]
    out = {}
    for resp in ("total", "floor", "frontWing", "rearWing", "body"):
        y = np.array([v[resp] for r, v, *_ in rows if any(r)])
        X = np.array(fac, float)
        eff = {k: float(2 * np.mean(y * X[:, i])) for i, k in enumerate("ABCD")}       # high minus low
        for (i, k1), (j, k2) in itertools.combinations(enumerate("ABC"), 2):               # two-factor interactions (each aliased with another: AB=CD, AC=BD, BC=AD)
            eff[k1 + k2] = float(2 * np.mean(y * X[:, i] * X[:, j]))
        out[resp] = eff
        print(f"{resp:10s} " + "  ".join(f"{k}:{v:+.3f}" for k, v in eff.items()))
    cen = [v for r, v, *_ in rows if not any(r)]
    if cen:
        print("centre point total", round(cen[0]["total"], 3), "mean of corners", round(np.mean([v["total"] for r, v, *_ in rows if any(r)]), 3))
    best = max(rows, key=lambda t: t[1]["total"] - 2 * max(0, t[3] - 0.5))
    print("best corner:", name(*best[0]), round(best[1]["total"], 3), "balance", round(best[3], 2))
    (ROOT / "results" / "doe_floor.json").write_text(json.dumps(dict(effects=out, runs=[dict(name=name(*r), levels=r, ClA=v, CdA=cd, balance=bal) for r, v, cd, bal in rows]), indent=1))


if __name__ == "__main__":
    {"queue": queue, "analyse": analyse}[sys.argv[1]]()
