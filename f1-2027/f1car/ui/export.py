"""Write the console as a static snapshot (no server): the same pages, reading saved JSON beside them.

    python -m f1car.ui.export OUTDIR [--data]

Run buttons are disabled in a snapshot; everything else works, including the 3D view.
"""
import json, shutil, sys, time
from pathlib import Path
from .. import ROOT
from .__main__ import STATIC, state, jobs, activity


def main(out, data_only=False):
    """data_only: write just api/*.json (state, jobs, live runs) for a quick refresh of a published snapshot."""
    out = Path(out)
    (out / "img").mkdir(parents=True, exist_ok=True); (out / "mesh").mkdir(exist_ok=True); (out / "vendor").mkdir(exist_ok=True); (out / "api").mkdir(exist_ok=True)
    for f in ("index.html", "app.css", "app.js", "gaps.json"):
        shutil.copy(STATIC / f, out / f)
    for f in ([] if data_only else (STATIC / "vendor").glob("*.js")):
        shutil.copy(f, out / "vendor" / f.name)
    s = state()
    s["snapshot"] = time.time()
    (out / "api" / "state.json").write_text(json.dumps(s))
    js = jobs()
    for j in js:
        j["tail"] = j["tail"][-1500:]
    (out / "api" / "jobs.json").write_text(json.dumps(js))
    (out / "api" / "activity.json").write_text(json.dumps(dict(at=time.time(), runs=activity())))
    n = 0
    if data_only:
        return print(f"data refreshed -> {out / 'api'}")
    for c in s["cfd"]:
        for i in c["images"]:
            shutil.copy(ROOT / "docs" / "img" / i, out / "img" / i); n += 1
    for f in ("ui_mesh.json",):
        if (ROOT / "out" / f).exists():
            shutil.copy(ROOT / "out" / f, out / "mesh" / f)
    print(f"snapshot -> {out}  ({n} pictures)")


if __name__ == "__main__":
    main(sys.argv[1], data_only="--data" in sys.argv)
