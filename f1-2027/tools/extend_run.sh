#!/bin/bash
# Continue a finished standard-mesh run from 650 to 1250 iterations and re-score it:   bash tools/extend_run.sh NAME
# Needed since the tyre correction: full-car runs no longer settle within 650 iterations.
set -e
export NAME=$1
cd "$(dirname "$0")/.."
export WM_PROJECT_DIR=/usr/share/openfoam PYTHONPATH=.
cd cfd_runs/$NAME
rm -f done
sed -i "s/endTime [0-9]*;/endTime ${2:-1250};/" system/controlDict      # optional second argument: iterate to that count instead of 1250
mpirun --allow-run-as-root --oversubscribe -np 4 simpleFoam -parallel >> log.simpleFoam 2>&1
touch done
cd ../..
python -m f1car.cfd results $NAME
python -m f1car.cfd_viz $NAME
python - <<'P'
import json, os, sys, time
from f1car import queue as Q, ROOT
from f1car.laptime import gaps
n = os.environ["NAME"]
sys.path.insert(0, str(ROOT / "tools"))
import floor_strips, body_strips
out = {"floor": {k: [round(float(x), 4) for x in v] for k, v in floor_strips.strips(n).items()},
       "body": {k: [round(float(x), 4) for x in v] for k, v in body_strips.strips(n).items()}}
(ROOT / "results" / f"strips_{n}.json").write_text(json.dumps(out))
q = Q.load()
for j in q:
    if j["name"] == n:
        r = json.load(open(f"results/cfd_{n}.json"))
        j["status"], j["ended"] = "done", time.time()
        j["result"] = {k: round(v["ClA"], 3) for k, v in r["components"].items()}; j["ClA_std"] = round(r.get("ClA_std", 0), 3)
        g = gaps([n])[n]; j["gap_pct"], j["balance_front"] = round(g["gap_pct"], 2), round(g["balance_front"], 2)
        j["why"] = "Extended to 1250 iterations. | " + j["why"]
        print(j["result"], j["gap_pct"], j["balance_front"], j["ClA_std"])
        print({k: round(v["ClA"], 2) for k, v in r["history"].items() if int(k) >= 650})
Q.save(q)
P
rm -rf cfd_runs/$NAME/processor*/[1-9][0-9][0-9] cfd_runs/$NAME/processor*/1[01][0-9][0-9] cfd_runs/$NAME/processor*/12[0-4][0-9]
