"""FIA Reference Volumes (2027 Section C, Appendix C2) as real B-rep solids.

Each function follows the numbered construction steps of the Appendix, using the
as-amended Issue 05 values.  The volumes are the legal envelope that bodywork
must stay inside, so everything else in the CAD model is designed against them.

Frame: Car Coordinate System (C2.1.1), X origin on the front axle (XF = 0).
Only the Y >= 0 half is constructed (Appendix C2 §1.4); `both_sides` mirrors it.

Not yet applied (small edge treatments, listed so nobody mistakes this for final):
  §4.4 R200 edge radius on RV-FLOOR-BODY, §11.2 fillets and §11.4 chamfers on
  RV-PLANK.  Volumes defined only by FIA CAD parts (Appendix C2 §2.1: FIA-LEG-xxxx,
  e.g. RV-PU-ICE, RV-HALO, cockpit templates) come from the FIA CAD portal, which
  is open to entered teams only, and are therefore absent.
"""
import math
import cadquery as cq

V = cq.Vector
BIG = 20000.0
DIRS = {"above": (0, 0, 1), "below": (0, 0, -1), "forward": (-1, 0, 0), "rearward": (1, 0, 0),
        "outboard": (0, 1, 0), "inboard": (0, -1, 0)}


def prism(pts, vec):
    """Planar polygon (3-D points) swept along vec."""
    face = cq.Face.makeFromWires(cq.Wire.makePolygon([V(*p) for p in pts], close=True))
    return cq.Solid.extrudeLinear(face, V(*vec))


def prism_xy(xy, z0, z1):
    return prism([(x, y, z0) for x, y in xy], (0, 0, z1 - z0))


def prism_xz(xz, y0, y1):
    return prism([(x, y0, z) for x, z in xz], (0, y1 - y0, 0))


def prism_yz(yz, x0, x1):
    return prism([(x0, y, z) for y, z in yz], (x1 - x0, 0, 0))


def box(p1, p2):
    lo = [min(a, b) for a, b in zip(p1, p2)]
    hi = [max(a, b) for a, b in zip(p1, p2)]
    return cq.Solid.makeBox(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], V(*lo))


def cyl_y(x, z, dia, y0, y1):
    return cq.Solid.makeCylinder(dia / 2, y1 - y0, V(x, y0, z), V(0, 1, 0))


def trim(solid, p1, p2, p3, discard):
    """Cut `solid` with the plane through three points, discarding one side."""
    a, b, c = V(*p1), V(*p2), V(*p3)
    n = (b - a).cross(c - a).normalized()
    d = V(*DIRS[discard])
    if n.dot(d) < 0:
        n = n * -1
    assert abs(n.dot(d)) > 1e-6, "discard direction lies in the trim plane"
    u = (b - a).normalized()
    w = n.cross(u)
    corners = [a + u * su * BIG + w * sw * BIG for su, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    cutter = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(corners, close=True)), n * BIG)
    return solid.cut(cutter)


def above_sheet_xz(xz, y0, y1, top=3000.0):
    """Solid region above an open [X, Z] polyline (first/last points are extended by the caller)."""
    return prism_xz(list(xz) + [(xz[-1][0], top), (xz[0][0], top)], y0, y1)


def build(d):
    """d: datum X positions {XA, XC, XPU, XR, XDIF} with XF = 0.  Returns {name: solid}."""
    F = lambda v: v
    A = lambda v: d["XA"] + v
    C = lambda v: d["XC"] + v
    R = lambda v: d["XR"] + v
    DF = lambda v: d["XDIF"] + v
    rv = {}

    # --- §11 RV-PLANK ---------------------------------------------------------
    rv["RV-PLANK"] = prism_xy([(F(730), 0), (F(730), 75), (F(990), 125), (R(-1300), 125), (R(-350), 50), (R(-350), 0)], 0, -10)

    # --- §4 RV-FLOOR-BODY -----------------------------------------------------
    v = prism_xy([(F(350), 0), (F(350), 25), (F(1250), 340), (F(1400), 390), (R(-1050), 390), (R(-775), 350),
                  (R(-625), 300), (R(-475), 240), (R(300), 75), (R(300), 0)], 0, 275)                      # 4.1-4.2
    v = trim(v, (F(1650), 250, 0), (F(850), 250, 0), (F(1650), 375, 10), "below")                          # 4.3
    sheet45 = [(F(1450), 75), (R(-600), 75), (R(-350), 175), (R(300), 250), (R(1000), 250)]                # 4.5 (extended aft)
    v = v.cut(above_sheet_xz(sheet45, -1, 401))                                                            # 4.6-4.7
    v = trim(v, (F(650), 0, 275), (F(725), 0, 0), (F(725), 75, 0), "forward")                              # 4.8
    b = prism_xy([(F(1100), 0), (F(1100), 770), (R(-335), 700), (R(-335), 400), (R(-150), 365), (R(300), 365),
                  (R(300), 0)], 50, 250)                                                                   # 4.9-4.10
    sheet411 = [(F(900), 175 + 200 * 100 / 675), (F(1100), 175), (F(1775), 75), (R(-600), 75), (R(-350), 175),
                (R(300), 250), (R(1000), 250)]                                                             # 4.11 (extended)
    b = b.cut(above_sheet_xz(sheet411, -1, 771))                                                           # 4.12-4.13
    sheet414 = [(350, 175), (650, 125), (770, 75), (900, 75 - 130 * 50 / 120)]                             # 4.14 (extended outboard)
    b = b.cut(prism_yz(sheet414 + [(900, 3000), (350, 3000)], F(930), F(1775)))                            # 4.15-4.16
    notch = trim(box((R(-600), 400, 75), (R(-335), 760, 250)),
                 (R(-600), 550, 75), (R(-335), 400, 75), (R(-335), 400, 250), "inboard")                   # 4.17-4.18
    b = b.cut(notch)                                                                                       # 4.19
    b = b.cut(prism_xz([(R(-525), 40), (R(-525), 50), (R(310), 165 + 10 * 115 / 825), (R(310), 40)], -1, 345))  # 4.20-4.21
    b = b.cut(box((R(-325), 345, 40), (R(310), 400, 100)))                                                 # 4.22-4.23
    rv["RV-FLOOR-BODY"] = v.fuse(b).clean()                                                                # 4.24

    # --- §5-§10 floor details ------------------------------------------------------
    s = prism_xy([(R(-335), 400), (R(-150), 365), (R(350), 365), (R(350), 345), (R(-335), 345)], 35, 275)
    rv["RV-FLOOR-SIDEWALL"] = s.cut(above_sheet_xz(sheet411, -1, 771))
    rv["RV-FLOOR-FOOT"] = prism_xy([(650, 650), (650, 890), (825, 890), (1350, 760), (1350, 625)], 50, 100)
    fb = prism_xy([(650, 890), (825, 890), (1350, 750), (1350, 710), (750, 800), (650, 800)], 70, 450)
    rv["RV-FLOOR-BOARD"] = trim(fb, (1350, 730, 200), (1350, 710, 200), (1000, 890, 400), "above")
    rv["RV-FLOOR-BIB"] = trim(box((725, 0, 0), (1025, 300, 50)), (350, 25, 0), (350, 25, 50), (1250, 340, 0), "outboard")
    rv["RV-FLOOR-LED"] = box((1075, 310, 50), (1225, 480, 150))
    fc = prism_xy([(R(-825), 750), (R(-825), 625), (R(-495), 580), (R(-495), 510), (R(-335), 420), (R(-335), 750)], 50, 85)
    rv["RV-FLOOR-CORNER"] = trim(fc, (1100, 770, 50), (R(-335), 700, 50), (R(-335), 700, 100), "outboard")
    rv["RV-FLOOR-FENCE"] = box((R(-315), 170, 25), (R(135), 310, 225))

    # --- §12 RV-BODY-FRONT and its three sub-volumes ---------------------------------
    p1 = cyl_y(C(-1000), -4853, 11000, 0, 400).intersect(
        prism_xz([(C(-875), 195), (C(-875), 645), (F(-1300), 645), (F(-1300), 125), (F(-1000), 125), (C(-1830), 225)], 0, 400))
    p2 = prism_xz([(C(-875), 75), (C(320), 75), (C(320), 680), (C(0), 680), (C(0), 770), (C(-350), 770),
                   (C(-350), 645), (C(-875), 645)], 0, 400)
    p3 = box((C(0), 170, 680), (C(75), 400, 970))
    plan = prism_xy([(F(-1300), 0), (F(-1300), 150), (C(-1830), 200), (C(-1015), 265), (C(-400), 400), (C(75), 400),
                     (C(75), 170), (C(320), 170), (C(320), 0)], 75, 970)
    body = p1.fuse(p2).fuse(p3).intersect(plan).clean()
    rv["RV-NOSE"] = body.intersect(box((-BIG, -1, -BIG), (A(0), BIG, BIG)))
    rv["RV-CH-FRONT"] = body.intersect(box((A(0), -1, -BIG), (C(-875), BIG, BIG)))
    rv["RV-CH-MID"] = body.intersect(box((C(-875), -1, -BIG), (BIG, BIG, BIG)))

    # --- §14, §16, §17 -----------------------------------------------------------
    rv["RV-MIRROR-BODY"] = prism_xy([(C(-830), 470), (C(-730), 470), (C(-650), 680), (C(-750), 680)], 640, 720)
    rv["RV-SIDEPOD"] = prism_xy([(900, 0), (900, 275), (1200, 715), (1300, 715), (1300, 0)], 125, 600)
    e1 = prism_xy([(F(1300), 0), (F(1300), 715), (R(-1500), 715), (R(-500), 575), (R(-500), 350), (R(-50), 300), (R(-50), 0)], 50, 600)
    e1 = trim(e1, (C(0), 0, 600), (C(0), 725, 600), (R(-50), 0, 350), "above")
    e2 = prism_xz([(C(320), 50), (R(-50), 50), (R(-50), 600), (C(500), 970), (C(320), 970)], 0, 400)
    e2 = trim(e2, (R(-500), 350, 50), (R(-50), 300, 50), (R(-50), 300, 600), "outboard")
    e3 = prism_xz([(R(-150), 825), (R(-900), 950), (C(500), 970), (C(500), 500), (R(-50), 500)], 0, 25)
    e4 = box((C(75), 170, 50), (C(320), 400, 970))
    rv["RV-EC"] = e1.fuse(e2).fuse(e3).fuse(e4).clean()
    rv["RV-ROLL-HOOP"] = box((C(0), 0, 680), (C(320), 170, 970))

    # --- §19, §20 rear end ----------------------------------------------------------
    t1 = prism_xz([(DF(-110), 0), (DF(-110), 500), (DF(260), 500), (DF(450), 380), (DF(760), 380), (DF(760), 175),
                   (DF(450), 175), (DF(10), 0)], 0, 145)
    t2 = prism_xy([(DF(-110), 0), (DF(760), 0), (DF(760), 60), (DF(10), 145), (DF(-110), 145)], 0, 500)
    rv["RV-TAIL"] = t1.intersect(t2)
    rv["RV-TAILPIPE"] = box((R(-55), 0, 350), (R(400), 75, 550))

    # --- §21-§23 front wing ----------------------------------------------------------
    fw_section = ((-1250, 100, 0), (-1025, 700, 0), (-1025, 700, 275))
    fw = prism_yz([(0, 60), (100, 60), (675, 115), (675, 275), (400, 300), (0, 200)], -1250, -475)
    fw = trim(fw, *fw_section, "forward")
    rv["RV-FW-PROFILES"] = trim(fw, (-750, 0, 0), (-500, 400, 0), (-500, 400, 275), "rearward")
    ep = trim(box((-1250, 575, 75), (-300, 680, 375)), *fw_section, "forward")
    ep = ep.cut(cyl_y(0, 360, 925, 560, 900))
    rv["RV-FWEP-BODY"] = trim(ep, (-750, 675, 375), (-1050, 675, 250), (-1050, 600, 250), "above")

    # --- §30-§32 rear wing -----------------------------------------------------------
    rw = box((R(165), 0, 745), (R(630), 575, 880))
    rv["RV-RW-PROFILES"] = trim(rw, (R(165), 150, 745), (R(165), 575, 785), (R(630), 575, 785), "below")
    rep = prism_yz([(345, 250), (345, 425), (535, 700), (535, 880), (575, 880), (575, 675), (375, 375), (375, 250)], R(150), R(750))
    rep = trim(rep, (R(160), 575, 700), (R(375), 575, 250), (R(375), 375, 250), "forward")
    rep = trim(rep, (R(750), 575, 625), (R(625), 575, 250), (R(625), 375, 250), "rearward")
    rv["RV-RWEP-BODY"] = trim(rep, (R(450), 425, 250), (R(750), 425, 325), (R(750), 400, 325), "below")
    rv["RV-RW-PYLON"] = prism([(R(0), 50, 300), (R(0), 50, 450), (R(200), 50, 825), (R(450), 50, 825), (DF(400), 50, 300)], (0, 60, 0))
    return rv


def both_sides(solid):
    return solid.fuse(solid.mirror("XZ")).clean()


def summary(rv):
    rows = []
    for name, s in rv.items():
        bb = s.BoundingBox()
        rows.append((name, s.isValid(), s.Volume() / 1e6, bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
    return rows
