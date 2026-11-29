#!/usr/bin/env python3
"""Cut files for the modular gingerbread-house kit (xTool, 3 mm plywood, 300 x 300 mm sheets).

    python3 tools/make_gingerbread_kit.py [--thickness 3.0] [--fit 0.1]

Writes gingerbread/kit/*.svg (red = cut, blue = score, black = engrave), a parts manifest, and
preview SVGs.  Every example home is assembled in 3D and each tab is checked against its slot.

The system
  * Walls: 80 mm tall, 80 / 120 / 160 mm wide.  Every wall has the same finger pattern on its
    side edges (left edge = complement of right edge), so any wall joins any wall at a corner.
  * Plates: walls tab down into a base plate and up into a ceiling plate.  Each 40 mm of wall has
    two slot positions; a wall uses one for its bottom tabs and the other for its top tabs, so
    anything with wall-style bottom tabs (another storey, or roof ends) stacks on a ceiling plate.
  * Roofs: end pieces tab into the ceiling plate; roof panels have slots that drop over tabs on
    the end pieces.  The 45-degree roofs meet at 90 degrees, so the ridge is a finger joint.
"""
import argparse, copy, json, math, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "gingerbread", "kit")
PREV = os.path.join(ROOT, "gingerbread", "previews")

ap = argparse.ArgumentParser()
ap.add_argument("--thickness", type=float, default=3.0, help="measured plywood thickness, mm")
ap.add_argument("--fit", type=float, default=0.1, help="slots are drawn this much smaller (kerf allowance), mm")
ap.add_argument("--sheet", type=float, default=300.0, help="sheet size, mm (square)")
ARGS = ap.parse_args()

T, FIT, SHEET = ARGS.thickness, ARGS.fit, ARGS.sheet
U, H, NSEG = 40.0, 80.0, 8          # wall module, wall height, corner fingers
PM, BM = 4.0, 20.0                  # ceiling-plate and base-plate margins beyond the walls
OV, EAVE = 10.0, 14.0               # roof overhang past the end walls / past the eave
KNEE = PM                           # 45-degree roof ends rise this much before the slope starts
R2 = math.sqrt(2)
WOOD, CREAM = "#dcb37a", "#f6ecd6"
V = lambda *a: np.array(a, float)
UP = V(0, 0, 1)


# ------------------------------------------------------------------ 2D helpers
def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def arc(cx, cy, r, a0, a1, n=14):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def circle(cx, cy, r, n=28):
    return arc(cx, cy, r, 0, 360, n)[:-1]


def clean(pts):
    pts = list(pts)
    changed = True
    while changed and len(pts) > 3:
        changed = False
        for i in range(len(pts)):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
            if math.hypot(b[0] - a[0], b[1] - a[1]) < 1e-6 or \
                    abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) < 1e-6:
                del pts[i]
                changed = True
                break
    return pts


def edge(p0, p1, feats):
    """Points from p0 towards p1 (p1 excluded) with rectangular features (a, b, depth) measured
    along the edge.  depth > 0 sticks out to the right of travel (outward on a CCW outline)."""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    nx, ny = uy, -ux
    pts, quads = [p0], []
    for a, b, d in sorted(feats):
        A, B = (p0[0] + ux * a, p0[1] + uy * a), (p0[0] + ux * b, p0[1] + uy * b)
        q = [A, (A[0] + nx * d, A[1] + ny * d), (B[0] + nx * d, B[1] + ny * d), B]
        pts += q
        quads.append(q)
    return pts, quads


def inside(poly, p, margin=0.0):
    x, y = p
    c = False
    for i in range(len(poly)):
        (x0, y0), (x1, y1) = poly[i - 1], poly[i]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
        if margin:
            dx, dy = x1 - x0, y1 - y0
            t = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy or 1)))
            if math.hypot(x - x0 - t * dx, y - y0 - t * dy) < margin:
                return False
    return c


def bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


class Part:
    def __init__(s, name, color=WOOD):
        s.name, s.color = name, color
        s.outline, s.holes, s.scores, s.engr = [], [], [], []
        s.tabs, s.slots, s.openings = [], [], []

    def poly(s, start, specs):
        """specs: [(next_point, features, finger_segments)].  Features with depth > 0 are tabs,
        < 0 are notches (slots); finger_segments are solid stretches that act as tabs."""
        pts, p0 = [], start
        for p1, feats, fingers in specs:
            e, quads = edge(p0, p1, feats)
            pts += e
            for q, f in zip(quads, sorted(feats)):
                (s.tabs if f[2] > 0 else s.slots).append(q)
            s.tabs += edge(p0, p1, [(a, b, -T) for a, b in fingers])[1]
            p0 = p1
        s.outline = clean(pts)
        return s

    def slot(s, x0, y0, x1, y1):
        f = FIT / 2
        s.holes.append(rect(x0 + f, y0 + f, x1 - f, y1 - f))
        s.slots.append(rect(x0, y0, x1, y1))

    def hline(s, y, x0, x1, excl=()):
        cuts = sorted((a, b) for a, b in excl if b > x0 and a < x1)
        x = x0
        for a, b in cuts:
            if a - x > 1.5:
                s.scores.append([(x, y), (a, y)])
            x = max(x, b)
        if x1 - x > 1.5:
            s.scores.append([(x, y), (x1, y)])

    def clipped(s, line, margin=1.6):
        """Score a polyline, keeping only the stretches that stay inside the outline and clear of holes."""
        boxes = [bbox(h) for h in s.holes]
        cur = []
        for p in line:
            ok = inside(s.outline, p, margin) and not any(
                b[0] - 1.2 < p[0] < b[2] + 1.2 and b[1] - 1.2 < p[1] < b[3] + 1.2 for b in boxes)
            if ok:
                cur.append(p)
            else:
                if len(cur) > 1:
                    s.scores.append(cur)
                cur = []
        if len(cur) > 1:
            s.scores.append(cur)

    def mapped(s, f, flip=False):
        p = copy.copy(s)
        m = lambda L: [f(q) for q in L]
        p.outline = m(s.outline)[::-1] if flip else m(s.outline)
        p.holes, p.scores, p.engr = [m(h) for h in s.holes], [m(h) for h in s.scores], [m(h) for h in s.engr]
        p.tabs, p.slots = [m(h) for h in s.tabs], [m(h) for h in s.slots]
        return p

    def mirrored(s, name=None):
        p = s.mapped(lambda q: (-q[0], q[1]), flip=True)
        p.name = name or s.name
        return p

    def bbox(s):
        return bbox(s.outline)


def shingles(p, x0, x1, y0, y1, step=8.0, w=10.0, drop=3.0):
    """Rows of scalloped shingles; local +y is down the slope."""
    row, y = 0, y0
    while y < y1:
        x, line = x0 - (w / 2 if row % 2 else 0), []
        while x < x1:
            line += [(x + w * i / 6, y + drop * math.sin(math.pi * i / 6)) for i in range(6)]
            x += w
        p.clipped(line + [(x, y)])
        y += step
        row += 1


def bricks(p, x0, x1, y0, y1, h=4.0, w=9.0):
    y, row = y0, 0
    while y < y1 - 0.5:
        p.clipped([(x0 + i * 0.5, y) for i in range(int((x1 - x0) * 2) + 1)], 0.8)
        x = x0 + (w / 2 if row % 2 else w)
        while x < x1 - 1:
            p.clipped([(x, y), (x, min(y + h, y1))], 0.8)
            x += w
        y += h
        row += 1


# ------------------------------------------------------------------ walls and plates
def bottom_tabs(W, off=0.0):
    return [(U * j + 7 + off, U * j + 17 + off, T) for j in range(int(round(W / U)))]


DOOR, WIN, WIDE = (24.0, 44.0, 4.0), (22.0, 32.0, 30.0), (52.0, 32.0, 30.0)   # width, height, sill height


def wall(name, W, feats=()):
    """feats: [('door' | 'win' | 'wide', centre_x)]"""
    p, seg = Part(name), H / NSEG
    n = int(round(W / U))
    right = [(k * seg, (k + 1) * seg, -T) for k in range(0, NSEG, 2)]
    rf = [(k * seg, (k + 1) * seg) for k in range(1, NSEG, 2)]
    left = [(H - (k + 1) * seg, H - k * seg, -T) for k in range(1, NSEG, 2)]
    lf = [(H - (k + 1) * seg, H - k * seg) for k in range(0, NSEG, 2)]
    top = [(W - U * j - 33, W - U * j - 23, T) for j in range(n)]
    p.poly((0, 0), [((W, 0), bottom_tabs(W), []), ((W, H), right, rf), ((0, H), top, []), ((0, 0), left, lf)])
    for kind, xc in feats:
        w, h, z = {"door": DOOR, "win": WIN, "wide": WIDE}[kind]
        p.holes.append(rect(xc - w / 2, z, xc + w / 2, z + h))
        p.openings.append((kind, xc - w / 2, z, xc + w / 2, z + h))
    y = 5.0
    while y < H - 1:
        ex = [(x0 - (14 if k == "win" else 4.5), x1 + (14 if k == "win" else 4.5)) for k, x0, y0, x1, y1 in p.openings
              if y0 - 5.5 < y < y1 + 5.5]
        p.hline(y, 5, W - 5, ex)
        y += 5
    return p


def plate_slots(p, W, D, ox, oy):
    for j in range(int(round(W / U))):
        for a in (7, 23):
            p.slot(ox + U * j + a, oy, ox + U * j + a + 10, oy + T)
            p.slot(ox + U * j + a, oy + D - T, ox + U * j + a + 10, oy + D)
    for j in range(int(round(D / U))):
        for a in (7, 23):
            p.slot(ox, oy + U * j + a, ox + T, oy + U * j + a + 10)
            p.slot(ox + W - T, oy + U * j + a, ox + W, oy + U * j + a + 10)


def ceiling(W, D):
    p = Part(f"Ceiling plate {W:.0f}x{D:.0f}")
    p.outline = rect(0, 0, W + 2 * PM, D + 2 * PM)
    plate_slots(p, W, D, PM, PM)
    p.holes.append(rect(PM + 16, PM + 16, PM + W - 16, PM + D - 16))
    if W == D:                                    # hip-roof truss slots at the middle of each side
        c = PM + W / 2
        for a in (PM + 6, PM + W - 12):
            p.slot(a, c - T / 2, a + 6, c + T / 2)
            p.slot(c - T / 2, a, c + T / 2, a + 6)
    return p


def key_edge(p0, p1):
    """Base-plate edge with a key socket in the middle of every 40 mm."""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    nx, ny = -uy, ux                              # inward (left of travel)
    pts = [p0]
    for j in range(int(round(L / U))):
        c = U * j + U / 2
        for a, d in ((-2, 0), (-2, 3), (-4, 3), (-4, 7), (4, 7), (4, 3), (2, 3), (2, 0)):
            pts.append((p0[0] + ux * (c + a) + nx * d, p0[1] + uy * (c + a) + ny * d))
    return pts


def base(name, W, D, slots=None):
    """Base plate W x D (multiples of 40).  slots: function adding slots, or None for no slots."""
    p = Part(name)
    c = rect(0, 0, W, D)
    p.outline = clean(sum((key_edge(c[i], c[(i + 1) % 4]) for i in range(4)), []))
    if slots:
        slots(p)
    return p


def house_base(W, D):
    return base(f"Base plate for {W:.0f}x{D:.0f} house", W + 2 * BM, D + 2 * BM, lambda p: plate_slots(p, W, D, BM, BM))


PD, PF, PB = 46.0, 60.0, 74.0       # porch depth from the wall, front height, height at the wall
PX = {"entry": (30.0, 60.0), "extended": (0.0, 120.0)}     # porch x offset from the wall corner, width
PTAB = [(30.5, 36.5), (83.5, 89.5)]                       # front-frame tabs (house x)
PSIDE = (-40.0, -30.0)                                    # side-frame tab (house y)


def porch_base():
    def slots(p):
        for a, b in PTAB:
            p.slot(BM + a, 60 - PD, BM + b, 60 - PD + T)
        for x0, w in PX.values():
            for x in (x0, x0 + w - T):
                p.slot(BM + x, 60 + PSIDE[0], BM + x + T, 60 + PSIDE[1])
    return base("Porch base plate", 160, 40, slots)


def key():
    p = Part("Base-plate key")
    p.outline = [(-4, -7), (4, -7), (4, -3), (2, -3), (2, 3), (4, 3), (4, 7), (-4, 7), (-4, 3), (-2, 3), (-2, -3), (-4, -3)]
    return p


# ------------------------------------------------------------------ roofs
def slope_tabs(L, w=12.0, fr=(0.28, 0.62)):
    return [(L * f - w / 2, L * f + w / 2) for f in fr]      # distances from the top of the slope


def gable_end(S, name=None, window=True):
    p, L = Part(name or f"Gable end, span {S:.0f}"), S / R2
    up = [(L - b, L - a, T) for a, b in slope_tabs(L)]
    dn = [(a, b, T) for a, b in slope_tabs(L)]
    p.poly((0, 0), [((S, 0), bottom_tabs(S), []), ((S, KNEE), [], []), ((S / 2, KNEE + S / 2), up, []),
                    ((0, KNEE), dn, []), ((0, 0), [], [])])
    cy, r = KNEE + S * 0.2, S * 0.065
    if window:
        p.holes.append(circle(S / 2, cy, r))
        p.scores.append(circle(S / 2, cy, r + 2.5) + [(S / 2 + r + 2.5, cy)])
    y = 5.0
    while y < KNEE + S / 2 - 8:
        half = S / 2 - max(0, y - KNEE) - 5
        dx = math.sqrt(max(0, (r + 4) ** 2 - (y - cy) ** 2)) if window else 0
        p.hline(y, S / 2 - half, S / 2 + half, [(S / 2 - dx, S / 2 + dx)] if dx else [])
        y += 5
    return p


def ridge_fingers(L, n, first_tab=True):
    seg = L / n
    tab = lambda i: (i % 2 == 0) == first_tab
    return ([(i * seg, (i + 1) * seg, -T) for i in range(n) if not tab(i)],
            [(i * seg, (i + 1) * seg) for i in range(n) if tab(i)])


def gable_panel(S, R, variant="plain", cross=(40.0, 80.0)):
    """Roof panel for a 45-degree gable roof.  Local x runs along the ridge, y down the slope
    (y = 0 is the ridge line on the underside).  Both sides of a roof use the same panel."""
    L, Lr = S / R2, R + 2 * OV
    p = Part(f"Gable roof panel {S:.0f} span x {R:.0f} long" + {"plain": "", "dormer": ", dormer cut-out", "cross": ", cross-gable notch"}[variant])
    notch, fing = ridge_fingers(Lr, max(2, 2 * round(Lr / 34)))
    top = []
    if variant == "cross":
        yoff, Sc = cross
        top = [(Lr - (R + OV - yoff) - 0.3, Lr - (R + OV - yoff - Sc) + 0.3, -(EAVE + 8))]
    p.poly((0, -T), [((Lr, -T), notch, fing), ((Lr, L + EAVE), [], []), ((0, L + EAVE), top, []), ((0, -T), [], [])])
    for a, b in slope_tabs(L):
        p.slot(OV, a, OV + T, b)
        p.slot(Lr - OV - T, a, Lr - OV, b)
    if variant == "dormer":
        uc, vf = Lr / 2, DORMER["vf"]
        vm = vf - R2 * (T + DORMER["hf"]) / 2
        p.slot(uc - DORMER["w"] / 2, vm - 4, uc - DORMER["w"] / 2 + T, vm + 4)
        p.slot(uc + DORMER["w"] / 2 - T, vm - 4, uc + DORMER["w"] / 2, vm + 4)
        p.holes.append(rect(uc - 10, vf - R2 * (DORMER["hf"] - 3), uc + 10, vf - R2 * (T + 3)))
    shingles(p, 0, Lr, 6, L + EAVE - 2)
    return p


DORMER = {"w": 36.0, "hf": 22.0, "vf": 64.0, "of": 5.0, "e": 5.0}


def valley_panel(name, Ur, s_e, slots, phase):
    """Roof panel of a cross gable or dormer: ridge at y = -T..0, front edge at x = 0, and a
    diagonal valley edge that lies on the main roof."""
    p, Ue = Part(name), Ur + T / R2
    notch, fing = ridge_fingers(Ue, 3, phase)
    xe = Ur - s_e / R2
    tail = [((xe, s_e), [], []), ((0, s_e), [], [])] if xe > 1 else [((0, R2 * Ur), [], [])]
    if phase:
        p.poly((0, -T), [((Ue, -T), notch, fing)] + tail + [((0, -T), [], [])])
    else:                                   # ridge ends in a notch: start the valley edge from its inner corner
        a = 2 * Ue / 3
        p.poly((0, -T), [((a, -T), notch[:1], fing), ((a, 0), [], []), ((Ur, 0), [], [])] + tail + [((0, -T), [], [])])
        p.slots.append(rect(a, -T, Ue, 0))
    for x0, y0, x1, y1 in slots:
        p.slot(x0, y0, x1, y1)
    shingles(p, 0, Ue, 5, R2 * Ur)
    return p


def cross_gable_parts(Sc=80.0):
    L, Ur = Sc / R2, OV + Sc / 2 - T * R2
    sl = [(OV, a, OV + T, b) for a, b in slope_tabs(L)]
    q = valley_panel(f"Cross-gable roof panel {Sc:.0f}, left", Ur, 1e9, sl, True)
    pm = valley_panel("", Ur, 1e9, sl, False).mirrored(f"Cross-gable roof panel {Sc:.0f}, right")
    return gable_end(Sc, f"Cross-gable front {Sc:.0f}"), pm, q


def dormer_parts(arched=False):
    dw, hf, of = DORMER["w"], DORMER["hf"], DORMER["of"]
    hw, L = hf - T, dw / R2
    f = Part("Dormer front" + (", arched window" if arched else ""))
    tb = (L / 2 - 4, L / 2 + 4)
    f.poly((0, 0), [((dw, 0), [], []), ((dw, hw), [(6, 14, -T)], []), ((dw / 2, hw + dw / 2), [(L - tb[1], L - tb[0], T)], []),
                    ((0, hw), [(tb[0], tb[1], T)], []), ((0, 0), [(hw - 14, hw - 6, -T)], [])])
    if arched:
        f.holes.append([(dw / 2 - 7, 5), (dw / 2 + 7, 5)] + arc(dw / 2, 15, 7, 0, 180))
    else:
        f.holes += [rect(dw / 2 - 7, 5, dw / 2 - 0.9, 12.1), rect(dw / 2 + 0.9, 5, dw / 2 + 7, 12.1),
                    rect(dw / 2 - 7, 13.9, dw / 2 - 0.9, 21), rect(dw / 2 + 0.9, 13.9, dw / 2 + 7, 21)]
    hy = hw * R2
    cb = Part("Dormer cheek, right")
    cb.poly((0, 0), [((hw, hw), [(hy / 2 - 4, hy / 2 + 4, T)], []), ((0, hw), [], []), ((0, 0), [(hw - 14, hw - 6, T)], [])])
    for y in (6.5, 13):
        cb.clipped([(0, y), (hw, y)], 1.5)
    ca = cb.mirrored("Dormer cheek, left")
    Ur = of + hf + dw / 2
    sl = [(of, tb[0], of + T, tb[1])]
    q = valley_panel("Dormer roof panel, left", Ur, L + DORMER["e"], sl, True)
    pm = valley_panel("", Ur, L + DORMER["e"], sl, False).mirrored("Dormer roof panel, right")
    return f, ca, cb, pm, q


def chimney_parts():
    v = Part("Chimney front/back (sits on the ridge)")
    v.outline = [(0, 0), (1, 0), (13, 12), (25, 0), (26, 0), (26, 40), (0, 40)]
    v.slot(2, 22, 5, 32)
    v.slot(21, 22, 24, 32)
    bricks(v, 0, 26, 0, 40)
    s = Part("Chimney side")
    s.poly((0, 0), [((18, 0), [], []), ((18, 35), [(17, 27, T)], []), ((0, 35), [], []), ((0, 0), [(8, 18, T)], [])])
    bricks(s, 0, 18, 3, 35)
    return v, s


def hip_parts(S):
    L, B = S / R2, S / 2 + PM + 6
    tr = []
    for i, nm in enumerate(("A (slot at top)", "B (slot at bottom)")):
        p = Part(f"Hip roof truss {S:.0f} {nm}")
        up = [(L - b, L - a, T) for a, b in slope_tabs(L)]
        dn = [(a, b, T) for a, b in slope_tabs(L)]
        ht, c, f = KNEE + S / 2, S / 2, (T - FIT) / 2
        bot = [(6, 12, T), (S - 12, S - 6, T)]
        if i == 0:
            p.poly((0, 0), [((S, 0), bot, []), ((S, KNEE), [], []), ((c + f, ht - f), up, []), ((c + f, ht / 2), [], []),
                            ((c - f, ht / 2), [], []), ((c - f, ht - f), [], []), ((0, KNEE), [(d[0] - f * R2, d[1] - f * R2, T) for d in slope_tabs(L)], []), ((0, 0), [], [])])
        else:
            p.poly((0, 0), [((c - f, 0), [(6, 12, T)], []), ((c - f, ht / 2), [], []), ((c + f, ht / 2), [], []), ((c + f, 0), [], []),
                            ((S, 0), [(S - 12 - c - f, S - 6 - c - f, T)], []), ((S, KNEE), [], []), ((c, ht), up, []), ((0, KNEE), dn, []), ((0, 0), [], [])])
        p.holes.append(circle(S * 0.27, KNEE + S * 0.1, S * 0.07))
        p.holes.append(circle(S * 0.73, KNEE + S * 0.1, S * 0.07))
        tr.append(p)
    pan = Part(f"Hip roof panel {S:.0f}")
    pan.outline = [(0, 0), (B, B * R2), (-B, B * R2)]
    for a, b in slope_tabs(L):
        pan.slot(-T / 2, a, T / 2, b)
    shingles(pan, -B, B, 14, B * R2 - 2)
    return tr[0], tr[1], pan


GAMB = dict(a=0.2, h1=0.4, b=0.3, h2=0.15)


def gambrel_parts(S, R):
    a, h1, b, h2 = (GAMB[k] * S for k in ("a", "h1", "b", "h2"))
    k = PM * h1 / a
    l1, l2, Lr = math.hypot(a, h1), math.hypot(b, h2), R + 2 * OV
    e = Part(f"Gambrel end, span {S:.0f}")
    t1, t2 = [(l1 / 2 - 6, l1 / 2 + 6, T)], [(l2 / 2 - 6, l2 / 2 + 6, T)]
    e.poly((0, 0), [((S, 0), bottom_tabs(S), []), ((S, k), [], []), ((S - a, k + h1), t1, []), ((S / 2, k + h1 + h2), t2, []),
                    ((a, k + h1), t2, []), ((0, k), t1, []), ((0, 0), [], [])])
    e.holes.append([(S / 2 - 9, k + 14), (S / 2 + 9, k + 14)] + arc(S / 2, k + 26, 9, 0, 180))
    y = 5.0
    while y < k + h1 + h2 - 8:
        half = (S / 2 - (y - k) * a / h1 if y < k + h1 else b - (y - k - h1) * b / h2) if y > k else S / 2
        ex = [(S / 2 - 12, S / 2 + 12)] if k + 11 < y < k + 38 else []
        e.hline(y, S / 2 - half + 5, S / 2 + half - 5, ex)
        y += 5
    lo = Part(f"Gambrel lower roof panel {S:.0f} x {R:.0f}")
    lo.outline = rect(0, 0, Lr, l1 + 10)
    hi = Part(f"Gambrel upper roof panel {S:.0f} x {R:.0f}")
    hi.outline = rect(0, 0, Lr, l2)
    for p, l in ((lo, l1), (hi, l2)):
        p.slot(OV, l / 2 - 6, OV + T, l / 2 + 6)
        p.slot(Lr - OV - T, l / 2 - 6, Lr - OV, l / 2 + 6)
        shingles(p, 0, Lr, 4, l + 8)
    return e, lo, hi, (a, h1, b, h2, k, l1, l2)


SHED_TAN, SHED_HI, SHED_LO = 0.5, 6.0, 12.0


def shed_parts(S, R):
    k, Ls = PM * SHED_TAN, S * math.hypot(1, SHED_TAN)
    ends = []
    for mir in (False, True):
        e = Part("")
        tb = [(Ls * f - 6, Ls * f + 6, T) for f in (0.3, 0.7)]
        e.poly((0, 0), [((S, 0), bottom_tabs(S, 16 if mir else 0), []), ((S, k + S * SHED_TAN), [(20, 32, -T)], []),
                        ((0, k), tb, []), ((0, 0), [], [])])
        y = 5.0
        while y < S * SHED_TAN - 4:
            e.hline(y, 5 + max(0, (y - k) / SHED_TAN + 5), S - 5)
            y += 5
        e.holes.append(circle(S * 0.72, S * SHED_TAN * 0.45, 7))
        ends.append(e.mirrored() if mir else e)
        ends[-1].name = f"Shed roof end {S:.0f}, " + ("rear" if mir else "front")
    Lh, hh = R - 2 * T, k + (S - T) * SHED_TAN
    hw = Part(f"Shed roof high wall {R:.0f}")
    hw.poly((0, 0), [((Lh, 0), [(U * j + 7 - T, U * j + 17 - T, T) for j in range(int(R / U))], []), ((Lh, hh), [(20, 32, T)], []),
                     ((0, hh), [], []), ((0, 0), [(hh - 32, hh - 20, T)], [])])
    y = 5.0
    while y < hh - 2:
        hw.hline(y, 4, Lh - 4)
        y += 5
    pan = Part(f"Shed roof panel {S:.0f} x {R:.0f}")
    Lr = R + 2 * OV
    pan.outline = rect(0, 0, Lr, SHED_HI + Ls + SHED_LO)
    for f in (0.3, 0.7):
        for x in (OV, OV + R - T):
            pan.slot(x, SHED_HI + Ls * f - 6, x + T, SHED_HI + Ls * f + 6)
    shingles(pan, 0, Lr, 6, SHED_HI + Ls + SHED_LO - 2)
    return ends[0], ends[1], hw, pan


# ------------------------------------------------------------------ porch
def balusters(p, x0, x1, y0=4.0, y1=15.0, bar=2.4):
    n = max(1, round((x1 - x0 + bar) / 6.6))
    w = (x1 - x0 - (n - 1) * bar) / n
    for i in range(n):
        p.holes.append(rect(x0 + i * (w + bar), y0, x0 + i * (w + bar) + w, y1))


def porch_front(kind):
    x0, Pw = PX[kind]
    p = Part(f"Porch front, {kind}", CREAM)
    posts = [(a - x0 - 0.5, b - x0 + 0.5) for a, b in PTAB]          # the posts beside the door
    L, Rr = posts[0], posts[1]
    tabs = [(a - x0, b - x0) for a, b in PTAB]
    hb, br = PF - 8, 8.0
    pts = [(0, 0)]
    for a, b in tabs[:1]:
        pts += [(a, 0), (a, -T), (b, -T), (b, 0)]
    pts += [(L[1], 0), (L[1], hb - br), (L[1] + br, hb), (Rr[0] - br, hb), (Rr[0], hb - br), (Rr[0], 0)]
    for a, b in tabs[1:]:
        pts += [(a, 0), (a, -T), (b, -T), (b, 0)]
    pts += [(Pw, 0)]
    for a, b in ((8, 16), (34, 42)):
        pts += [(Pw, a), (Pw - T, a), (Pw - T, b), (Pw, b)]
    pts += [(Pw, PF), (0, PF)]
    for a, b in ((34, 42), (8, 16)):
        pts += [(0, b), (T, b), (T, a), (0, a)]
    p.outline = clean(pts)
    p.tabs += [rect(a, -T, b, 0) for a, b in tabs]
    p.slots += [rect(x, a, x + T, b) for x in (0, Pw - T) for a, b in ((8, 16), (34, 42))]
    if kind == "extended":
        for a, b in ((7, L[0]), (Rr[1], Pw - 7)):
            p.holes.append([(a, 18), (b, 18), (b, hb - br), (b - br, hb), (a + br, hb), (a, hb - br)])
            balusters(p, a, b)
    x = 4.0
    while x < Pw - 4:                                               # scalloped header
        p.scores.append([(x + 4 * i / 6, PF - 4 - 2 * math.sin(math.pi * i / 6)) for i in range(7)])
        x += 4
    return p


def porch_side():
    Ln, tan = PD - T, (PB - PF) / PD
    top = lambda x: PF + (x + T) * tan
    Lt = math.hypot(Ln, top(Ln) - top(0))
    p = Part("Porch side, right", CREAM)
    p.poly((0, 0), [((Ln, 0), [(PD + PSIDE[0] - T, PD + PSIDE[1] - T, T)], []), ((Ln, top(Ln)), [], []),
                    ((0, top(0)), [(Lt / 2 - 4, Lt / 2 + 4, T)], []),
                    ((0, 0), [(top(0) - 42, top(0) - 34, T), (top(0) - 16, top(0) - 8, T)], [])])
    p.holes.append([(7, 18), (Ln - 5, 18), (Ln - 5, top(Ln - 5) - 7), (7, top(7) - 7)])
    balusters(p, 7, Ln - 5)
    return p, p.mirrored("Porch side, left")


def porch_roof(kind):
    Pw = PX[kind][1]
    Lp = math.hypot(PD, PB - PF)
    p = Part(f"Porch roof, {kind}")
    p.outline = rect(0, 0, Pw + 12, Lp + 8)
    vm = Lp * ((PD - T) / 2) / PD
    for x in (6, Pw + 3):
        p.slot(x, vm - 4, x + T, vm + 4)
    shingles(p, 0, Pw + 12, 9, Lp + 6)
    return p


# ------------------------------------------------------------------ windows, doors, trim
def window(kind):
    names = {"hung": "Window, double-hung", "colonial": "Window, colonial multi-pane", "arched": "Window, arched",
             "shutter": "Window, shuttered", "bay": "Wide window, bay style", "picture": "Wide window, picture"}
    p = Part(names[kind], CREAM)
    p.fits = "wide" if kind in ("bay", "picture") else "win"
    if kind == "bay":
        p.outline = rect(0, 0, 60, 40)
        for a, b in ((4, 14), (17, 43), (46, 56)):
            p.holes += [rect(a, 4, b, 26), rect(a, 28.4, b, 36)]
        p.off = (-4, -4)
    elif kind == "picture":
        p.outline = rect(0, 0, 60, 40)
        p.holes.append(rect(4, 4, 56, 27))
        for i in range(4):
            p.holes.append(rect(4 + i * 13.6, 29.4, 4 + i * 13.6 + 11.2, 36))
        p.off = (-4, -4)
    else:
        sx = 9.0 if kind == "shutter" else 0.0
        if kind == "arched":
            p.outline = [(0, 0), (30, 0)] + arc(15, 29, 15, 0, 180, 20)
            p.holes += [rect(4, 4, 13.8, 17.8), rect(16.2, 4, 26, 17.8),
                        [(4, 20.2), (13.8, 20.2), (13.8, 39.9)] + arc(15, 29, 11, 96.3, 180, 8),
                        [(16.2, 20.2), (26, 20.2)] + arc(15, 29, 11, 0, 83.7, 8)]
        else:
            p.outline = rect(0, 0, 30 + 2 * sx, 40)
            if kind == "hung":
                p.holes += [rect(sx + 4, 4, sx + 26, 18.8), rect(sx + 4, 21.2, sx + 26, 36)]
            elif kind == "shutter":
                p.holes += [rect(sx + 4, 4, sx + 13.8, 18.8), rect(sx + 16.2, 4, sx + 26, 18.8),
                            rect(sx + 4, 21.2, sx + 13.8, 36), rect(sx + 16.2, 4 + 17.2, sx + 26, 36)]
                for x in (1.5, 30 + sx + 1.5):
                    p.scores.append(rect(x, 2, x + 6, 38) + [(x, 2)])
                    for i in range(8):
                        p.scores.append([(x + 1, 5 + i * 4.3), (x + 5, 5 + i * 4.3)])
            else:
                for i in range(2):
                    for j in range(3):
                        p.holes.append(rect(4 + i * 12.2, 4 + j * 11.2, 4 + i * 12.2 + 9.8, 4 + j * 11.2 + 9.6))
        p.off = (-4 - sx, -4)
    return p


def door(kind):
    names = {"classic": "Door, classic panelled", "colonial": "Door, colonial 6-panel", "glass": "Door, glass and transom",
             "arched": "Door, arched", "screen": "Door, 1940s screen", "double": "Door, double"}
    p = Part(names[kind], "#c98f5a")
    p.outline, p.fits, p.off = rect(0, 0, 30, 50), "door", (-3, -3)
    box = lambda x0, y0, x1, y1: p.scores.append(rect(x0, y0, x1, y1) + [(x0, y0)])
    p.engr.append(circle(25.5 if kind != "double" else 13.2, 24, 1.1, 12))
    if kind == "classic":
        for x in (5, 16.5):
            box(x, 5, x + 8.5, 22)
        box(5, 27, 25, 45)
        p.scores.append(circle(15, 36, 5) + [(20, 36)])
        p.scores.append(circle(15, 36, 3) + [(18, 36)])
    elif kind == "colonial":
        for x in (5, 16.5):
            box(x, 5, x + 8.5, 16)
            box(x, 19, x + 8.5, 31)
            box(x, 34, x + 8.5, 45)
    elif kind == "glass":
        for i in range(2):
            for j in range(2):
                p.holes.append(rect(6 + i * 9.6, 25 + j * 7.6, 6 + i * 9.6 + 7.4, 25 + j * 7.6 + 5.6))
        p.holes.append(rect(6, 42, 24, 46.5))
        box(5, 5, 25, 20)
    elif kind == "arched":
        p.scores.append([(5, 3), (5, 35)] + arc(15, 35, 10, 180, 0, 16) + [(25, 3)])
        p.holes.append([(8, 35.5), (22, 35.5)] + arc(15, 35.5, 7, 0, 180, 12))
        for x in (6.5, 16.5):
            box(x, 5, x + 7, 30)
    elif kind == "screen":
        p.holes.append(rect(6, 26, 24, 44))
        for i in range(-3, 4):                       # diagonal lattice, clipped to the lower panel
            a, b = max(6, 6 + i * 4.5), min(24, 24 + i * 4.5)
            p.scores.append([(a, 5 + a - 6 - i * 4.5), (b, 5 + b - 6 - i * 4.5)])
            p.scores.append([(30 - a, 5 + a - 6 - i * 4.5), (30 - b, 5 + b - 6 - i * 4.5)])
        box(6, 5, 24, 23)
    else:
        p.scores.append([(15, 2), (15, 48)])
        for x in (4, 17):
            box(x, 5, x + 9, 22)
            p.holes.append(rect(x + 1, 28, x + 8, 44))
    return p


def bargeboard(S):
    w = 7.0 * R2
    p = Part(f"Gable trim (bargeboard) for span {S:.0f}", CREAM)
    inner, n = [], int((S / 2 - w) * R2 / 6)
    for leg in (0, 1):
        a, b = ((S - w, 0), (S / 2, S / 2 - w)) if leg == 0 else ((S / 2, S / 2 - w), (w, 0))
        ux, uy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        for i in range(n):
            for j in range(6):
                t, bump = i + j / 6, 2.2 * math.sin(math.pi * j / 6)
                inner.append((a[0] + ux * t, a[1] + uy * t - bump))
    p.outline = clean([(0, 0), (S / 2, S / 2), (S, 0)] + [(S - w, 0)] + inner[1:] + [(w, 0)])
    for i in range(1, 2 * n, 2):
        t = i / (2 * n)
        x = 4.5 + (S - 9) * t
        p.holes.append(circle(x, min(x, S - x) - 4.4, 1.3, 10))
    return p


def icicles(L):
    p = Part(f"Icicle eave trim {L:.0f}", CREAM)
    pts, x, i = [(L, 0), (L, 9), (0, 9), (0, 0)], 0.0, 0
    pts = [(0, 9), (0, 4)]
    drops = [7, 3, 5, 9, 2, 6, 4, 8, 3, 6]
    while x < L - 0.1:
        w = min(8.0, L - x)
        d = drops[i % len(drops)]
        pts += [(x + w * 0.2, 4 - d * 0.55), (x + w * 0.5, 4 - d - 1), (x + w * 0.8, 4 - d * 0.55), (x + w, 4)]
        x += w
        i += 1
    p.outline = clean(pts + [(L, 9)])
    return p


def fence(L=80.0):
    p = Part("Picket fence", CREAM)
    pts, x = [(0, 0)], 0.0
    for a in (12, L - 12):
        pts += [(a - T / 2, 0), (a - T / 2, 4), (a + T / 2, 4), (a + T / 2, 0)]
    pts += [(L, 0)]
    n = int(L // 8)
    g = (L - 5 * n) / (n - 1)
    pts += [(L, 17)]
    for i in range(n):
        x = L - i * (5 + g)
        pts += [(x, 17), (x - 2.5, 21), (x - 5, 17)] + ([(x - 5, 14.5), (x - 5 - g, 14.5)] if i < n - 1 else [])
    p.outline = clean(pts)
    for i in range(n - 1):
        x = L - 5 - i * (5 + g)
        p.holes.append(rect(x - g + 0.4, 7.5, x - 0.4, 11.5))
    foot = Part("Fence foot", CREAM)
    foot.outline = [(0, 0), (16, 0), (14, 8), (8 + T / 2, 8), (8 + T / 2, 4), (8 - T / 2, 4), (8 - T / 2, 8), (2, 8)]
    return p, foot


def tree():
    halves = []
    for top in (True, False):
        p = Part("Tree half " + ("A" if top else "B"), "#cfe0c0")
        prof = [(22, 0), (22, 6), (4, 6), (20, 12), (9, 28), (16, 30), (6, 46), (11, 48), (0, 68)]
        f = (T - FIT) / 2
        left = [(-x, y) for x, y in prof[::-1][1:]]
        if top:
            pts = prof[:-1] + [(f, 60), (f, 34), (-f, 34), (-f, 60)] + left
        else:
            pts = [(f, 0), (f, 34), (-f, 34), (-f, 0)] + left[::-1] + [(0, 68)] + prof[::-1][1:]
            pts = pts[::-1]
        p.outline = clean(pts)
        halves.append(p)
    return halves


def wreath():
    p = Part("Wreath", "#cfe0c0")
    p.outline = circle(0, 0, 6.5, 24)
    p.holes.append(circle(0, 0, 3.4, 16))
    for i in range(12):
        a = math.radians(i * 30)
        p.scores.append([(4 * math.cos(a), 4 * math.sin(a)), (6 * math.cos(a + 0.3), 6 * math.sin(a + 0.3))])
    return p


def stoop(kind):
    out = []
    for i, d in enumerate((20.0, 10.0)):
        p = Part(f"Step, {kind}, layer {i + 1}", "#e9d2a6")
        if kind == "corner":
            p.outline = [(0, 0)] + arc(0, 0, d + 6, 0, 90, 12)
        else:
            p.outline = rect(0, 0, 32 if kind == "straight" else 56, d)
        out.append(p)
    return out


def coupon():
    a = Part("Fit test: tab")
    a.poly((0, 0), [((30, 0), [(10, 20, T)], []), ((30, 14), [], []), ((0, 14), [], []), ((0, 0), [], [])])
    b = Part("Fit test: slots (2.6 to 3.2 mm, left to right)")
    b.outline = rect(0, 0, 76, 22)
    for i, w in enumerate((T - 0.4, T - 0.2, T - 0.1, T, T + 0.2)):
        b.holes.append(rect(8 + i * 14, 6, 8 + i * 14 + w, 16))
        for j in range(i + 1):
            b.scores.append([(7 + i * 14 + j * 1.5, 18.5), (7 + i * 14 + j * 1.5, 20.5)])
    return a, b


# ------------------------------------------------------------------ 3D assembly + fit check
class Asm:
    def __init__(s, name, sub=""):
        s.name, s.sub, s.items = name, sub, []
        s.R, s.t = np.eye(3), V(0, 0, 0)

    def turn(s, R, t):
        s.R, s.t = np.array(R, float), V(*t)

    def add(s, part, O, ex, ey):
        s.items.append((part, s.R @ V(*O) + s.t, s.R @ V(*ex), s.R @ V(*ey)))
        return s.items[-1]


def side_frame(side, W, D, z, off=0.0):
    return {"front": ((off, T, z), (1, 0, 0)), "right": ((W - T, off, z), (0, 1, 0)),
            "rear": ((W - off, D - T, z), (-1, 0, 0)), "left": ((T, D - off, z), (0, -1, 0))}[side]


OVERLAYS = {}


def storey(a, W, D, z, walls, dress=None):
    """walls: front, right, rear, left."""
    for side, w in zip(("front", "right", "rear", "left"), walls):
        O, ex = side_frame(side, W, D, z)
        _, Ow, exw, eyw = a.add(w, O, ex, UP)
        ez = np.cross(exw, eyw)
        for i, (kind, x0, y0, x1, y1) in enumerate(w.openings):
            pool = [o for o in OVERLAYS.values() if o.fits == kind]
            o = pool[(len(a.items) + i * 3 + (dress or 0)) % len(pool)]
            a.items.append((o, Ow + exw * (x0 + o.off[0]) + eyw * (y0 + o.off[1]) + ez * (T + 0.05), exw, eyw))
    c = ceiling(W, D)
    a.add(c, (-PM, -PM, z + H), (1, 0, 0), (0, 1, 0))
    return z + H + T


def gable_roof(a, W, D, z0, right="plain", left="plain", cross=(40.0, 80.0)):
    for side in ("front", "rear"):
        O, ex = side_frame(side, W, D, z0)
        a.add(gable_end(W), O, ex, UP)
    za = z0 + KNEE + W / 2
    pr = a.add(gable_panel(W, D, right, cross), (W / 2, D + OV, za), (0, -1, 0), (1 / R2, 0, -1 / R2))
    pl = a.add(gable_panel(W, D, left, cross), (W / 2, -OV, za), (0, 1, 0), (-1 / R2, 0, -1 / R2))
    for item, var in ((pr, right), (pl, left)):
        if var == "dormer":
            dormer_on(a, item)
    if right == "cross":
        yoff, Sc = cross
        f, pm, q = cross_gable_parts(Sc)
        O, ex = side_frame("right", W, D, z0, yoff)
        a.add(f, O, ex, UP)
        valley_roof(a, V(W + OV, yoff + Sc / 2, z0 + KNEE + Sc / 2), V(1, 0, 0), V(0, 1, 0), pm, q, world=False)
    return za + T * R2


def valley_roof(a, Or, fo, exf, pm, q, world=True):
    add = (lambda p, O, ex, ey: a.items.append((p, O, ex, ey))) if world else a.add
    add(pm, Or, fo, (exf - UP) / R2)
    add(q, Or, -fo, (-exf - UP) / R2)


def dormer_on(a, item, arched=False):
    part, O, ex, ey = item
    n = np.cross(ex, ey)
    hr, up = -(ey + n) / R2, (n - ey) / R2
    fo = -hr
    exf = np.cross(up, fo)
    dw, hf = DORMER["w"], DORMER["hf"]
    Lr = part.bbox()[2]
    F0 = O + ex * Lr / 2 + ey * DORMER["vf"] + n * T
    f, ca, cb, pm, q = dormer_parts(arched)
    Of = F0 - exf * dw / 2 - fo * T + up * T
    a.items.append((f, Of, exf, up))
    a.items.append((ca, Of + exf * T, fo, up))
    a.items.append((cb, Of + exf * (dw - T), hr, up))
    Or = F0 + up * (hf + dw / 2) + fo * DORMER["of"]
    a.items.append((pm, Or, fo, (exf - up) / R2))
    a.items.append((q, Or, -fo, (-exf - up) / R2))


def chimney_on(a, W, yc, ztop):
    v, s = chimney_parts()
    a.add(v, (W / 2 - 13, yc - 9, ztop - 12), (1, 0, 0), UP)
    a.add(v, (W / 2 + 13, yc + 9, ztop - 12), (-1, 0, 0), UP)
    a.add(s, (W / 2 + 8, yc - 9, ztop - 7), (0, 1, 0), UP)
    a.add(s, (W / 2 - 8, yc + 9, ztop - 7), (0, -1, 0), UP)


def hip_roof(a, S, z0):
    ta, tb, pan = hip_parts(S)
    a.add(ta, (0, S / 2 + T / 2, z0), (1, 0, 0), UP)
    a.add(tb, (S / 2 - T / 2, 0, z0), (0, 1, 0), UP)
    O = (S / 2, S / 2, z0 + KNEE + S / 2)
    for ex, ey in (((0, -1, 0), (1, 0, -1)), ((-1, 0, 0), (0, -1, -1)), ((0, 1, 0), (-1, 0, -1)), ((1, 0, 0), (0, 1, -1))):
        a.add(pan, O, ex, V(*ey) / R2)


def gambrel_roof(a, W, D, z0):
    e, lo, hi, (ga, h1, gb, h2, k, l1, l2) = gambrel_parts(W, D)
    for side in ("front", "rear"):
        O, ex = side_frame(side, W, D, z0)
        a.add(e, O, ex, UP)
    a.add(lo, (W - ga, D + OV, z0 + k + h1), (0, -1, 0), V(ga, 0, -h1) / l1)
    a.add(lo, (ga, -OV, z0 + k + h1), (0, 1, 0), V(-ga, 0, -h1) / l1)
    a.add(hi, (W / 2, D + OV, z0 + k + h1 + h2), (0, -1, 0), V(gb, 0, -h2) / l2)
    a.add(hi, (W / 2, -OV, z0 + k + h1 + h2), (0, 1, 0), V(-gb, 0, -h2) / l2)


def shed_roof(a, W, D, z0):
    ef, er, hw, pan = shed_parts(W, D)
    a.add(ef, (0, T, z0), (1, 0, 0), UP)
    a.add(er, (0, D - T, z0), (-1, 0, 0), UP)
    a.add(hw, (W - T, T, z0), (0, 1, 0), UP)
    d = V(-1, 0, -SHED_TAN) / math.hypot(1, SHED_TAN)
    a.add(pan, V(W, -OV, z0 + PM * SHED_TAN + W * SHED_TAN) - SHED_HI * d, (0, 1, 0), d)


def porch(a, kind, x_house=0.0):
    """Built in world coordinates in front of the wall at y = 0 (not turned with the house)."""
    x0, Pw = PX[kind]
    x0 += x_house
    put = lambda p, O, ex, ey: a.items.append((p, V(*O), V(*ex), V(*ey)))
    sr, sl = porch_side()
    put(porch_front(kind), (x0, -PD + T, 0), (1, 0, 0), UP)
    put(sr, (x0 + Pw - T, -PD + T, 0), (0, 1, 0), UP)
    put(sl, (x0 + T, -PD + T, 0), (0, -1, 0), UP)
    put(porch_roof(kind), (x0 + Pw + 6, 0, PB), (-1, 0, 0), V(0, -PD, -(PB - PF)) / math.hypot(PD, PB - PF))
    put(porch_base(), (x_house - BM, -60, -T), (1, 0, 0), (0, 1, 0))


def ground(a, W, D):
    a.items.append((house_base(W, D), V(-BM, -BM, -T), V(1, 0, 0), V(0, 1, 0)))


def check(a, tol=0.35):
    """Every tab must sit inside a slot of another part; no slot may be used twice."""
    bad, used = [], {}
    for i, (p, O, ex, ey) in enumerate(a.items):
        ez = np.cross(ex, ey)
        for q in p.tabs:
            pts = [O + ex * x + ey * y + ez * z for x, y in q for z in (0, T)]
            hit = None
            for j, (p2, O2, ex2, ey2) in enumerate(a.items):
                if j == i:
                    continue
                ez2 = np.cross(ex2, ey2)
                loc = [((w - O2) @ ex2, (w - O2) @ ey2, (w - O2) @ ez2) for w in pts]
                if not all(-tol <= l[2] <= T + tol for l in loc):
                    continue
                for k, sq in enumerate(p2.slots):
                    b = bbox(sq)
                    if all(b[0] - tol <= l[0] <= b[2] + tol and b[1] - tol <= l[1] <= b[3] + tol for l in loc):
                        hit = (j, k)
                        break
                if hit:
                    break
            c = np.mean(pts, axis=0)
            if not hit:
                bad.append(f"  no slot for a tab of '{p.name}' at {np.round(c, 1)}")
            elif hit in used and np.linalg.norm(used[hit] - c) > 1:
                bad.append(f"  slot shared by two tabs: '{p.name}' at {np.round(c, 1)}")
            else:
                used[hit] = c
    return bad


# ------------------------------------------------------------------ output
def path(pts, close=True, f=lambda q: q):
    return "M" + "L".join("%.2f,%.2f" % f(q) for q in pts) + ("Z" if close else "")


def pack(parts, gap=3.0, margin=2.0):
    """Shelf-pack parts onto sheets; returns [[(part, dx, dy)]] with y flipped for SVG."""
    sheets, cur, x, y, rowh = [], [], margin, margin, 0.0
    for p in parts:
        x0, y0, x1, y1 = p.bbox()
        w, h = x1 - x0, y1 - y0
        if x + w > SHEET - margin and x > margin:
            x, y, rowh = margin, y + rowh + gap, 0.0
        if y + h > SHEET - margin:
            sheets.append(cur)
            cur, x, y, rowh = [], margin, margin, 0.0
        assert w <= SHEET - 2 * margin and h <= SHEET - 2 * margin, p.name
        cur.append((p, x - x0, y + y1))          # svg = (px + dx, dy - py)
        x, rowh = x + w + gap, max(rowh, h)
    sheets.append(cur)
    return sheets


def sheet_svg(placed):
    cut, score, engr = [], [], []
    for p, dx, dy in placed:
        f = lambda q: (q[0] + dx, dy - q[1])
        cut += [path(h, True, f) for h in p.holes] + [path(p.outline, True, f)]
        score += [path(s, False, f) for s in p.scores]
        engr += [path(e, True, f) for e in p.engr]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{SHEET}mm" height="{SHEET}mm" viewBox="0 0 {SHEET} {SHEET}">']
    if engr:
        out.append(f'<g id="engrave"><path fill="#000000" stroke="none" d="{"".join(engr)}"/></g>')
    if score:
        out.append(f'<g id="score"><path fill="none" stroke="#0000ff" stroke-width="0.1" d="{"".join(score)}"/></g>')
    out.append('<g id="cut" fill="none" stroke="#ff0000" stroke-width="0.1">' + "".join(f'<path d="{d}"/>' for d in cut) + "</g></svg>")
    return "\n".join(out)


def sheet_map(title, placed):
    """Labelled picture of a sheet for the README."""
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-6 -22 {SHEET + 12} {SHEET + 34 + 9 * len(placed)}" font-family="Inter,Arial,sans-serif">',
           f'<rect x="-6" y="-22" width="{SHEET + 12}" height="{SHEET + 34 + 9 * len(placed)}" fill="#24282c"/>',
           f'<text x="0" y="-8" font-size="10" font-weight="700" fill="#f3e9d2">{title}</text>',
           f'<rect width="{SHEET}" height="{SHEET}" fill="#3a2a1c" rx="2"/>']
    for i, (p, dx, dy) in enumerate(placed):
        f = lambda q: (q[0] + dx, dy - q[1])
        d = path(p.outline, True, f) + "".join(path(h, True, f) for h in p.holes)
        out.append(f'<path d="{d}" fill="{p.color}" fill-rule="evenodd" stroke="#6b3f1c" stroke-width="0.3"/>')
        out.append(f'<path d="{"".join(path(s, False, f) for s in p.scores)}" fill="none" stroke="#8a5a2c" stroke-width="0.25"/>')
        x0, y0, x1, y1 = p.bbox()
        cx, cy = f(((x0 + x1) / 2, (y0 + y1) / 2))
        if "panel" in p.name and "Cross" in p.name or "Hip roof panel" in p.name:
            cy = f((0, y0 * 0.4 + y1 * 0.6))[1]
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="#24282c"/><text x="{cx:.1f}" y="{cy + 2.6:.1f}" font-size="7.5" '
                   f'font-weight="700" text-anchor="middle" fill="#fff">{i + 1}</text>')
        out.append(f'<text x="0" y="{SHEET + 12 + 9 * i}" font-size="7.5" fill="#d8d2c4"><tspan font-weight="700" fill="#fff">{i + 1}</tspan>  {p.name}</text>')
    return "\n".join(out) + "</svg>"


TH, PH = math.radians(34), math.radians(22)


def proj(w):
    """Orthographic view from the front right, looking down; returns (screen point, depth)."""
    x, y, z = w
    xr, yr = x * math.cos(TH) + y * math.sin(TH), -x * math.sin(TH) + y * math.cos(TH)
    return (xr, -(z * math.cos(PH) + yr * math.sin(PH))), yr * math.cos(PH) - z * math.sin(PH)


def render(a):
    """Simple painter's-algorithm picture of an assembled home."""
    light = V(-0.35, -0.75, 0.55) / np.linalg.norm(V(-0.35, -0.75, 0.55))
    items = []
    for p, O, ex, ey in a.items:
        n = np.cross(ex, ey)
        f = lambda q: proj(O + ex * q[0] + ey * q[1] + n * T)[0]
        x0, y0, x1, y1 = p.bbox()
        dep = proj(O + ex * (x0 + x1) / 2 + ey * (y0 + y1) / 2)[1]
        if "plate" in p.name:
            dep += 400 if "Ceiling" not in p.name else 0
        if any(k in p.name for k in ("Dormer", "Cross-gable", "Chimney")):
            dep -= 70                                  # add-ons sit on top of the main roof
        sh = 0.42 * (1 - max(0.0, float(n @ light)))
        d = path(p.outline, True, f) + "".join(path(h, True, f) for h in p.holes)
        s = "".join(path(sc, False, f) for sc in p.scores)
        g = (f'<path d="{d}" fill="{p.color}" fill-rule="evenodd" stroke="#6b3f1c" stroke-width="0.35" stroke-linejoin="round"/>'
             f'<path d="{d}" fill="#3a2008" fill-rule="evenodd" opacity="{sh:.2f}"/>'
             f'<path d="{s}" fill="none" stroke="#8a5a2c" stroke-width="0.22"/>')
        pts = [f(q) for q in p.outline]
        items.append((dep, g, pts))
    items.sort(key=lambda t: -t[0])
    xs = [q[0] for it in items for q in it[2]]
    ys = [q[1] for it in items for q in it[2]]
    return "".join(g for _, g, _ in items), (min(xs), min(ys), max(xs), max(ys))


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(PREV, exist_ok=True)
    for k in ("hung", "colonial", "arched", "shutter", "bay", "picture"):
        OVERLAYS[k] = window(k)
    for k in ("classic", "colonial", "glass", "arched", "screen", "double"):
        OVERLAYS["door_" + k] = door(k)

    W = {  # wall variants
        "120 centre door": wall("Wall 120: centre door + 2 windows", 120, [("win", 22), ("door", 60), ("win", 98)]),
        "120 classic": wall("Wall 120: door + window (classic front)", 120, [("door", 34), ("win", 86)]),
        "120 bay": wall("Wall 120: door + wide window (bay front)", 120, [("door", 26), ("wide", 82)]),
        "120 double": wall("Wall 120: two windows (side)", 120, [("win", 34), ("win", 86)]),
        "120 single": wall("Wall 120: one window (side)", 120, [("win", 60)]),
        "120 plain": wall("Wall 120: plain (rear)", 120),
        "160 front": wall("Wall 160: centre door + 2 windows", 160, [("win", 30), ("door", 80), ("win", 130)]),
        "160 picture": wall("Wall 160: wide window + 2 windows", 160, [("win", 24), ("wide", 80), ("win", 136)]),
        "160 plain": wall("Wall 160: plain (rear)", 160),
        "80 door": wall("Wall 80: door", 80, [("door", 40)]),
        "80 window": wall("Wall 80: window", 80, [("win", 40)]),
        "80 wide": wall("Wall 80: wide window", 80, [("wide", 40)]),
        "80 plain": wall("Wall 80: plain", 80),
    }

    # ---- example homes (each one is fit-checked)
    homes = []
    a = Asm("Holiday Cottage", "120 x 120 · gable roof · dormer · chimney · entry porch")
    ground(a, 120, 120)
    z = storey(a, 120, 120, 0, [W["120 classic"], W["120 double"], W["120 plain"], W["120 single"]], 1)
    zt = gable_roof(a, 120, 120, z, right="dormer")
    chimney_on(a, 120, 86, zt)
    porch(a, "entry", 4)
    homes.append(a)

    a = Asm("Main Street Porch House", "160 x 120 · cross-gable roof · extended porch")
    a.turn([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], (0, 120, 0))        # ridge runs side to side
    a.items.append((house_base(160, 120), V(-BM, -BM, -T), V(1, 0, 0), V(0, 1, 0)))
    z = storey(a, 120, 160, 0, [W["120 single"], W["160 front"], W["120 double"], W["160 plain"]])
    zt = gable_roof(a, 120, 160, z, right="cross")
    chimney_on(a, 120, 132, zt)
    porch(a, "extended", 20)
    homes.append(a)

    a = Asm("Town Library", "120 x 120 · two storeys · hip roof")
    ground(a, 120, 120)
    z = storey(a, 120, 120, 0, [W["120 centre door"], W["120 double"], W["120 plain"], W["120 double"]], 2)
    z = storey(a, 120, 120, z, [W["120 double"], W["120 double"], W["120 single"], W["120 single"]], 3)
    hip_roof(a, 120, z)
    homes.append(a)

    a = Asm("Dutch Barn Bakery", "120 x 120 · gambrel roof")
    ground(a, 120, 120)
    z = storey(a, 120, 120, 0, [W["120 bay"], W["120 single"], W["120 plain"], W["120 single"]], 4)
    gambrel_roof(a, 120, 120, z)
    homes.append(a)

    a = Asm("Corner Shop", "120 x 120 · shed roof")
    ground(a, 120, 120)
    z = storey(a, 120, 120, 0, [W["120 bay"], W["120 plain"], W["120 plain"], W["120 double"]], 5)
    shed_roof(a, 120, 120, z)
    homes.append(a)

    a = Asm("Gatehouse", "80 x 80 · steep little gable roof")
    a.items.append((house_base(80, 80), V(-BM, -BM, -T), V(1, 0, 0), V(0, 1, 0)))
    z = storey(a, 80, 80, 0, [W["80 door"], W["80 window"], W["80 plain"], W["80 window"]])
    gable_roof(a, 80, 80, z)
    homes.append(a)

    a = Asm("Tall Townhouse", "80 x 120 · two storeys · gable roof")
    a.items.append((house_base(80, 120), V(-BM, -BM, -T), V(1, 0, 0), V(0, 1, 0)))
    z = storey(a, 80, 120, 0, [W["80 door"], W["120 double"], W["80 plain"], W["120 single"]], 1)
    z = storey(a, 80, 120, z, [W["80 wide"], W["120 double"], W["80 window"], W["120 double"]], 2)
    gable_roof(a, 80, 120, z)
    homes.append(a)

    a = Asm("Dormer Bungalow", "160 x 120 · gable roof with two dormers")
    a.turn([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], (0, 120, 0))
    a.items.append((house_base(160, 120), V(-BM, -BM, -T), V(1, 0, 0), V(0, 1, 0)))
    z = storey(a, 120, 160, 0, [W["120 single"], W["160 picture"], W["120 single"], W["160 plain"]], 2)
    gable_roof(a, 120, 160, z, right="dormer", left="dormer")
    homes.append(a)

    extra = Asm("(check only) 120 x 120 with cross gable")
    ground(extra, 120, 120)
    z = storey(extra, 120, 120, 0, [W["120 plain"]] * 4)
    gable_roof(extra, 120, 120, z, right="cross")
    ok = True
    for a in homes + [extra]:
        bad = check(a)
        ntab = sum(len(p.tabs) for p, *_ in a.items)
        print(f"{a.name}: {len(a.items)} pieces, {ntab} tabs checked, {len(bad)} problems")
        for b in bad[:12]:
            print(b)
        ok = ok and not bad

    # ---- sheets
    ge120, ge80 = gable_end(120), gable_end(80)
    cf, cpm, cq = cross_gable_parts(80)
    d1, d2 = dormer_parts(False), dormer_parts(True)
    chv, chs = chimney_parts()
    ha, hb, hp = hip_parts(120)
    gm_e, gm_lo, gm_hi, _ = gambrel_parts(120, 120)
    sh = shed_parts(120, 120)
    ps_r, ps_l = porch_side()
    fen, foot = fence()
    ta, tb = tree()
    cpa, cpb = coupon()
    ov = OVERLAYS
    sheets = [
        ("00_fit_test", "Fit test (cut this first)", [cpa, cpb]),
        ("01_walls_120", "Walls, 120 mm wide", [W[k] for k in ("120 centre door", "120 classic", "120 bay", "120 double", "120 single", "120 plain")]),
        ("02_walls_160", "Walls, 160 mm wide", [W["160 front"], W["160 picture"], W["160 plain"]] + [key()] * 16),
        ("03_walls_80", "Walls, 80 mm wide", [W[k] for k in ("80 door", "80 window", "80 wide", "80 plain", "80 window", "80 plain", "80 door", "80 window", "80 plain")]),
        ("04_plates_120x120", "Plates for a 120 x 120 house", [house_base(120, 120), ceiling(120, 120), ceiling(120, 120), porch_base()]),
        ("05_plates_160x120", "Plates for a 160 x 120 house", [house_base(160, 120), ceiling(160, 120)]),
        ("06_plates_small", "Plates for 80 x 80 and 80 x 120 houses", [house_base(80, 120), ceiling(80, 120), house_base(80, 80), ceiling(80, 80), ceiling(80, 120), ceiling(80, 80)]),
        ("07_roof_gable_120x120", "Gable roof: 120 span, 120 long", [gable_panel(120, 120), gable_panel(120, 120), ge120, ge120]),
        ("08_roof_gable_120x160", "Gable roof: 120 span, 160 long", [gable_panel(120, 160), gable_panel(120, 160), ge120, ge120]),
        ("09_roof_gable_80", "Gable roofs: 80 span, 80 or 120 long", [gable_panel(80, 120), gable_panel(80, 120), gable_panel(80, 80), gable_panel(80, 80), ge80, ge80, ge80, ge80]),
        ("10_roof_cross_gable", "Cross-gable add-on (swap for one plain 160 panel)", [gable_panel(120, 160, "cross"), cf, cpm, cq, chv, chv, chs, chs, gable_panel(120, 120, "cross")]),
        ("11_roof_dormers", "Dormer add-ons (swap for plain panels)", [gable_panel(120, 160, "dormer"), gable_panel(120, 120, "dormer")] + list(d1) + list(d2)),
        ("12_roof_hip_120", "Hip (pyramid) roof for 120 x 120", [hp, hp, hp, hp, ha, hb]),
        ("13_roof_gambrel_120", "Gambrel (Dutch) roof for 120 x 120", [gm_lo, gm_lo, gm_hi, gm_hi, gm_e, gm_e]),
        ("14_roof_shed_120", "Shed (single-slope) roof for 120 x 120", [sh[3], sh[0], sh[1], sh[2]]),
        ("15_porches", "Porch modules", [porch_front("extended"), porch_roof("extended"), porch_front("entry"), porch_roof("entry"), ps_l, ps_r, ps_l, ps_r, porch_base()]),
        ("16_windows_doors", "Window and door inserts", [ov[k] for k in ("hung", "hung", "colonial", "colonial", "arched", "arched", "shutter", "shutter", "hung", "colonial", "arched", "shutter", "bay", "picture", "bay", "picture",
                                                                               "door_classic", "door_colonial", "door_glass", "door_arched", "door_screen", "door_double")]),
        ("17_trim_scenery", "Trim, steps, keys and scenery", [bargeboard(120), bargeboard(120), bargeboard(80), bargeboard(80), icicles(140), icicles(140), icicles(180), icicles(180),
                                                              fen, fen, fen] + [foot] * 6 + [ta, tb, ta, tb] + stoop("straight") + stoop("wide") + stoop("corner") + [wreath()] * 6 + [key()] * 3),
    ]
    manifest, maps = [], []
    for fname, title, parts in sheets:
        for n, placed in enumerate(pack(parts)):
            fn = fname + ("" if n == 0 else f"_{chr(97 + n)}") + ".svg"
            open(os.path.join(OUT, fn), "w").write(sheet_svg(placed))
            manifest.append({"file": fn, "title": title, "parts": [p.name for p, _, _ in placed]})
            maps.append(sheet_map(f"{fn}  ·  {title}", placed))
    json.dump({"thickness_mm": T, "fit_mm": FIT, "sheet_mm": SHEET, "sheets": manifest}, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)

    # ---- previews (rasterised by tools/render_gingerbread_kit.js)
    cells = []
    for a in homes:
        g, bb = render(a)
        cells.append((a, g, bb))
    cw, chh, cols = 330.0, 300.0, 4
    rows = math.ceil(len(cells) / cols)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cw * cols} {chh * rows + 44}" font-family="Inter,Arial,sans-serif">',
           f'<rect width="{cw * cols}" height="{chh * rows + 44}" fill="#24282c"/>',
           f'<text x="{cw * cols / 2}" y="28" text-anchor="middle" font-size="19" font-weight="800" fill="#f3e9d2" letter-spacing="2">MODULAR GINGERBREAD KIT · EIGHT HOMES FROM THE SAME PARTS</text>']
    for i, (a, g, bb) in enumerate(cells):
        ox, oy = cw * (i % cols), 44 + chh * (i // cols)
        s = min((cw - 30) / (bb[2] - bb[0]), (chh - 70) / (bb[3] - bb[1]), 1.15)
        tx = ox + cw / 2 - s * (bb[0] + bb[2]) / 2
        ty = oy + (chh - 50) - s * bb[3]
        out.append(f'<g transform="translate({tx:.1f},{ty:.1f}) scale({s:.3f})">{g}</g>')
        out.append(f'<text x="{ox + cw / 2}" y="{oy + chh - 28}" text-anchor="middle" font-size="13" font-weight="700" fill="#f3e9d2">{a.name.upper()}</text>')
        out.append(f'<text x="{ox + cw / 2}" y="{oy + chh - 12}" text-anchor="middle" font-size="9.5" fill="#b9b3a5">{a.sub}</text>')
    open(os.path.join(PREV, "kit_homes.svg"), "w").write("\n".join(out) + "</svg>")
    json.dump(maps, open(os.path.join(PREV, "sheet_maps.json"), "w"))
    print(f"{len(manifest)} sheets written to {os.path.relpath(OUT, ROOT)}")
    if not ok:
        raise SystemExit("FIT CHECK FAILED")


if __name__ == "__main__":
    main()
