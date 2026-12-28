// AURORA-27 engineering console. No build step: plain ES modules, SVG charts drawn by hand, three.js for the 3D view.
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const f = (x, d = 2) => (x == null || isNaN(x) ? "–" : Number(x).toFixed(d));
const lapt = s => `${Math.floor(s / 60)}:${(s % 60).toFixed(3).padStart(6, "0")}`;
const C = { s1: "var(--series-1)", s2: "var(--series-2)", n: "var(--neutral)" };
let S = null, GAPS = null, view = location.hash.slice(1) || "overview", sel = {};

const VIEWS = [["overview", "Overview"], ["benchmark", "Benchmark"], ["aero", "Aerodynamics"], ["car", "3D car"], ["tests", "Sign-off tests"], ["parts", "Parts and joints"], ["gaps", "Weak points"], ["audit", "Model audit"], ["run", "Run"], ["glossary", "Glossary"]];

// ---------------------------------------------------------------- tooltip
const tip = $("#tip");
function hover(el, html) {
  el.addEventListener("mousemove", e => { tip.hidden = false; tip.innerHTML = html; tip.style.left = Math.min(e.clientX + 14, innerWidth - 300) + "px"; tip.style.top = e.clientY + 14 + "px"; });
  el.addEventListener("mouseleave", () => (tip.hidden = true));
}
const svgEl = (tag, attrs = {}, text) => { const e = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; return e; };

// ---------------------------------------------------------------- charts
// Horizontal bars from a zero baseline; rows: {label, value, color, tip, text}
function hbar(host, rows, { unit = "", digits = 2, labelW = 150, rowH = 26 } = {}) {
  const W = Math.max(host.clientWidth || 600, 320), H = rows.length * rowH + 8;
  const lo = Math.min(0, ...rows.map(r => r.value)), hi = Math.max(0, ...rows.map(r => r.value));
  const x0 = labelW, x1 = W - 64, sx = v => x0 + (v - lo) / (hi - lo || 1) * (x1 - x0);
  const svg = svgEl("svg", { width: W, height: H, role: "img" });
  svg.append(svgEl("line", { x1: sx(0), x2: sx(0), y1: 0, y2: H, class: "grid-l" }));
  rows.forEach((r, i) => {
    const y = i * rowH + 5, h = rowH - 10, a = sx(Math.min(0, r.value)), b = sx(Math.max(0, r.value));
    svg.append(svgEl("text", { x: x0 - 10, y: y + h / 2 + 4, "text-anchor": "end" }, r.label));
    const bar = svgEl("rect", { x: a, y, width: Math.max(b - a, 1.5), height: h, rx: 4, fill: r.color || C.s1 });
    const hit = svgEl("rect", { x: 0, y: y - 5, width: W, height: rowH, fill: "transparent" });
    svg.append(bar, svgEl("text", { x: (r.value < 0 ? sx(0) : b) + 6, y: y + h / 2 + 4, class: "val", "text-anchor": "start" }, r.text ?? f(r.value, digits) + unit), hit);
    hover(hit, r.tip || `<b>${esc(r.label)}</b>${f(r.value, digits)}${unit}`);
  });
  host.replaceChildren(svg);
}
// One line with markers; pts: {label, value, tip}
function line(host, pts, { digits = 2, height = 220, color = C.s1, ref } = {}) {
  const W = Math.max(host.clientWidth || 600, 320), H = height, m = { l: 44, r: 18, t: 12, b: 34 };
  const vals = pts.map(p => p.value).concat(ref ? [ref.value] : []);
  let lo = Math.min(...vals), hi = Math.max(...vals); const pad = (hi - lo || 1) * 0.15; lo -= pad; hi += pad;
  const sx = i => m.l + (pts.length < 2 ? 0.5 : i / (pts.length - 1)) * (W - m.l - m.r), sy = v => H - m.b - (v - lo) / (hi - lo) * (H - m.t - m.b);
  const svg = svgEl("svg", { width: W, height: H, role: "img" });
  for (let k = 0; k <= 4; k++) { const v = lo + (hi - lo) * k / 4; svg.append(svgEl("line", { x1: m.l, x2: W - m.r, y1: sy(v), y2: sy(v), class: "grid-l" }), svgEl("text", { x: m.l - 8, y: sy(v) + 4, "text-anchor": "end" }, f(v, digits))); }
  if (ref) svg.append(svgEl("line", { x1: m.l, x2: W - m.r, y1: sy(ref.value), y2: sy(ref.value), stroke: "var(--text-faint)", "stroke-dasharray": "4 4" }), svgEl("text", { x: W - m.r, y: sy(ref.value) - 6, "text-anchor": "end" }, ref.label));
  svg.append(svgEl("polyline", { points: pts.map((p, i) => `${sx(i)},${sy(p.value)}`).join(" "), fill: "none", stroke: color, "stroke-width": 2, "stroke-linejoin": "round" }));
  const every = Math.ceil(pts.length / 12);
  pts.forEach((p, i) => {
    svg.append(svgEl("circle", { cx: sx(i), cy: sy(p.value), r: 4, fill: color, stroke: "var(--surface-1)", "stroke-width": 2 }));
    if (i % every === 0 || i === pts.length - 1) svg.append(svgEl("text", { x: sx(i), y: H - 12, "text-anchor": "middle" }, p.label));
    const hit = svgEl("rect", { x: sx(i) - 14, y: 0, width: 28, height: H, fill: "transparent" });
    svg.append(hit); hover(hit, p.tip || `<b>${esc(p.label)}</b>${f(p.value, digits)}`);
  });
  svg.append(svgEl("text", { x: sx(pts.length - 1) - 8, y: sy(pts.at(-1).value) - 10, class: "val", "text-anchor": "end" }, f(pts.at(-1).value, digits)));
  host.replaceChildren(svg);
}

// ---------------------------------------------------------------- helpers on the data
const aurora = () => S.benchmark.teams.find(t => t.constructorId.startsWith("AURORA"));
const runNo = n => (n === "baseline" ? 1 : parseFloat((n.match(/^v(\d+)/) || [0, 999])[1]));
const fullCars = () => S.cfd.filter(c => c.full_car).sort((a, b) => runNo(a.name) - runNo(b.name));
const anchor = () => S.cfd.find(c => c.name === S.car.aero_anchor);
const pill = (cls, text) => `<span class="pill ${cls}"><i></i>${esc(text)}</span>`;
const teamName = id => id.startsWith("AURORA") ? "AURORA-27" : id.split("-").map(w => w[0].toUpperCase() + w.slice(1)).join(" ");

// ---------------------------------------------------------------- views
const V = {};

V.overview = el => {
  const a = aurora(), b = S.benchmark, n = S.counts, an = anchor(), last = fullCars().at(-1);
  el.innerHTML = `
  <h1>Where the car stands</h1>
  <p class="sub">AURORA-27 is ${f(a.median_gap_pct, 1)} % slower than the benchmark car over ten circuits, and almost all of that is missing downforce. The mechanical design passes ${n.tests_pass} of ${n.tests} sign-off checks.</p>
  <div class="live stack" style="margin:0 0 14px"></div>
  <div class="grid g4">
    <div class="card tile"><div class="k">Gap to the benchmark car</div><div class="v">${f(a.median_gap_pct, 1)} %</div><div class="d">target: within 2 %</div></div>
    <div class="card tile"><div class="k">Downforce still to find (ClA)</div><div class="v">${f(a.equiv_ClA_deficit, 1)}</div><div class="d">car ${f(b.concept_aero.corner.ClA)} · benchmark ${f(b.benchmark_car.ClA_corner)}</div></div>
    <div class="card tile"><div class="k">Sign-off checks passing</div><div class="v">${n.tests_pass} / ${n.tests}</div><div class="d">${n.tests - n.tests_pass} failing</div></div>
    <div class="card tile"><div class="k">Bolted joints sized</div><div class="v">${n.joints}</div><div class="d">${n.fasteners} fasteners, ${f(n.fastener_mass_kg, 1)} kg</div></div>
  </div>
  <div class="grid g32 stack">
    <div class="card"><h2>Median qualifying gap to the fastest car, 2026 field re-run under 2027 rules</h2><div id="ladder"></div></div>
    <div class="card"><h2>Downforce by component, latest full-car CFD (${esc(last?.name ?? "none")})</h2>
      <div class="legend"><span><i style="background:${C.s1}"></i>downforce</span><span><i style="background:${C.s2}"></i>lift</span></div><div id="comp"></div>
      <p class="muted" style="margin:10px 0 0">Vehicle model anchored to case ${esc(S.car.aero_anchor)} (${f(an?.components.total.ClA)} ClA).</p></div>
  </div>
  <div class="card stack"><div class="row sp"><h2>Biggest weaknesses</h2><button class="btn ghost" data-go="gaps">All weak points and untested areas</button></div>
    <div class="weak">${GAPS.weak.slice(0, 4).map(w => `<div>${pill(w.level, w.area)}</div><p>${esc(w.text)}</p>`).join("")}</div></div>`;
  hbar($("#ladder"), b.teams.map(t => ({ label: teamName(t.constructorId), value: t.median_gap_pct, color: t.constructorId.startsWith("AURORA") ? C.s2 : C.s1, text: f(t.median_gap_pct, 2) + " %", tip: `<b>${esc(teamName(t.constructorId))}</b>${f(t.median_gap_pct, 2)} % off the fastest car<br>equal to ${f(t.equiv_ClA_deficit, 2)} ClA of downforce` })), { labelW: 110 });
  if (last) compBars($("#comp"), last);
};

function compBars(host, c) {
  const names = { frontWing: "Front wing", floor: "Floor", rearWing: "Rear wing", body: "Body", frontWheel: "Front wheels", rearWheel: "Rear wheels", total: "Total" };
  hbar(host, Object.entries(c.components).map(([k, v]) => ({ label: names[k] || k, value: v.ClA, color: k === "total" ? C.n : v.ClA < 0 ? C.s2 : C.s1, tip: `<b>${names[k] || k}</b>ClA ${f(v.ClA, 3)}<br>CdA ${f(v.CdA, 3)}` })), { labelW: 100 });
}

V.benchmark = el => {
  const b = S.benchmark, a = aurora();
  const err = b.tracks.map(t => Math.abs(t.err_pct)), mean = err.reduce((x, y) => x + y, 0) / err.length;
  el.innerHTML = `
  <h1>Benchmark against the grid</h1>
  <p class="sub">A benchmark car is fitted so the lap simulator reproduces every 2026 pole lap (mean error ${f(mean)} %, worst ${f(Math.max(...err))} %). Both cars are then run under 2027 rules. AURORA-27 is ${f(a.median_gap_pct, 1)} % slower. 2027 results are not used yet because that season has not been raced.</p>
  <div class="grid g2">
    <div class="card"><h2>AURORA-27 gap to the benchmark car by circuit</h2><div id="trk"></div></div>
    <div class="card"><h2>The 2026 field, and where AURORA-27 would sit</h2><div id="ladder"></div></div>
  </div>
  <div class="grid stack">
    <div class="card"><h2>Lap times</h2><div class="scroll"><table><thead><tr><th>Circuit</th><th class="num">2026 pole</th><th class="num">Simulated</th><th class="num">Error</th><th class="num">Benchmark 2027</th><th class="num">AURORA-27</th><th class="num">Gap</th><th class="num">Top speed, km/h</th></tr></thead><tbody>
      ${b.tracks.map(t => `<tr><td>${esc(t.track)}</td><td class="num">${lapt(t.pole_2026)}</td><td class="num">${lapt(t.sim_2026)}</td><td class="num">${f(t.err_pct)} %</td><td class="num">${lapt(t.bench_2027)}</td><td class="num">${lapt(t.aurora_2027)}</td><td class="num">${f(t.gap_pct, 1)} %</td><td class="num">${f(t.vmax_aurora, 0)} vs ${f(t.vmax_bench, 0)}</td></tr>`).join("")}
      </tbody></table></div>
      <p class="muted" style="margin:10px 0 0">Left out: ${Object.entries(b.excluded).map(([k, v]) => `${esc(k)} (${esc(v)})`).join("; ")}.</p></div>
    <div class="card"><h2>What a change is worth on an average lap</h2><div id="sens"></div><p class="muted" style="margin:8px 0 0">Seconds per lap on a ${f(b.mean_lap_s, 1)} s lap. Negative is faster.</p></div>
  </div>`;
  hbar($("#trk"), [...b.tracks].sort((x, y) => y.gap_pct - x.gap_pct).map(t => ({ label: t.track, value: t.gap_pct, color: C.s2, text: f(t.gap_pct, 1) + " %", tip: `<b>${esc(t.track)}</b>AURORA-27 ${lapt(t.aurora_2027)}<br>benchmark ${lapt(t.bench_2027)}` })), { labelW: 100 });
  hbar($("#ladder"), b.teams.map(t => ({ label: teamName(t.constructorId), value: t.median_gap_pct, color: t.constructorId.startsWith("AURORA") ? C.s2 : C.s1, text: f(t.median_gap_pct, 2) + " %" })), { labelW: 110 });
  hbar($("#sens"), Object.entries(b.sensitivities_s).map(([k, v]) => ({ label: k, value: v, color: C.n, text: (v > 0 ? "+" : "") + f(v, 2) + " s" })), { labelW: 170 });
};

V.aero = el => {
  const cases = [...S.cfd].reverse(), fc = fullCars();
  sel.cfd ??= cases[0]?.name;
  const c = S.cfd.find(x => x.name === sel.cfd) || cases[0];
  el.innerHTML = `
  <h1>Aerodynamics</h1>
  <p class="sub">${S.cfd.length} CFD cases, ${fc.length} of them the full car. Downforce and drag are areas times coefficients (ClA, CdA, in m²) at 180 km/h. The benchmark car needs about ${f(S.benchmark.benchmark_car.ClA_corner, 1)}.</p>
  <div class="card"><h2>Full-car downforce, run by run</h2><div id="dev"></div></div>
  <div class="grid g2 stack">
    <div class="card"><div class="row sp"><h2>Cases</h2><div class="seg" id="cfdf"><button data-f="all">All</button><button data-f="full">Full car</button><button data-f="part">Component studies</button></div></div>
      <div class="scroll"><table><thead><tr><th>Case</th><th>Scope</th><th class="num">ClA</th><th class="num">CdA</th><th class="num">Cells</th></tr></thead><tbody id="cfdrows"></tbody></table></div></div>
    <div class="card"><div class="row sp"><h2>${esc(c.name)}</h2>${c.name === S.car.aero_anchor ? pill("good", "vehicle model anchor") : ""}</div>
      <div id="comp"></div><h2 style="margin-top:16px">Convergence of total ClA</h2><div id="conv"></div>
      <p class="muted">${(c.cells || 0).toLocaleString()} cells, ${c.iterations} iterations, last three saves vary by ${f(c.spread, 3)}.</p></div>
  </div>
  <div class="card stack"><h2>Pressure and flow pictures, ${esc(c.name)}</h2><div class="imgs">${c.images.length ? c.images.map(i => `<img src="img/${esc(i)}" alt="${esc(i)}" onerror="this.remove()">`).join("") : '<p class="muted">No pictures saved for this case.</p>'}</div></div>`;
  line($("#dev"), fc.map(x => ({ label: x.name.replace(/_.*/, ""), value: x.components.total.ClA, tip: `<b>${esc(x.name)}</b>ClA ${f(x.components.total.ClA, 3)}<br>CdA ${f(x.components.total.CdA, 3)}` })), { height: 200 });
  compBars($("#comp"), c);
  const h = Object.entries(c.history);
  if (h.length > 1) line($("#conv"), h.map(([k, v]) => ({ label: k, value: v })), { height: 150, digits: 3, color: C.n }); else $("#conv").innerHTML = '<p class="muted">One saved step only.</p>';
  const draw = () => {
    const flt = sel.cfdf || "all";
    document.querySelectorAll("#cfdf button").forEach(b => b.classList.toggle("on", b.dataset.f === flt));
    $("#cfdrows").innerHTML = cases.filter(x => flt === "all" || (flt === "full") === x.full_car).map(x => `<tr class="click ${x.name === c.name ? "sel" : ""}" data-c="${esc(x.name)}"><td>${esc(x.name)}</td><td class="muted">${x.full_car ? "full car" : Object.keys(x.components).filter(k => k !== "total").join(", ")}</td><td class="num">${f(x.components.total.ClA, 3)}</td><td class="num">${f(x.components.total.CdA, 3)}</td><td class="num">${((x.cells || 0) / 1e6).toFixed(2)} M</td></tr>`).join("");
  };
  draw();
  $("#cfdf").onclick = e => { if (e.target.dataset.f) { sel.cfdf = e.target.dataset.f; draw(); } };
  $("#cfdrows").onclick = e => { const tr = e.target.closest("tr"); if (tr) { sel.cfd = tr.dataset.c; render(); } };
  el.querySelectorAll(".imgs img").forEach(img => img.onclick = () => zoom(img.src));
};

function zoom(src) { const d = document.createElement("dialog"); d.innerHTML = `<img src="${src}">`; d.onclick = () => d.remove(); document.body.append(d); d.showModal(); }

V.tests = el => {
  const t = S.tests, bad = t.filter(x => !x.ok);
  el.innerHTML = `<h1>Sign-off tests</h1><p class="sub">${t.length - bad.length} of ${t.length} checks pass. Each one is recomputed from the car definition and the regulations when the report is run.</p>
  <div class="card"><div class="row" style="margin-bottom:10px"><input id="q" placeholder="Filter checks" size="34"><div class="seg" id="tf"><button data-f="all">All ${t.length}</button><button data-f="fail">Failing ${bad.length}</button></div></div>
  <div class="scroll" style="max-height:70vh"><table><thead><tr><th>Check</th><th>Result</th><th>Detail</th></tr></thead><tbody id="trows"></tbody></table></div></div>`;
  const draw = () => {
    const q = $("#q").value.toLowerCase(), fl = sel.tf || "all";
    document.querySelectorAll("#tf button").forEach(b => b.classList.toggle("on", b.dataset.f === fl));
    $("#trows").innerHTML = t.filter(x => (fl === "all" || !x.ok) && (x.test + x.detail).toLowerCase().includes(q)).map(x => `<tr><td>${esc(x.test)}</td><td>${pill(x.ok ? "good" : "critical", x.ok ? "Pass" : "Fail")}</td><td class="muted">${esc(x.detail)}</td></tr>`).join("");
  };
  draw(); $("#q").oninput = draw; $("#tf").onclick = e => { if (e.target.dataset.f) { sel.tf = e.target.dataset.f; draw(); } };
};

V.parts = el => {
  sel.pt ??= "joints";
  const J = S.joints, B = S.bom, n = S.counts;
  el.innerHTML = `<h1>Parts and joints</h1><p class="sub">${n.joints} bolted joints with ${n.fasteners} fasteners, each sized for a stated load. ${n.bom_parts} parts in the bill of materials, ${f(n.bom_mass_kg, 0)} kg drawn in CAD.</p>
  <div class="card"><div class="row" style="margin-bottom:10px"><div class="seg" id="pt"><button data-f="joints">Bolted joints</button><button data-f="bom">Bill of materials</button></div><input id="q" placeholder="Filter" size="30"></div>
  <div class="scroll" style="max-height:70vh"><table id="ptab"></table></div></div>`;
  const draw = () => {
    const q = $("#q").value.toLowerCase();
    document.querySelectorAll("#pt button").forEach(b => b.classList.toggle("on", b.dataset.f === sel.pt));
    if (sel.pt === "joints") $("#ptab").innerHTML = `<thead><tr><th>Joint</th><th>System</th><th>Fastener</th><th class="num">Qty</th><th class="num">Tension, kN</th><th class="num">Shear, kN</th><th class="num">Reserve</th><th class="num">Torque, Nm</th><th>Status</th><th>Load case</th></tr></thead><tbody>` +
      J.filter(j => (j.joint + j.system + j.fastener + j.basis).toLowerCase().includes(q)).map(j => `<tr><td>${esc(j.joint)}</td><td class="muted">${esc(j.system)}</td><td>${esc(j.fastener)}</td><td class="num">${esc(j.fasteners)}</td><td class="num">${f(j.tension_kN, 1)}</td><td class="num">${f(j.shear_kN, 1)}</td><td class="num">${f(j.reserve)}</td><td class="num">${f(j.torque_Nm, 0)}</td><td>${pill(j.ok === "True" ? "good" : "critical", j.ok === "True" ? "Pass" : "Fail")}</td><td class="muted">${esc(j.basis)}</td></tr>`).join("") + "</tbody>";
    else $("#ptab").innerHTML = `<thead><tr><th>Part</th><th>Group</th><th>Material</th><th>Mass from</th><th class="num">Mass, kg</th><th>Budget line</th></tr></thead><tbody>` +
      B.filter(p => (p.part + p.group + p.material + p.line).toLowerCase().includes(q)).map(p => `<tr><td>${esc(p.part)}</td><td class="muted">${esc(p.group)}</td><td>${esc(p.material)}</td><td class="muted">${esc(p.method)}</td><td class="num">${f(p.mass_kg, 3)}</td><td class="muted">${esc(p.line)}</td></tr>`).join("") + "</tbody>";
  };
  draw(); $("#q").oninput = draw; $("#pt").onclick = e => { if (e.target.dataset.f) { sel.pt = e.target.dataset.f; draw(); } };
};

V.gaps = el => {
  el.innerHTML = `<h1>Weak points and what has not been tested</h1><p class="sub">An honest list, kept by hand in <code>f1car/ui/static/gaps.json</code> and last updated ${esc(GAPS.updated)}.</p>
  <div class="card"><h2>Where the car is weak</h2><div class="weak">${GAPS.weak.map(w => `<div>${pill(w.level, w.area)}</div><p>${esc(w.text)}</p>`).join("")}</div></div>
  <h2 style="margin:22px 0 10px">Tests a Formula 1 team runs that this project has not done yet</h2>
  <div class="grid g2">${GAPS.untested.map(u => `<div class="card"><h2>${esc(u.area)}</h2><ul class="plain">${u.items.map(i => `<li>${esc(i)}</li>`).join("")}</ul></div>`).join("")}</div>`;
};

V.run = el => {
  el.innerHTML = `<h1>Run tests, analyses and simulations</h1><p class="sub">Each button starts the same command an engineer would type. Results appear across the console when the job finishes.</p>
  <div class="grid g2">
    <div class="card"><h2>Analyses</h2>${Object.entries(S.jobs).map(([k, j]) => `<div class="job"><div><b>${esc(j.title)}</b><small>${esc(j.what)} About ${esc(j.time)}.</small></div><button class="btn ghost" data-job="${k}">Run</button></div>`).join("")}</div>
    <div><div class="card"><h2>New CFD case</h2>
      <p class="muted" style="margin-top:0">Meshes and solves the current car at 180 km/h. Floor and body alone take about 25 minutes; the full car about an hour. One case at a time.</p>
      <div class="row"><label>Name <input id="cname" value="ui_case" size="12"></label><label>Ride height front <input id="rf" value="25" size="3"></label><label>rear <input id="rr" value="42" size="3"> mm</label></div>
      <div class="row" style="margin:12px 0">${S.regions.map(r => `<label class="pill"><input type="checkbox" class="reg" value="${r}" checked style="margin:0"> ${r}</label>`).join("")}</div>
      <button class="btn" id="cfdgo">Start CFD case</button> <span id="cfdmsg" class="muted"></span></div>
    <div class="live stack" data-empty="1"></div>
    <div class="card stack"><h2>Jobs</h2><div id="jobs"><p class="muted">Nothing run from the console yet.</p></div></div></div>
  </div>`;
  el.onclick = async e => {
    const j = e.target.dataset.job;
    if (j) { e.target.disabled = true; await post("api/run?job=" + j, {}); pollJobs(); setTimeout(() => (e.target.disabled = false), 1500); }
    if (e.target.id === "cfdgo") {
      const r = await post("api/run?job=cfd", { name: $("#cname").value, rf: $("#rf").value, rr: $("#rr").value, regions: [...document.querySelectorAll(".reg:checked")].map(x => x.value) });
      $("#cfdmsg").textContent = r.error || "Started."; pollJobs();
    }
    if (e.target.dataset.stop) { await post("api/stop", { id: e.target.dataset.stop }); pollJobs(); }
  };
  if (STATIC) { el.querySelectorAll("[data-job], #cfdgo").forEach(b => (b.disabled = true)); $("#cfdmsg").textContent = "This is a snapshot: runs are started from the project session or the local console."; }
  pollJobs();
};

const post = (url, body) => fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then(r => r.json());
let jobTimer = null, wasRunning = false;
async function pollJobs() {
  clearTimeout(jobTimer);
  const jobs = await getJ("jobs"); let act = await getJ("activity"); ACT = Array.isArray(act) ? { at: Date.now() / 1000, runs: act } : act;
  drawLive();
  const running = jobs.filter(j => j.status === "running");
  const nrun = running.length + ACT.runs.filter(r => !running.some(j => j.title.endsWith(" " + r.name))).length;
  $("#sidefoot").innerHTML = (nrun ? pill("run", `${nrun} job${nrun > 1 ? "s" : ""} running`) : "") + (STATIC ? `<p style="margin:10px 0 8px">Data as of ${new Date(ACT.at * 1000).toLocaleTimeString([], { timeStyle: "short" })} (${ago(ACT.at)}). This hosted page is a snapshot: it changes only when a new one is published, after each run finishes. Refresh loads the latest published snapshot.</p><button class="btn ghost" id="refresh">Refresh now</button>${refreshNote ? `<p id="refnote" style="margin:8px 0 0">${refreshNote}</p>` : ""}` : "");
  const host = $("#jobs");
  if (host && jobs.length) {
    const open = new Set([...host.querySelectorAll("details[open]")].map(d => d.dataset.id));
    host.innerHTML = jobs.slice(0, 12).map(j => `<details data-id="${j.id}" ${open.has(j.id) || (j.status === "running" && !open.size) ? "open" : ""}><summary class="row sp" style="padding:8px 0;cursor:pointer"><span><b>${esc(j.title)}</b> <span class="muted">${new Date(j.started * 1000).toLocaleTimeString()}${j.progress ? " · " + esc(j.progress) : ""}</span></span>
      <span class="row">${pill(j.status === "running" ? "run" : j.status === "done" ? "good" : "critical", j.status === "running" ? "Running" : j.status === "done" ? "Done" : j.status === "stopped" ? "Stopped" : "Failed")}${j.status === "running" ? `<button class="btn ghost" data-stop="${j.id}">Stop</button>` : ""}</span></summary><pre class="log">${esc(j.tail) || "(no output yet)"}</pre></details>`).join("");
    host.querySelectorAll("details[open] pre").forEach(p => (p.scrollTop = p.scrollHeight));
  }
  if (STATIC && lastAt && ACT.at !== lastAt) { await load(); if (view !== "car") render(); }      // a newer snapshot was published
  lastAt = ACT.at;
  if (wasRunning && !running.length) { await load(); if (view !== "run" && view !== "car") render(); }
  wasRunning = running.length > 0;
  const live = running.length || ACT.runs.length;
  jobTimer = setTimeout(pollJobs, STATIC ? 60000 : live ? 3000 : 10000);
}

const ago = t => { const m = Math.round((Date.now() / 1000 - t) / 60); return m < 1 ? "just now" : m < 60 ? `${m} min ago` : `${Math.round(m / 60)} h ago`; };
let lastAt = 0;
let refreshNote = "";
document.addEventListener("click", async e => { if (e.target.id === "refresh") { e.target.textContent = "Checking…"; const before = ACT.at; lastAt = 0; try { await load(); refreshNote = ""; await pollJobs(); refreshNote = ACT.at === before ? "No newer snapshot yet. If one was just published and this does not change, close the console and open it again." : "Updated."; } catch (err) { refreshNote = "Could not load the data. Close the console and open it again."; } await pollJobs(); if (view !== "car") render(); } });
// Live CFD runs, however they were started
const dur = s => (s < 90 ? `${Math.round(s)} s` : `${Math.round(s / 60)} min`);
function drawLive() {
  document.querySelectorAll(".live").forEach(host => {
    if (!ACT.runs.length) { host.innerHTML = host.dataset.empty ? `<div class="card"><h2>Running now</h2><p class="muted" style="margin:0">No CFD case is running.</p></div>` : ""; return; }
    host.innerHTML = `<div class="card"><div class="row sp"><h2>Running now and queued</h2><span class="muted">${STATIC ? "as of " + new Date(ACT.at * 1000).toLocaleTimeString([], { timeStyle: "short" }) + ", " + ago(ACT.at) : "live"}</span></div>${ACT.runs.map(r => `
      <div class="run"><div class="row sp"><span><b>CFD case ${esc(r.name)}</b> <span class="muted">${r.stage === "queued" ? "queued, starts when the run ahead finishes" : (r.stage === "meshing" ? "meshing" : `iteration ${r.iteration} of ${r.total}`) + ` · started ${new Date(r.started * 1000).toLocaleTimeString([], { timeStyle: "short" })}` + (r.eta_s ? ` · about ${dur(r.eta_s)} left` : "")}</span></span>${r.stage === "queued" ? pill("", "queued") : pill("run", Math.round(r.progress * 100) + " %")}</div>${r.why ? `<div class="muted" style="margin:4px 0">${esc(r.why)}</div>` : ""}
      <div class="bar"><i style="width:${r.progress * 100}%"></i></div>
      ${Object.keys(r.history).length ? `<div class="muted" style="margin-top:6px">Total ClA so far: ${Object.entries(r.history).map(([k, v]) => `<span class="step">${k}: <b>${f(v, 3)}</b></span>`).join(" ")}</div>` : ""}</div>`).join("")}</div>`;
  });
}

// ---------------------------------------------------------------- 3D car
V.car = async el => {
  el.innerHTML = `<h1>3D car</h1><p class="sub">Every part in the CAD model, straight from the same geometry the CFD and the mass budget use. Paint, carbon, rubber and metal finishes and the yellow tyre markings are for display only. Drag to orbit, scroll or pinch to zoom, click or tap a part for its details.</p><div id="view3d"><p class="muted pad" id="v3msg">Loading the model…</p></div>`;
  const host = $("#view3d");
  if (!S.vendor) return ($("#v3msg").innerHTML = "The 3D library is not installed. Run <code>tools/fetch_ui_vendor.sh</code> once, then reload.");
  if (!S.mesh) return ($("#v3msg").innerHTML = "No 3D model yet. Use Run → Rebuild 3D model, then come back.");
  const [THREE, { OrbitControls }, meta] = await Promise.all([import("./vendor/three.module.js"), import("./vendor/OrbitControls.js"), fetch("mesh/ui_mesh.json").then(r => r.json())]);
  const buf = Uint8Array.from(atob(meta.data), c => c.charCodeAt(0)).buffer;
  if (view !== "car") return;
  const P = new Float32Array(buf, 0, meta.vertices * 3), I = new Uint32Array(buf, meta.vertices * 12, meta.indices);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(32, host.clientWidth / host.clientHeight, 50, 60000);
  const rnd = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  const size = () => { const w = host.clientWidth; return innerWidth <= 760 ? [w, Math.round(Math.min(w * 0.82, innerHeight * 0.55))] : [w, host.clientHeight]; };   // phone: the picture gets its own block, controls sit below it
  rnd.setPixelRatio(Math.min(devicePixelRatio, 2)); rnd.setSize(...size()); host.replaceChildren(rnd.domElement); cam.aspect = size()[0] / size()[1]; cam.updateProjectionMatrix();
  rnd.toneMapping = THREE.ACESFilmicToneMapping; rnd.toneMappingExposure = 1.05; rnd.shadowMap.enabled = true; rnd.shadowMap.type = THREE.PCFSoftShadowMap;
  { // studio reflections, built here so no extra file is needed: a dark room with a few bright light panels, baked into an environment map
    const room = new THREE.Scene(), box = (w, h, d, x, y, z, c, k) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.BackSide })); m.position.set(x, y, z); room.add(m); return m; };
    box(40, 20, 40, 0, 8, 0, 0x2a2d33, 1); box(40, 0.2, 40, 0, -2, 0, 0x15171a, 1);
    for (const [w, d, x, y, z, k] of [[18, 6, 0, 17.5, 0, 9], [5, 12, -14, 17.5, 8, 6], [5, 12, 14, 17.5, -8, 6]]) box(w, 0.2, d, x, y, z, 0xffffff, k).material.side = THREE.DoubleSide;
    for (const [x, z, k] of [[-19.5, 0, 3], [19.5, 0, 2], [0, 19.5, 2.5], [0, -19.5, 1.5]]) box(x ? 0.2 : 14, 6, x ? 14 : 0.2, x, 7, z, 0xdfe8ff, k).material.side = THREE.DoubleSide;
    const pm = new THREE.PMREMGenerator(rnd); scene.environment = pm.fromScene(room, 0.03).texture; pm.dispose();
  }
  scene.add(new THREE.HemisphereLight(0xffffff, 0x30343a, 0.35));
  const sun = new THREE.DirectionalLight(0xffffff, 2.0); sun.position.set(-1500, 6000, 3200); sun.target.position.set(1500, 0, 0); scene.add(sun, sun.target);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 4; sun.shadow.radius = 5;
  Object.assign(sun.shadow.camera, { left: -3600, right: 3600, top: 2400, bottom: -2400, near: 500, far: 12000 }); sun.shadow.camera.updateProjectionMatrix();
  const ground = new THREE.Mesh(new THREE.CircleGeometry(9000, 64), new THREE.MeshStandardMaterial({ color: 0x0e0f11, roughness: 0.6, metalness: 0.1 })); ground.rotation.x = -Math.PI / 2; ground.position.set(1500, -1, 0); ground.receiveShadow = true; scene.add(ground);
  const grid = new THREE.GridHelper(9000, 36, 0x2c2f33, 0x202326); grid.position.set(1400, 0, 0); grid.material.transparent = true; grid.material.opacity = 0.5; scene.add(grid);
  // Surface finish by what the part is made of (the CAD colour says which): painted bodywork, bare carbon, rubber, machined metal
  const same = (c, r, g, b) => Math.abs(c[0] - r) + Math.abs(c[1] - g) + Math.abs(c[2] - b) < 0.02;
  const finish = p => {
    const c = p.colour, col = new THREE.Color().setRGB(...c, THREE.SRGBColorSpace);
    if (same(c, 0.07, 0.07, 0.07)) return new THREE.MeshStandardMaterial({ color: 0x0b0b0c, roughness: 0.88, metalness: 0, envMapIntensity: 0.55 });                    // tyre rubber
    if (same(c, 0.05, 0.25, 0.55) || same(c, 0.95, 0.55, 0.1)) return new THREE.MeshPhysicalMaterial({ color: col, roughness: 0.38, metalness: 0.25, clearcoat: 1, clearcoatRoughness: 0.06 });   // paint under lacquer
    if (same(c, 0.13, 0.13, 0.15) || same(c, 0.2, 0.2, 0.25)) return new THREE.MeshPhysicalMaterial({ color: 0x141518, roughness: 0.42, metalness: 0.35, clearcoat: 0.7, clearcoatRoughness: 0.25 });   // lacquered carbon
    if (same(c, 0.25, 0.22, 0.22)) return new THREE.MeshStandardMaterial({ color: col, roughness: 0.7, metalness: 0.3 });                                            // carbon brake disc
    if (same(c, 0.5, 0.35, 0.2)) return new THREE.MeshStandardMaterial({ color: col, roughness: 0.8, metalness: 0 });                                                // plank
    if (same(c, 0.6, 0.6, 0.63)) return new THREE.MeshStandardMaterial({ color: 0x2b2d31, roughness: 0.32, metalness: 0.9 });                                        // forged wheel, dark finish
    const metal = [[0.62, 0.64, 0.68], [0.75, 0.77, 0.8], [0.55, 0.5, 0.45], [0.8, 0.45, 0.2], [0.75, 0.3, 0.2]].some(m => same(c, ...m));
    return new THREE.MeshStandardMaterial({ color: col, roughness: metal ? 0.3 : 0.55, metalness: metal ? 0.9 : 0.15 });
  };
  // Smooth shading across the joins between CAD faces, sharp where the surface really turns a corner (more than 38 degrees)
  const shade = (v, idx) => {
    const nt = idx.length / 3, fn = new Float32Array(nt * 3), by = new Map(), out = new Float32Array(nt * 9), pos = new Float32Array(nt * 9), keys = new Array(nt * 3), cos = Math.cos(38 * Math.PI / 180);
    for (let t = 0; t < nt; t++) {
      const a = idx[t * 3] * 3, b = idx[t * 3 + 1] * 3, c = idx[t * 3 + 2] * 3;
      const ux = v[b] - v[a], uy = v[b + 1] - v[a + 1], uz = v[b + 2] - v[a + 2], wx = v[c] - v[a], wy = v[c + 1] - v[a + 1], wz = v[c + 2] - v[a + 2];
      fn[t * 3] = uy * wz - uz * wy; fn[t * 3 + 1] = uz * wx - ux * wz; fn[t * 3 + 2] = ux * wy - uy * wx;          // length = twice the area, so big faces count for more
      for (let k = 0; k < 3; k++) { const o = idx[t * 3 + k] * 3, key = Math.round(v[o] * 20) + "," + Math.round(v[o + 1] * 20) + "," + Math.round(v[o + 2] * 20); let l = by.get(key); if (!l) by.set(key, l = []); l.push(t); keys[t * 3 + k] = l; pos.set(v.subarray(o, o + 3), t * 9 + k * 3); }
    }
    for (let t = 0; t < nt; t++) {
      const ax = fn[t * 3], ay = fn[t * 3 + 1], az = fn[t * 3 + 2], al = Math.hypot(ax, ay, az) || 1;
      for (let k = 0; k < 3; k++) {
        let x = 0, y = 0, z = 0;
        for (const u of keys[t * 3 + k]) { const bx = fn[u * 3], by2 = fn[u * 3 + 1], bz = fn[u * 3 + 2], bl = Math.hypot(bx, by2, bz) || 1; if ((ax * bx + ay * by2 + az * bz) / (al * bl) > cos) { x += bx; y += by2; z += bz; } }
        const l = Math.hypot(x, y, z) || 1, o = t * 9 + k * 3; out[o] = x / l; out[o + 1] = y / l; out[o + 2] = z / l;
      }
    }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setAttribute("normal", new THREE.BufferAttribute(out, 3)); return g;
  };
  const groups = {}, meshes = [];
  for (const p of meta.parts) {
    const v = new Float32Array(p.nv * 3);
    for (let i = 0; i < p.nv; i++) { const o = (p.v0 + i) * 3; v[i * 3] = P[o]; v[i * 3 + 1] = P[o + 2]; v[i * 3 + 2] = P[o + 1]; }       // car X, Z, Y -> scene x, y, z
    const idx = Int32Array.from(I.subarray(p.i0, p.i0 + p.ni)); for (let t = 0; t < idx.length; t += 3) { const s = idx[t + 1]; idx[t + 1] = idx[t + 2]; idx[t + 2] = s; }   // the axis swap mirrors the part, so turn each triangle back to face outwards
    const m = new THREE.Mesh(shade(v, idx), finish(p)); m.material.side = THREE.DoubleSide; m.castShadow = m.receiveShadow = p.group !== "fasteners";
    m.userData = p; (groups[p.group] ??= new THREE.Group()).add(m); meshes.push(m);
    if (/_tyre_/.test(p.name)) {            // compound marking on both sidewalls: display only, not part of the CAD
      m.geometry.computeBoundingBox(); const bb = m.geometry.boundingBox, R = (bb.max.x - bb.min.x) / 2, cx = (bb.max.x + bb.min.x) / 2, cy = (bb.max.y + bb.min.y) / 2;
      for (const z of [bb.min.z - 0.6, bb.max.z + 0.6]) { const r = new THREE.Mesh(new THREE.RingGeometry(R * 0.775, R * 0.8, 96), new THREE.MeshStandardMaterial({ color: 0xf2c230, roughness: 0.7, side: THREE.DoubleSide })); r.position.set(cx, cy, z); groups[p.group].add(r); }
    }
  }
  Object.values(groups).forEach(g => scene.add(g));
  { const k = Math.max(1, 1.3 / cam.aspect); cam.position.set(1500 - 6700 * k, 350 + 2550 * k, 5600 * k); }      // narrow screen: stand further back so the whole car fits
  const ctl = new OrbitControls(cam, rnd.domElement); ctl.target.set(1500, 350, 0); ctl.enableDamping = true; ctl.update();
  const hud = document.createElement("div"); hud.className = "hud";
  hud.innerHTML = `<div class="card"><b>Systems</b>${Object.keys(groups).map(g => `<label><input type="checkbox" data-g="${g}" checked> ${g} <span class="muted" style="margin-left:auto">${groups[g].children.length}</span></label>`).join("")}</div>
    <div class="card"><label><input type="checkbox" id="xray"> See through the bodywork</label><label style="display:block">Explode <input type="range" id="expl" min="0" max="1" step="0.01" value="0" style="width:100%"></label></div>
    <div class="card muted">${meta.parts.length} parts · ${(meta.indices / 3).toLocaleString()} triangles</div>`;
  const info = document.createElement("div"); info.className = "info3d card"; info.hidden = true; host.append(hud, info);
  const lift = { aero: [0, 1, 0], chassis: [0, 0.35, 0], suspension: [0, 0, 1], powertrain: [0.5, 0.75, 0], systems: [0, 0.55, 0], fasteners: [0, 0, 0] };
  hud.oninput = e => {
    if (e.target.dataset.g) groups[e.target.dataset.g].visible = e.target.checked;
    if (e.target.id === "xray") meshes.forEach(m => { if (["aero", "chassis"].includes(m.userData.group)) { m.material.transparent = e.target.checked; m.material.opacity = e.target.checked ? 0.16 : 1; m.material.depthWrite = !e.target.checked; } });
    if (e.target.id === "expl") for (const g in groups) { const k = e.target.value * 1500, d = lift[g] || [0, 0, 0]; groups[g].position.set(d[0] * k, d[1] * k, 0); if (g === "suspension") groups[g].scale.set(1, 1, 1 + 0.5 * e.target.value); }
  };
  const ray = new THREE.Raycaster(), mouse = new THREE.Vector2(); let picked = null, down = null;
  rnd.domElement.onpointerdown = e => (down = [e.clientX, e.clientY]);
  rnd.domElement.onpointerup = e => {
    if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return;
    const r = rnd.domElement.getBoundingClientRect(); mouse.set((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1); ray.setFromCamera(mouse, cam);
    const hit = ray.intersectObjects(meshes.filter(m => m.parent.visible && !m.material.transparent))[0];
    if (picked) picked.material.emissive.set(0);
    picked = hit?.object; info.hidden = !picked;
    if (picked) { picked.material.emissive.set(0x1f5fae); const p = picked.userData, row = S.bom.find(b => b.part === p.name);
      info.innerHTML = `<b>${esc(p.name.replace(/_/g, " "))}</b><div class="muted">${esc(p.group)}</div><table style="margin-top:6px"><tr><td class="muted">Size</td><td class="num">${p.size.join(" × ")} mm</td></tr><tr><td class="muted">Volume</td><td class="num">${p.volume_cm3.toLocaleString()} cm³</td></tr>${row ? `<tr><td class="muted">Material</td><td class="num">${esc(row.material)}</td></tr><tr><td class="muted">Mass</td><td class="num">${f(row.mass_kg, 3)} kg</td></tr>` : ""}</table>`; }
  };
  const fit = () => { if (!host.isConnected) return; const [w, h] = size(); cam.aspect = w / h; cam.updateProjectionMatrix(); rnd.setSize(w, h); };
  addEventListener("resize", fit);
  (function tick() { if (!host.isConnected) { rnd.dispose(); removeEventListener("resize", fit); return; } ctl.update(); rnd.render(scene, cam); requestAnimationFrame(tick); })();
};

// ---------------------------------------------------------------- shell
// Plain-English glossary: every term below is underlined wherever it appears; tap or hover for the meaning.
const GLOSS = {
  "CFD": ["Computational fluid dynamics", "Simulating the airflow around the car on a computer instead of in a wind tunnel."],
  "ClA": ["Downforce figure (lift coefficient × frontal area, m²)", "How much the air presses the car onto the track. Bigger is better. A front-running car has about 5.3."],
  "CdA": ["Drag figure (drag coefficient × frontal area, m²)", "How hard the air holds the car back. Smaller is better."],
  "downforce": ["Downforce", "Air pressure pushing the car down onto the track, which lets the tyres grip harder in corners."],
  "drag": ["Drag", "Air resistance holding the car back on the straights."],
  "lift": ["Lift", "The opposite of downforce: air pulling a part upwards, which costs grip."],
  "benchmark car": ["Benchmark car", "An imaginary front-running car, tuned so our lap simulator reproduces the real 2026 pole laps. It is the target we measure against."],
  "mesh": ["Mesh", "The millions of small cells the air around the car is divided into for a simulation. A finer mesh is more accurate and slower."],
  "iteration": ["Iteration", "One step of the simulation. The answer settles gradually; our runs take 650 steps."],
  "converge": ["Converged", "The simulation's answer has stopped changing from step to step, so it can be trusted."],
  "diverged": ["Diverged", "The simulation became unstable and produced nonsense. Its numbers are thrown away."],
  "ride height": ["Ride height", "The gap between the underside of the car and the track."],
  "rake": ["Rake", "The car sitting nose-down, with the rear higher than the front."],
  "balance": ["Aero balance", "The share of downforce carried by the front wheels. Too much at the front or rear makes the car hard to drive."],
  "floor": ["Floor", "The shaped underside of the car. On a modern F1 car it makes most of the downforce."],
  "diffuser": ["Diffuser", "The upswept rear of the floor. It lets the fast air under the car slow down smoothly, which is what creates suction under the floor."],
  "ground effect": ["Ground effect", "Suction created by squeezing air through the narrow gap between the floor and the track."],
  "wake": ["Wake", "The slow, messy air left behind a part, especially the wheels. It hurts anything downstream of it."],
  "vortex": ["Vortex", "A spinning tube of air, like a small tornado. Teams create them on purpose to steer and seal the airflow."],
  "outwash": ["Outwash", "Shaping the front of the car to push the dirty air from the front wheels outwards, away from the floor."],
  "endplate": ["Endplate", "The vertical plate at each tip of a wing."],
  "anchor": ["Aero anchor", "The simulation run whose numbers the lap-time model currently uses for our car."],
  "screen": ["Screening run", "A quick, coarse simulation used to rank ideas before spending an hour on a full run."],
  "sign-off": ["Sign-off check", "A pass/fail test the design must meet: a regulation limit, a strength margin, a mass target and so on."],
  "bolted joint": ["Bolted joint", "Two parts clamped together by bolts, each sized for the load it has to carry."],
  "fastener": ["Fastener", "A bolt, screw, nut or stud."],
  "preload": ["Preload", "The clamping force a tightened bolt holds, which keeps a joint from opening or slipping."],
  "fatigue": ["Fatigue", "Metal cracking after many repeated load cycles, even at loads far below its breaking strength."],
  "BOM": ["Bill of materials", "The full list of parts in the car, with material and mass."],
  "CAD": ["Computer-aided design", "The 3D computer model of every part."],
  "FIA": ["Fédération Internationale de l'Automobile", "The governing body that writes the Formula 1 rules."],
  "ERS": ["Energy recovery system", "The hybrid part of the power unit: a battery and electric motor that harvest energy under braking and deploy it for extra power."],
  "MGU-K": ["Motor generator unit, kinetic", "The electric motor-generator connected to the engine. It recovers braking energy and adds up to 350 kW."],
  "PU": ["Power unit", "The engine together with its hybrid system."],
  "ICE": ["Internal combustion engine", "The petrol engine part of the power unit."],
  "pole": ["Pole lap", "The fastest qualifying lap at a race weekend."],
  "gap": ["Gap to benchmark", "How much slower our car is than the benchmark car, as a percentage of lap time."],
  "wall functions": ["Wall functions", "A shortcut that estimates the thin layer of slow air right at a surface instead of resolving it with very fine cells."],
  "k-omega SST": ["k-omega SST", "The standard mathematical model of turbulence used in car aerodynamics simulations."],
  "RANS": ["Reynolds-averaged Navier-Stokes", "The usual type of airflow simulation: it solves for the time-averaged flow rather than every swirl."],
  "wishbone": ["Wishbone", "A V-shaped suspension arm linking the wheel to the chassis."],
  "pushrod": ["Pushrod", "A suspension link that transmits wheel movement to the springs and dampers inside the chassis."],
  "pullrod": ["Pullrod", "As a pushrod, but mounted so it works in tension."],
  "halo": ["Halo", "The titanium hoop over the cockpit that protects the driver's head."],
  "monocoque": ["Monocoque", "The carbon-fibre survival cell the driver sits in; the car's main structure."],
};
const GKEYS = Object.keys(GLOSS).sort((a, b) => b.length - a.length);
const GRE = new RegExp("(^|[^A-Za-z0-9-])(" + GKEYS.map(k => k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + (/^[a-z]/.test(k) ? "(?:s|es|ed)?" : "")).join("|") + ")(?![A-Za-z0-9])", "gi");
const gkey = t => { const l = t.toLowerCase(); return GKEYS.find(k => /^[a-z]/.test(k) ? l === k || l === k + "s" || l === k + "es" || l === k + "ed" : t === k); };
function annotate(root) {
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, { acceptNode: n => n.parentElement.closest("svg, abbr, script, style, button, input, select, textarea, code, pre, .tip, #view3d") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
  const nodes = []; while (w.nextNode()) nodes.push(w.currentNode);
  for (const n of nodes) {
    GRE.lastIndex = 0; if (!GRE.test(n.nodeValue)) continue;
    const frag = document.createDocumentFragment(); let last = 0, m; GRE.lastIndex = 0;
    while ((m = GRE.exec(n.nodeValue))) {
      const k = gkey(m[2]); if (!k) continue;
      const st = m.index + m[1].length;
      frag.append(n.nodeValue.slice(last, st)); const a = document.createElement("abbr"); a.className = "term"; a.dataset.term = k; a.textContent = m[2]; a.tabIndex = 0; frag.append(a); last = st + m[2].length;
    }
    if (last) { frag.append(n.nodeValue.slice(last)); n.replaceWith(frag); }
  }
}
let annT = 0;
new MutationObserver(() => { clearTimeout(annT); annT = setTimeout(() => annotate($("#main")), 80); }).observe($("#main"), { childList: true, subtree: true });
const showTerm = a => { const [name, text] = GLOSS[a.dataset.term]; const r = a.getBoundingClientRect(); tip.innerHTML = `<b>${esc(name)}</b>${esc(text)}`; tip.hidden = false; const tw = Math.min(280, innerWidth - 16); tip.style.left = Math.max(8, Math.min(r.left, innerWidth - tw - 8)) + "px"; tip.style.top = (r.bottom + 6 + tip.offsetHeight > innerHeight ? r.top - tip.offsetHeight - 6 : r.bottom + 6) + "px"; };
document.addEventListener("click", e => { const a = e.target.closest && e.target.closest("abbr.term"); if (a) showTerm(a); else if (!tip.hidden && !e.target.closest("svg")) tip.hidden = true; });
document.addEventListener("mouseover", e => { const a = e.target.closest && e.target.closest("abbr.term"); if (a) showTerm(a); });
document.addEventListener("mouseout", e => { if (e.target.closest && e.target.closest("abbr.term")) tip.hidden = true; });
// Model audit: which parts of the car and the tool have been checked against something real.
const AUDIT_PILL = [["unverified", "serious"], ["absent", "critical"], ["partly", "warning"], ["found", "warning"], ["verified", "good"], ["corrected", "good"], ["complies", "good"]];   // order matters: "unverified" contains "verified"
const auditPill = t => { const k = AUDIT_PILL.find(([w]) => String(t).toLowerCase().includes(w)); return k ? pill(k[1], t) : esc(t); };
V.audit = el => {
  const A = S.audit || [];
  const all = A.flatMap(s => { const i = s.headers.findIndex(h => /status/i.test(h)); return i < 0 ? [] : s.rows.map(r => String(r[i] || "").toLowerCase()); });
  const cls = all.map(t => (AUDIT_PILL.find(([w]) => t.includes(w)) || ["", "other"])[1]);
  const n = c => cls.filter(x => x === c).length;
  el.innerHTML = `<h1>Model audit</h1><p class="sub">The car was drawn from the rulebook with simple shapes. This page lists, part by part, what has been checked against something real (a published measurement or a real car's dimensions) and what is still an unverified guess. Of ${all.length} items: ${n("good")} checked, ${n("warning")} partly, ${n("serious")} unverified, ${n("critical")} absent from the model.</p>` +
    A.map(s => { const si = s.headers.findIndex(h => /status/i.test(h)); return `<div class="card"><h2>${esc(s.title)}</h2><div style="overflow-x:auto"><table class="gl"><tr>${s.headers.map(h => `<td><b>${esc(h)}</b></td>`).join("")}</tr>${s.rows.map(r => `<tr>${r.map((c, i) => `<td style="white-space:normal">${i === si ? auditPill(c) : esc(c.replace(/\*\*/g, ""))}</td>`).join("")}</tr>`).join("")}</table></div></div>`; }).join("");
};

V.glossary = el => { el.innerHTML = `<h1>Glossary</h1><p class="sub">Every engineering term and acronym used in this console, in plain English. Anywhere else in the console, underlined words can be tapped for the same explanation.</p><div class="card"><table class="gl">${Object.entries(GLOSS).sort((a, b) => a[0].localeCompare(b[0], "en", { sensitivity: "base" })).map(([k, [n, t]]) => `<tr><td><b>${esc(k)}</b></td><td><span>${esc(n)}</span><br><span class="muted">${esc(t)}</span></td></tr>`).join("")}</table></div>`; };

function render() {
  setTimeout(drawLive, 0);
  $("#nav").innerHTML = VIEWS.map(([k, t]) => `<button data-v="${k}" class="${k === view ? "on" : ""}">${t}${k === "tests" ? `<span class="n">${S.counts.tests_pass}/${S.counts.tests}</span>` : k === "aero" ? `<span class="n">${S.cfd.length}</span>` : ""}</button>`).join("");
  const main = $("#main"); main.scrollTop = 0; tip.hidden = true;
  (V[view] || V.overview)(main);
}
let STATIC = false, ACT = { at: 0, runs: [] };
const getJ = async name => { if (!STATIC) { try { const r = await fetch("api/" + name); if (r.ok && (r.headers.get("content-type") || "").includes("json")) return r.json(); } catch (e) { /* no server: snapshot */ } STATIC = true; } return fetch(`api/${name}.json`, { cache: "no-store" }).then(r => r.json()); };
async function load() { [S, GAPS] = await Promise.all([getJ("state"), fetch("gaps.json").then(r => r.json())]); }
$("#nav").onclick = e => { const b = e.target.closest("button"); if (b) { view = b.dataset.v; location.hash = view; render(); } };
document.addEventListener("click", e => { if (e.target.dataset.go) { view = e.target.dataset.go; location.hash = view; render(); } });
let rz; addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => view !== "car" && render(), 200); });
load().then(() => { render(); pollJobs(); }).catch(e => ($("#main").innerHTML = `<p class="pad">Could not load the project data: ${esc(e.message)}</p>`));
