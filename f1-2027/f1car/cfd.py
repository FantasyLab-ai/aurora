"""Steady RANS CFD of the car with OpenFOAM (simpleFoam, k-omega SST).

Half car on a symmetry plane, moving ground, rotating wheels.  The geometry comes
straight from f1car.cad.parts, transformed into the ground frame at the design
ride heights.  Forces are reported per component so the low-order aero model can
be checked piece by piece.

    python -m f1car.cfd setup  [name]     write the case to cfd_runs/<name>
    python -m f1car.cfd results [name]    read forces -> results/cfd_<name>.json
Run the case with cfd_runs/<name>/Allrun (needs OpenFOAM v1912+ on PATH).
"""
import json
import sys
from pathlib import Path
import numpy as np
from . import ROOT, load_car, load_regs

U, RHO, NU = 50.0, 1.2, 1.5e-5
SINK = 0.008                       # tyres are pressed this far into the ground plane
REGIONS = {"frontWing": ("front_wing",), "rearWing": ("rear_wing",), "floor": ("floor", "diffuser", "plank"),
           "frontWheel": ("front_tyre", "front_rim"), "rearWheel": ("rear_tyre", "rear_rim"),
           "rearLip": ("rear_lip",),      # winglets on the rear upright (C3.14.3): stationary, carried by the wheel, own force component
           "body": ()}             # everything else that is wetted
SKIP = ("fuel_cell", "radiator", "brake", "axle", "upright")   # inside bodywork or inside the wheel
LEVELS = {"frontWing": (6, 7), "rearWing": (6, 7), "floor": (5, 5), "frontWheel": (4, 5), "rearWheel": (4, 5), "rearLip": (5, 6), "body": (4, 5)}

LAYERS = {}                       # wall layers per region, e.g. {"frontWheel": 4}; empty = none (all car runs so far). Used by tools/wheel_check.py

COOL = ("coolIn", "coolOut")      # cooling air: taken in through a window on the sidepod front face, blown out through the pod's rear deck


def _refine(tris, h):
    """Split triangles on their longest edge until no edge is longer than h (so a window can be cut out of a coarse face)."""
    out = []
    while len(tris):
        e = np.linalg.norm(tris - np.roll(tris, -1, axis=1), axis=2)            # edge i joins vertex i and i+1
        big = e.max(1) > h
        out.append(tris[~big])
        t, i = tris[big], e[big].argmax(1)
        if not len(t):
            break
        r = np.arange(len(t))
        a, b, c = t[r, i], t[r, (i + 1) % 3], t[r, (i + 2) % 3]
        m = (a + b) / 2
        tris = np.concatenate([np.stack([a, m, c], 1), np.stack([m, b, c], 1)])
    return np.concatenate(out)


HEAD = """FoamFile {{ version 2.0; format ascii; class {cls}; object {obj}; }}
"""


def write_stl(car, regs, path, parts=None, only=None):
    from .cad.parts import all_parts
    G = parts or all_parts(car, regs)
    rf, rr, L = car["wheels"]["front_ride_height"], car["wheels"]["rear_ride_height"], car["datums"]["XR"]
    od = regs["assumptions"]
    groups = {k: [] for k in REGIONS}
    cool = car.get("cfd", {}).get("cooling") or {}
    cool = cool if cool.get("enabled") and (not only or "body" in only) else {}
    if cool:
        groups.update({k: [] for k in COOL})
    to_ground = lambda v: np.column_stack([v[:, 0], v[:, 1], v[:, 2] + rf + (rr - rf) * v[:, 0] / L]) / 1e3
    items = [kv for grp in ("aero", "chassis", "suspension") for kv in G[grp].items()]
    items += [("driver", G["systems"]["driver"])] if "driver" in G.get("systems", {}) else []
    for extra in car.get("cfd", {}).get("include", ()):   # parts outside the usual groups that sit in the airstream, e.g. the exposed end of the exhaust tailpipe
        for grp in ("powertrain", "systems"):
            if extra in G.get(grp, {}):
                items.append((extra, G[grp][extra]))                        # the helmet sits in the airstream ahead of the airbox
    if True:
        for name, (shape, _) in items:
            if name.endswith("_L") or any(s in name for s in SKIP + tuple(car.get("cfd", {}).get("skip", ()))):
                continue
            reg = next((r for r, keys in REGIONS.items() if any(name.startswith(k) for k in keys)), "body")
            if only and reg not in only:
                continue
            verts, faces = shape.tessellate(0.4 if "wing_element" in name else 1.2, 0.25)
            if not verts:                                               # a part the legal volume clipped away completely
                continue
            v = np.array([p.toTuple() for p in verts])
            if cool and name.startswith("sidepod"):
                t = _refine(v[np.array(faces)], 18.0)
                c, nn = t.mean(1), np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
                (y0, y1), (z0, z1), (x0, x1) = cool["inlet_y"], cool["inlet_z"], cool["exit_x"]
                m_in = (nn[:, 0] < -0.9) & (c[:, 0] < t[:, :, 0].min() + 5) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
                m_out = (nn[:, 2] > cool.get("exit_nz", 0.85)) & (c[:, 0] > x0) & (c[:, 0] < x1)
                for key, m in (("coolIn", m_in), ("coolOut", m_out), (reg, ~(m_in | m_out))):
                    groups[key].append(np.stack([to_ground(t[m][:, i]) for i in range(3)], 1))
                continue
            z = v[:, 2] + rf + (rr - rf) * v[:, 0] / L                   # into the ground frame (ground = 0)
            if reg in ("frontWheel", "rearWheel", "rearLip"):
                axle = "front" if reg == "frontWheel" else "rear"
                wc = car["suspension"][axle]["wheel_centre"]
                zc = wc[2] + rf + (rr - rf) * wc[0] / L
                z += (od[f"tyre_od_{axle}"]["value"] / 2 - SINK * 1e3) - zc   # contact patch on the ground
            v = np.column_stack([v[:, 0], v[:, 1], z]) / 1e3
            groups[reg].append(v[np.array(faces)])
    n = 0
    with open(path, "w") as fh:
        for reg, tl in groups.items():
            if not tl:
                continue
            fh.write(f"solid {reg}\n")
            for t in np.concatenate(tl):
                nn = np.cross(t[1] - t[0], t[2] - t[0]); ln = np.linalg.norm(nn)
                if ln < 1e-14:
                    continue
                nn /= ln; n += 1
                fh.write(f"facet normal {nn[0]:.6e} {nn[1]:.6e} {nn[2]:.6e}\n outer loop\n" +
                         "".join(f"  vertex {p[0]:.6e} {p[1]:.6e} {p[2]:.6e}\n" for p in t) + " endloop\nendfacet\n")
            fh.write(f"endsolid {reg}\n")
    if cool:      # area vectors pointing out of the body, for the velocities that carry the cooling flow
        area = {k: 0.5 * np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]).sum(0) for k in COOL for t in [np.concatenate(groups[k])]}
        q, th = cool["flow_m3s_per_side"], np.radians(cool.get("exit_angle_deg", 5.0))
        d = np.array([np.cos(th), 0.0, np.sin(th)])
        fi, fo = cool.get("inlet_factor", 1.0), cool.get("exit_factor", 1.0)      # diagnostic runs: switch either opening's flow off
        write_stl.cool = dict(inlet_area_m2=float(-area["coolIn"][0]), U_in=[float(fi * q / -area["coolIn"][0]), 0.0, 0.0],
                              exit_area_m2=float(np.linalg.norm(area["coolOut"])), U_out=(fo * d * q / float(area["coolOut"] @ d)).tolist(), flow_m3s_per_side=q)
    else:
        write_stl.cool = None
    write_stl.empty = [r for r, tl in groups.items() if not tl]
    return n


def setup(name="baseline", cores=4, iters=700, car=None, only=None, slab=None, gap_level=None, profile=None, robust=False, hull_level=None, parts=None, coarse=False, floor_level=None):
    """only: tuple of component names to keep (component study), e.g. ("floor", "body").
    slab: (y0, y1) in metres - a thin slice between two symmetry planes (a 2-D-like section study
    with 50 mm base cells, so refinement levels reach 3 mm in the ground gap).
    gap_level: refinement level of the under-floor box (default 5 for the car, 4 for a slab).
    profile: closed [x, z] polygon in metres, ground frame - a clean 2-D section used instead of the CAD
    (the CAD sliced thin leaves sealed pockets between floor and chassis that wreck the solve).
    hull_level: finer refinement level for the lowest 50 mm under the central hull (y < 0.45 m), where the
    ground gap is only 25-40 mm; None leaves it at gap_level.
    coarse: screening mesh (see below), about a fifth of the cells.
    robust: first-order convection and low relaxation, for section studies with full-width blockage."""
    car, regs = car or load_car(), load_regs()
    case = ROOT / "cfd_runs" / name
    for d in ("system", "constant/triSurface", "0"):
        (case / d).mkdir(parents=True, exist_ok=True)
    if profile:
        P = np.array(profile, float)
        with open(case / "constant/triSurface/car.stl", "w") as fh:
            fh.write("solid body\n")
            for (xa, za), (xb, zb) in zip(P, np.roll(P, -1, axis=0)):
                q4 = [(xa, -0.2, za), (xb, -0.2, zb), (xb, 0.6, zb), (xa, 0.6, za)]
                for tri in ((q4[0], q4[1], q4[2]), (q4[0], q4[2], q4[3])):
                    fh.write("facet normal 0 0 0\n outer loop\n" + "".join(f"  vertex {v[0]:.6e} {v[1]:.6e} {v[2]:.6e}\n" for v in tri) + " endloop\nendfacet\n")
            fh.write("endsolid body\n")
        ntri, only = 2 * len(P), ("body",)
    else:
        ntri = write_stl(car, regs, case / "constant/triSurface/car.stl", parts=parts, only=only)
    used = [r for r in REGIONS if (not only or r in only) and (profile is not None or r not in getattr(write_stl, "empty", ()))]
    cool = None if profile else write_stl.cool
    (case / "cooling.json").write_text(json.dumps(cool))
    if cool:
        used += list(COOL)
    od, L = regs["assumptions"], car["datums"]["XR"] / 1e3
    rfw, rrw = od["tyre_od_front"]["value"] / 2e3, od["tyre_od_rear"]["value"] / 2e3
    w = lambda rel, cls, obj, body: (case / rel).write_text(HEAD.format(cls=cls, obj=obj) + body)

    if slab:
        y0, y1 = slab
        nx, ny, nz, dom = 280, max(1, round((y1 - y0) / 0.05)), 80, (-4, 10, y0, y1, 0, 4)
        lv = dict(near=2, wake=1, under=gap_level or 4, wing=3, surf={r: (3, 4) for r in REGIONS})
        loc = f"(-3.0137 {y0 + 0.3 * (y1 - y0):.5f} 2.0113)"
    else:
        nx, ny, nz, dom = 80, 20, 20, (-6, 14, 0, 5, 0, 5)
        lv = dict(near=3, wake=2, under=gap_level or 5, wing=4, surf=LEVELS)
        if coarse:      # screening mesh, one level coarser everywhere near the car: ranks shapes, does not give absolute numbers
            lv = dict(near=2, wake=1, under=gap_level or 4, wing=3, surf={r: (max(a - 1, 2), b - 1) for r, (a, b) in LEVELS.items()})
        if floor_level:     # mesh-resolution studies: floor surface cells finer than the standard level 5 (7.8 mm)
            lv["surf"] = dict(lv["surf"], floor=(floor_level, floor_level))
        loc = "(-3.0137 2.0171 2.0113)"
    x0, x1, ya, yb, z0, z1 = dom
    side_type = "symmetryPlane" if slab else "patch"
    w("system/blockMeshDict", "dictionary", "blockMeshDict", f"""
scale 1;
vertices (({x0} {ya} {z0}) ({x1} {ya} {z0}) ({x1} {yb} {z0}) ({x0} {yb} {z0}) ({x0} {ya} {z1}) ({x1} {ya} {z1}) ({x1} {yb} {z1}) ({x0} {yb} {z1}));
blocks (hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1));
edges ();
boundary (
  inlet  {{ type patch; faces ((0 4 7 3)); }}
  outlet {{ type patch; faces ((1 2 6 5)); }}
  ground {{ type wall;  faces ((0 3 2 1)); }}
  top    {{ type patch; faces ((4 5 6 7)); }}
  side   {{ type {side_type}; faces ((3 7 6 2)); }}
  centre {{ type symmetryPlane; faces ((0 1 5 4)); }}
);
""")
    regions = "\n".join(f"      {r} {{ name car_{r}; }}" for r in used)
    surf = "\n".join(f"        {r} {{ level ({a} {b}); patchInfo {{ type wall; }} }}" for r, (a, b) in lv["surf"].items() if r in used)
    if cool:
        surf += "".join(f"\n        {r} {{ level ({lv['surf']['body'][1]} {lv['surf']['body'][1]}); patchInfo {{ type patch; }} }}" for r in COOL)
    lay = " ".join(f"car_{r} {{ nSurfaceLayers {n}; }}" for r, n in LAYERS.items() if r in used)
    skew = car.get("cfd", {}).get("max_boundary_skew", 20)      # snappyHexMesh undoes a snap that leaves a boundary face more skewed than this; 20 lets through the 20-70 highly skew faces every mesh has had
    w("system/snappyHexMeshDict", "dictionary", "snappyHexMeshDict", f"""
castellatedMesh true; snap true; addLayers {'true' if lay else 'false'};
geometry
{{
  car.stl {{ type triSurfaceMesh; name car; regions {{
{regions}
  }} }}
  nearBox  {{ type searchableBox; min (-1.6 0 0); max ({L + 1.1:.2f} 1.15 1.15); }}
  wakeBox  {{ type searchableBox; min ({L + 1.1:.2f} 0 0); max ({L + 5.0:.2f} 1.3 1.3); }}
  underBox {{ type searchableBox; min (0.55 0 0); max ({L + 0.45:.2f} 0.80 0.10); }}
  hullBox  {{ type searchableBox; min (0.55 0 0); max ({L + 0.45:.2f} 0.45 0.05); }}
  fwBox    {{ type searchableBox; min (-1.35 0 0); max (-0.35 0.72 0.40); }}
  rwBox    {{ type searchableBox; min ({L + 0.05:.2f} 0 0.60); max ({L + 0.80:.2f} 0.62 1.05); }}
}}
castellatedMeshControls
{{
  maxLocalCells 3000000; maxGlobalCells 7000000; minRefinementCells 10; maxLoadUnbalance 0.10; nCellsBetweenLevels 3;
  features (); resolveFeatureAngle 30; allowFreeStandingZoneFaces true;
  refinementSurfaces {{ car {{ level (4 5); patchInfo {{ type wall; }} regions {{
{surf}
  }} }} }}
  refinementRegions
  {{
    nearBox  {{ mode inside; levels ((1E15 {lv["near"]})); }}
    wakeBox  {{ mode inside; levels ((1E15 {lv["wake"]})); }}
    underBox {{ mode inside; levels ((1E15 {lv["under"]})); }}
    hullBox  {{ mode inside; levels ((1E15 {hull_level or lv["under"]})); }}
    fwBox    {{ mode inside; levels ((1E15 {lv["wing"]})); }}
    rwBox    {{ mode inside; levels ((1E15 {lv["wing"]})); }}
  }}
  locationInMesh {loc};
}}
snapControls {{ nSmoothPatch 3; tolerance 2.0; nSolveIter 30; nRelaxIter 5; nFeatureSnapIter 10; implicitFeatureSnap true; explicitFeatureSnap false; multiRegionFeatureSnap false; }}
addLayersControls {{ relativeSizes true; layers {{ {lay} }} expansionRatio {1.25 if lay else 1.0}; finalLayerThickness 0.3; minThickness 0.1; nGrow 0; featureAngle 60; slipFeatureAngle 30; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10; maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedialAxisAngle 90; nBufferCellsNoExtrude 0; nLayerIter 50; }}
meshQualityControls {{ maxNonOrtho 65; maxBoundarySkewness {skew}; maxInternalSkewness 4; maxConcave 80; minVol 1e-13; minTetQuality 1e-15; minArea -1; minTwist 0.02; minDeterminant 0.001; minFaceWeight 0.05; minVolRatio 0.01; minTriangleTwist -1; nSmoothScale 4; errorReduction 0.75; relaxed {{ maxNonOrtho 75; }} }}
mergeTolerance 1e-6;
""")
    w("system/controlDict", "dictionary", "controlDict", f"""
application simpleFoam; startFrom latestTime; startTime 0; stopAt endTime; endTime {iters}; deltaT 1;
writeControl timeStep; writeInterval 100; purgeWrite 0; writeFormat binary; writePrecision 7; timeFormat general; timePrecision 6; runTimeModifiable false;
""")   # no function objects: the Debian v1912 build fails constructing any of them; forces come from read_boundary()
    w("system/decomposeParDict", "dictionary", "decomposeParDict", f"numberOfSubdomains {cores}; method simple; coeffs {{ n ({cores} 1 1); }}\n")
    w("system/fvSchemes", "dictionary", "fvSchemes", """
ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; grad(U) cellLimited Gauss linear 1; }
divSchemes { default none; div(phi,U) bounded Gauss """ + ("upwind" if robust else "linearUpwindV grad(U)") + """; div(phi,k) bounded Gauss upwind; div(phi,omega) bounded Gauss upwind; div(phi,nuTilda) bounded Gauss upwind; div((nuEff*dev2(T(grad(U))))) Gauss linear; }
laplacianSchemes { default Gauss linear limited 0.5; }
interpolationSchemes { default linear; }
snGradSchemes { default limited 0.5; }
wallDist { method meshWave; }
""")
    w("system/fvSolution", "dictionary", "fvSolution", """
solvers
{
  p { solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.05; }
  "(U|k|omega|nuTilda)" { solver smoothSolver; smoother GaussSeidel; tolerance 1e-8; relTol 0.1; nSweeps 1; }
}
SIMPLE { nNonOrthogonalCorrectors 1; consistent no; }
relaxationFactors { fields { p """ + ("0.2" if robust else "0.3") + """; } equations { U """ + ("0.5" if robust else "0.7") + """; k 0.4; omega 0.4; nuTilda 0.4; } }
""")
    w("constant/transportProperties", "dictionary", "transportProperties", f"transportModel Newtonian; nu {NU};\n")
    # turbulence model: k-omega SST by default; car.cfd.turbulence = "SA" selects Spalart-Allmaras.  Ravelli (Bergamo PhD, 2019) found on a
    # full F1 car in OpenFOAM that k-omega SST separates too early on the wings and in the diffuser (downforce 20 % low), and S-A agreed with
    # the reference within 7 %
    sa = (car or {}).get("cfd", {}).get("turbulence") == "SA"
    w("constant/turbulenceProperties", "dictionary", "turbulenceProperties", "simulationType RAS; RAS { RASModel " + ("SpalartAllmaras" if sa else "kOmegaSST") + "; turbulence on; printCoeffs off; }\n")
    k0 = 1.5 * (0.005 * U) ** 2
    om0 = k0**0.5 / (0.09**0.25 * 0.05)
    car_wall = lambda body: f'"car_.*" {{ {body} }}'
    common = "centre { type symmetryPlane; } top { type slip; } side { type " + ("symmetryPlane" if slab else "slip") + "; }"
    vec = lambda v: "(" + " ".join(f"{x:.4f}" for x in v) + ")"
    cu = f"car_coolIn {{ type fixedValue; value uniform {vec(cool['U_in'])}; }} car_coolOut {{ type fixedValue; value uniform {vec(cool['U_out'])}; }}" if cool else ""
    czg = "car_coolIn { type zeroGradient; } car_coolOut { type zeroGradient; }" if cool else ""
    ccalc = "car_coolIn { type calculated; value uniform 0; } car_coolOut { type calculated; value uniform 0; }" if cool else ""
    w("0/U", "volVectorField", "U", f"""
dimensions [0 1 -1 0 0 0 0]; internalField uniform ({U} 0 0);
boundaryField
{{
  inlet {{ type fixedValue; value uniform ({U} 0 0); }}
  outlet {{ type inletOutlet; inletValue uniform (0 0 0); value uniform ({U} 0 0); }}
  ground {{ type fixedValue; value uniform ({U} 0 0); }}
  car_frontWheel {{ type rotatingWallVelocity; origin (0 0 {rfw - SINK:.4f}); axis (0 1 0); omega {-U / rfw:.3f}; value uniform (0 0 0); }}
  car_rearWheel {{ type rotatingWallVelocity; origin ({L} 0 {rrw - SINK:.4f}); axis (0 1 0); omega {-U / rrw:.3f}; value uniform (0 0 0); }}
  {cu}
  {car_wall("type noSlip;")}
  {common}
}}
""")
    w("0/p", "volScalarField", "p", f"""
dimensions [0 2 -2 0 0 0 0]; internalField uniform 0;
boundaryField {{ inlet {{ type zeroGradient; }} outlet {{ type fixedValue; value uniform 0; }} ground {{ type zeroGradient; }} {czg} {car_wall("type zeroGradient;")} {common} }}
""")
    for fld, val, wf in (("k", k0, "kqRWallFunction"), ("omega", om0, "omegaWallFunction")):
        dims = "[0 2 -2 0 0 0 0]" if fld == "k" else "[0 0 -1 0 0 0 0]"
        wall = f"type {wf}; value uniform {val:.5g};"
        vout = max(1.5 * (0.05 * np.linalg.norm(cool["U_out"])) ** 2, 1e-3) if cool else 0      # air leaving the radiator core: 5 % turbulence, 10 mm scale
        cko = f"car_coolIn {{ type zeroGradient; }} car_coolOut {{ type fixedValue; value uniform {(vout if fld == 'k' else vout ** 0.5 / (0.09 ** 0.25 * 0.01)):.5g}; }}" if cool else ""
        w(f"0/{fld}", "volScalarField", fld, f"""
dimensions {dims}; internalField uniform {val:.5g};
boundaryField {{ inlet {{ type fixedValue; value uniform {val:.5g}; }} outlet {{ type inletOutlet; inletValue uniform {val:.5g}; value uniform {val:.5g}; }}
  ground {{ {wall} }} {cko} {car_wall(wall)} {common} }}
""")
    w("0/nut", "volScalarField", "nut", f"""
dimensions [0 2 -1 0 0 0 0]; internalField uniform 0;
boundaryField {{ inlet {{ type calculated; value uniform 0; }} outlet {{ type calculated; value uniform 0; }}
  ground {{ type {"nutUSpaldingWallFunction" if sa else "nutkWallFunction"}; value uniform 0; }} {ccalc} {car_wall("type " + ("nutUSpaldingWallFunction" if sa else "nutkWallFunction") + "; value uniform 0;")} {common} }}
""")
    nt0 = 4 * NU
    w("0/nuTilda", "volScalarField", "nuTilda", f"""
dimensions [0 2 -1 0 0 0 0]; internalField uniform {nt0:.4g};
boundaryField {{ inlet {{ type fixedValue; value uniform {nt0:.4g}; }} outlet {{ type inletOutlet; inletValue uniform {nt0:.4g}; value uniform {nt0:.4g}; }}
  ground {{ type fixedValue; value uniform 0; }} {czg} {car_wall("type fixedValue; value uniform 0;")} {common} }}
""")
    (case / "Allrun").write_text(f"""#!/bin/bash
# Mesh and solve.  Logs: log.*
cd "$(dirname "$0")"; export WM_PROJECT_DIR=/usr/share/openfoam
set -e
blockMesh > log.blockMesh 2>&1
snappyHexMesh -overwrite > log.snappyHexMesh 2>&1
checkMesh > log.checkMesh 2>&1 || true
decomposePar -force > log.decomposePar 2>&1
mpirun --allow-run-as-root --oversubscribe -np {cores} simpleFoam -parallel > log.simpleFoam 2>&1
touch done
""")
    (case / "Allrun").chmod(0o755)
    print(f"case written to {case.relative_to(ROOT)} ({ntri} surface triangles)")
    return case


# ----------------------------------------------------------------------------- reading OpenFOAM binary output
def _list(buf, pos, dtype, ncomp=1):
    """Read the next binary List after pos: '<count>\n(' + raw data + ')'."""
    import re
    m = re.compile(rb"\n(\d+)\s*\(").search(buf, pos)
    n = int(m.group(1))
    a = np.frombuffer(buf, dtype=dtype, count=n * ncomp, offset=m.end())
    return (a.reshape(n, ncomp) if ncomp > 1 else a), m.end() + a.nbytes + 1


def _patches(text):
    import re
    out = {}
    for m in re.finditer(r"\n\s*(\w+)\s*\{[^}]*?nFaces\s+(\d+);[^}]*?startFace\s+(\d+);", text):
        out[m.group(1)] = (int(m.group(3)), int(m.group(2)))
    return out


def read_boundary(case, time, want=None):
    """Per patch, over all processors: face centroids, area vectors (pointing out of the fluid),
    kinematic pressure and velocity of the adjacent cell."""
    acc = {}
    for proc in sorted(Path(case).glob("processor*")):
        pm = proc / "constant/polyMesh"
        pts, _ = _list((pm / "points").read_bytes(), 0, "<f8", 3)
        fb = (pm / "faces").read_bytes()
        off, pos = _list(fb, 0, "<i4")
        lab, _ = _list(fb, pos, "<i4")
        owner, _ = _list((pm / "owner").read_bytes(), 0, "<i4")
        pb = (proc / str(time) / "p").read_bytes()
        pfield, _ = _list(pb, pb.index(b"internalField"), "<f8")
        ub = (proc / str(time) / "U").read_bytes()
        ufield, _ = _list(ub, ub.index(b"internalField"), "<f8", 3)
        for name, (start, n) in _patches((pm / "boundary").read_text()).items():
            if n == 0 or (want and name not in want) or name.startswith("procBoundary"):
                continue
            f = np.arange(start, start + n)
            size = off[f + 1] - off[f]
            cen, area = np.zeros((n, 3)), np.zeros((n, 3))
            for k in np.unique(size):
                sel = np.where(size == k)[0]
                v = pts[lab[off[f[sel]][:, None] + np.arange(k)[None, :]]]          # (m, k, 3)
                c = v.mean(1)
                cr = np.cross(v - c[:, None], np.roll(v, -1, axis=1) - c[:, None]).sum(1) * 0.5
                cen[sel], area[sel] = c, cr
            d = acc.setdefault(name, dict(c=[], S=[], p=[], U=[]))
            d["c"].append(cen); d["S"].append(area); d["p"].append(pfield[owner[f]]); d["U"].append(ufield[owner[f]])
    return {k: {q: np.concatenate(v) for q, v in d.items()} for k, d in acc.items()}


def read_cells(case, time):
    """Cell centres (mean of the cell's face centres), velocity and kinematic pressure over all processors."""
    C, Uo, Po = [], [], []
    for proc in sorted(Path(case).glob("processor*")):
        pm = proc / "constant/polyMesh"
        pts, _ = _list((pm / "points").read_bytes(), 0, "<f8", 3)
        fb = (pm / "faces").read_bytes()
        off, pos = _list(fb, 0, "<i4")
        lab, _ = _list(fb, pos, "<i4")
        owner, _ = _list((pm / "owner").read_bytes(), 0, "<i4")
        neigh, _ = _list((pm / "neighbour").read_bytes(), 0, "<i4")
        pb = (proc / str(time) / "p").read_bytes()
        pf, _ = _list(pb, pb.index(b"internalField"), "<f8")
        ub = (proc / str(time) / "U").read_bytes()
        uf, _ = _list(ub, ub.index(b"internalField"), "<f8", 3)
        nf = len(off) - 1
        csum = np.concatenate([[np.zeros(3)], np.cumsum(pts[lab], axis=0)])
        fc = (csum[off[1:]] - csum[off[:-1]]) / (off[1:] - off[:-1])[:, None]          # face centres as vertex means
        acc, cnt = np.zeros((len(pf), 3)), np.zeros(len(pf))
        np.add.at(acc, owner[:nf], fc); np.add.at(cnt, owner[:nf], 1)
        np.add.at(acc, neigh, fc[:len(neigh)]); np.add.at(cnt, neigh, 1)
        C.append(acc / cnt[:, None]); Uo.append(uf); Po.append(pf)
    return np.concatenate(C), np.concatenate(Uo), np.concatenate(Po)


def onset(case, time, box):
    """Flow arriving in a box ((x0, x1), (y0, y1), (z0, z1)) [m, ground frame]: mean speed ratio, flow angle
    (positive = rising) and total-pressure coefficient, overall and in spanwise strips."""
    c, u, p = read_cells(case, time)
    (x0, x1), (y0, y1), (z0, z1) = box
    m = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    def stat(sel):
        v = u[sel]
        return dict(speed=float(np.linalg.norm(v, axis=1).mean() / U), angle_deg=float(np.degrees(np.arctan2(v[:, 2].mean(), v[:, 0].mean()))),
                    cp_total=float(((p[sel] + 0.5 * (v ** 2).sum(1)) / (0.5 * U * U)).mean()), cells=int(sel.sum()))
    out = dict(all=stat(m))
    edges = np.linspace(y0, y1, 5)
    out["strips"] = [dict(y=[round(float(a), 3), round(float(b), 3)], **stat(m & (c[:, 1] >= a) & (c[:, 1] < b))) for a, b in zip(edges, edges[1:])]
    return out


def forces(case, time):
    """Pressure forces per car component as full-car ClA / CdA [m2] (half model doubled)."""
    L = load_car()["datums"]["XR"] / 1e3
    b = read_boundary(case, time, want=set(REGIONS) | {f"car_{r}" for r in tuple(REGIONS) + COOL})
    cj = Path(case) / "cooling.json"
    cool = json.loads(cj.read_text()) if cj.exists() else None
    q, out = 0.5 * U * U, {}
    tot = np.zeros(3)
    for name, d in b.items():
        F = d["p"][:, None] * d["S"]                                   # on the body: p times the out-of-fluid area vector
        if cool and name in ("car_coolIn", "car_coolOut"):             # plus the momentum the air carries across the opening
            u = np.array(cool["U_in" if name == "car_coolIn" else "U_out"])
            F = F + u[None, :] * (d["S"] @ u)[:, None]
        fz_front = (-(F[:, 2] * (L - d["c"][:, 0])).sum() - (F[:, 0] * d["c"][:, 2]).sum()) / L
        r = np.array([2 * F[:, 0].sum() / q, -2 * F[:, 2].sum() / q, 2 * fz_front / q])
        out[name.replace("car_", "")] = dict(CdA=float(r[0]), ClA=float(r[1]), ClA_front_axle=float(r[2]), wetted_area_m2=float(2 * np.linalg.norm(d["S"], axis=1).sum()))
        tot += r
    out["total"] = dict(CdA=float(tot[0]), ClA=float(tot[1]), ClA_front_axle=float(tot[2]), balance_front=float(tot[2] / tot[1]))
    return out


def results(name="baseline"):
    """Force history at every saved iteration, and the final breakdown -> results/cfd_<name>.json"""
    case = ROOT / "cfd_runs" / name
    times = sorted(int(p.name) for p in (case / "processor0").iterdir() if p.name.isdigit() and int(p.name) > 0)
    every = {t: forces(case, t) for t in times}
    hist = {t: f["total"] for t, f in every.items()}
    last = every[times[-1]]
    # headline numbers are the mean over the samples of the last 200 iterations (one sample for runs saved every 100)
    win = [t for t in times if t >= times[-1] - 200 and t >= 450] or times[-1:]
    if times[-1] >= 1250:      # extended runs: since the tyre correction the flow swings with a period of a few hundred iterations,
        win = [t for t in times if t >= 650]   # so a 200-iteration window catches a different phase each time; use all 600
    final = {k: {q: float(np.mean([every[t][k][q] for t in win])) for q in last[k]} for k in last}
    final["total"]["balance_front"] = final["total"]["ClA_front_axle"] / final["total"]["ClA"]
    tail = [hist[t]["ClA"] for t in (win if len(win) >= 3 else times[-3:])]
    cm = case / "log.checkMesh"
    cells = next((int(l.split()[-1]) for l in cm.read_text().splitlines() if l.strip().startswith("cells:")), None) if cm.exists() else None
    wet = sum(v["wetted_area_m2"] for k, v in final.items() if k != "total")
    res = dict(case=name, speed_m_s=U, cells=cells, iterations=times[-1], wetted_area_m2=wet,
               skin_friction_CdA=0.0030 * wet,      # flat-plate turbulent estimate; the wall-function mesh cannot resolve it
               solver="simpleFoam, k-omega SST, wall functions, no prism layers; pressure forces only (no skin friction)",
               history={str(t): dict(ClA=h["ClA"], CdA=h["CdA"]) for t, h in hist.items()},
               ClA_spread_last3=float(max(tail) - min(tail)), samples=len(win), ClA_std=float(np.std([hist[t]["ClA"] for t in win])),
               last_step=last, components=final)
    (ROOT / "results" / f"cfd_{name}.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    cmd, nm = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "baseline")
    if cmd == "setup":
        setup(nm)
    else:
        r = results(nm)
        print(f"{r['cells']} cells, {r['iterations']} iterations; history:", {t: round(h['ClA'], 3) for t, h in r["history"].items()})
        for k, v in r["components"].items():
            print(f"  {k:<12} ClA {v['ClA']:6.3f}  CdA {v['CdA']:6.3f}")
        print("  front balance", round(r["components"]["total"]["balance_front"], 3))
