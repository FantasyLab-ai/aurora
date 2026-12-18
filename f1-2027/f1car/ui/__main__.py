"""Local server for the engineering console. Standard library only.

    python -m f1car.ui [port]

Read endpoints serve what is already in results/ and docs/. POST /api/run starts one of the whitelisted jobs
below as a subprocess; nothing else can be executed through the server, and it listens on localhost only.
"""
import csv, json, re, subprocess, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from .. import ROOT, load_car

STATIC = Path(__file__).parent / "static"
JOBDIR = ROOT / "results" / "ui_jobs"
PY = sys.executable
REGIONS = ("floor", "body", "frontWheel", "rearWheel", "frontWing", "rearWing")

# name -> (title, what it does, typical run time, command)
JOBS = {
    "tests": ("Unit tests", "The 23 regression tests on the whole model.", "20 s", [PY, "-m", "pytest", "-q", "tests"]),
    "report": ("Virtual test report", "Recompute every sign-off check and rewrite docs/TEST_REPORT.md.", "1 min", [PY, "-m", "f1car.report"]),
    "benchmark": ("Grid benchmark", "Fit the benchmark car to 2026 poles and compare AURORA-27 on ten circuits.", "2 min", [PY, "-m", "f1car.benchmark"]),
    "rigs": ("Rig tests", "Aero platform sweep, seven-post, brake stop and straight-line run.", "20 s", [PY, "-m", "f1car.rigs"]),
    "race": ("Race simulation", "Fuel, brake temperatures and cooling over five circuits.", "1 min", [PY, "-m", "f1car.race"]),
    "joints": ("Joint register", "Size every bolted joint and rewrite the fastener list.", "10 s", [PY, "-m", "f1car.joints.register"]),
    "compliance": ("Regulation checks", "Check the car against the 2027 technical regulations.", "5 s", [PY, "-m", "f1car.compliance"]),
    "mesh": ("Rebuild 3D model", "Tessellate the CAD again after a geometry change.", "40 s", [PY, "-m", "f1car.ui.mesh"]),
    "cad": ("Export STEP", "Write the full car as a STEP file in out/.", "2 min", [PY, "-m", "f1car.cad.parts"]),
}
RUNNING = {}          # job id -> Popen


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def _rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def signoff():
    out = []
    for line in (ROOT / "docs" / "TEST_REPORT.md").read_text().splitlines():
        m = re.match(r"\| (.+?) \| (PASS|\*\*FAIL\*\*) \| (.*) \|$", line)
        if m:
            out.append(dict(test=m.group(1), ok=m.group(2) == "PASS", detail=m.group(3)))
    return out


def cfd_cases():
    out = []
    for p in sorted((ROOT / "results").glob("cfd_*.json"), key=lambda p: p.stat().st_mtime):
        r = json.loads(p.read_text())
        name = r.get("case", p.stem[4:])
        comp = {k: dict(ClA=round(v["ClA"], 3), CdA=round(v["CdA"], 3)) for k, v in r["components"].items()}
        imgs = [f"cfd_{name}_{k}.png" for k in ("surface_cp", "centre_plane", "energy_slices") if (ROOT / "docs" / "img" / f"cfd_{name}_{k}.png").exists()]
        out.append(dict(name=name, cells=r.get("cells"), iterations=r.get("iterations"), spread=r.get("ClA_spread_last3"),
                        components=comp, history={k: round(v["ClA"], 3) for k, v in r.get("history", {}).items()},
                        full_car=all(k in comp for k in REGIONS), images=imgs, note=r.get("note", "")))
    return out


def audit():
    """The tables of docs/MODEL_AUDIT.md: which parts of the model have been checked against reality."""
    f = ROOT / "docs" / "MODEL_AUDIT.md"
    out, cur = [], None
    for line in (f.read_text().splitlines() if f.exists() else []):
        if line.startswith("## "):
            cur = dict(title=line[3:].strip(), headers=[], rows=[]); out.append(cur)
        elif cur is not None and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if set("".join(cells)) <= set("-: "):
                continue
            if not cur["headers"]:
                cur["headers"] = cells
            else:
                cur["rows"].append(cells)
    return [s for s in out if s["rows"]]


def state():
    car = load_car()
    bench = json.loads((ROOT / "results" / "benchmark_2026.json").read_text())
    tests = signoff()
    joints = _rows(ROOT / "results" / "joints.csv")
    bom = _rows(ROOT / "results" / "bom.csv")
    mesh = ROOT / "out" / "ui_mesh.json"
    return dict(
        car=dict(aero_anchor=car.get("aero_anchor"), datums=car["datums"], ride=[car["wheels"]["front_ride_height"], car["wheels"]["rear_ride_height"]]),
        benchmark=bench, tests=tests, cfd=cfd_cases(), joints=joints, bom=bom, audit=audit(),
        counts=dict(tests_pass=sum(t["ok"] for t in tests), tests=len(tests), joints=len(joints),
                    fasteners=int(sum(_num(j["fasteners"]) for j in joints)), fastener_mass_kg=round(sum(_num(j["mass_g"]) for j in joints) / 1e3, 2),
                    bom_parts=len(bom), bom_mass_kg=round(sum(_num(b["mass_kg"]) for b in bom), 1)),
        jobs={k: dict(title=v[0], what=v[1], time=v[2]) for k, v in JOBS.items()}, regions=REGIONS,
        mesh=mesh.exists(), vendor=(STATIC / "vendor" / "three.module.js").exists())


def start(job, body):
    JOBDIR.mkdir(parents=True, exist_ok=True)
    if job == "cfd":
        name = re.sub(r"[^A-Za-z0-9_]", "", str(body.get("name", "")))[:24]
        regions = [r for r in body.get("regions", []) if r in REGIONS]
        if not name or not regions:
            raise ValueError("a CFD case needs a name and at least one component")
        if any(p.poll() is None and jid.startswith("cfd-") for jid, p in RUNNING.items()):
            raise ValueError("a CFD case is already running; it uses every core")
        rf, rr = float(body.get("rf", 25)), float(body.get("rr", 42))
        cmd = [PY, "-m", "f1car.ui.cfdjob", name, "all" if len(regions) == len(REGIONS) else ",".join(regions), str(rf), str(rr)]
        title = f"CFD case {name}"
    elif job in JOBS:
        cmd, title = JOBS[job][3], JOBS[job][0]
    else:
        raise ValueError("unknown job")
    jid = f"{job}-{int(time.time())}"
    log = open(JOBDIR / f"{jid}.log", "w")
    RUNNING[jid] = subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    (JOBDIR / f"{jid}.json").write_text(json.dumps(dict(id=jid, title=title, started=time.time())))
    return jid


def jobs():
    out = []
    if JOBDIR.exists():
        for meta in sorted(JOBDIR.glob("*.json"), reverse=True)[:30]:
            m = json.loads(meta.read_text())
            p = RUNNING.get(m["id"])
            rc = p.poll() if p else m.get("rc", -1)
            if p and rc is not None and "rc" not in m:
                m["rc"], m["ended"] = rc, time.time()
                meta.write_text(json.dumps(m))
            m["status"] = "running" if (p and rc is None) else ("done" if rc == 0 else ("stopped" if p is None and "rc" not in m else "failed"))
            log = JOBDIR / f"{m['id']}.log"
            m["tail"] = log.read_text(errors="replace")[-6000:] if log.exists() else ""
            if m["id"].startswith("cfd-") and m["status"] == "running":      # solver progress from the case log
                name = m["title"].split()[-1]
                for lg, stage in (("log.simpleFoam", "solve, second stage"), ("log.simpleFoam.stage1", "solve, first stage"), ("log.snappyHexMesh", "meshing")):
                    f = ROOT / "cfd_runs" / name / lg
                    if f.exists():
                        t = re.findall(r"^Time = (\d+)", f.read_text(errors="replace")[-20000:], re.M)
                        m["progress"] = f"{stage}" + (f", iteration {t[-1]} of 650" if t and "solve" in stage else "")
                        break
            out.append(m)
    return out


_FORCE_CACHE = {}


def activity():
    """CFD cases being solved right now, however they were started (console, terminal or a script)."""
    out = []
    root = ROOT / "cfd_runs"
    for case in (sorted(root.iterdir()) if root.exists() else []):
        logs = [case / n for n in ("log.blockMesh", "log.snappyHexMesh", "log.simpleFoam.stage1", "log.simpleFoam")]
        logs = [f for f in logs if f.exists()]
        if (case / "done").exists() or not logs or time.time() - max(f.stat().st_mtime for f in logs) > 900:
            continue
        last, it, total = logs[-1], 0, 650
        if last.name.startswith("log.simpleFoam"):
            t = re.findall(r"^Time = (\d+)", last.read_text(errors="replace")[-20000:], re.M)
            it = int(t[-1]) if t else (150 if last.name == "log.simpleFoam" else 0)
            stage = "solving"
        else:
            stage = "meshing"
        started = logs[0].stat().st_mtime
        eta = None
        if stage == "solving":                 # pace from the solver's own clock over the recent iterations
            tail = last.read_text(errors="replace")[-20000:]
            its = [int(x) for x in re.findall(r"^Time = (\d+)", tail, re.M)]
            clk = [float(x) for x in re.findall(r"ClockTime = ([\d.]+) s", tail)]
            if len(its) > 3 and len(clk) > 3 and its[-1] > its[0]:
                n = min(len(its), len(clk))
                eta = (clk[-1] - clk[-n]) / max(its[-1] - its[-n], 1) * (total - it)
        hist = {}
        try:
            from ..cfd import forces
            p0 = case / "processor0"
            for step in sorted(int(d.name) for d in p0.iterdir() if d.name.isdigit() and int(d.name) > 0) if p0.exists() else []:
                key = (case.name, step, (p0 / str(step)).stat().st_mtime)
                if key not in _FORCE_CACHE and time.time() - key[2] > 20:          # let the solver finish writing
                    _FORCE_CACHE[key] = round(forces(case, step)["total"]["ClA"], 3)
                if key in _FORCE_CACHE:
                    hist[str(step)] = _FORCE_CACHE[key]
        except Exception:                                   # noqa: BLE001  (progress still shows without forces)
            pass
        out.append(dict(name=case.name, stage=stage, iteration=it, total=total, started=started, eta_s=eta, history=hist,
                        progress=round((0.08 if stage == "meshing" else 0.15 + 0.85 * it / total), 3)))
    try:                                                    # runs waiting in the queue, so a planned run is visible before it starts
        for j in json.loads((ROOT / "results" / "queue.json").read_text()):
            if j.get("status") in ("queued", "held"):
                out.append(dict(name=j["name"], stage="queued", iteration=0, total=650, started=None, eta_s=None, history={}, progress=0.0, why=j.get("why", "")))
    except Exception:                                       # noqa: BLE001
        pass
    return out


TYPES = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".png": "image/png", ".json": "application/json", ".bin": "application/octet-stream", ".svg": "image/svg+xml"}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        if not isinstance(body, bytes):
            body = (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(body)

    def file(self, base, rel):
        p = (base / rel).resolve()
        if base.resolve() not in p.parents or not p.is_file():
            return self.send(404, dict(error="not found"))
        self.send(200, p.read_bytes(), TYPES.get(p.suffix, "application/octet-stream"))

    def do_GET(self):
        u = urlparse(self.path)
        try:
            if u.path == "/api/state":
                return self.send(200, state())
            if u.path == "/api/jobs":
                return self.send(200, jobs())
            if u.path == "/api/activity":
                return self.send(200, activity())
            if u.path.startswith("/img/"):
                return self.file(ROOT / "docs" / "img", u.path[5:])
            if u.path.startswith("/mesh/"):
                return self.file(ROOT / "out", u.path[6:])
            return self.file(STATIC, "index.html" if u.path == "/" else u.path.lstrip("/"))
        except Exception as e:                                  # noqa: BLE001  (report it to the page)
            self.send(500, dict(error=str(e)))

    def do_POST(self):
        u = urlparse(self.path)
        if self.headers.get("Origin") and urlparse(self.headers["Origin"]).hostname not in ("localhost", "127.0.0.1"):
            return self.send(403, dict(error="cross-site request refused"))
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0) or b"{}")
            if u.path == "/api/run":
                return self.send(200, dict(id=start(parse_qs(u.query).get("job", [""])[0], body)))
            if u.path == "/api/stop":
                p = RUNNING.get(body.get("id"))
                if p and p.poll() is None:
                    p.terminate()
                return self.send(200, dict(ok=True))
            self.send(404, dict(error="not found"))
        except ValueError as e:
            self.send(400, dict(error=str(e)))


def main(port=8027):
    print(f"AURORA-27 engineering console: http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", int(port)), H).serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:2])
