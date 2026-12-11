#!/usr/bin/env python3
"""Cut files for the core gingerbread cottage (3 mm plywood, press-fit).

The same nine parts are laid out two ways, so cut one or the other:
  cottage_whole_kit_one_board.svg   the whole cottage packed close on one 600 x 300 mm board, for a single job
  cottage_sheet_1_walls.svg         300 x 300 mm sheet: front gable, back gable, two side walls
  cottage_sheet_2_roof_base.svg     300 x 300 mm sheet: two roof panels, base plate, two icicle bargeboards

Each file holds two objects and nothing else, so xTool Studio has only two things to tell apart:
  red line     cut      (outlines, window panes, slots)
  black fill   engrave  (icing piping, window frames, gumdrops, and the brick, shingle, plank
                         and cobble lines, drawn as strips LINE wide)
Studio brings a filled shape in as Engrave and a line in as Score, so the one change to make after
importing is Score -> Cut. It never has to tell one line colour from another.

The two sheets are also written to cut/scored/ with the texture left as blue score lines, which
run faster and burn finer. Those only work if Studio lists the red and the blue lines separately.

fit_test.svg is a tab and a slot with the real joint sizes, to cut from a scrap first.

Every part is built as real geometry in millimetres, y up, then flipped for SVG.
Tabs are drawn KERF wider and slots KERF narrower than nominal, so that after the
laser has burnt its kerf away they come out line-to-line.
"""
import math, os
from shapely.geometry import Polygon, LineString, Point, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely import affinity

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "gingerbread", "cut")

T = 3.0            # plywood thickness: measure the sheet and change this if it is not 3.0
KERF = 0.15        # width the laser burns away: raise for a tighter fit, lower for a looser one
W, D, H = 120.0, 95.0, 60.0          # footprint across the gable, footprint along the side, wall height to the eave
PITCH = math.radians(45)
RISE = W / 2 * math.tan(PITCH)       # eave to ridge
RAKE = W / 2 / math.cos(PITCH)       # length of each sloping gable edge
OV_END, OV_EAVE = 9.0, 10.0          # roof overhang past the gables / past the side walls
ROOF_L, ROOF_S = D + 2 * OV_END, (W / 2 + OV_EAVE) / math.cos(PITCH)
FINGERS = ((12, 24), (36, 48))       # corner joints: the gables are notched here, the side walls everywhere else
GABLE_FEET = ((25, 40), (80, 95))    # tabs into the base plate, measured along each wall
SIDE_FEET = ((20, 35), (60, 75))
RAKE_TABS = ((18, 33), (52, 67))     # tabs into the roof, measured down each sloping edge from the ridge
PLATE_W, PLATE_D, PLATE_X, PLATE_Y = W + 36, D + 48, 18.0, 30.0   # base plate and where the house sits on it
SHEET = 300.0
BOARD = (600.0, 300.0)               # the one board that takes the whole cottage in a single job: it fits a 615 x 320 mm bed
MARGIN, SNUG = 6.0, 3.0              # bare wood kept all round that board, and between two parts on it
LINE = 0.4         # width of an engraved texture line (brick, shingles, planks, cobbles)
GAP = 0.8          # bare wood kept between a texture line and the solid engraving beside it
COURSE, BRICK = 4.6, 13.0            # brick course height and brick length
BRICK_Y0, BRICK_N = 3 * COURSE, 8    # brickwork starts above the gumdrop skirting and stops under the icing swags
k2 = KERF / 2


# ------------------------------------------------------------------ small geometry helpers
def arc(cx, cy, rx, ry, a0, a1, n=14):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def quad(p0, c, p1, n=10):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1])
            for t in (i / n for i in range(n + 1))]


def lines_of(geom):
    if geom.is_empty:
        return []
    if isinstance(geom, LineString):
        return [geom]
    return [g for g in getattr(geom, "geoms", []) for g in lines_of(g)]


def polys_of(geom):
    if geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    return [g for g in getattr(geom, "geoms", []) for g in polys_of(g)]


class Part:
    """cut: the outline with its holes.  engrave: solid shapes.  lines: texture drawn as centre lines."""

    def __init__(self, name, outline):
        self.name, self.cut, self.lines, self.whole, self.engrave = name, outline, [], [], []

    def finish(self, keep_clear=None, face=None):
        """Trim the texture lines and the solid engraving so they stay on the wood and off each other.
        face is the part of the panel that shows; texture is kept off the tabs and feet outside it."""
        body = self.cut
        ink = unary_union(self.engrave).intersection(body.buffer(-0.3)) if self.engrave else Polygon()
        clear = body.buffer(-1.0).difference(ink.buffer(GAP))
        if face is not None:
            clear = clear.intersection(face.buffer(-1.0))
        if keep_clear is not None:
            clear = clear.difference(keep_clear)
        self.lines = [l for g in self.lines for l in lines_of(g.intersection(clear)) if l.length > 3.0] \
            + [l for l in self.whole if clear.covers(l)]                 # a brick joint is kept whole or not at all
        self.whole = []
        self.engrave = polys_of(ink)
        return self

    def moved(self, dx, dy, rot=0):
        out = Part(self.name, None)
        f = lambda g: affinity.translate(affinity.rotate(g, rot, origin=(0, 0)), dx, dy)
        out.cut, out.lines, out.engrave = f(self.cut), [f(g) for g in self.lines], [f(g) for g in self.engrave]
        return out


# ------------------------------------------------------------------ decoration
def stroke(points, width):
    return LineString(points).buffer(width / 2, cap_style=1, join_style=1)


def swag(x0, x1, y, sag=6.0):
    """Piped icing swags with a bead where they meet."""
    n = max(2, round((x1 - x0) / 14)); st = (x1 - x0) / n
    pts = []
    for i in range(n):
        pts += quad((x0 + st * i, y), (x0 + st * (i + 0.5), y - sag), (x0 + st * (i + 1), y))
    return [stroke(pts, 1.1)] + [Point(x0 + st * i, y).buffer(1.4) for i in range(n + 1)]


def skirting(x0, x1, y):
    """A piped wave over a row of gumdrops along the foot of a wall."""
    n = max(2, round((x1 - x0) / 9)); st = (x1 - x0) / n
    wave = []
    for i in range(n):
        wave += quad((x0 + st * i, y + 8.2), (x0 + st * (i + 0.25), y + 10.8), (x0 + st * (i + 0.5), y + 8.2))
        wave += quad((x0 + st * (i + 0.5), y + 8.2), (x0 + st * (i + 0.75), y + 5.6), (x0 + st * (i + 1), y + 8.2))
    out = [stroke(wave, 1.1)]
    for i in range(n):
        drop = Polygon(arc(x0 + st * (i + 0.5), y + 0.8, 2.5, 3.6, 0, math.pi))
        out.append(drop if i % 2 else drop.difference(drop.buffer(-0.7)))      # alternate solid and outlined
    return out


def brick(x0, x1, y0, courses):
    """Returns (course lines, joints). The joints come back separately because half a joint looks like a stray mark."""
    rows, joints = [], []
    for k in range(courses + 1):
        y = y0 + k * COURSE
        rows.append(LineString([(x0, y), (x1, y)]))
        if k < courses:
            x = x0 + (BRICK / 2 if k % 2 else 0)
            while x < x1:
                joints.append(LineString([(x, y), (x, y + COURSE)]))
                x += BRICK
    return rows, joints


def scales(x0, x1, y0, y1, sw=7.0, row=4.4):
    """Fish-scale shingles: rows of little arcs, every other row shifted half a scale. The lowest row sits whole on y0."""
    out, y, k = [], y0 + sw / 2, 0
    while y - sw / 2 < y1:
        x = x0 - sw / 2 * (k % 2)
        pts = []
        while x < x1 + sw:
            pts += arc(x + sw / 2, y, sw / 2, sw / 2, math.pi, 2 * math.pi, 8)
            x += sw
        out.append(LineString(pts))
        y += row; k += 1
    return out


def window(shape, bars, sill_w):
    """Returns (holes to cut, engraving) for a window: glass panes between glazing bars, an icing frame, a snowy sill."""
    panes = polys_of(shape.difference(unary_union(bars)))
    x0, y0, x1, y1 = shape.bounds
    cx = (x0 + x1) / 2
    frame = shape.buffer(2.4, join_style=1).difference(shape.buffer(0.45))
    snow = [(cx - sill_w / 2, y0 - 5.4), (cx + sill_w / 2, y0 - 5.4)] \
        + quad((cx + sill_w / 2, y0 - 3.4), (cx + sill_w * 0.3, y0 - 0.6), (cx + sill_w * 0.1, y0 - 2.7))[:-1] \
        + quad((cx + sill_w * 0.1, y0 - 2.7), (cx - sill_w * 0.12, y0 - 0.9), (cx - sill_w * 0.3, y0 - 2.6))[:-1] \
        + quad((cx - sill_w * 0.3, y0 - 2.6), (cx - sill_w * 0.42, y0 - 1.6), (cx - sill_w / 2, y0 - 3.4))
    return panes, [frame, Polygon(snow)]


def arch_window(cx, cy, w, h):
    y0, ys = cy - h / 2, cy + h / 2 - w / 2
    shape = Polygon([(cx - w / 2, y0), (cx + w / 2, y0)] + arc(cx, ys, w / 2, w / 2, 0, math.pi))
    return window(shape, [box(cx - 1.2, y0, cx + 1.2, cy + h / 2), box(cx - w / 2, ys - 1.2, cx + w / 2, ys + 1.2)], w + 7)


def square_window(cx, cy, w):
    shape = box(cx - w / 2, cy - w / 2, cx + w / 2, cy + w / 2)
    return window(shape, [box(cx - 1.2, cy - w / 2, cx + 1.2, cy + w / 2), box(cx - w / 2, cy - 1.2, cx + w / 2, cy + 1.2)], w + 7)


def round_window(cx, cy, r):
    shape = Point(cx, cy).buffer(r, 32)
    panes, ink = window(shape, [box(cx - 1.2, cy - r, cx + 1.2, cy + r), box(cx - r, cy - 1.2, cx + r, cy + 1.2)], 2 * r + 5)
    ink += [Point(cx + (r + 5.4) * math.cos(a), cy + (r + 5.4) * math.sin(a)).buffer(0.9) for a in [i * math.tau / 16 for i in range(16)]
            if math.sin(a) > -0.75]
    return panes, ink


def heart(cx, cy, s):
    pts = [(cx + s * 0.9 * math.sin(t) ** 3, cy + s * (0.72 * math.cos(t) - 0.28 * math.cos(2 * t) - 0.11 * math.cos(3 * t) - 0.06 * math.cos(4 * t)))
           for t in [i * math.tau / 40 for i in range(40)]]
    return Polygon(pts)


# ------------------------------------------------------------------ parts
def gable(front):
    face = Polygon([(0, 0), (W, 0), (W, H), (W / 2, H + RISE), (0, H)])
    body = face
    for a, b in FINGERS:                                               # corner notches
        body = body.difference(box(-1, a + k2, T, b - k2)).difference(box(W - T, a + k2, W + 1, b - k2))
    for a, b in GABLE_FEET:                                            # feet into the base plate
        body = body.union(box(a - k2, -T, b + k2, 0.01))
    apex = (W / 2, H + RISE)
    for side in (-1, 1):                                               # tabs up through the roof
        dx, dy = side * math.cos(PITCH), -math.sin(PITCH)              # down the sloping edge
        nx, ny = side * math.sin(PITCH), math.cos(PITCH)               # out of it
        for a, b in RAKE_TABS:
            a, b = a - k2, b + k2
            body = body.union(Polygon([(apex[0] + dx * a - nx * 0.01, apex[1] + dy * a - ny * 0.01), (apex[0] + dx * a + nx * T, apex[1] + dy * a + ny * T),
                                       (apex[0] + dx * b + nx * T, apex[1] + dy * b + ny * T), (apex[0] + dx * b - nx * 0.01, apex[1] + dy * b - ny * 0.01)]))
    p = Part("front gable" if front else "back gable", body)
    holes, ink = [], []
    quiet = []                                                         # areas the brickwork must stay out of
    if front:
        for cx in (25, 95):
            h, i = arch_window(cx, 32, 18, 28); holes += h; ink += i
        dw, dh = 24.0, 42.0
        door = Polygon([(W / 2 - dw / 2, 0), (W / 2 + dw / 2, 0)] + arc(W / 2, dh - dw / 2, dw / 2, dw / 2, 0, math.pi))
        ink += [door.buffer(3.2, join_style=1).difference(door.buffer(1.1)).intersection(box(0, 2.6, W, H)),      # icing arch
                box(W / 2 - dw / 2 - 5, 0.3, W / 2 + dw / 2 + 5, 2.6),                                           # doorstep
                Point(W / 2 + dw * 0.3, dh * 0.42).buffer(1.5), heart(W / 2, dh * 0.74, 3.4)]
        for y in (dh * 0.22, dh * 0.6):                                                                          # strap hinges
            ink.append(stroke([(W / 2 - dw / 2 + 0.6, y), (W / 2 - dw / 2 + dw * 0.42, y)], 1.0))
        quiet.append(door.buffer(3.6))
        ink.append(Point(W / 2, H + RISE - 38).buffer(7).difference(Point(W / 2, H + RISE - 38).buffer(4.2)))    # wreath ring
        quiet.append(Point(W / 2, H + RISE - 38).buffer(7))                                                     # no shingles showing through it
    else:
        h, i = round_window(W / 2, 34, 13); holes += h; ink += i
        ink.append(heart(W / 2, H + RISE - 36, 6))
    foot = skirting(7, W - 7, 0)
    if front:                                                          # the skirting stops either side of the door
        gap = door.buffer(4.2)
        foot = [foot[0].difference(gap).buffer(-0.4).buffer(0.4)] + [g for g in foot[1:] if not g.intersects(gap)]      # wave ends rounded off
    ink += swag(7, W - 7, H - 2.4) + foot
    p.cut = body.difference(unary_union(holes))
    p.engrave = ink
    rows, p.whole = brick(0, W, BRICK_Y0, BRICK_N)
    p.lines += rows + [LineString([(0, H), (W, H)])] + scales(0, W, H + 1.6, H + RISE)
    glass = unary_union(holes).buffer(3.0)
    joints = unary_union([box(-1, 0, T + 1.2, H), box(W - T - 1.2, 0, W + 1, H)])
    keep = unary_union([glass, joints] + quiet)
    p.finish(keep, face)
    if front:                                                          # the door keeps its own outline and planks
        extra = [LineString(door.exterior.coords).intersection(box(0, 0.3, W, H))] + \
                [LineString([(W / 2 - dw / 2 + dw * i / 4, 3.2), (W / 2 - dw / 2 + dw * i / 4, dh - dw * 0.42)]) for i in (1, 2, 3)]
        inkb = unary_union(p.engrave).buffer(GAP)
        p.lines += [l for g in extra for l in lines_of(g.difference(inkb)) if l.length > 3.0]
    return p


def side_wall():
    face = box(0, 0, D, H)
    body = face
    notches = [(0, FINGERS[0][0])] + [(FINGERS[i][1], FINGERS[i + 1][0]) for i in range(len(FINGERS) - 1)] + [(FINGERS[-1][1], H)]
    for a, b in notches:
        lo, hi = (a - 1 if a == 0 else a + k2), (b + 1 if b == H else b - k2)
        body = body.difference(box(-1, lo, T, hi)).difference(box(D - T, lo, D + 1, hi))
    for a, b in SIDE_FEET:
        body = body.union(box(a - k2, -T, b + k2, 0.01))
    p = Part("side wall", body)
    holes, ink = [], []
    for cx in (28, 67):
        h, i = square_window(cx, 32, 20); holes += h; ink += i
    ink += swag(8, D - 8, H - 2.6, 5.5) + skirting(8, D - 8, 0)
    p.cut = body.difference(unary_union(holes))
    p.engrave = ink
    p.lines, p.whole = brick(0, D, BRICK_Y0, BRICK_N)
    return p.finish(unary_union([unary_union(holes).buffer(3.0), box(-1, 0, T + 1.2, H), box(D - T - 1.2, 0, D + 1, H)]), face)


def roof():
    """Ridge edge at y = ROOF_S, eave at y = 0 with a scalloped edge hanging below it."""
    n = max(1, round(ROOF_L / 9)); sw = ROOF_L / n
    pts = [(0, ROOF_S), (ROOF_L, ROOF_S), (ROOF_L, 0)]
    for i in range(n):
        pts += arc(ROOF_L - sw * (i + 0.5), 0, sw / 2, sw / 2, 0, -math.pi, 10)[1:]
    body = Polygon(pts)
    slots = []
    for u in (OV_END, ROOF_L - OV_END - T):                           # one row of slots over each gable
        for a, b in RAKE_TABS:
            slots.append(box(u + k2, ROOF_S - b + k2, u + T - k2, ROOF_S - a - k2))
    p = Part("roof panel", body.difference(unary_union(slots)))
    y, k = ROOF_S - 9.0, 0
    while y > 2:
        x = -sw / 2 * (k % 2)
        row = []
        while x < ROOF_L + sw:
            row += arc(x + sw / 2, y, sw / 2, sw * 0.42, math.pi, 2 * math.pi, 8)
            x += sw
        p.lines.append(LineString(row))
        if k % 2 == 0:
            p.engrave += [Point(sw * (i + 0.5), y + 3.6).buffer(0.95) for i in range(n)]      # candy buttons
        y -= 9; k += 1
    nr = max(2, round(ROOF_L / 11)); rs = ROOF_L / nr                 # icing along the ridge
    cap = [(0, ROOF_S), (ROOF_L, ROOF_S), (ROOF_L, ROOF_S - 4.2)]
    for i in range(nr):
        x1 = ROOF_L - rs * i
        cap += quad((x1, ROOF_S - 4.2), (x1 - rs / 4, ROOF_S - 7.6), (x1 - rs / 2, ROOF_S - 4.8))[1:]
        cap += quad((x1 - rs / 2, ROOF_S - 4.8), (x1 - rs * 0.75, ROOF_S - 2.2), (x1 - rs, ROOF_S - 4.2))[1:]
    p.engrave.append(Polygon(cap))
    return p.finish(unary_union(slots).buffer(1.2))


def base_plate():
    body = box(0, 0, PLATE_W, PLATE_D).buffer(-8).buffer(8, resolution=12)
    slots = []
    for y in (PLATE_Y, PLATE_Y + D - T):
        slots += [box(PLATE_X + a + k2, y + k2, PLATE_X + b - k2, y + T - k2) for a, b in GABLE_FEET]
    for x in (PLATE_X, PLATE_X + W - T):
        slots += [box(x + k2, PLATE_Y + a + k2, x + T - k2, PLATE_Y + b - k2) for a, b in SIDE_FEET]
    light = Point(PLATE_X + W / 2, PLATE_Y + D / 2).buffer(20, 48)     # room for a battery tea light
    p = Part("base plate", body.difference(unary_union(slots + [light])))
    y, k = 7.0, 0
    while y < PLATE_Y - 4:                                             # cobbled path to the door
        for dx in ((-8.5, 0, 8.5) if k % 2 else (-4.2, 4.2)):
            p.lines.append(LineString(arc(PLATE_X + W / 2 + dx, y, 3.6, 2.5, 0, math.tau, 20)))
        y += 6.2; k += 1
    for i in range(14):                                                # a scatter of snowflakes
        fx, fy = 12 + (i * 53.7) % (PLATE_W - 24), 8 + (i * 31.3 + (i % 3) * 17) % 16
        if abs(fx - PLATE_X - W / 2) > 17:
            p.lines += [LineString([(fx + 2.4 * math.cos(a), fy + 2.4 * math.sin(a)), (fx - 2.4 * math.cos(a), fy - 2.4 * math.sin(a))]) for a in (0, math.pi / 3, 2 * math.pi / 3)]
    return p.finish(unary_union(slots).buffer(1.5))


def bargeboard(t=8.5):
    """Icicle trim that glues flat onto a gable, tucked up under the roof overhang."""
    tan = math.tan(PITCH); hb = W / 2 * tan
    low = lambda x: hb - abs(x - W / 2) * tan - t                      # lower edge of the band before the drips
    pts = [(0, 0), (W / 2, hb), (W, 0), (W, low(W))]
    n = 7; s = W / 2 / n
    lens = (7, 12, 5, 10, 6, 13)
    for half in (1, -1):
        for i in range(n):
            xa = W - i * s if half == 1 else W / 2 - i * s
            xb = xa - s; xm = (xa + xb) / 2; ym = low(xm); ln = lens[(i + (0 if half == 1 else 2)) % 6]
            pts += quad(pts[-1], (xm + s * 0.12, ym - ln * 0.25), (xm, ym - ln))[1:]
            pts += quad((xm, ym - ln), (xm - s * 0.12, ym - ln * 0.25), (xb, low(xb)))[1:]
    return Part("icicle bargeboard", Polygon(pts).buffer(0))


# ------------------------------------------------------------------ output
# Every path carries its own colours, both as attributes and as a style, so nothing depends on a parent group.
PAINT = {"engrave": 'fill="#000000" fill-rule="evenodd" stroke="none" style="fill:#000000;fill-rule:evenodd;stroke:none"',
         "score": 'fill="none" stroke="#0000ff" stroke-width="0.1" style="fill:none;stroke:#0000ff;stroke-width:0.1"',
         "cut": 'fill="none" stroke="#ff0000" stroke-width="0.1" style="fill:none;stroke:#ff0000;stroke-width:0.1"'}


def trail(coords, top, close=True):
    return "M" + "L".join(f"{x:.3f},{top - y:.3f}" for x, y in coords) + ("Z" if close else "")


def outlines(geom, top):
    """Cut lines for a part: holes first, then the outline that frees it from the sheet."""
    return "".join("".join(trail(r.coords[:-1], top) for r in poly.interiors) + trail(poly.exterior.coords[:-1], top) for poly in polys_of(geom))


def filled(shapes, top):
    """One welded shape with no overlaps. Outer rings run one way and holes the other, so a hole stays a hole
    whichever fill rule the importer uses. Slivers too small to engrave are dropped."""
    d, welded = "", unary_union(shapes).simplify(0.004)
    for poly in polys_of(welded):
        if poly.area < 0.05:
            continue
        poly = orient(Polygon(poly.exterior, [r for r in poly.interiors if Polygon(r).area > 0.03]), 1.0)
        d += trail(poly.exterior.coords[:-1], top) + "".join(trail(r.coords[:-1], top) for r in poly.interiors)
    return d, welded


def write_svg(file, width, height, layers):
    """layers: (kind, path data) in the order they should be run. One path per kind, nothing else in the file."""
    os.makedirs(os.path.dirname(file), exist_ok=True)
    body = "".join(f'<path id="{kind}" {PAINT[kind]} d="{d}"/>\n' for kind, d in layers if d)
    open(file, "w").write('<?xml version="1.0" encoding="UTF-8"?>\n'
                          f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="{width:g}mm" height="{height:g}mm" viewBox="0 0 {width:g} {height:g}">\n'
                          + body + "</svg>\n")


def write_sheet(name, placed, wide=SHEET, tall=SHEET, margin=3.0, apart=2.5, scored=True):
    """One file for a sheet `wide` x `tall`: every part at least `margin` in from its edges and `apart` from the next part."""
    for p in placed:
        x0, y0, x1, y1 = p.cut.bounds
        assert min(x0, y0, wide - x1, tall - y1) >= margin - 1e-6, (p.name, p.cut.bounds)
    near = min(a.cut.distance(b.cut) for i, a in enumerate(placed) for b in placed[i + 1:])
    assert near >= apart - 1e-6, f"two parts are only {near:.2f} mm apart"
    wood = unary_union([p.cut for p in placed])
    cut = "".join(outlines(p.cut, tall) for p in placed)
    solid = [g for p in placed for g in p.engrave]
    lines = [l for p in placed for l in p.lines]
    strips = [l.buffer(LINE / 2, cap_style=2, join_style=1, resolution=4) for l in lines]      # square ends, rounded bends
    both, burnt = filled(solid + strips, tall)
    assert burnt.difference(wood.buffer(-0.25)).area < 1e-6, "engraving runs off the wood"
    write_svg(os.path.join(OUT, name), wide, tall, [("engrave", both), ("cut", cut)])
    if scored:
        write_svg(os.path.join(OUT, "scored", name.replace(".svg", "_scored.svg")), wide, tall,
                  [("engrave", filled(solid, tall)[0]), ("score", "".join(trail(l.coords, tall, False) for l in lines)), ("cut", cut)])
    x0, y0, x1, y1 = wood.bounds
    print(f"{name}: {len(placed)} parts, {len(lines)} texture lines, engraved area {burnt.area:.0f} mm2, "
          f"design measures {x1 - x0:.1f} x {y1 - y0:.1f} mm, parts {near:.1f} mm apart or more")


def nest(top, base, gap):
    """`top`, centred over `base` and lowered until the two are `gap` apart: a bargeboard fits over the peak of a gable."""
    tx0, ty0, tx1, ty1 = top.cut.bounds
    bx0, by0, bx1, by1 = base.cut.bounds
    dx = (bx0 + bx1 - tx0 - tx1) / 2
    clear = lambda dy: affinity.translate(top.cut, dx, dy).distance(base.cut) >= gap
    hi = by1 + gap - ty0                                               # this high, the two bounding boxes are `gap` apart
    while hi - 0.5 > by0 - ty0 and clear(hi - 0.5):
        hi -= 0.5
    lo = hi - 0.5
    for _ in range(24):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if clear(mid) else (mid, hi)
    return top.moved(dx, hi)


def one_board():
    """The whole cottage packed close on one board, for a single job, in three columns as tall as the board allows:
    the base plate over the two side walls, then each gable with a bargeboard over its peak (the shape the
    bargeboard was drawn to fit) and a roof panel under it. The design stops short of the end of the board."""
    tall = BOARD[1] - 2 * MARGIN
    bounds = lambda parts: unary_union([p.cut for p in parts]).bounds
    size = lambda parts: (bounds(parts)[2] - bounds(parts)[0], bounds(parts)[3] - bounds(parts)[1])

    def column(x, groups):
        """Groups of parts one above the other: the first against the top margin, the last against the bottom one, equal
        spaces between them, and each centred on the column. Returns (the parts placed, the width of the column)."""
        sizes = [size(g) for g in groups]
        width = max(w for w, _ in sizes)
        space = (tall - sum(h for _, h in sizes)) / (len(groups) - 1)
        assert space >= SNUG - 1e-9, "a column is too tall for the board"
        out, y = [], BOARD[1] - MARGIN
        for g, (w, h) in zip(groups, sizes):
            x0, y0 = bounds(g)[:2]
            out += [p.moved(x + (width - w) / 2 - x0, y - h - y0) for p in g]
            y -= h + space
        return out, width

    side, r, b, plate = side_wall(), roof(), bargeboard(), base_plate()
    turned = plate.moved(0, 0, 90)                                     # a quarter turn makes the first column narrower,
    if size([turned])[1] + 2 * (size([side])[1] + SNUG) <= tall + 1e-9:        # if the side walls still fit under the plate
        plate = turned
    placed, x = [], MARGIN
    for groups in [[[plate], [side], [side]]] + [[[g, nest(b, g, SNUG)], [r]] for g in (gable(True), gable(False))]:
        col, width = column(x, groups)
        placed += col
        x += width + SNUG
    assert x - SNUG <= BOARD[0] - MARGIN + 1e-9, "the cottage has outgrown the board"
    return placed


def write_fit_test():
    """A tab and a slot the same size as the wall feet and the base-plate slots, on two scraps."""
    a, b, top = 12.5, 27.5, 52.0
    tab = box(0, 0, 40, 16).union(box(a - k2, -T, b + k2, 0.01))
    slot = box(0, 0, 40, 20).difference(box(a + k2, 8.5 + k2, b - k2, 8.5 + T - k2))
    for (fa, fb) in GABLE_FEET + SIDE_FEET:                            # the real feet are the same 15 mm
        assert abs((fb - fa) - (b - a)) < 1e-9
    placed = [affinity.translate(tab, 5, 8), affinity.translate(slot, 5, 28)]
    write_svg(os.path.join(OUT, "fit_test.svg"), 50, top, [("cut", "".join(outlines(g, top) for g in placed))])
    print(f"fit_test.svg: tab {b - a + KERF:.2f} mm into a slot {b - a - KERF:.2f} x {T - KERF:.2f} mm")


def check_fit():
    """The joints share their numbers, but prove it anyway: every tab must have a slot or notch in the same place."""
    g, s = gable(True), side_wall()
    for a, b in FINGERS:                                               # a gable notch is where a side wall finger is
        mid = (a + b) / 2
        assert not g.cut.contains(Point(T / 2, mid)) and s.cut.contains(Point(T / 2, mid))
    for z in (FINGERS[0][0] / 2, (FINGERS[0][1] + FINGERS[1][0]) / 2, (FINGERS[-1][1] + H) / 2):
        assert g.cut.contains(Point(T / 2, z)) and not s.cut.contains(Point(T / 2, z))
    plate, r = base_plate(), roof()
    for a, b in GABLE_FEET:
        assert g.cut.contains(Point((a + b) / 2, -T / 2))
        for y in (PLATE_Y + T / 2, PLATE_Y + D - T / 2):
            assert not plate.cut.contains(Point(PLATE_X + (a + b) / 2, y))
    for a, b in SIDE_FEET:
        assert s.cut.contains(Point((a + b) / 2, -T / 2))
        for x in (PLATE_X + T / 2, PLATE_X + W - T / 2):
            assert not plate.cut.contains(Point(x, PLATE_Y + (a + b) / 2))
    apex = (W / 2, H + RISE)
    for a, b in RAKE_TABS:                                             # roof tabs: same distance from the ridge on both parts
        m = (a + b) / 2
        assert g.cut.contains(Point(apex[0] - math.cos(PITCH) * m - math.sin(PITCH) * T / 2, apex[1] - math.sin(PITCH) * m + math.cos(PITCH) * T / 2))
        for u in (OV_END + T / 2, ROOF_L - OV_END - T / 2):
            assert not r.cut.contains(Point(u, ROOF_S - m))
    assert RAKE_TABS[-1][1] < RAKE and ROOF_S > RAKE
    print("joint check passed: corner fingers, base-plate feet and roof tabs all line up")


def main():
    check_fit()
    front, back, side = gable(True), gable(False), side_wall()
    write_sheet("cottage_sheet_1_walls.svg", [front.moved(8, 172), back.moved(138, 172), side.moved(8, 100), side.moved(113, 100)])
    r, b = roof(), bargeboard()
    write_sheet("cottage_sheet_2_roof_base.svg", [r.moved(8, 188), r.moved(131, 188), base_plate().moved(8, 8),
                                                  b.moved(172, 30), b.moved(172, 60)])
    write_sheet("cottage_whole_kit_one_board.svg", one_board(), *BOARD, margin=MARGIN, apart=SNUG, scored=False)
    write_fit_test()


if __name__ == "__main__":
    main()
