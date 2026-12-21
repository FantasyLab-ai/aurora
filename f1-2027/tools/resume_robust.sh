#!/bin/bash
# Resume a standard-mesh run that blew up, from its last good saved step, with more damping:
#   bash tools/resume_robust.sh NAME FROM_STEP
# upwind and relaxation p 0.2 / U 0.5 for 150 iterations, then the normal schemes with p 0.25 / U 0.6 to 650.
set -e
NAME=$1; FROM=$2
cd "$(dirname "$0")/.."
export WM_PROJECT_DIR=/usr/share/openfoam PYTHONPATH=.
cd cfd_runs/$NAME
for p in processor*; do for t in $(ls $p | grep -E '^[0-9]+$'); do [ "$t" -gt "$FROM" ] && rm -rf $p/$t; done; done
rm -f done
sed -i 's/div(phi,U) bounded Gauss linearUpwindV grad(U)/div(phi,U) bounded Gauss upwind/' system/fvSchemes
sed -i 's/p 0\.[0-9]*;/p 0.2;/; s/U 0\.[0-9]*;/U 0.5;/' system/fvSolution
sed -i "s/endTime [0-9]*;/endTime $((FROM + 150));/; s/writeInterval [0-9]*;/writeInterval 50;/" system/controlDict
mpirun --allow-run-as-root --oversubscribe -np 4 simpleFoam -parallel >> log.simpleFoam 2>&1
cp fvSchemes.final system/fvSchemes
sed -i 's/p 0\.[0-9]*;/p 0.25;/; s/U 0\.[0-9]*;/U 0.6;/' system/fvSolution
sed -i "s/endTime [0-9]*;/endTime 650;/; s/writeInterval [0-9]*;/writeInterval 25;/" system/controlDict
mpirun --allow-run-as-root --oversubscribe -np 4 simpleFoam -parallel >> log.simpleFoam 2>&1
touch done
cd ../..
python -m f1car.cfd results $NAME
python -m f1car.cfd_viz $NAME
python - <<PY
import json, sys
sys.path.insert(0, "tools")
import floor_strips, body_strips, loss_map
from f1car import ROOT, queue as Q
out = {"floor": {k: [round(float(x), 4) for x in v] for k, v in floor_strips.strips("$NAME").items()},
       "body": {k: [round(float(x), 4) for x in v] for k, v in body_strips.strips("$NAME").items()}}
(ROOT / "results" / "strips_$NAME.json").write_text(json.dumps(out))
loss_map.main("$NAME")
q = Q.load()
for j in q:
    if j["name"] == "$NAME":
        j["status"] = "done"
Q.save(q)
PY
