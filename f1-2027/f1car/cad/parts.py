"""Real part geometry for AURORA-27, generated from car/car.yaml.

Everything here is a B-rep solid positioned in the Car Coordinate System, grouped as
  aero        wings, endplates, floor, diffuser, plank, bodywork
  chassis     survival cell, nose, halo, fuel cell, radiators
  suspension  wishbones, tie rods, uprights, brake discs, wheels
  powertrain  crankshaft, pistons, rods, block, heads, turbo, MGU-K, energy store, gearbox

    python -m f1car.cad.parts        -> out/aurora27_car.step, docs/img/car_*.png
"""
import math
import numpy as np
import cadquery as cq
from .. import load_car, load_regs, ROOT
from .refvol import build as build_rv, both_sides, box, prism_xy
from ..aero import wing_elements
from ..powertrain import Engine

V = cq.Vector
C = {"carbon": (0.13, 0.13, 0.15), "body": (0.05, 0.25, 0.55), "accent": (0.95, 0.55, 0.1), "tyre": (0.07, 0.07, 0.07),
     "rim": (0.6, 0.6, 0.63), "steel": (0.62, 0.64, 0.68), "alu": (0.75, 0.77, 0.8), "ti": (0.55, 0.5, 0.45),
     "disc": (0.25, 0.22, 0.22), "copper": (0.8, 0.45, 0.2), "es": (0.2, 0.6, 0.3), "plank": (0.5, 0.35, 0.2), "hot": (0.75, 0.3, 0.2)}


def cyl(p1, p2, r):
    p1, p2 = V(*p1), V(*p2)
    return cq.Solid.makeCylinder(r, (p2 - p1).Length, p1, p2 - p1)


def strut(p1, p2, r, aspect=1.0, nose_down=0.0):
    """A link between two points: a round tube of radius r, or for aspect > 1 a streamlined (elliptical) section
    of the same thickness with its long axis along the car, as suspension members are really made."""
    if aspect <= 1.0:
        return cyl(p1, p2, r)
    p1, p2 = V(*p1), V(*p2)
    d = p2 - p1
    n = d.normalized()
    xd = (V(1, 0, 0) - n * n.x).normalized()        # the car's X axis projected into the section plane
    if nose_down:                                  # C3.17.3 e: major axis up to 10 deg nose down (front and rear); nose down pushes the car down
        zd = (V(0, 0, 1) - n * n.z).normalized()
        t = math.radians(nose_down)
        xd = (xd * math.cos(t) + zd * math.sin(t)).normalized()   # rearward end raised = leading edge lowered
    w = cq.Wire.makeEllipse(r * aspect, r, p1, n, xd)
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(w), d)


def mirror(s):
    return s.mirror("XZ")


# ------------------------------------------------------------------ aero surfaces
def naca_t(xi, tc):
    return 5 * tc * (0.2969 * np.sqrt(xi) - 0.1260 * xi - 0.3516 * xi**2 + 0.2843 * xi**3 - 0.1036 * xi**4)


def wing_solids(car, which, mode="corner", tc=0.10):
    """Each element lofted through aerofoil sections built on the camber surfaces the aero model uses."""
    w = car["wings"][which]
    x0 = 0.0 if which == "front" else car["datums"]["XR"]
    out = []
    for g in wing_elements(w, mode, x0, nc=14, ns=10):
        chord = np.linalg.norm(g[-1, 0] - g[0, 0])
        xi = np.linspace(0, 1, g.shape[0])
        t = np.maximum(naca_t(xi, tc) * chord, 0.6)
        wires = []
        for j in range(g.shape[1]):
            c = g[:, j]
            up = [(c[i, 0], c[i, 1], c[i, 2] + 0.35 * t[i]) for i in range(len(xi))]       # pressure side (top)
            lo = [(c[i, 0], c[i, 1], c[i, 2] - 0.65 * t[i]) for i in range(len(xi) - 1, 0, -1)]
            wires.append(cq.Wire.makePolygon([V(*p) for p in up + lo], close=True))
        out.append(cq.Solid.makeLoft(wires, True))
    gh = w.get("gurney", 0)          # mm; C3.11.1 allows a Gurney of up to 10 mm on the trailing edge of the upper surface of the rearmost section
    if gh:
        g, wires = out and wing_elements(w, mode, x0, nc=14, ns=10)[-1], []
        for j in range(g.shape[1]):
            x, y, z = g[-1, j]
            wires.append(cq.Wire.makePolygon([V(x - 3, y, z - 1), V(x, y, z - 1), V(x, y, z + gh), V(x - 3, y, z + gh)], close=True))
        out[-1] = out[-1].fuse(cq.Solid.makeLoft(wires, True))
    return out


def superellipse(x, half_w, z0, z1, p=3.0, n=36, y0=0.0, tuck=0.0, shoulder=0.55):
    """tuck [mm]: undercut. The outboard flank below the shoulder (a fraction of the height) is drawn inboard,
    by `tuck` at the bottom and nothing at the shoulder, so the top overhangs a waisted lower flank."""
    zc, hz = 0.5 * (z0 + z1), 0.5 * (z1 - z0)
    zs = z0 + shoulder * (z1 - z0)
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        y, z = half_w * math.copysign(abs(c) ** (2 / p), c), zc + hz * math.copysign(abs(s) ** (2 / p), s)
        if tuck and z < zs:
            t = (zs - z) / (zs - z0)
            out = max(0.0, math.copysign(1.0, y0) * y / half_w + 0.35) / 1.35      # 1 on the outboard flank, fading to 0 towards the inboard side
            y -= math.copysign(1.0, y0) * tuck * t * t * (3 - 2 * t) * out
        pts.append(V(x, y0 + y, z))
    return cq.Wire.makePolygon(pts, close=True)


SMOOTH = False      # set from car["body"]["smooth"]: bodies drawn through their stations as smooth curves, not straight segments


def resample(stations, extra=None, step=60.0):
    """Stations [x, half-width, z0, z1] (and optional per-station values) interpolated every `step` mm with a
    shape-preserving cubic: no overshoot past the given stations, so a body that was inside its legal volume stays there."""
    from scipy.interpolate import PchipInterpolator
    import numpy as np
    a = np.array([list(s) + ([e] if extra is not None else []) for s, e in zip(stations, extra if extra is not None else stations)], float)
    xs = np.unique(np.concatenate([np.linspace(a[0, 0], a[-1, 0], max(int((a[-1, 0] - a[0, 0]) / step), 2) + 1), a[:, 0]]))
    out = PchipInterpolator(a[:, 0], a[:, 1:])(xs)
    return [(x, *row) for x, row in zip(xs, out)]


def smooth_on(car, part):
    """body.smooth: true (everything), "front" (all but the engine cover) or a list of parts from nose, chassis, pods, cover."""
    sm = car.get("body", {}).get("smooth")
    return sm is True or (sm == "front" and part != "cover") or (isinstance(sm, (list, tuple)) and part in sm)


def loft(stations, **kw):
    if SMOOTH and len(stations) > 2:
        return cq.Solid.makeLoft([superellipse(*s, n=72, **kw) for s in resample(stations)], True)
    return cq.Solid.makeLoft([superellipse(*s, **kw) for s in stations], True)


def aero_parts(car, rv):
    global SMOOTH
    d = car["datums"]
    XC, XR, XA = d["XC"], d["XR"], d["XA"]
    P = {}
    for which in ("front", "rear"):
        for i, s in enumerate(wing_solids(car, which)):
            P[f"{which}_wing_element_{i + 1}"] = (s, C["accent"] if i else C["carbon"])
    epl = car["wings"]["front"].get("endplate_line")     # optional [[x0, y0], [x1, y1]]: an angled endplate (outwash when y1 > y0)
    ep = prism_xy([(epl[0][0], epl[0][1]), (epl[1][0], epl[1][1]), (epl[1][0], epl[1][1] + 10), (epl[0][0], epl[0][1] + 10)], 70, 380) if epl else box((-1060, 668, 70), (-380, 678, 380))   # 10 mm thick: C3.10.6 f (it was 8 mm until 21 Dec)
    for (x0, y0), (x1, y1), zt in car["wings"]["front"].get("endplate_vanes", ()):   # extra upright vanes inside the endplate volume (C3.10 endplate body):
        ep = ep.fuse(prism_xy([(x0, y0), (x1, y1), (x1, y1 + 6), (x0, y0 + 6)], 76, zt))  # turning vanes that throw the front-wheel wake outboard
    fp = car["wings"]["front"].get("footplate")       # [x0, x1, y_in, thickness]: a horizontal footplate at the endplate's foot, whose
    if fp:                                            # outboard edge sheds a vortex along the tyre's inner face (C3.10 endplate body)
        fx0, fx1, fyi, ft = fp
        ep = ep.fuse(box((fx0, fyi, 76), (fx1, 680, 76 + ft)))
    ep = ep.intersect(rv["RV-FWEP-BODY"])
    P["front_wing_endplate_R"], P["front_wing_endplate_L"] = (ep, C["carbon"]), (mirror(ep), C["carbon"])
    rep = box((XR + 150, 561, 250), (XR + 750, 573, 880)).intersect(rv["RV-RWEP-BODY"])
    P["rear_wing_endplate_R"], P["rear_wing_endplate_L"] = (rep, C["body"]), (mirror(rep), C["body"])
    py = box((XR, 52, 300), (XR + 900, 64, 830)).intersect(rv["RV-RW-PYLON"])
    P["rear_wing_pylon_R"], P["rear_wing_pylon_L"] = (py, C["carbon"]), (mirror(py), C["carbon"])
    f = car["floor"]
    legal = both_sides(rv["RV-FLOOR-BODY"])
    if "tunnel_front" in f:
        # venturi-tunnel floor: side profile swept across the car, then clipped to the legal volume
        # The legal volume is stepped: a central hull that may reach Z = 0 (half-width up to 390 mm) and
        # an outer floor that must stay above Z = 50.  We sweep a thick block whose underside is the
        # tunnel profile and let the legal volume cut it, so the floor sits as low as the rules allow.
        prof = [tuple(f.get("tunnel_lead", (660, 0)))] + [(x, z) for x, z in f["tunnel_front"]] + [(XR + x, z) for x, z in f["tunnel_rear"]]
        t = f["skin"]
        top = [(x, max(z + t, 78)) for x, z in prof]                       # 78: meets the underside of the survival cell
        poly = [V(x, -900, z) for x, z in prof] + [V(x, -900, z) for x, z in reversed(top)]
        block = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(poly, close=True)), V(0, 1800, 0))
        ks = f.get("keel", [[705, 30, 24], [820, 110, 120], [XC - 855, 250, 212]])   # [x, half-width, height] stations; [] = no keel
        if ks:
            keel = cq.Solid.makeLoft([superellipse(x, hw, 0, h, p=2.0 + 0.3 * i) for i, (x, hw, h) in enumerate(ks)], True)   # faired keel under the front of the survival cell
            block = block.fuse(keel)
        if f.get("seal"):      # close the open channel between the floor's upper face and the chassis / engine above it
            x0, x1, hw, zt = f["seal"]
            P["underbody_seal"] = (box((x0, -hw, 70), (x1, hw, zt)), C["carbon"])
        fl = block.intersect(legal).clean()
        if f.get("raised_edge"):
            # Raised outer leading edge [height at X = 1100, X where it is back down to the flat floor].  The legal volume lets the
            # outer floor (outboard of the central hull) start as high as Z = 175 at X = 1100, and C3.5.12 q expects the floor
            # to stand above the leading-edge device.  A 26 mm skin follows the lower of our roof line and the legal roof.
            h0, xe = f["raised_edge"]
            for sgn in (1, -1):
                y0, y1 = sorted((sgn * 392, sgn * 775))
                reg = box((1100, y0, 50), (xe, y1, 300))
                roof = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(
                    [V(1100, y0, 40), V(xe, y0, 40), V(xe, y0, 78), V(1100, y0, h0)], close=True)), V(0, y1 - y0, 0))
                A = legal.intersect(reg).intersect(roof)
                skin = A.cut(A.translate(V(0, 0, -26)))
                wy = min(sgn * 384, sgn * 392)
                wall = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(
                    [V(1100, wy, 52), V(xe, wy, 52), V(xe, wy, 78), V(1100, wy, h0)], close=True)), V(0, 9, 0)).intersect(legal)   # closes the step between the hull and the raised skin
                fl = fl.cut(reg).fuse(skin).fuse(wall)
            fl = fl.clean()
        if f.get("tyre_ramp"):
            # Ramp on top of the outer floor ahead of the rear tyre [x0 from XR, x1 from XR, height at the back, y inner, y outer].  The legal
            # volume's roof rises there from Z = 75 at XR - 600 to 175 at XR - 350.  Air meeting the ramp's upper face slows and pushes down
            # on it, and is lifted over the tyre (the "tyre ramp" of the PERRINN study, which turned that car's sidepod lift into downforce).
            x0, x1, hr, yi, yo = f["tyre_ramp"]
            for sgn in (1, -1):
                ya, yb = sorted((sgn * yi, sgn * yo))
                ramp = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(
                    [V(XR + x0, ya, 60), V(XR + x1, ya, 60), V(XR + x1, ya, hr), V(XR + x0, ya, 78)], close=True)), V(0, yb - ya, 0))
                fl = fl.fuse(ramp.intersect(legal))
            fl = fl.clean()
        P["floor"] = (fl, C["carbon"])
        for sgn, tag in ((1, "R"), (-1, "L")):                                     # tunnel side walls down to the reference plane
            wall_pts = [V(x, 0, z + t) for x, z in prof if x <= XR - 600] + [V(XR - 600, 0, 0), V(prof[0][0], 0, 0)]
            wall = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon([V(p.x, sgn * 690, p.z) for p in wall_pts], close=True)), V(0, sgn * 8, 0))
            P[f"floor_edge_{tag}"] = (wall.intersect(legal), C["carbon"])
    else:
        # flat floor: the legal floor volume trimmed to a 14 mm skin under Z = 14, plus the diffuser roof
        fl = legal.intersect(box((0, -900, 0), (XR - 600, 900, 14)))
        xd, xe, he = XR + f["diffuser_start_from_xr"], XR + f["diffuser_exit_from_xr"], f["diffuser_exit_height"]
        hw = 1e3 * f["width_diffuser"] / 2
        roof = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(
            [V(xd, -hw, 0), V(xe, -hw, he), V(xe, -hw, he + 8), V(xd, -hw, 14)], close=True)), V(0, 2 * hw, 0))
        P["floor"] = (fl.fuse(roof).clean(), C["carbon"])
        for sgn, tag in ((1, "R"), (-1, "L")):
            P[f"diffuser_fence_{tag}"] = (box((xd, sgn * hw, 0), (xe, sgn * (hw - 6), he + 8)), C["carbon"])
    # floor board and floor foot behind the front tyre (RV-FLOOR-BOARD, RV-FLOOR-FOOT): they turn the tyre wake
    # away from the floor inlet
    board = prism_xy([(660, 884), (825, 884), (1350, 744), (1350, 750), (825, 890), (660, 890)], 70, 450).intersect(rv["RV-FLOOR-BOARD"])
    inner_board = prism_xy([(655, 800), (750, 800), (1350, 710), (1350, 716), (750, 806), (655, 806)], 70, 450).intersect(rv["RV-FLOOR-BOARD"])
    if car["floor"].get("board_vanes"):               # optional: thin vanes [[x0, y0], [x1, y1]] replacing the two boards ([] = the two boards)
        vs = None
        for (x0, y0), (x1, y1) in car["floor"]["board_vanes"]:
            v = prism_xy([(x0, y0), (x1, y1), (x1, y1 + 6), (x0, y0 + 6)], 70, 450)
            vs = v if vs is None else vs.fuse(v)
        board, inner_board = vs.intersect(rv["RV-FLOOR-BOARD"]), None
    if car["floor"].get("board_slats"):               # optional: slats [z of the leading edge, rise over the board's length] filling the board volume, replacing boards and vanes:
        sl = None                                     # near-horizontal plates rising rearwards lift the front-wheel wake away from the floor mouth (as on the 2026 cars)
        gur = dict(car["floor"].get("slat_gurney", []))   # optional [[slat index, height mm]]: upright lip on the slat's trailing edge, upper side (as on Ferrari's 2026 middle element)
        for i, (z0, rise) in enumerate(car["floor"]["board_slats"]):
            plate = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(
                [V(650, 700, z0), V(1350, 700, z0 + rise), V(1350, 700, z0 + rise + 6), V(650, 700, z0 + 6)], close=True)), V(0, 200, 0))
            if i in gur:
                plate = plate.fuse(box((1344, 700, z0 + rise), (1350, 900, z0 + rise + 6 + gur[i])))
            sl = plate if sl is None else sl.fuse(plate)
        # C3.5.5 c: rearward of X = 825 every side-visible surface must face rearwards and run at 15 deg or more to the X axis.
        # The slats' outboard edge is that surface, so it is cut at 15.3 deg (the legal volume's own edge is 14.9 deg).
        plan = prism_xy([(650, 800), (650, 890), (825, 888), (1350, 744), (1350, 712), (750, 802)], 60, 460)
        sl = sl.intersect(plan)
        fv = car["floor"].get("board_fore_vane")      # optional upright vane [[x0, y0], [x1, y1]] ahead of X = 825, where C3.5.5 c does not apply, so it
        if fv:                                        # may turn air outwards; the slats then start behind it so no plane cuts more than three sections (C3.5.5 b)
            (x0, y0), (x1, y1) = fv
            sl = sl.intersect(box((x1 + 8, 600, 0), (1400, 900, 500))).fuse(prism_xy([(x0, y0), (x1, y1), (x1, y1 + 6), (x0, y0 + 6)], 70, 450))
        board, inner_board = sl.intersect(rv["RV-FLOOR-BOARD"]), None
    foot = prism_xy([(650, 650), (650, 890), (825, 890), (1350, 760), (1350, 625)], 50, car["floor"].get("foot_top", 56)).intersect(rv["RV-FLOOR-FOOT"])
    for nm, sh in (("floor_board_outer", board), ("floor_board_inner", inner_board), ("floor_foot", foot)):
        if sh is None or nm in car["floor"].get("devices_off", ()):
            continue
        P[f"{nm}_R"], P[f"{nm}_L"] = (sh, C["carbon"]), (mirror(sh), C["carbon"])
    # floor devices in their own legal volumes: leading-edge vane, diffuser fences, sidewall and corner
    led = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(
        [V(1078, 315, 146), V(1150, 315, 96), V(1222, 315, 58), V(1222, 315, 53), V(1150, 315, 90), V(1078, 315, 141)], close=True)), V(0, 163, 0)).intersect(rv["RV-FLOOR-LED"])
    if car["floor"].get("edge_vanes") and car["floor"].get("raised_edge"):
        # turning vanes under the raised outer edge [[y at X = 1080, outboard shift over 140 mm], ...] (at most three: C3.5.7 b).  They stand
        # under the ramp, which hides them from behind (C3.5.12 q), and throw the air the ramp captures outboard.
        led = None
        for y0, dy in car["floor"]["edge_vanes"]:
            v = prism_xy([(1080, y0), (1220, y0 + dy), (1220, y0 + dy + 5), (1080, y0 + 5)], 52, 150)
            led = v if led is None else led.fuse(v)
        led = led.intersect(rv["RV-FLOOR-LED"]).cut(P["floor"][0])
        led = cq.Compound.makeCompound([q for q in led.Solids() if q.BoundingBox().zmin < 60])      # keep the pieces under the ramp, drop what the cut leaves above it
    # C3.5.9 a.i: the fence bodywork must fit in a 450 x 40 x 200 cuboid, so the pair spans 40 mm in Y (it spanned 70 until v34)
    fences = box((XR - 315, 266, 25), (XR + 135, 272, 225)).fuse(box((XR - 315, 300, 25), (XR + 135, 306, 225))).intersect(rv["RV-FLOOR-FENCE"])
    sidewall = rv["RV-FLOOR-SIDEWALL"].intersect(box((XR - 340, 345, 0), (XR + 360, 353, 300)))
    if car["floor"].get("sidewall_hole"):          # opening in the diffuser side wall [x0, x1, z0, z1] (x from XR): lets air from outside the floor into the diffuser, as several 2026 cars do
        hx0, hx1, hz0, hz1 = car["floor"]["sidewall_hole"]
        sidewall = sidewall.cut(box((XR + hx0, 340, hz0), (XR + hx1, 360, hz1)))
    corner = rv["RV-FLOOR-CORNER"].intersect(box((XR - 900, 0, 50), (XR, 900, 56)))
    if car["floor"].get("corner_slots"):
        # slots through the floor corner ahead of the rear tyre, [x0, x1 from XR, width, angle deg] each, cut from the corner and the main floor:
        # every 2026 car has them, to let air from above the floor into the diffuser edge and push the rear tyre's "squirt" outboard
        cut = None
        for x0, x1, wd, ang in car["floor"]["corner_slots"]:
            sl = box((XR + x0, -wd / 2, 0), (XR + x1, wd / 2, 200)).rotate(V(XR + x0, 0, 0), V(XR + x0, 0, 1), ang).translate(V(0, 640, 0))
            cut = sl if cut is None else cut.fuse(sl)
        corner = corner.cut(cut)
        P["floor"] = (P["floor"][0].cut(cut).cut(cut.mirror("XZ")).clean(), C["carbon"])
    dg = car["floor"].get("diffuser_gurney")       # [height mm, z of the roof's upper surface at the exit]: upright lip across the diffuser roof's trailing edge, upper side
    if dg:
        P["floor"] = (P["floor"][0].fuse(box((XR + 290, -365, dg[1] - 2), (XR + 295, 365, dg[1] + dg[0]))).clean(), C["carbon"])
    for nm, sh in (("floor_leading_edge_vane", led), ("floor_diffuser_fences", fences), ("floor_sidewall", sidewall), ("floor_corner", corner)):
        if nm in car["floor"].get("devices_off", ()) and not (nm == "floor_leading_edge_vane" and car["floor"].get("edge_vanes")):      # for CFD ablation studies
            continue
        P[f"{nm}_R"], P[f"{nm}_L"] = (sh, C["carbon"]), (mirror(sh), C["carbon"])
    P["plank"] = (both_sides(rv["RV-PLANK"]), C["plank"])
    # sidepods (inside RV-SIDEPOD / RV-EC) and engine cover
    # sidepods: slim, with a top that rises gently to the radiator and then falls away (CFD showed the old
    # broad convex top carried most of the body lift)
    st = [(1310, 130, 190, 455), (1700, 142, 170, 545), (2050, 135, 150, 555), (2300, 115, 120, 465), (2900, 72, 90, 265), (3250, 40, 80, 170)]
    yoff = [505, 498, 468, 410, 300, 220]          # blended into the chassis side: a thin channel between the two meshed badly
    st = car.get("body", {}).get("pod_stations") or st      # screening: [x, half-width, z bottom, z top] stations
    yoff = car.get("body", {}).get("pod_yoff") or yoff      # and the lateral centre of each station
    for sgn, tag in ((1, "R"), (-1, "L")):
        SMOOTH = smooth_on(car, "pods")
        rs = [(r[:4], r[4]) for r in resample(st, yoff)] if SMOOTH else list(zip(st, yoff))
        tk = car.get("body", {}).get("pod_tuck")        # undercut per station [mm]: wide overhanging top, waisted lower flank (as on the PERRINN reference car)
        import numpy as np
        tks = np.interp([r[0][0] for r in rs], [r[0] for r in st], tk) if tk else [0.0] * len(rs)
        sp = cq.Solid.makeLoft([superellipse(x, hw_, z0, z1, p=3.6, y0=sgn * yo, n=72 if SMOOTH else 36, tuck=float(t_)) for ((x, hw_, z0, z1), yo), t_ in zip(rs, tks)], True)
        P[f"sidepod_{tag}"] = (sp, C["body"])
    SMOOTH = smooth_on(car, "cover")
    # slim, low tail. A taller cover on the legal roof line (18.6 deg) fed the rear wing better behind the body alone
    # (0.21 -> 0.32) but the full car lost 0.14 with it (CFD v17 against v9), so it was not adopted.
    cover = loft([(XC + 20, 165, 420, 960), (XC + 300, 150, 380, 900), (XC + 700, 125, 300, 690), (XR - 500, 100, 230, 480), (XR - 60, 55, 220, 380)])
    if car.get("body", {}).get("tall_cover"):      # the roof-line cover, kept as a switch for screening
        cover = loft([(XC + 20, 165, 420, 955), (XC + 320, 150, 380, 950), (XC + 700, 120, 300, 890), (XC + 1000, 100, 260, 790),
                      (XR - 500, 90, 230, 735), (XR - 60, 50, 220, 590)])
    if car.get("body", {}).get("pod_cover"):       # low deck with the airbox carried back as a boat-tailed pod that closes well ahead of the rear wing
        deck = loft([(XC + 20, 165, 420, 640), (XC + 300, 150, 380, 640), (XC + 700, 125, 300, 560), (XR - 500, 100, 230, 480), (XR - 60, 55, 220, 380)])
        dk = car.get("body", {}).get("deck")           # optional stations [x from XC or, if negative, from XR; half-width; z bottom; z top] replacing the deck: shoulders behind the cockpit padding
        if dk:
            deck = loft([((XC if a >= 0 else XR) + a, b, c, d) for a, b, c, d in dk])
        ap = car.get("body", {}).get("airbox_pod")     # optional stations [x from XC, half-width, z bottom, z top] replacing the default boat-tail
        pod = loft([(XC + a, b, c, d) for a, b, c, d in ap] if ap else [(XC + 20, 125, 600, 955), (XC + 300, 118, 600, 948), (XC + 650, 70, 560, 860), (XC + 1000, 12, 520, 770)], p=2.2)
        cover = deck.fuse(pod).clean()
    P["engine_cover"] = (cover, C["body"])
    lc = car.get("body", {}).get("lower_cover")    # optional stations [x from XC or, if negative, from XR; half-width; z bottom; z top]: room for cam covers and exhaust
    lower = loft([((XC if a >= 0 else XR) + a, b, c, d) for a, b, c, d in lc] if lc else [(XC + 20, 290, 69, 430), (XC + 700, 230, 69, 330), (XR - 500, 170, 69, 260), (XR - 60, 110, 150, 300)], p=4.0)      # bottom sunk 7 mm into the 10 mm floor skin so that body and floor meet in one curve (C3.12.2 b)
    gf = car.get("body", {}).get("groove_fill")    # height [mm] of a sill that fills the groove between engine cover and sidepod at floor level,
    if gf:                                         # so that the upper bodywork meets the floor in one curve per side (C3.12.2 b)
        xs = [1790, 2100, 2500, 2900, 3200]
        import numpy as np
        yo = np.interp(xs, [r[0] for r in st], yoff)
        for sgn in (1, -1):
            sill = cq.Solid.makeLoft([superellipse(x, (y - 90) / 2, 69, 69 + gf * (1 - 0.3 * i / 4), p=4.0, y0=sgn * (90 + y) / 2) for i, (x, y) in enumerate(zip(xs, yo))], True)
            lower = lower.fuse(sill)
        lower = lower.clean()
    P["lower_engine_cover"] = (lower, C["carbon"])
    # The survival cell's underside sits 2 mm above the floor's top on the centreline and curves away to 14 mm at
    # y = 200: a wedge-shaped slot along both sides from the cell's nose to the engine cover (tools/slot_audit.py).
    # Real cars seat the chassis on the floor.  A sill fills the wedge; switch for a back-to-back CFD pair.
    if car.get("body", {}).get("chassis_seal"):
        P["chassis_floor_seal"] = (box((880, -205, 69), (XC + 40, 205, 100)), C["carbon"])
    # Behind the diffuser kick the floor rises but the body bottoms above were drawn flat at Z = 69: the sill and the
    # sidepod tails hung 18-25 mm into the diffuser tunnel over the last 300 mm (found when v67 / v68 blew up in the
    # one-cell slot between them and the roof).  Trim all bodywork to 4 mm above the tunnel roof's underside.
    tr = car["floor"].get("tunnel_rear")
    if tr and car.get("body", {}).get("clip_to_floor", True):
        pts = [(XR + x, z + 4.0) for x, z in tr if x >= -700]
        poly = [(pts[0][0], -200.0)] + pts + [(pts[-1][0], -200.0)]
        keep_out = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(
            [cq.Vector(x, -900, z) for x, z in poly], close=True)), cq.Vector(0, 1800, 0))
        for nm in ("sidepod_R", "sidepod_L", "lower_engine_cover", "engine_cover"):
            sh, col = P[nm]
            if sh.BoundingBox().xmax > pts[0][0]:
                P[nm] = (sh.cut(keep_out).clean(), col)
    return P


def chassis_parts(car, rv):
    global SMOOTH
    d = car["datums"]
    XC, XA, XPU = d["XC"], d["XA"], d["XPU"]
    P = {}
    ns = car.get("body", {}).get("nose_stations") or [(-1285, 45, 140, 185), (-1000, 85, 150, 262), (-600, 120, 175, 345), (XA, 150, 205, 430)]
    SMOOTH = smooth_on(car, "nose")
    nose = loft([tuple(x) for x in ns], p=2.6)     # [x, half-width, z bottom, z top]; a raised bottom leaves more room for air to reach the floor
    P["nose_and_front_impact_structure"] = (nose, C["body"])
    SMOOTH = smooth_on(car, "chassis")
    ts = car.get("body", {}).get("tub_stations") or [(XA, 150, 205, 430), (300, 195, 205, 520), (XC - 880, 255, 200, 600), (XC - 860, 300, 76, 630),
                (XC - 400, 370, 76, 640), (XC, 380, 76, 660), (XPU, 300, 76, 600)]      # screening: [x, half-width, z bottom, z top]
    tub = loft([tuple(t) for t in ts], p=3.2)
    cockpit = loft([(XC - 950, 205, 420, 900), (XC - 520, 245, 330, 900), (XC - 40, 235, 300, 900)], p=4.0)
    P["survival_cell"] = (tub.cut(cockpit), C["carbon"])
    # halo: titanium tube, centre pillar + hoop
    r = 24
    hoop = [(XC - 905, 0, 610), (XC - 700, 200, 668), (XC - 380, 268, 690), (XC - 40, 262, 672)]
    halo = cyl((XC - 990, 0, 520), hoop[0], r)
    for sgn in (1, -1):
        pts = [(x, sgn * y, z) for x, y, z in hoop]
        for a, b in zip(pts, pts[1:]):
            halo = halo.fuse(cyl(a, b, r)).fuse(cq.Solid.makeSphere(r, V(*b)))
    hf = car.get("body", {}).get("halo_fairing")   # C3.13.3: a fairing may be attached to the secondary roll structure (inside RV-HALO, an FIA CAD volume we do not have).
    if hf:                                         # Value = tail length in mm behind the centre pillar and the two front arcs, the parts of the tube that cross the flow
        def tail(a, b):
            a, b = np.array(a, float), np.array(b, float)
            n = np.cross(b - a, [1.0, 0, 0]); n = n / np.linalg.norm(n) * (r - 2)
            tri = lambda c: cq.Wire.makePolygon([V(*(c + n)), V(*(c - n)), V(*(c + [hf + r, 0, 0])), V(*(c + n))])
            return cq.Solid.makeLoft([tri(a), tri(b)], True)
        halo = halo.fuse(tail((XC - 990, 0, 520), hoop[0]))
        for sgn in (1, -1):
            halo = halo.fuse(tail(hoop[0], (hoop[1][0], sgn * hoop[1][1], hoop[1][2])))
    P["halo"] = (halo, C["ti"])
    P["roll_hoop_and_airbox"] = (loft([(XC + 5, 130, 660, 955), (XC + 300, 120, 640, 935)], p=2.5), C["carbon"])
    if car.get("body", {}).get("tall_cover"):
        P["roll_hoop_and_airbox"] = (loft([(XC + 5, 55, 770, 900), (XC + 70, 115, 690, 950), (XC + 300, 120, 640, 945)], p=2.5), C["carbon"])
    if car.get("body", {}).get("airbox_nose"):     # long pointed fairing from above the headrest: the blunt face separated the flow over the whole cover
        P["roll_hoop_and_airbox"] = (loft([(XC - 150, 18, 800, 832), (XC - 60, 65, 772, 895), (XC + 90, 108, 700, 945), (XC + 300, 120, 640, 948)], p=2.2), C["carbon"])
    if car.get("body", {}).get("roll_hoop"):       # stations [x from XC, half-width, z bottom, z top] replacing the 260 mm wide slab-sided block
        P["roll_hoop_and_airbox"] = (loft([(XC + x, hw, zb, zt) for x, hw, zb, zt in car["body"]["roll_hoop"]], p=2.5), C["carbon"])
    P["headrest"] = (loft([(XC - 120, 150, 560, 765), (XC + 10, 140, 600, 768)], p=2.5), C["carbon"])
    if car.get("body", {}).get("cockpit_fit"):     # what actually sits in the cockpit opening on a real car. Our cut ran 950 mm forward of XC as an open pit above the driver's legs.
        # chassis top closed ahead of the opening (front edge taken 850 mm ahead of XC, the length of the pre-2026 entry template; RV-COCKPIT-ENTRY itself is an FIA CAD file we do not have)
        P["cockpit_scuttle"] = (loft([(XC - 955, 204, 400, 598), (XC - 900, 209, 392, 615), (XC - 850, 214, 385, 626)], p=4.0), C["carbon"])
        # steering wheel (C12.5.3: at least 50 mm behind the front edge) and the driver's arms; both are allowed inside the entry volume (C12.2.1)
        wheel = box((XC - 640, -140, 470), (XC - 600, 140, 630))
        for sgn in (1, -1):
            wheel = wheel.fuse(cq.Solid.makeLoft([superellipse(x, 50, zb, zt, p=2.5, y0=sgn * y) for x, y, zb, zt in ((XC - 615, 125, 500, 600), (XC - 440, 170, 470, 590), (XC - 270, 180, 470, 600))], True))
        P["steering_wheel_and_arms"] = (wheel, (0.2, 0.2, 0.22))
    sp = car.get("body", {}).get("side_padding")   # C12.6.1 h-m: the two mandatory areas of padding either side of the driver's head, at least 95 mm thick between
    if sp:                                         # XC - 400 and XC - 75 above Z = 545, 320 mm apart or more, upper surface at least as high as the survival cell and "as
        z_f, z_m, z_r = sp                         # high as practicable", joined to the rear padding without a void. [top Z at XC - 400, at the helmet centre, at the rear padding]
        for sgn, tag in ((1, "R"), (-1, "L")):
            pad = cq.Solid.makeLoft([superellipse(x, 47.5, 545, z, p=5.0, y0=sgn * 207.5) for x, z in ((XC - 400, z_f), (XC - 215, z_m), (XC - 40, z_r), (XC + 5, z_r))], True)
            P[f"headrest_side_{tag}"] = (pad, C["carbon"])
    if car.get("body", {}).get("helmet_fairing"):  # screening switch: fills the gap between the helmet and the airbox so the two shed one wake, not two
        P["headrest_fairing"] = (loft([(XC - 215, 128, 600, 868), (XC - 100, 132, 630, 915), (XC + 5, 130, 660, 955)], p=2.5), C["carbon"])
    if car.get("body", {}).get("helmet_fairing") == "rear":   # legal form: C12.6.1 g forbids anything hiding the helmet from above, so the fairing starts at the helmet's rearmost point (X = XC - 80)
        P["headrest_fairing"] = (loft([(XC - 72, 130, 600, 880), (XC - 30, 131, 625, 925), (XC + 5, 130, 660, 955)], p=2.5), C["carbon"])   # 77 mm deep (C12.6.1: padding 75-90 mm thick), which leaves 8 mm to the helmet; a 2 mm gap (v25) left sliver cells and diverged, 30 mm (v25b-v39b) was 20 mm short of the rule
    if car.get("body", {}).get("mirrors"):
        # C3.7.5: a mirror each side, body inside RV-MIRROR-BODY.  The two stay volumes are FIA CAD files and not public, so the inner
        # stay is a thin plate to the survival cell and the rear stay is left out.
        mb = cq.Solid.makeLoft([superellipse(x, hw, z0, z1, p=3.0, y0=560) for x, hw, z0, z1 in
                                ((XC - 792, 30, 660, 700), (XC - 765, 70, 648, 712), (XC - 735, 78, 645, 715))], True).intersect(rv["RV-MIRROR-BODY"])
        stay = box((XC - 772, 370, 668), (XC - 764, 540, 692))
        m = mb.fuse(stay)
        P["mirror_R"], P["mirror_L"] = (m, C["carbon"]), (mirror(m), C["carbon"])
    P["fuel_cell"] = (loft([(XC + 30, 300, 90, 570), (XC + 200, 300, 90, 570), (XPU - 20, 290, 190, 570)], p=5.0), (0.3, 0.3, 0.1))
    # radiator cores: 10 deg to the car's axis at y = 420. As first drawn (24 deg at y = 330) each core stuck 0.95 litre out of
    # its sidepod and 0.6 litre into the survival cell; this position is clear of both, for the adopted and the slimmer pod
    # drawn as a finned core between two end tanks, a hose stub on each tank and four mounting lugs, inside the same 600 x 38 x 340 envelope
    rad = box((30, 3, 0), (570, 35, 340)).fuse(box((0, 0, 0), (30, 38, 340))).fuse(box((570, 0, 0), (600, 38, 340)))
    for i in range(26):
        rad = rad.fuse(box((39 + i * 20.8, 0, 5), (41 + i * 20.8, 38, 335)))
    rad = rad.fuse(cyl((15, 19, 300), (-22, 19, 300), 17)).fuse(cyl((585, 19, 40), (622, 19, 40), 17))
    for x in (8, 592):
        for z in (25, 315):
            rad = rad.fuse(cyl((x, 37, z), (x, 46, z), 8))
    rad = rad.clean().rotate(V(0, 0, 0), V(0, 0, 1), 10).translate(V(1500, 420, 150))
    P["radiator_R"], P["radiator_L"] = (rad, C["alu"]), (mirror(rad), C["alu"])
    return P


# ------------------------------------------------------------------ suspension and wheels
def corner_parts(car, regs, axle):
    hp = {k: np.array(v, float) for k, v in car["suspension"][axle].items() if k != "camber_deg"}
    wr, br = regs["wheels"], car["brakes"]
    od = regs["assumptions"][f"tyre_od_{axle}"]["value"]
    width = wr[f"{axle}_rim_overall_width"]["value"]
    y_in = car["wheels"][f"{axle}_origin_y"]
    wc = hp["wheel_centre"]
    P = {}
    r_tube = 13 if axle == "front" else 15
    asp = car["suspension"].get("link_aspect", 1.0)        # section chord / thickness of the links
    nd = car["suspension"].get("link_nose_down", {}).get(axle, 0.0)   # deg; C3.17.3 e allows 0..10 nose down at the front, -10..10 at the rear
    links = {"lower_wishbone_front_leg": ("lower_inner_front", "lower_outer"), "lower_wishbone_rear_leg": ("lower_inner_rear", "lower_outer"),
             "upper_wishbone_front_leg": ("upper_inner_front", "upper_outer"), "upper_wishbone_rear_leg": ("upper_inner_rear", "upper_outer"),
             "tie_rod" if axle == "front" else "toe_link": ("tie_rod_inner", "tie_rod_outer")}
    for name, (a, b) in links.items():
        P[name] = (strut(hp[a], hp[b], r_tube if "tie" not in name and "toe" not in name else 9, asp, nd), C["carbon"])
    P["pushrod" if axle == "front" else "pullrod"] = (strut(hp["pushrod_outer"], hp["pushrod_inner"], 10, asp, nd), C["carbon"])
    up = cyl(hp["lower_outer"], hp["upper_outer"], 26).fuse(cyl(wc - np.array([0, 150, 0]), wc - np.array([0, 60, 0]), 62))
    up = up.fuse(cyl(hp["tie_rod_outer"], 0.5 * (hp["lower_outer"] + hp["upper_outer"]), 12))
    # upright: bearing housing bored for the hub, a clevis boss at each ball joint, two caliper lugs
    up = up.cut(cyl(wc - np.array([0, 151, 0]), wc - np.array([0, 59, 0]), 44))
    for key in ("lower_outer", "upper_outer"):
        up = up.fuse(cyl(hp[key] - np.array([24, 0, 0]), hp[key] + np.array([24, 0, 0]), 22))
    for dz in (-40, 40):
        up = up.fuse(cyl(wc + np.array([-100, -135, dz]), wc + np.array([-55, -135, dz]), 13))
    P["upright"] = (up.clean(), C["alu"])
    dd = br[f"{axle}_disc_dia"]
    din = car["brakes_thermal"][f"disc_inner_dia_{axle}"]
    yd = y_in + 70
    Y = np.array([0, 1, 0])
    # hub: hollow stub axle with two bearing seats, the disc bell with its lightening holes, the wheel drive flange with six pegs, the nut thread
    hub = cyl(wc - Y * 150, wc + Y * 110, 30).fuse(cyl(wc - Y * 148, wc - Y * 120, 38)).fuse(cyl(wc - Y * 90, wc - Y * 62, 38))
    ybell = yd + br["disc_thickness"] / 2 - wc[1]
    hub = hub.fuse(cyl(wc + Y * (ybell - 3), wc + Y * (ybell + 3), din / 2 + 6)).fuse(cyl(wc + Y * (ybell - 3), wc + Y * 62, 44))
    hub = hub.fuse(cyl(wc + Y * 62, wc + Y * 72, 70))
    for i in range(6):
        a_ = i * math.pi / 3
        o = np.array([math.cos(a_), 0, math.sin(a_)])
        hub = hub.fuse(cyl(wc + Y * 72 + o * 55, wc + Y * 84 + o * 55, 6))
        hub = hub.cut(cyl(wc + Y * (ybell - 4) + o * (din / 4 + 25), wc + Y * (ybell + 4) + o * (din / 4 + 25), 13))
    P["axle_and_hub"] = (hub.cut(cyl(wc - Y * 151, wc + Y * 111, 20)).clean(), C["steel"])
    # disc: two rows of radial vent holes through the rim (a real disc has over a thousand smaller ones) and drive scallops on the bore
    disc = cyl((wc[0], yd, wc[2]), (wc[0], yd + br["disc_thickness"], wc[2]), dd / 2).cut(cyl((wc[0], yd - 1, wc[2]), (wc[0], yd + 40, wc[2]), din / 2))
    cuts = []
    for i in range(36):
        a_ = (i + 0.5) * 2 * math.pi / 36
        o = np.array([math.cos(a_), 0, math.sin(a_)])
        for fy in (0.3, 0.7):
            c0 = np.array([wc[0], yd + fy * br["disc_thickness"], wc[2]])
            cuts.append(cyl(c0 + o * (din / 2 - 2), c0 + o * (dd / 2 + 2), 2.4))
        if i % 3 == 0:
            cuts.append(cyl(np.array([wc[0], yd - 1, wc[2]]) + o * (din / 2), np.array([wc[0], yd + 40, wc[2]]) + o * (din / 2), 8))
    for c_ in cuts:
        disc = disc.cut(c_)
    P["brake_disc"] = (disc, C["disc"])
    # caliper: two bodies either side of the disc joined by a bridge over its rim, three piston bosses a side, pads, bleed nipple
    xo, xi_ = wc[0] - dd / 2 - 20, wc[0] - dd / 2 + 62
    cal = box((xo, yd - 28, wc[2] - 75), (xi_, yd - 3, wc[2] + 75)).fuse(box((xo, yd + br["disc_thickness"] + 3, wc[2] - 75), (xi_, yd + 62, wc[2] + 75)))
    cal = cal.fuse(box((xo, yd - 28, wc[2] - 75), (wc[0] - dd / 2 - 3, yd + 62, wc[2] + 75)))
    cal = cal.cut(box((xo - 1, yd + 6, wc[2] - 30), (wc[0] - dd / 2 - 2, yd + 28, wc[2] + 30)))                       # window in the bridge
    for dz in (-46, 0, 46):
        for ya, yb in ((yd - 34, yd - 27), (yd + 61, yd + 68)):
            cal = cal.fuse(cyl((wc[0] - dd / 2 + 26, ya, wc[2] + dz), (wc[0] - dd / 2 + 26, yb, wc[2] + dz), 21))
    cal = cal.fuse(box((wc[0] - dd / 2 - 1, yd - 3.5, wc[2] - 62), (xi_ - 6, yd - 1, wc[2] + 62)))                    # pads
    cal = cal.fuse(box((wc[0] - dd / 2 - 1, yd + br["disc_thickness"] + 1, wc[2] - 62), (xi_ - 6, yd + br["disc_thickness"] + 3.5, wc[2] + 62)))
    cal = cal.fuse(cyl((xo + 10, yd + 50, wc[2] + 74), (xo + 10, yd + 50, wc[2] + 88), 4))                            # bleed nipple
    P["brake_caliper"] = (cal.clean(), C["alu"])
    tyre = cyl((wc[0], y_in, wc[2]), (wc[0], y_in + width, wc[2]), od / 2).cut(cyl((wc[0], y_in - 1, wc[2]), (wc[0], y_in + width + 1, wc[2]), wr["rim_lip_external_dia"]["value"] / 2))
    rim_d = wr["rim_diameter"]["value"]
    # rim with its outer cover (C10.7: the rim disc must be enclosed) and the inboard brake drum closed:
    # aerodynamically the wheel is a closed cylinder
    rim = cyl((wc[0], y_in, wc[2]), (wc[0], y_in + width, wc[2]), wr["rim_lip_external_dia"]["value"] / 2)
    sh = car["wheels"].get("tyre_shoulder", 0.0)            # mm; rounded tyre shoulders (a real tyre has about 40-50 mm; 0 = square-edged cylinder)
    if sh:
        outer = [e for e in tyre.Edges() if e.geomType() == "CIRCLE" and abs(e.radius() - od / 2) < 0.5]
        tyre = tyre.fillet(sh, outer)
    P["tyre"], P["rim"] = (tyre, C["tyre"]), (rim, C["rim"])
    lip = car["wheels"].get(f"{axle}_lip")
    if lip:
        # Wheel "Lip" bodywork (C3.14.3): winglets carried on the upright, inboard of the tyre, up to two sections in any plane.
        # The Rear Lip is mandatory.  Its legal volume (RV-RWH-LIP) is an FIA CAD file and not public, so this is sized from
        # what the text gives (lower part of the wheel, below Zw = -170) and kept well inside the gap to the diffuser wall.
        # elements: [x of leading edge from the wheel centre, z of leading edge from the wheel centre, chord, incidence deg, camber]
        (ya, yb), tc = lip["y"], lip.get("tc", 0.09)
        xi = np.linspace(0, 1, 15)
        for n, (dx, dz, ch, inc, cam) in enumerate(lip["elements"]):
            a = np.radians(inc)
            xs = wc[0] + dx + xi * ch * np.cos(a) + cam * ch * 4 * xi * (1 - xi) * np.sin(a)
            zs = wc[2] + dz + xi * ch * np.sin(a) - cam * ch * 4 * xi * (1 - xi) * np.cos(a)
            t = np.maximum(naca_t(xi, tc) * ch, 1.0)
            up = [(xs[i], ya, zs[i] + 0.35 * t[i]) for i in range(len(xi))]
            lo = [(xs[i], ya, zs[i] - 0.65 * t[i]) for i in range(len(xi) - 1, 0, -1)]
            P[f"lip_{n}"] = (cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon([V(*q) for q in up + lo], close=True)), V(0, yb - ya, 0)), C["carbon"])
    rd = car["wheels"].get(f"{axle}_rear_deflector")
    if rd:
        # Front Drum Rear Deflector (C3.14.7): mandatory, built from the FIA surface RS-FWH-RDEF plus a leading edge inside RV-FWH-RDEF.
        # Both are FIA CAD files and not public, so this is a stand-in from what the text gives: a plate no more than 15 mm thick,
        # carried by the upright just inboard of the tyre, behind the axle line.  [x0, x1, z0, z1 from the wheel centre, gap to the tyre, thickness]
        x0, x1, z0, z1, gap, th = rd
        P["drum_rear_deflector"] = (box((wc[0] + x0, y_in - gap - th, wc[2] + z0), (wc[0] + x1, y_in - gap, wc[2] + z1)), C["carbon"])
    out = {}
    for k, (s, col) in P.items():
        out[f"{axle}_{k}_R"], out[f"{axle}_{k}_L"] = (s, col), (mirror(s), col)
    return out


# ------------------------------------------------------------------ power unit
def cranktrain(car, regs, theta_deg=20.0):
    """Crankshaft, six rods and pistons at a given crank angle.  Crank axis at Y = 0, Z = 90 (C5.4.5)."""
    eng = Engine(car, regs)
    e, pu = eng.e, regs["power_unit"]
    r, l, bore = eng.stroke * 1e3 / 2, e["conrod_length"], eng.bore * 1e3
    x0 = car["datums"]["XPU"] + 70
    spacing = 101.0                                                    # C5.4.2
    zc = pu["crank_axis_z"]["value"]
    mj, mw = pu["min_main_journal_dia"]["value"] + 0.05, pu["min_main_journal_width"]["value"] + 0.05
    pj, pw = e["crankpin_dia"], e["crankpin_width"]
    P = {}
    crank = cyl((x0 - 60, 0, zc), (x0 - 12, 0, zc), 30).fuse(cyl((x0 - 13, 0, zc), (x0, 0, zc), mj / 2))   # nose / flywheel flange, joined to the first main
    for k in range(4):
        xm = x0 + k * spacing
        crank = crank.fuse(cyl((xm - mw / 2, 0, zc), (xm + mw / 2, 0, zc), mj / 2))
    pins = []
    for k in range(3):
        a = math.radians(theta_deg + 120 * k)
        xc = x0 + (k + 0.5) * spacing
        pc = np.array([xc, r * math.sin(a), zc + r * math.cos(a)])
        crank = crank.fuse(cyl(pc - [pw, 0, 0], pc + [pw, 0, 0], pj / 2))
        for sgn in (-1, 1):                                             # webs with counterweight
            wa, wb = pw - 0.5, spacing / 2 - mw / 2 + 0.5                 # each web fills the gap from the pin end to the main journal
            xw, hw_ = xc + sgn * (wa + wb) / 2, (wb - wa) / 2
            web = cyl((xw - hw_, 0.5 * pc[1], zc + 0.5 * (pc[2] - zc)), (xw + hw_, 0.5 * pc[1], zc + 0.5 * (pc[2] - zc)), r / 2 + pj / 2 + 3)
            cw = cyl((xw - hw_, -0.9 * (pc[1]), zc - 0.9 * (pc[2] - zc)), (xw + hw_, -0.9 * pc[1], zc - 0.9 * (pc[2] - zc)), 34)
            crank = crank.fuse(web).fuse(cw)
        pins.append((a, pc))
    crank = crank.fuse(cyl((x0 + 3 * spacing + mw / 2, 0, zc), (x0 + 3 * spacing + 70, 0, zc), 22))   # output shaft
    P["crankshaft"] = (crank.clean(), C["steel"])
    comp_h = pu["min_deck_height"]["value"] + 0.1 - (r + l)             # piston compression height that gives the legal deck
    for k, (a, pc) in enumerate(pins):
        for bank, sgn in (("R", 1), ("L", -1)):
            axis = np.array([0, sgn * math.sin(math.radians(45)), math.cos(math.radians(45))])
            off = np.array([sgn * pw / 2, 0, 0])                        # two rods side by side on one pin
            throw = pc - [pc[0], 0, zc]
            along = throw @ axis
            perp = np.linalg.norm(throw - along * axis)
            s = along + math.sqrt(l * l - perp * perp)                  # piston-pin distance from the crank axis
            pin = np.array([pc[0], 0, zc]) + axis * s + off
            big = pc + off
            rod = cyl(big - [pw / 2 - 1, 0, 0], big + [pw / 2 - 1, 0, 0], pj / 2 + 7).cut(cyl(big - [pw, 0, 0], big + [pw, 0, 0], pj / 2))
            rod = rod.fuse(cyl(big + (pin - big) / l * (pj / 2 + 3), pin, 8.5)).fuse(cyl(pin - [8, 0, 0], pin + [8, 0, 0], 14))
            n = 2 * k + (1 if sgn > 0 else 2)
            P[f"conrod_{n}"] = (rod, C["ti"])
            crown = pin + axis * comp_h
            piston = cyl(crown - axis * 38, crown, bore / 2 - 0.05).cut(cyl(crown - axis * 39, crown - axis * 9, bore / 2 - 6))
            piston = piston.fuse(cyl(pin - [30, 0, 0], pin + [30, 0, 0], pu["piston_pin_dia"]["min"] / 2 + 0.25))
            for sx in (-1, 1):                                                  # pin bosses tying the pin to the skirt
                piston = piston.fuse(cyl(pin + [sx * 17, 0, 0], pin + [sx * (bore / 2 - 2), 0, 0], pu["piston_pin_dia"]["min"] / 2 + 5).intersect(cyl(crown - axis * 38, crown, bore / 2 - 0.05)))
            for a0_, a1_ in ((4.0, 5.0), (7.5, 8.5), (11.5, 13.5)):             # two compression ring grooves and the oil control ring groove
                piston = piston.cut(cyl(crown - axis * a1_, crown - axis * a0_, bore / 2 + 1).cut(cyl(crown - axis * (a1_ + 1), crown - axis * (a0_ - 1), bore / 2 - 3.2)))
            P[f"piston_{n}"] = (piston.clean(), C["alu"])
    return P, dict(x0=x0, spacing=spacing, zc=zc, deck=pu["min_deck_height"]["value"] + 0.1, bore=bore, comp_h=comp_h, r=r)


def powertrain_parts(car, regs, with_block=True):
    d = car["datums"]
    XPU, XR = d["XPU"], d["XR"]
    P, g = cranktrain(car, regs)
    x0, sp, zc, deck, bore = g["x0"], g["spacing"], g["zc"], g["deck"], g["bore"]
    xl = x0 + 3 * sp
    s45 = math.sin(math.radians(45))
    for bank, sgn in (("R", 1), ("L", -1)):
        axis = np.array([0, sgn * s45, s45]); side = np.array([0, s45, -sgn * s45])
        base, top = np.array([0, 0, zc]) + axis * 62, np.array([0, 0, zc]) + axis * deck
        def slab(a, b, half, xa, xb):
            pts = [V(xa, *(a + side * half)[1:]), V(xa, *(a - side * half)[1:]), V(xa, *(b - side * half)[1:]), V(xa, *(b + side * half)[1:])]
            return cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(pts, close=True)), V(xb - xa, 0, 0))
        if with_block:
            blk = slab(base, top, bore / 2 + 9, x0 - 12, xl + 12)
            for k in range(3):
                xc = x0 + (k + 0.5) * sp + sgn * car["engine"]["crankpin_width"] / 2
                blk = blk.cut(cyl(np.array([xc, 0, zc]) + axis * 40, np.array([xc, 0, zc]) + axis * (deck + 1), bore / 2))
            P[f"cylinder_bank_{bank}"] = (blk, C["alu"])
        # cylinder head: combustion chambers, two intake ports per cylinder rising into the V, two exhaust ports to the outboard face,
        # a plug well on each bore axis and an exhaust flange pad per cylinder.  Cam cover: chamfered section, coil wells, ribs, breather.
        # Exhaust manifold: one primary per cylinder from its flange, merging into a collector that runs to this bank's turbine inlet.
        inward = -side * sgn; outward = -inward; hw = bore / 2 + 14
        head = slab(top + axis * 1.0, top + axis * 78, hw, x0 - 12, xl + 12)
        cover = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(
            [V(x0 - 8, *(top + axis * a + side * b)[1:]) for a, b in ((79, 50), (79, -50), (100, -50), (112, -34), (112, 34), (100, 50))], close=True)), V(xl - x0 + 16, 0, 0))
        # merge point behind the head and outboard of its exhaust face, so no primary passes back through the head
        mpt = np.array([xl + 62, 0, zc]) + axis * (deck + 40) + outward * (hw + 14); tin = np.array([xl + 226, sgn * 78, zc + 255 - 62])
        man = cyl(mpt, tin, 24).fuse(cq.Solid.makeSphere(24, V(*mpt)))
        for k in range(3):
            xc = x0 + (k + 0.5) * sp + sgn * car["engine"]["crankpin_width"] / 2
            cc = np.array([xc, 0, zc]) + axis * (deck + 1)
            head = head.cut(cyl(cc - axis * 1, cc + axis * 9, bore / 2 - 1))                                  # chamber
            head = head.cut(cyl(cc + axis * 5, cc + axis * 80, 7))                                            # plug well
            for dx in (-bore * 0.22, bore * 0.22):
                o = np.array([dx, 0, 0])
                head = head.cut(cyl(cc + o + inward * bore * 0.21 + axis * 6, cc + o * 0.8 + inward * (hw + 4) + axis * 62, 12.5))    # intake port
                head = head.cut(cyl(cc + o + outward * bore * 0.21 + axis * 6, cc + o * 0.45 + outward * (hw + 4) + axis * 46, 11))   # exhaust port
            fl = cc + outward * hw + axis * 46
            pad = cyl(fl - outward * 2, fl + outward * 6, 24).cut(cyl(fl - outward * 3, fl + outward * 7, 17))
            head = head.fuse(pad)
            cover = cover.fuse(cyl(cc + axis * 110, cc + axis * 124, 15))                                     # ignition coil well
            if k < 2:
                xr = x0 + (k + 1) * sp
                cover = cover.fuse(cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(
                    [V(xr - 3, *(top + axis * a + side * b)[1:]) for a, b in ((99, 52), (99, -52), (103, -52), (115, -35), (115, 35), (103, 52))], close=True)), V(6, 0, 0)))
            s0 = fl + outward * 6; s1 = s0 + outward * 34
            man = man.fuse(cyl(s0, s0 + outward * 5, 26)).fuse(cyl(s0, s1, 19)).fuse(cq.Solid.makeSphere(19, V(*s1))).fuse(cyl(s1, mpt, 19))
        cover = cover.fuse(cyl(np.array([x0 + 6, 0, zc]) + axis * (deck + 110) + inward * 26, np.array([x0 + 6, 0, zc]) + axis * (deck + 128) + inward * 26, 11))   # breather
        P[f"cylinder_head_{bank}"] = (head.clean(), C["alu"])
        P[f"cam_cover_{bank}"] = (cover.clean(), C["carbon"])
        P[f"exhaust_manifold_{bank}"] = (man.clean(), C["hot"])
    if with_block:
        # crankcase: a 90 deg V section (flat sump floor, vertical skirts, 45 deg decks the banks bolt to) with a bulkhead rib at each of
        # the four main bearings, the two end covers, and the crank tunnel bored through.  The valley between the banks closes 6 mm above the crank tunnel.
        def vsec(x, length, grow):
            pts = [(-66 - grow, zc - 62), (66 + grow, zc - 62), (86 + grow, zc - 38), (86 + grow, zc + 6), (28 + grow, zc + 64 + grow),
                   (-28 - grow, zc + 64 + grow), (-86 - grow, zc + 6), (-86 - grow, zc - 38)]
            return cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon([V(x, y, max(z, zc - 62)) for y, z in pts], close=True)), V(length, 0, 0))
        case = vsec(x0 - 12, xl - x0 + 24, 0)
        for k in range(4):                                                   # main bearing bulkheads, either side of each crank throw
            case = case.fuse(vsec(x0 + k * sp - 6, 12, 6))
        for x in (x0 - 12, xl + 4):                                         # front and rear covers
            case = case.fuse(vsec(x, 8, 6))
        # the sump floor's rear corner is relieved where the floor panel starts to rise under it (tools/packaging_check.py)
        relief = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon([V(xl - 42, -120, zc - 63), V(xl + 16, -120, zc - 63), V(xl + 16, -120, zc - 55)], close=True)), V(0, 240, 0))
        P["crankcase"] = (case.cut(cyl((x0 - 20, 0, zc), (xl + 20, 0, zc), 58)).cut(relief).clean(), C["alu"])
    # intake plenum: the chamber, a runner down to each cylinder's intake ports, and the charge-air inlet on the front face
    plen = cq.Solid.makeLoft([superellipse_x(x, 62, zc + 215, zc + 300) for x in (x0, xl)], True)
    for sgn in (1, -1):
        ax_, inw = np.array([0, sgn * s45, s45]), np.array([0, -sgn * s45, s45])
        for k in range(3):
            xc = x0 + (k + 0.5) * sp + sgn * car["engine"]["crankpin_width"] / 2
            mouth = np.array([xc, 0, zc]) + ax_ * (deck + 63) + inw * (bore / 2 + 18)
            plen = plen.fuse(cyl(mouth, (xc, sgn * 40, zc + 240), 20))
    plen = plen.fuse(cyl((x0 - 45, 0, zc + 258), (x0 + 5, 0, zc + 258), 30))
    P["intake_plenum"] = (plen.clean(), C["carbon"])
    zt = zc + 255
    # turbocharger: compressor (inlet snout, wheel housing, scroll and outlet stub), bearing housing with oil flanges, turbine (scroll,
    # wheel housing, twin inlets from the two manifolds).  Envelopes as before: compressor 160 dia (105 mm exducer inside, C5.3.5), turbine 144 dia.
    X = V(1, 0, 0)
    comp = cyl((xl + 100, 0, zt), (xl + 150, 0, zt), 56).fuse(cq.Solid.makeTorus(60, 19, V(xl + 128, 0, zt), X))
    comp = comp.fuse(cyl((xl + 62, 0, zt), (xl + 102, 0, zt), 44)).cut(cyl((xl + 60, 0, zt), (xl + 110, 0, zt), 39))          # inlet snout, open
    comp = comp.fuse(cyl((xl + 128, 0, zt + 60), (xl + 128, 70, zt + 60), 16))   # outlet stub to the charge cooler
    P["turbo_compressor"] = (comp.clean(), C["alu"])
    shaft = cyl((xl + 150, 0, zt), (xl + 200, 0, zt), 22).fuse(cyl((xl + 150, 0, zt), (xl + 156, 0, zt), 40)).fuse(cyl((xl + 194, 0, zt), (xl + 200, 0, zt), 40))
    shaft = shaft.fuse(box((xl + 166, -14, zt - 34), (xl + 184, 14, zt - 20))).fuse(box((xl + 166, -14, zt + 20), (xl + 184, 14, zt + 34)))    # oil feed and drain flanges
    P["turbo_shaft"] = (shaft.clean(), C["steel"])
    turb = cyl((xl + 200, 0, zt), (xl + 262, 0, zt), 50).fuse(cq.Solid.makeTorus(52, 20, V(xl + 226, 0, zt), X))
    for sg in (1, -1):
        turb = turb.fuse(cyl((xl + 226, sg * 40, zt - 40), (xl + 226, sg * 78, zt - 62), 17))                                   # one inlet per bank
    turb = turb.fuse(cyl((xl + 258, 0, zt), (xl + 270, 0, zt), 52))                                                             # outlet flange to the tailpipe
    P["turbo_turbine"] = (turb.clean(), C["hot"])
    # C3.9.2: exit between XR + 390 and XR + 400 and above Z = 350; bore 90-130 mm, constant over the last 370 mm; wall within 3 mm of the
    # bore; last 150 mm a straight cylinder on Y = 0 at 0-2.5 deg tail up.  Bore 92 mm, wall 2.5 mm, exit at XR + 395, 1.5 deg tail up.
    # (As first drawn: 88 mm bore, 4 mm wall, exit at XR + 380 - three small breaches found in the audit.)
    te = V(XR + 395, 0, 450)
    tk = V(XR + 395 - 400, 0, 450 - 400 * math.tan(math.radians(1.5)))         # straight tail section, 400 mm long
    P["tailpipe"] = (cyl(V(xl + 270, 0, zt), tk, 48.5).fuse(cq.Solid.makeSphere(48.5, tk)).fuse(cyl(tk, te, 48.5))
                     .cut(cyl(V(xl + 260, 0, zt), tk, 46).fuse(cq.Solid.makeSphere(46, tk)).fuse(cyl(tk, te + V(5, 0, 0.13), 46))), C["hot"])
    # MGU-K: finned stator housing with end bells, a three-phase terminal box and coolant ports.  Envelope as before (136 dia x 240).
    mk = cyl((XPU - 288, -170, 95), (XPU - 72, -170, 95), 62)
    for i in range(10):
        mk = mk.fuse(cyl((XPU - 280 + i * 21.5, -170, 95), (XPU - 275 + i * 21.5, -170, 95), 67))                               # cooling fins
    mk = mk.fuse(cyl((XPU - 300, -170, 95), (XPU - 286, -170, 95), 68)).fuse(cyl((XPU - 74, -170, 95), (XPU - 60, -170, 95), 68))   # end bells
    mk = mk.fuse(box((XPU - 250, -200, 150), (XPU - 170, -140, 163)))                                                           # terminal box
    for i in range(3):
        mk = mk.fuse(cyl((XPU - 236 + i * 26, -170, 160), (XPU - 236 + i * 26, -170, 172), 8))                                   # phase studs
    for x in (XPU - 130, XPU - 100):
        mk = mk.fuse(cyl((x, -170, 150), (x, -170, 172), 7))                                                                    # coolant in / out
    P["mgu_k"] = (mk.clean(), C["copper"])
    # MGU-K geartrain: a cast case with rounded corners, a bearing boss on the motor axis and on the output, and stiffening ribs
    gk = cq.Workplane("XY").box(100, 230, 110, centered=False).edges("|X").fillet(22).val().translate(V(XPU - 60, -200, 40))
    gk = gk.fuse(cyl((XPU + 38, -170, 95), (XPU + 46, -170, 95), 40)).fuse(cyl((XPU + 38, -20, 95), (XPU + 46, -20, 95), 34))
    for y in (-120, -70):
        gk = gk.fuse(box((XPU - 55, y - 3, 148), (XPU + 35, y + 3, 154)))
    P["mgu_k_geartrain"] = (gk.clean(), C["alu"])
    # energy store: a tray with rounded corners, a bolted lid with a raised panel over each of the 2 x 4 cell modules, a service
    # disconnect, two HV connectors on the rear face and two coolant ports on the front face.  Envelope as before (430 x 450 x 138).
    ex0, ex1 = XPU - 760, XPU - 330
    es = cq.Workplane("XY").box(ex1 - ex0, 450, 118, centered=False).edges("|Z").fillet(30).val().translate(V(ex0, -225, 12))
    es = es.fuse(cq.Workplane("XY").box(ex1 - ex0, 450, 6, centered=False).edges("|Z").fillet(30).val().translate(V(ex0, -225, 130)).cut(
        cq.Workplane("XY").box(ex1 - ex0 - 36, 414, 8, centered=False).edges("|Z").fillet(14).val().translate(V(ex0 + 18, -207, 129))))      # lid flange
    es = es.fuse(box((ex0 + 18, -207, 129), (ex1 - 18, 207, 132)))
    for i in range(2):                                                       # raised panel over each module
        for j in range(4):
            mx, my = ex0 + 26 + i * 191, -199 + j * 100.5
            es = es.fuse(cq.Workplane("XY").box(187, 96.5, 14, centered=False).edges("|Z").fillet(10).val().translate(V(mx, my, 132)))
    for i in range(5):                                                       # lid bolts along each long side
        for sy in (-216, 216):
            es = es.fuse(cyl((ex0 + 35 + i * 90, sy, 136), (ex0 + 35 + i * 90, sy, 141), 6))
    es = es.fuse(box((ex0 + 195, -30, 146), (ex0 + 235, 30, 150)))            # service disconnect
    for y in (60, 130):
        es = es.fuse(cyl((ex1 - 2, y, 90), (ex1 + 26, y, 90), 19))           # HV connectors towards the MGU-K inverter
    for y in (-150, -105):
        es = es.fuse(cyl((ex0 + 2, y, 60), (ex0 - 22, y, 60), 9))            # coolant in / out
    P["energy_store"] = (es.clean(), C["es"])
    # gearbox: primary shaft on the crank axis, secondary 100 mm above (C9.5.1), final drive at XDIF, Z = 270
    gb = car["gearbox"]
    xg = d["XDIF"] - 430                                               # first pair 390..450 ahead of the final drive
    a, m = gb["centre_distance"], gb["module"]
    # shafts: hollow, with a bearing journal collar at each end of the gear cluster and a reduced splined end
    ps = cyl((xl + 70, 0, zc), (xg + 190, 0, zc), 16).fuse(cyl((xg - 22, 0, zc), (xg - 6, 0, zc), 21)).fuse(cyl((xg + 196, 0, zc), (xg + 212, 0, zc), 21))
    ps = ps.fuse(cyl((xg + 190, 0, zc), (xg + 212, 0, zc), 16)).cut(cyl((xl + 69, 0, zc), (xg + 213, 0, zc), 7))
    P["gearbox_primary_shaft"] = (ps.clean(), C["steel"])
    ss = cyl((xg - 25, 0, zc + a), (d["XDIF"] - 70, 0, zc + a), 18).fuse(cyl((xg - 25, 0, zc + a), (xg - 9, 0, zc + a), 24)).fuse(cyl((xg + 196, 0, zc + a), (xg + 212, 0, zc + a), 24))
    P["gearbox_secondary_shaft"] = (ss.cut(cyl((xg - 26, 0, zc + a), (d["XDIF"] - 69, 0, zc + a), 9)).clean(), C["steel"])
    # clutch: slotted basket, four carbon plates on a splined hub, pressure plate
    ck = cyl((xl + 75, 0, zc), (xl + 122, 0, zc), 52).cut(cyl((xl + 81, 0, zc), (xl + 123, 0, zc), 45))
    for i in range(12):
        a_ = i * math.pi / 6
        ck = ck.cut(cyl((xl + 100, 0, zc), (xl + 123, 0, zc), 53).intersect(
            cyl((xl + 111, 40 * math.cos(a_), zc + 40 * math.sin(a_)), (xl + 111, 56 * math.cos(a_), zc + 56 * math.sin(a_)), 5).fuse(
            box((xl + 111, -60, zc - 60), (xl + 124, 60, zc + 60)).intersect(cyl((xl + 100, 48.5 * math.cos(a_), zc + 48.5 * math.sin(a_)), (xl + 125, 48.5 * math.cos(a_), zc + 48.5 * math.sin(a_)), 5)))))
    ck = ck.fuse(cyl((xl + 75, 0, zc), (xl + 130, 0, zc), 20))
    for i in range(4):
        ck = ck.fuse(cyl((xl + 86 + i * 8, 0, zc), (xl + 91 + i * 8, 0, zc), 43))
    ck = ck.fuse(cyl((xl + 118, 0, zc), (xl + 123, 0, zc), 38))
    P["clutch"] = (ck.clean(), C["carbon"])
    for i, (z1, z2) in enumerate(gb["pairs"]):
        x = xg + i * gb["pair_pitch"]
        fw = car["structures"]["gear"]["face_width"]
        P[f"gear_{i + 1}_primary_{z1}T"] = (spur_gear(x, fw, z1, m, zc, 16), C["steel"])
        P[f"gear_{i + 1}_secondary_{z2}T"] = (spur_gear(x, fw, z2, m, zc + a, 18), C["ti"])
    zf = d["final_drive_z"]
    XD = d["XDIF"]
    P["bevel_pinion"] = (cq.Solid.makeCone(34, 22, 30, V(XD - 100, 0, zc + a), V(1, 0, 0)).fuse(cyl((XD - 110, 0, zc + a), (XD - 100, 0, zc + a), 34))
                         .fuse(cyl((XD - 112, 0, zc + a), (XD - 70, 0, zc + a), 14)), C["steel"])
    nb = gb["bevel_and_final"][0][0]
    for i in range(nb):                                                       # tooth spaces along the cone
        a_ = i * 2 * math.pi / nb
        P["bevel_pinion"] = (P["bevel_pinion"][0].cut(cyl((XD - 101, 35.5 * math.cos(a_), zc + a + 35.5 * math.sin(a_)), (XD - 69, 23 * math.cos(a_), zc + a + 23 * math.sin(a_)), 4.2)), C["steel"])
    fdg = spur_gear(-22, 44, gb["bevel_and_final"][1][1], gb["final_drive_module"], 0, 34).rotate(V(0, 0, 0), V(0, 0, 1), 90).translate(V(XD, 0, zf))
    P["final_drive_gear_46T"] = (fdg, C["steel"])
    # differential: barrel housing tapering to the two output bearings, a bolted cover flange and the output stubs
    df = cyl((XD, -40, zf), (XD, 40, zf), 62)
    for sg in (1, -1):
        df = df.fuse(cq.Solid.makeCone(62, 36, 30, V(XD, sg * 40, zf), V(0, sg, 0))).fuse(cyl((XD, sg * 68, zf), (XD, sg * 75, zf), 40))
    df = df.fuse(cyl((XD, 30, zf), (XD, 38, zf), 70))
    for i in range(12):
        a_ = i * math.pi / 6
        df = df.fuse(cyl((XD + 66 * math.cos(a_), 38, zf + 66 * math.sin(a_)), (XD + 66 * math.cos(a_), 43, zf + 66 * math.sin(a_)), 4))
    P["differential"] = (df.clean(), C["alu"])
    # driveshafts: tripod joint housing at the differential, the shaft, a boot at each end, the outboard joint and its splined stub
    for sgn, tag in ((1, "R"), (-1, "L")):
        wc = car["suspension"]["rear"]["wheel_centre"]
        A, B = np.array([XD, sgn * 75, zf], float), np.array([wc[0], sgn * (wc[1] - 150), wc[2]], float)
        L = float(np.linalg.norm(B - A)); u = (B - A) / L
        ds = cyl(A, A + u * 52, 36).fuse(cq.Solid.makeCone(34, 16, 40, V(*(A + u * 52)), V(*u))).fuse(cyl(A + u * 50, B - u * 50, 14))
        ds = ds.fuse(cq.Solid.makeCone(16, 32, 36, V(*(B - u * 84)), V(*u))).fuse(cyl(B - u * 50, B - u * 6, 34)).fuse(cyl(B - u * 8, B, 17))
        for i in range(3):
            ds = ds.fuse(cyl(A + u * (60 + i * 11), A + u * (64 + i * 11), 34 - i * 6.5))
        P[f"driveshaft_{tag}"] = (ds.clean(), C["steel"])
    P["rear_impact_structure"] = (cq.Solid.makeLoft([superellipse(XR + 120, 95, 200, 400, p=4), superellipse(XR + 740, 50, 200, 370, p=4)], True), C["carbon"])
    return P


def valvetrain_parts(car, regs):
    """Valves, camshafts, injectors and spark plugs: four valves per cylinder at the regulated head
    diameters (C5.4.13/14), stems of 5 mm (C5.4.12: >= 4.95), two camshafts per bank."""
    P, g = {}, cranktrain(car, regs)[1]
    ep = car["engine_parts"]
    x0, sp, zc, deck, bore = g["x0"], g["spacing"], g["zc"], g["deck"], g["bore"]
    s45 = math.sin(math.radians(45))
    for bank, sgn in (("R", 1), ("L", -1)):
        axis = np.array([0, sgn * s45, s45]); side = np.array([0, s45, -sgn * s45])     # side: towards the V (intake) for sgn..., see below
        inward = -side * sgn                                                         # points into the V on both banks
        for k in range(3):
            xc = x0 + (k + 0.5) * sp + sgn * car["engine"]["crankpin_width"] / 2
            base = np.array([xc, 0, zc]) + axis * (deck + 2)
            n = 2 * k + (1 if sgn > 0 else 2)
            for kind, dia, sd, tilt in (("intake", ep["intake_valve_dia"], 1, 12), ("exhaust", ep["exhaust_valve_dia"], -1, -12)):
                for j, dx in enumerate((-bore * 0.22, bore * 0.22)):
                    t = math.radians(tilt)
                    stem = axis * math.cos(t) + inward * math.sin(t)
                    head = base + inward * sd * bore * 0.21 + np.array([dx, 0, 0])
                    valve = (cyl(head, head + stem * 2.0, dia / 2).fuse(cq.Solid.makeCone(dia / 2, 2.5, 12, V(*(head + stem * 2.0)), V(*stem)))   # tulip
                             .fuse(cyl(head + stem * 2.0, head + stem * 78, 2.5)).fuse(cyl(head + stem * 70, head + stem * 74, 8))               # stem, retainer
                             .cut(cyl(head + stem * 75.5, head + stem * 76.5, 3).cut(cyl(head + stem * 75, head + stem * 77, 2.0))).clean())      # collet groove
                    P[f"{kind}_valve_{n}{'ab'[j]}"] = (valve, C["ti"] if kind == "intake" else C["hot"])
            plug = base + axis * 6
            hexp = [V(*(plug + axis * 30 + np.array([1, 0, 0]) * 8.5 * math.cos(i * math.pi / 3) + side * 8.5 * math.sin(i * math.pi / 3))) for i in range(6)]
            sp_ = (cyl(plug, plug + axis * 19, 5.0).fuse(cyl(plug + axis * 19, plug + axis * 31, 6.5))                    # thread, seat
                   .fuse(cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(hexp, close=True)), V(*(axis * 10))))   # hexagon
                   .fuse(cyl(plug + axis * 39, plug + axis * 64, 5.0)).fuse(cyl(plug + axis * 63, plug + axis * 70, 2.5))          # insulator, terminal
                   .fuse(cyl(plug - axis * 2, plug + axis * 1, 1.2)))                                                            # electrode
            P[f"spark_plug_{n}"] = (sp_.clean(), C["steel"])
            inj = base + inward * bore * 0.42 + axis * 8
            iu = axis * 0.8 + inward * 0.6
            ij = (cyl(inj, inj + iu * 14, 3.5).fuse(cyl(inj + iu * 13, inj + iu * 40, 6.0)).fuse(cyl(inj + iu * 24, inj + iu * 36, 8.5))   # nozzle, body, solenoid
                  .fuse(cyl(inj + iu * 39, inj + iu * 55, 4.5)).fuse(cyl(inj + iu * 48, inj + iu * 51, 6.0)))                              # fuel inlet and its seal land
            P[f"injector_{n}"] = (ij.clean(), C["copper"])
        for kind, sd in (("intake", 1), ("exhaust", -1)):
            c0 = np.array([0, 0, zc]) + axis * (deck + 92) + inward * sd * bore * 0.33
            cam = cyl((x0 - 5, c0[1], c0[2]), (x0 + 3 * sp + 5, c0[1], c0[2]), 11)
            for k in range(3):                                               # two lobes per cylinder, phased 120 deg apart along the bank; a journal between
                xc = x0 + (k + 0.5) * sp + sgn * car["engine"]["crankpin_width"] / 2
                ph = math.radians(120 * k + (0 if sgn > 0 else 60) + (0 if kind == "intake" else 110))
                e = (axis * math.cos(ph) + inward * math.sin(ph)) * 5.0
                for dx in (-bore * 0.22, bore * 0.22):
                    cam = cam.fuse(cyl((xc + dx - 6, c0[1] + e[1], c0[2] + e[2]), (xc + dx + 6, c0[1] + e[1], c0[2] + e[2]), 13.5))
                cam = cam.fuse(cyl((xc - 5, c0[1], c0[2]), (xc + 5, c0[1], c0[2]), 14))
            cam = cam.fuse(cyl((x0 - 12, c0[1], c0[2]), (x0 - 5, c0[1], c0[2]), 20))                                   # drive gear flange
            P[f"{kind}_camshaft_{bank}"] = (cam.clean(), C["steel"])
    pump = np.array([x0 - 55, 75, zc - 30])
    # oil pumps: one pressure and five scavenge sections on a common shaft, a flange between sections, a pick-up port under each
    op = cyl(pump, pump + np.array([250, 0, 0]), 25)
    for i in range(7):
        op = op.fuse(cyl(pump + [i * 40.7, 0, 0], pump + [i * 40.7 + 6, 0, 0], 30))
    for i in range(6):
        op = op.fuse(cyl(pump + [i * 40.7 + 23, 0, -18], pump + [i * 40.7 + 23, 0, -30], 8))
    op = op.fuse(cyl(pump + [-10, 0, 0], pump, 12))
    P["oil_pump_stack"] = (op.clean(), C["alu"])
    # water pump: impeller housing with its scroll, bearing body, axial inlet and tangential outlet
    wp0 = np.array([x0 - 60, -80, zc - 20])
    wp = cyl(wp0 + [8, 0, 0], wp0 + [30, 0, 0], 30).fuse(cq.Solid.makeTorus(25, 8, V(*(wp0 + [19, 0, 0])), V(1, 0, 0))).fuse(cyl(wp0 + [30, 0, 0], wp0 + [80, 0, 0], 22))
    wp = wp.fuse(cyl(wp0, wp0 + [10, 0, 0], 15)).fuse(cyl(wp0 + [19, -25, 0], wp0 + [19, -25, 34], 8)).fuse(cyl(wp0 + [72, 0, 0], wp0 + [80, 0, 0], 27))
    P["water_pump"] = (wp.clean(), C["alu"])
    # cam drive cover: rounded plate with a boss over each gear of the train from the crank up to the four camshafts
    cd = cq.Workplane("XY").box(26, 140, 240, centered=False).edges("|X").fillet(30).val().translate(V(x0 - 40, -70, zc + 20))
    for y, z in ((0, 45), (0, 105), (-38, 160), (38, 160), (-45, 215), (45, 215)):
        cd = cd.fuse(cyl((x0 - 45, y, zc + z), (x0 - 39, y, zc + z), 22))
    P["cam_drive_geartrain"] = (cd.clean(), C["alu"])
    return P


def spur_gear(x, face_width, teeth, module, zc, bore, y=0.0):
    """A spur gear on an axis along X: real tooth count and module, teeth as straight-flanked approximations of the involute
    (tip 0.25 p wide, root 0.5 p), addendum 1 m, dedendum 1.25 m, bored for its shaft, with a lightening recess in each face of the larger gears."""
    rp, ra, rf = module * teeth / 2, module * teeth / 2 + module, module * teeth / 2 - 1.25 * module
    pts, pitch = [], 2 * math.pi / teeth
    for i in range(teeth):
        a0 = i * pitch
        for frac, r in ((-0.30, rf), (-0.14, ra), (0.14, ra), (0.30, rf)):
            a_ = a0 + frac * pitch
            pts.append(V(x, y + r * math.cos(a_), zc + r * math.sin(a_)))
    g = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(pts, close=True)), V(face_width, 0, 0))
    g = g.cut(cyl((x - 1, y, zc), (x + face_width + 1, y, zc), bore))
    if rf - bore > 14:                                                    # web recess between hub and rim
        for xa, xb in ((x - 1, x + face_width * 0.22), (x + face_width * 0.78, x + face_width + 1)):
            g = g.cut(cyl((xa, y, zc), (xb, y, zc), rf - 5).cut(cyl((xa - 1, y, zc), (xb + 1, y, zc), bore + 6)))
    return g


def superellipse_x(x, half_w, z0, z1):
    return superellipse(x, half_w, z0, z1, p=4.0, n=24)


def systems_parts(car, regs):
    """Parts the mass budget carries that were not drawn before: gearbox casing, driver, ballast,
    steering, inboard suspension, electronics, hydraulics, side-impact structures, cockpit equipment."""
    from ..massbudget import rollup
    d, P = car["datums"], {}
    XC, XPU, XR, XA = d["XC"], d["XPU"], d["XR"], d["XA"]
    mb = rollup(car, regs)
    x0 = XPU + 70 + 3 * 101.0
    outer = cq.Solid.makeLoft([superellipse(x0 + 60, 165, 20, 350, p=3.5), superellipse(XR - 250, 135, 25, 330, p=3.5), superellipse(XR + 115, 105, 160, 390, p=3.5)], True)
    inner = cq.Solid.makeLoft([superellipse(x0 + 55, 160, 25, 345, p=3.5), superellipse(XR - 250, 130, 30, 325, p=3.5), superellipse(XR + 120, 100, 165, 385, p=3.5)], True)
    P["gearbox_case"] = (outer.cut(inner), C["carbon"])
    # oil tank in the bellhousing: domed vessel with a de-aerator neck, filler and two hose bosses
    ot = cyl((x0 + 62, 0, 250), (x0 + 150, 0, 250), 70).fuse(cyl((x0 + 90, 0, 310), (x0 + 90, 0, 338), 22)).fuse(cyl((x0 + 90, 0, 336), (x0 + 90, 0, 342), 27))
    for y in (-40, 40):
        ot = ot.fuse(cyl((x0 + 120, y, 190), (x0 + 120, y, 176), 11))
    P["bellhousing_oil_tank"] = (ot.fuse(cyl((x0 + 150, 0, 250), (x0 + 156, 0, 250), 50)).clean(), C["alu"])
    # hydraulic manifold: block with six servo valves on top and a row of ports along each side
    hm = box((XR - 300, -60, 335), (XR - 180, 60, 375))
    for i in range(3):
        for y in (-30, 30):
            hm = hm.fuse(cyl((XR - 280 + i * 40, y, 375), (XR - 280 + i * 40, y, 385), 14))
        for y0_, y1_ in ((-60, -68), (60, 68)):
            hm = hm.fuse(cyl((XR - 280 + i * 40, y0_, 352), (XR - 280 + i * 40, y1_, 352), 7))
    P["hydraulic_manifold"] = (hm.clean(), C["alu"])
    # driver: torso, legs, helmet (82 kg with driver ballast, C4.5.2)
    torso = cq.Solid.makeLoft([superellipse(XC - 620, 190, 130, 330, p=2.5), superellipse(XC - 250, 215, 150, 560, p=2.5), superellipse(XC - 120, 200, 380, 640, p=2.5)], True)
    legs = cq.Solid.makeLoft([superellipse(XA + 220, 120, 250, 390, p=2.5), superellipse(XC - 900, 150, 210, 400, p=2.5), superellipse(XC - 600, 190, 130, 330, p=2.5)], True)
    P["driver"] = (torso.fuse(legs).fuse(cq.Solid.makeSphere(135, V(XC - 215, 0, 745))), (0.85, 0.85, 0.82))
    P["seat"] = (cq.Solid.makeLoft([superellipse(XC - 640, 205, 118, 300, p=3), superellipse(XC - 100, 225, 118, 600, p=3)], True).cut(torso), C["carbon"])
    # pedals: base plate, brake and throttle pedals with pads, two brake master cylinders
    pb = box((XA + 140, -150, 215), (XA + 210, 150, 223))
    for y, w in ((-55, 70), (70, 50)):
        pb = pb.fuse(box((XA + 168, y - 6, 223), (XA + 180, y + 6, 385))).fuse(box((XA + 160, y - w / 2, 340), (XA + 168, y + w / 2, 400)))
        pb = pb.fuse(cyl((XA + 160, y - 14, 232), (XA + 190, y - 14, 232), 9)).fuse(cyl((XA + 160, y + 14, 232), (XA + 190, y + 14, 232), 9))
    for y in (-75, -35):
        pb = pb.fuse(cyl((XA + 140, y, 300), (XA + 168, y, 300), 12)).fuse(cyl((XA + 142, y, 300), (XA + 142, y, 326), 6)).fuse(box((XA + 140, y - 10, 220), (XA + 150, y + 10, 300)))
    P["pedal_box"] = (pb.clean(), C["alu"])
    # extinguisher: bottle with domed ends, valve head and two mounting bands
    fe = cyl((XA + 465, -90, 245), (XA + 595, -90, 245), 45).fuse(cq.Solid.makeSphere(45, V(XA + 465, -90, 245))).fuse(cq.Solid.makeSphere(45, V(XA + 595, -90, 245)))
    fe = fe.fuse(cyl((XA + 595, -90, 245), (XA + 640, -90, 245), 14)).fuse(cyl((XA + 622, -90, 245), (XA + 622, -90, 275), 7))
    for x in (XA + 490, XA + 570):
        fe = fe.fuse(cyl((x - 7, -90, 245), (x + 7, -90, 245), 47.5))
    P["fire_extinguisher"] = (fe.clean(), (0.8, 0.1, 0.1))
    vol = mb["ballast_kg"] / 17500 * 1e9
    bx, bh = mb["ballast_x_used"], vol / (200 * 180)
    bal = box((bx - 100, -90, 205), (bx + 100, 90, 205 + bh))               # tungsten ballast: bolted plates with four counterbored fixings
    for x in (bx - 75, bx + 75):
        for y in (-65, 65):
            bal = bal.cut(cyl((x, y, 205 + bh - min(4, bh / 3)), (x, y, 206 + bh), 9))
    P["ballast_tungsten"] = (bal, C["steel"])
    fr = car["suspension"]["front"]
    ti = np.array(fr["tie_rod_inner"], float)
    # steering rack: housing with the pinion tower, a clamp at each end, the rack bar and a clevis for each tie rod
    rk = cyl(ti * [1, -1, 1] * [1, 0.72, 1], ti * [1, 0.72, 1], 22).fuse(cyl(ti * [1, -1, 1], ti, 11))
    rk = rk.fuse(cyl((ti[0], 0, ti[2] - 10), (ti[0], 0, ti[2] + 52), 24)).fuse(cyl((ti[0] - 30, 0, ti[2] + 30), (ti[0] + 34, 0, ti[2] + 30), 16))
    for sg in (-1, 1):
        rk = rk.fuse(cyl((ti[0], sg * 0.72 * ti[1], ti[2]), (ti[0], sg * (0.72 * ti[1] - 16), ti[2]), 27))
        rk = rk.fuse(box((ti[0] - 14, sg * ti[1] - 12, ti[2] - 14), (ti[0] + 14, sg * ti[1] + 12, ti[2] + 14)).cut(box((ti[0] - 15, sg * ti[1] - 13, ti[2] - 5), (ti[0] + 15, sg * ti[1] + 13, ti[2] + 5))))
    P["steering_rack"] = (rk.clean(), C["alu"])
    c0_, c1_ = np.array([ti[0], 0, ti[2] + 30.0]), np.array([XC - 780.0, 0, 560])
    cu = (c1_ - c0_) / np.linalg.norm(c1_ - c0_)
    col = cyl(c0_, c1_, 11).fuse(cyl(c0_, c0_ + cu * 40, 17)).fuse(cyl(c1_ - cu * 45, c1_, 19)).fuse(cyl(c0_ + cu * 300, c0_ + cu * 330, 18))   # lower joint, quick release, bearing
    P["steering_column"] = (col.clean(), C["steel"])
    # steering wheel: central body with the display, two grips joined by upper and lower bars, shift and clutch paddles, rotary switches
    sx = XC - 780
    sw = box((sx, -95, 505), (sx + 22, 95, 610)).fuse(box((sx - 2, -45, 545), (sx + 1, 45, 600)))
    for sg in (-1, 1):
        sw = sw.fuse(cyl((sx + 11, sg * 120, 505), (sx + 11, sg * 120, 615), 15)).fuse(box((sx + 4, sg * 95, 590), (sx + 18, sg * 122, 608))).fuse(box((sx + 4, sg * 95, 508), (sx + 18, sg * 122, 524)))
        sw = sw.fuse(box((sx + 20, sg * 40, 545), (sx + 30, sg * 135, 585))).fuse(box((sx + 20, sg * 40, 506), (sx + 30, sg * 110, 530)))
        for z in (520, 535):
            sw = sw.fuse(cyl((sx - 6, sg * 70, z + 0.0), (sx, sg * 70, z + 0.0), 6))
    P["steering_wheel"] = (sw.clean(), C["carbon"])
    for axle in ("front", "rear"):
        hp = car["suspension"][axle]
        r = np.array(hp["pushrod_inner"], float)
        for sgn, tag in ((1, "R"), (-1, "L")):
            q = r * [1, sgn, 1]
            # rocker: pivot hub with three arms (push/pull rod, damper, anti-roll bar link), a clevis eye on each
            rk_ = cyl(q - [14, 0, 0], q + [14, 0, 0], 16).cut(cyl(q - [15, 0, 0], q + [15, 0, 0], 8))
            for ang in (80, 200, 320):
                o = np.array([0, math.cos(math.radians(ang)), math.sin(math.radians(ang))]) * 30
                rk_ = rk_.fuse(cyl(q + o * 0.4 - [5, 0, 0], q + o * 0.4 + [5, 0, 0], 13)).fuse(cyl(q + o - [7, 0, 0], q + o + [7, 0, 0], 8)).fuse(cyl(q + o * 0.7 - [5, 0, 0], q + o * 0.7 + [5, 0, 0], 10))
            P[f"{axle}_rocker_{tag}"] = (rk_.clean(), C["ti"])
            # damper: body, reservoir, rod, eye at each end, adjuster
            end = q + [230 if axle == "front" else -230, -sgn * (abs(q[1]) - 45), 0]
            L_ = float(np.linalg.norm(end - q)); u = (end - q) / L_
            dm = cyl(q + u * 18, q + u * (L_ * 0.58), 21).fuse(cyl(q + u * (L_ * 0.5), end - u * 18, 7)).fuse(cyl(q + u * (L_ * 0.58), q + u * (L_ * 0.58 + 10), 24))
            dm = dm.fuse(cyl(q + u * 40 + [0, 0, 20], q + u * 110 + [0, 0, 20], 12))
            for p_ in (q + u * 9, end - u * 9):
                dm = dm.fuse(cyl(p_ - [0, 0, 8], p_ + [0, 0, 8], 13))
            dm = dm.fuse(cyl(q + u * 10, q + u * 20, 8)).fuse(cyl(end - u * 20, end - u * 10, 6))
            for p_ in (q + u * 9, end - u * 9):
                dm = dm.cut(cyl(p_ - [0, 0, 9], p_ + [0, 0, 9], 5))
            P[f"{axle}_damper_{tag}"] = (dm.clean(), C["alu"])
        c = r * [1, 0, 1] + [120 if axle == "front" else -120, 0, 30]
        # heave element: damper body with a stack of Belleville washers on the rod and an eye at each end
        hs = cyl(c - [0, 95, 0], c + [0, 10, 0], 20).fuse(cyl(c + [0, 10, 0], c + [0, 95, 0], 9))
        for i in range(8):
            hs = hs.fuse(cyl(c + [0, 14 + i * 9, 0], c + [0, 19 + i * 9, 0], 26 if i % 2 == 0 else 22))
        for sg in (-1, 1):
            hs = hs.fuse(cyl(c + [-8, sg * 95, 0], c + [8, sg * 95, 0], 12))
        P[f"{axle}_heave_spring"] = (hs.clean(), C["steel"])
        # anti-roll bar: torsion bar with a splined lever arm and a drop-link eye at each end
        ab0, ab1 = c - [40, 150, 40], c + [-40, 150, -40]
        arb = cyl(ab0, ab1, 11)
        for e_, sg in ((ab0, 1), (ab1, -1)):
            arb = arb.fuse(cyl(e_, e_ + [0, sg * 14, 0], 16)).fuse(box(tuple(e_ + [-7, 0 if sg > 0 else -14, 0]), tuple(e_ + [7, 14 if sg > 0 else 0, 60])))
            arb = arb.fuse(cyl(e_ + [0, 0 if sg > 0 else -14, 60], e_ + [0, 14 if sg > 0 else 0, 60], 10))
        P[f"{axle}_anti_roll_bar"] = (arb.clean(), C["steel"])
    for sgn, tag in ((1, "R"), (-1, "L")):
        for nm, z in (("upper", 420), ("lower", 190)):
            # side-impact structure: tapered hollow carbon tube with a bonded root flange on the survival cell and a closed tip
            a_, b_ = np.array([XC - 700.0, sgn * 370, z]), np.array([XC - 560.0, sgn * 690, z])
            L_ = float(np.linalg.norm(b_ - a_)); u = (b_ - a_) / L_
            si = cq.Solid.makeCone(38, 30, L_ - 24, V(*a_), V(*u)).fuse(cq.Solid.makeSphere(30, V(*(b_ - u * 24)))).fuse(cyl(a_, a_ + u * 6, 52))
            si = si.cut(cq.Solid.makeCone(34, 26, L_ - 40, V(*(a_ - u * 1)), V(*u)))
            P[f"side_impact_structure_{nm}_{tag}"] = (si.clean(), C["carbon"])
    def ebox(lo, hi, conns, fins):
        """Electronics enclosure: rounded case, cooling fins on the outboard face, circular connectors on the front face, four mounting feet."""
        e_ = cq.Workplane("XY").box(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], centered=False).edges("|X").fillet(8).val().translate(V(*lo))
        ym = 0.5 * (lo[1] + hi[1]); out = hi[1] if ym > 0 else lo[1]; sg = 1 if ym > 0 else -1
        for i in range(fins):
            x = lo[0] + 14 + i * (hi[0] - lo[0] - 28) / max(fins - 1, 1)
            e_ = e_.fuse(box((x - 2, out - sg * 1, lo[2] + 12), (x + 2, out + sg * 8, hi[2] - 12)))
        for i in range(conns):
            z = lo[2] + 22 + i * (hi[2] - lo[2] - 44) / max(conns - 1, 1)
            e_ = e_.fuse(cyl((lo[0] + 1, ym, z), (lo[0] - 14, ym, z), 11)).fuse(cyl((lo[0] - 8, ym, z), (lo[0] - 11, ym, z), 13))
        for x in (lo[0] + 10, hi[0] - 10):
            for y in (lo[1] + 10, hi[1] - 10):
                e_ = e_.fuse(cyl((x, y, lo[2] - 5), (x, y, lo[2] + 1), 7))
        return e_.clean()
    P["ecu"] = (ebox((XC + 60, 250, 300), (XC + 260, 330, 430), 4, 8), (0.2, 0.2, 0.25))
    P["power_box"] = (ebox((XC + 60, -330, 300), (XC + 260, -250, 430), 3, 8), (0.2, 0.2, 0.25))
    bt = box((XC - 300, -300, 100), (XC - 180, -230, 182)).fuse(box((XC - 302, -302, 182), (XC - 178, -228, 186)))
    for x in (XC - 275, XC - 205):
        bt = bt.fuse(cyl((x, -265, 186), (x, -265, 196), 7))
    P["battery_12v"] = (bt.clean(), (0.2, 0.2, 0.25))
    # charge-air cooler: finned core between an inlet and an outlet tank, each with its hose stub, and four mounting lugs
    cac = box((40, 6, 0), (380, 54, 260)).fuse(box((0, 0, 0), (40, 60, 260))).fuse(box((380, 0, 0), (420, 60, 260)))
    cac = cac.fuse(cyl((20, 30, 260), (20, 30, 300), 26)).fuse(cyl((400, 30, 0), (400, 30, -40), 26))
    for i in range(16):
        cac = cac.fuse(box((48 + i * 21.6, 0, 6), (52 + i * 21.6, 60, 254)))
    for x in (8, 412):
        for z in (30, 230):
            cac = cac.fuse(cyl((x, -8, z), (x, 2, z), 8))
    P["charge_air_cooler"] = (cac.clean().rotate(V(0, 0, 0), V(0, 0, 1), -24).translate(V(XC + 60, -330, 170)).translate(V(0, -120, 0)), C["alu"])
    return P


def fastener_parts(car, regs):
    """The bolts and studs of the joints whose positions are defined so far, as solids."""
    from ..fasteners import Screw
    P, d = {}, car["datums"]

    def place(screw, point, axis):
        """Head at `point`, shank running along -axis."""
        s = screw.solid()
        ax = np.array(axis, float) / np.linalg.norm(axis)
        z = np.array([0, 0, 1.0])
        rot = np.cross(z, ax)
        if np.linalg.norm(rot) > 1e-9:
            s = s.rotate(V(0, 0, 0), V(*rot), math.degrees(math.acos(np.clip(z @ ax, -1, 1))))
        elif ax[2] < 0:
            s = s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
        return s.translate(V(*point))

    stud = Screw("M12", 60)
    for i, (y, z) in enumerate([(270, 25), (-270, 25), (360, 270), (-360, 270), (190, 440), (-190, 440)]):      # C5.4.17
        P[f"ICE_to_survival_cell_stud_{i + 1}"] = (place(stud, (d["XPU"] + 30, y, z), (1, 0, 0)), C["steel"])
    for i, (y, z) in enumerate([(125, 25), (-125, 25), (265, 360), (-265, 360)]):
        P[f"ICE_to_gearbox_stud_{i + 1}"] = (place(stud, (d["XPU"] + 480 + 30, y, z), (1, 0, 0)), C["steel"])
    lb = Screw(car["structures"]["link_bolt"], 45)
    for axle in ("front", "rear"):
        hp = car["suspension"][axle]
        for key in ("lower_inner_front", "lower_inner_rear", "upper_inner_front", "upper_inner_rear", "tie_rod_inner", "pushrod_inner",
                    "lower_outer", "upper_outer", "tie_rod_outer", "pushrod_outer"):
            p = np.array(hp[key], float)
            for sgn, tag in ((1, "R"), (-1, "L")):
                q = p * [1, sgn, 1]
                P[f"{axle}_{key}_bolt_{tag}"] = (place(lb, q + [22, 0, 0], (1, 0, 0)), C["ti"])
                # spherical bearing on the bolt: truncated ball, bored for the bolt, in its outer race
                ball = cq.Solid.makeSphere(9, V(*q)).intersect(cyl(q - [6, 0, 0], q + [6, 0, 0], 10)).cut(cyl(q - [7, 0, 0], q + [7, 0, 0], 4))
                race = cyl(q - [4.5, 0, 0], q + [4.5, 0, 0], 12.5).cut(cq.Solid.makeSphere(9.2, V(*q)))
                P[f"{axle}_{key}_bearing_{tag}"] = (cq.Compound.makeCompound([ball, race]), C["steel"])
    # engine: head studs (four round each bore), main-cap bolts, flywheel bolts
    g = cranktrain(car, regs)[1]
    x0, sp, zc, deck, bore = g["x0"], g["spacing"], g["zc"], g["deck"], g["bore"]
    s45 = math.sin(math.radians(45))
    hs, mc, fw = Screw("M12", 110), Screw("M12", 80), Screw("M8", 25)
    for bank, sgn in (("R", 1), ("L", -1)):
        axis = np.array([0, sgn * s45, s45]); side = np.array([0, s45, -sgn * s45])
        for k in range(3):
            xc = x0 + (k + 0.5) * sp + sgn * car["engine"]["crankpin_width"] / 2
            top = np.array([xc, 0, zc]) + axis * (deck + 80)
            for i, (dx, ds_) in enumerate(((-46, -46), (46, -46), (-46, 46), (46, 46))):
                P[f"cylinder_head_stud_{bank}{k + 1}_{i + 1}"] = (place(hs, top + [dx, 0, 0] + side * ds_, axis), C["steel"])
    for k in range(4):
        for sgn in (1, -1):
            P[f"main_cap_bolt_{k + 1}_{'R' if sgn > 0 else 'L'}"] = (place(mc, (x0 + k * sp, sgn * 38, zc - 58), (0, 0, -1)), C["steel"])
    for i in range(6):
        a = i * math.pi / 3
        P[f"flywheel_bolt_{i + 1}"] = (place(fw, (x0 - 62, 22 * math.cos(a), zc + 22 * math.sin(a)), (-1, 0, 0)), C["steel"])
    for axle, cb in (("front", Screw("M10", 45)), ("rear", Screw("M10", 40))):
        wc = np.array(car["suspension"][axle]["wheel_centre"], float)
        y_in = car["wheels"][f"{axle}_origin_y"]
        for sgn, tag in ((1, "R"), (-1, "L")):
            for i, dz in enumerate((-40, 40)):
                P[f"{axle}_caliper_bolt_{tag}{i + 1}"] = (place(cb, (wc[0] - 122, sgn * (y_in + 100), wc[2] + dz), (0, sgn, 0)), C["ti"])
            width = regs["wheels"][f"{axle}_rim_overall_width"]["value"]
            nut = cyl((wc[0], sgn * (y_in + width - 30), wc[2]), (wc[0], sgn * (y_in + width + 28), wc[2]), 50)     # 100 mm OD, within C10.9.1
            P[f"{axle}_wheel_nut_{tag}"] = (nut, C["alu"])
    fis = Screw("M16", 60)
    for i, (y, z) in enumerate([(-140, -120), (140, -120), (-140, 120), (140, 120)]):
        P[f"front_impact_structure_bolt_{i + 1}"] = (place(fis, (d["XA"] + 20, y, 318 + z * 0.8), (1, 0, 0)), C["steel"])
    ris = Screw("M12", 45)
    for i, (y, z) in enumerate([(-90, -100), (90, -100), (-90, 100), (90, 100)]):
        P[f"rear_impact_structure_bolt_{i + 1}"] = (place(ris, (d["XR"] + 135, y, 300 + z * 0.8), (1, 0, 0)), C["steel"])
    return P


BODY_PANELS = ("nose_and_front_impact_structure", "survival_cell", "roll_hoop_and_airbox", "headrest", "engine_cover", "lower_engine_cover", "sidepod_R", "sidepod_L")
BODY_VOLUMES = ("RV-NOSE", "RV-CH-FRONT", "RV-CH-MID", "RV-EC", "RV-SIDEPOD", "RV-FLOOR-BODY", "RV-ROLL-HOOP", "RV-TAIL")


def legal_body(rv):
    """Union of the reference volumes that bodywork may occupy."""
    u = both_sides(rv[BODY_VOLUMES[0]])
    for k in BODY_VOLUMES[1:]:
        u = u.fuse(both_sides(rv[k]))
    return u


def bodywork_legality(car=None, regs=None):
    """Volume of each aero and body part lying outside its legal reference volume [cm3]; all must be zero."""
    car, regs = car or load_car(), regs or load_regs()
    rv = build_rv(car["datums"])
    G = all_parts(car, regs)
    body = legal_body(rv)
    P = {**G["aero"], **G["chassis"]}
    out = {k: P[k][0].cut(body).Volume() / 1e3 for k in BODY_PANELS}
    fw, rw, fl = both_sides(rv["RV-FW-PROFILES"]), both_sides(rv["RV-RW-PROFILES"]), both_sides(rv["RV-FLOOR-BODY"])
    for k, (sh, _) in G["aero"].items():
        if k.startswith("front_wing_element"): out[k] = sh.cut(fw).Volume() / 1e3
        if k.startswith("rear_wing_element"): out[k] = sh.cut(rw).Volume() / 1e3
    out["floor"] = G["aero"]["floor"][0].cut(fl).Volume() / 1e3
    return out


def all_parts(car=None, regs=None):
    car, regs = car or load_car(), regs or load_regs()
    rv = build_rv(car["datums"])
    aero, chassis = aero_parts(car, rv), chassis_parts(car, rv)
    body = legal_body(rv)
    for grp in (aero, chassis):                       # body panels are clipped to the legal volumes: legal by construction
        for k in BODY_PANELS:
            if k in grp:
                grp[k] = (grp[k][0].intersect(body), grp[k][1])
    G = {"aero": aero, "chassis": chassis,
         "suspension": {**corner_parts(car, regs, "front"), **corner_parts(car, regs, "rear")},
         "powertrain": {**powertrain_parts(car, regs), **valvetrain_parts(car, regs)}, "systems": systems_parts(car, regs),
         "fasteners": fastener_parts(car, regs)}
    return G


def main():
    from .render import render
    car, regs = load_car(), load_regs()
    G = all_parts(car, regs)
    out, img = ROOT / "out", ROOT / "docs" / "img"
    asm = cq.Assembly(name="AURORA-27")
    n = 0
    for grp, parts in G.items():
        sub = cq.Assembly(name=grp)
        for name, (s, col) in parts.items():
            sub.add(s, name=name, color=cq.Color(*col)); n += 1
        asm.add(sub, name=grp)
    asm.export(str(out / "aurora27_car.step"))
    flat = lambda *groups, skip=(): [(s, c) for g in groups for k, (s, c) in G[g].items() if not any(t in k for t in skip)]
    render(flat("aero", "chassis", "suspension", "powertrain"), img / "car_exterior.png",
           views=(("front three-quarter", -55, 20), ("rear three-quarter", 140, 24)), title="AURORA-27 - complete car")
    body = ("sidepod", "engine_cover", "survival_cell", "nose", "roll_hoop", "floor", "fuel_cell")
    render(flat("aero", "chassis", "suspension", "powertrain", "systems", "fasteners", skip=body + ("gearbox_case", "tyre_L", "rim_L", "front_tyre_R", "front_rim_R", "rear_tyre_R", "rear_rim_R")),
           img / "car_internals.png", views=(("bodywork and wheels removed", -62, 28),), title="AURORA-27 - what is under the bodywork")
    ct, _ = cranktrain(car, regs)
    ct = {**ct, **valvetrain_parts(car, regs)}
    eng = powertrain_parts(car, regs, with_block=False)
    render([(s, c) for k, (s, c) in eng.items() if any(t in k for t in ("crank", "conrod", "piston", "gear", "shaft", "clutch", "turbo", "bevel", "final", "differential"))],
           img / "powertrain_rotating.png", views=(("cranktrain, turbo and gear stack", -70, 24), ("from above", -90, 80)), title="AURORA-27 - rotating assembly")
    render([(s, c) for k, (s, c) in ct.items()], img / "cranktrain.png", views=(("90-degree V6, three crank pins", -60, 25), ("end view", 0, 0)),
           title="Cranktrain and valvetrain: 80 mm bore, 52.99 mm stroke, 120 mm rods, four valves per cylinder")
    fr = [(s, c) for k, (s, c) in G["suspension"].items() if k.startswith("front") and k.endswith("_R") and "tyre" not in k]
    render(fr, img / "front_corner.png", views=(("front-right corner, tyre removed", -120, 18), ("from the front", 180, 4)), title="Front suspension, upright and brake")
    print(f"{n} parts -> out/aurora27_car.step; renders in docs/img/")
    return G


if __name__ == "__main__":
    main()
