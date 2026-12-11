#!/usr/bin/env python3
"""Mini gingerbread cottage with plug-in decorations (3 mm plywood).

The house is two thirds the size of the core cottage (80 x 64 mm on the ground, about 92 mm to the top
of the ridge rail) and keeps the 40 mm tea-light hole. What is new is that decorations plug in and swap:

  yard slots    26 slots, 8 x 3 mm, in the base plate. Anything with a yard tab stands in any of them.
  ridge notches 3 notches in the rail that runs along the roof ridge. Roof ornaments straddle the rail.
  rail ends     the rail pokes out past the roof at each end. Hanging ornaments have a hole that slips on.
  wall slits    4 slits in the side walls. Brackets hook in and hang by their own weight.

Writes into gingerbread/mini/:
  mini_sheet_1_*.svg, mini_sheet_2_*.svg   the kit on two 300 x 300 mm sheets
  mini_whole_kit_one_board.svg             the same parts packed close on one 600 x 300 mm board, for a single job
  mini_fit_test.svg                        the three kinds of fit in the kit on a strip, with a test piece, to cut from scrap first
  singles/                                 every decoration as a file of its own
Each file holds the same two objects as the cottage files: red line = cut, black fill = engrave.

T and KERF are shared with make_gingerbread_cottage.py: change them there and both kits follow.
Everything is drawn in millimetres, y up, and flipped when the SVG is written.

    python3 make_gingerbread_mini.py                 cut files only
    python3 make_gingerbread_mini.py --previews DIR  also write the preview drawings (SVG) into DIR
"""
import itertools, math, os, re, sys
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely import affinity

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_gingerbread_cottage import (T, KERF, LINE, GAP, k2, Part, arc, quad, lines_of, polys_of, stroke, heart,   # noqa: E402
                                      scales, filled, outlines, write_svg)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "gingerbread", "mini")
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
SHEET = 300.0

# ------------------------------------------------------------------ the house
W, D, H = 80.0, 64.0, 42.0           # across the gable, along the side, wall height to the eave
C45 = math.cos(math.radians(45))     # the roof pitch is 45 degrees
RISE = W / 2
APEX = H + RISE                      # where the two roof slopes would meet
HALF = T / 2                         # half the thickness of the ridge rail
SET = (HALF + 0.1) / C45             # the rail stands between the roof panels, so each panel starts this far down the slope
OV_END, OV_EAVE = 4.0, 8.0           # roof overhang past the gables / past the side walls
ROOF_L = D + 2 * OV_END
ROOF_S = (W / 2 + OV_EAVE) / C45 - SET
FINGERS = ((8, 17), (25, 34))        # corner joints: the gables are notched here, the side walls everywhere else
GABLE_FEET = ((14, 24), (56, 66))    # tabs into the base plate, measured along each wall
SIDE_FEET = ((10, 20), (44, 54))
RAKE_TABS = ((13, 23), (36, 46))     # tabs into the roof, measured down each sloping edge from the apex
COURSE, BRICK = 3.6, 10.0
BRICK_Y0, BRICK_N = 9.4, 7           # brickwork sits between the gumdrop skirting and the icing swags
PLATE_W, PLATE_D, PX, PY = 156.0, 108.0, 38.0, 30.0   # base plate, and where the house stands on it
CX = PX + W / 2
LIGHT = 20.0                         # radius of the tea-light hole

# ------------------------------------------------------------------ the four kinds of mount
EASE = 0.1                           # decorations are a light push fit so they swap: their slots are this much looser than a press fit
TAB = 8.0                            # yard: every yard decoration stands on one or two tabs this wide
YARD = {"front row A": [(CX + d, 6.0) for d in (-64, -48, -32, -16, 16, 32, 48, 64)],        # 16 mm apart, so a two-tab fence fits any neighbours
        "front row B": [(CX + d, 15.0) for d in (-56, -40, -24, 24, 40, 56)],
        "by the door": [(CX + d, 24.5) for d in (-14, 14)],
        "left side": [(13.0, PY + y) for y in (20, 32, 44)],
        "right side": [(PLATE_W - 13.0, PY + y) for y in (20, 32, 44)],
        "back row": [(x, PY + D + 8.0) for x in (13.0, 34.0, PLATE_W - 34.0, PLATE_W - 13.0)]}
N_YARD = sum(len(row) for row in YARD.values())
ROOF_OUT = T / C45                   # ridge: the roof's outer face is this far above the line of the gable edge
ROOF_TOP = T * C45 - HALF - 0.1      # top corner of each roof panel, measured up from the apex
RAIL_GRIP = 8.0                      # the rail drops this far into a slot in each gable peak, which holds it upright
KEEL = RAIL_GRIP + 2.5               # between the gables it hangs a little lower, which stops it sliding along the ridge
CREST = 9.0                          # how far the rail stands above the roof
RAIL_TOP = ROOF_TOP + CREST
RIDER_DEPTH = 6.0                    # depth of each notch; a roof ornament is solid above it and straddles the rail below
RIDER_SEAT = RAIL_TOP - RIDER_DEPTH
RIDER_AT = (14.0, 32.0, 50.0)        # where the three notches are, measured back from the front wall
HOIST = 9.5                          # rail ends: how far the rail pokes out past the roof at each end
HOIST_TOP, HOIST_DROP = 5.0, 2.5     # top of that stub above the apex, and the notch a hanging ornament drops into
HOIST_IN = 3.0                       # that notch starts this far from the tip
EYE_W, EYE_H = T + 0.15, HOIST_TOP + HALF + 0.4       # the hole in a hanging ornament
EYE_TOP = HOIST_TOP - HOIST_DROP     # where the top of that hole comes to rest
LOOP_BOT = EYE_TOP - EYE_H - 3.4     # bottom of the tab around the hole
HANG_LOW = -35.6                     # a hanging ornament stays above this, clear of the arch and the porch by the door
HOOK_Z0, HOOK_H = 17.0, 8.0          # wall slits: bottom of each slit above the base plate, and its height
HOOK_U = (9.0, D - 9.0)              # where the slits are along each side wall
HOOK_NECK, HOOK_DROP, HOOK_T = 4.8, 2.6, 2.8
HOOK_GAP = T - KERF + EASE + 0.05    # the wall sits in this gap between a bracket's hook and its back
BACK = (HOOK_Z0 - 11.0, HOOK_Z0 + 9.5)                # the strip of a bracket that bears on the wall


# ------------------------------------------------------------------ small drawing helpers
def C(x, y, r):
    return Point(x, y).buffer(r, 24)


def E(x, y, rx, ry, rot=0.0):
    g = Polygon(arc(x, y, rx, ry, 0, math.tau, 48)[:-1])
    return affinity.rotate(g, rot, origin=(x, y)) if rot else g


def R(x0, y0, x1, y1, r=0.0):
    b = box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    return b.buffer(-r).buffer(r, 8) if r else b


def P(*pts):
    return Polygon(pts)


def U(*shapes):
    return unary_union([s for s in shapes if s is not None and not s.is_empty])


def soft(g, r=0.5):
    """Round every corner, inside and out."""
    return g.buffer(r, 8).buffer(-2 * r, 8).buffer(r, 8)


def flip(g, x=0.0):
    return affinity.scale(g, xfact=-1, yfact=1, origin=(x, 0))


def ln(pts, w=0.5):
    """A thin engraved stroke."""
    return stroke(list(pts), w)


def loop(shape, w=0.5):
    """The outline of a shape as an engraved stroke."""
    return ln(shape.exterior.coords, w)


def spline(pts, closed=True, n=6):
    """A soft line through a handful of points (Catmull-Rom)."""
    m, out = len(pts), []
    for i in range(m if closed else m - 1):
        if closed:
            p0, p1, p2, p3 = pts[(i - 1) % m], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        else:
            p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, m - 1)]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    if not closed:
        out.append(tuple(pts[-1]))
    return out


def blob(*pts):
    return Polygon(spline(list(pts))).buffer(0)


def curve(*pts):
    return spline(list(pts), closed=False)


def wig(p0, p1, amp, waves):
    """A wavy line of piped icing from p0 to p1."""
    length = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    ux, uy = (p1[0] - p0[0]) / length, (p1[1] - p0[1]) / length
    n = waves * 12
    return [(p0[0] + ux * length * i / n - uy * amp * math.sin(i / n * waves * math.tau),
             p0[1] + uy * length * i / n + ux * amp * math.sin(i / n * waves * math.tau)) for i in range(n + 1)]


def star(x, y, big, small, n=5, rot=90.0):
    return Polygon([(x + (big if i % 2 == 0 else small) * math.cos(math.radians(rot) + i * math.pi / n),
                     y + (big if i % 2 == 0 else small) * math.sin(math.radians(rot) + i * math.pi / n)) for i in range(2 * n)])


def leaf(x, y, length, width, rot=0.0):
    """A pointed leaf that starts at (x, y) and points along rot."""
    pts = quad((0, 0), (length / 2, width), (length, 0), 8) + quad((length, 0), (length / 2, -width), (0, 0), 8)[1:-1]
    return affinity.translate(affinity.rotate(Polygon(pts), rot, origin=(0, 0)), x, y)


def mound(w, h=2.4, x=0.0):
    """A low drift of snow to stand on."""
    return Polygon([(x - w / 2, 0)] + arc(x, 0.5, w / 2, h - 0.5, math.pi, 0, 16) + [(x + w / 2, 0)])


def bow(x, y, s):
    """A ribbon bow about 2 s wide: (its outline, the creases to engrave)."""
    half = U(E(x + 0.55 * s, y + 0.05 * s, 0.52 * s, 0.30 * s, 16), P((x, y + 0.1 * s), (x + 0.62 * s, y - 0.95 * s), (x + 0.16 * s, y - 0.9 * s)))
    ink = [C(x, y, 0.2 * s)] + [ln([(x + f * 0.32 * s, y + 0.03 * s), (x + f * 0.8 * s, y + 0.1 * s)], 0.5) for f in (-1, 1)]
    return U(half, flip(half, x), C(x, y, 0.27 * s)), ink


def tube(pts, width, pitch=3.4, band=1.6, slant=1.8):
    """A candy-striped stick along a centre line: (its outline, the stripes to engrave)."""
    line = LineString(pts)
    n = max(8, int(line.length / 0.35))
    step = line.length / n
    mid = [line.interpolate(i * step) for i in range(n + 1)]
    left, right = [], []
    for i, m in enumerate(mid):
        a, b = mid[max(i - 1, 0)], mid[min(i + 1, n)]
        dx, dy = b.x - a.x, b.y - a.y
        ll = math.hypot(dx, dy)
        left.append((m.x - dy / ll * width / 2, m.y + dx / ll * width / 2))
        right.append((m.x + dy / ll * width / 2, m.y - dx / ll * width / 2))
    stripes, s = [], pitch * 0.25
    while s + slant + band < line.length:
        i0, i1, j0, j1 = int(s / step), int((s + band) / step), int((s + slant) / step), int((s + slant + band) / step)
        stripes.append(Polygon(left[i0:i1 + 1] + right[j0:j1 + 1][::-1]).buffer(0))
        s += pitch
    return line.buffer(width / 2, cap_style=1, join_style=1), stripes


def courses(x0, x1, z0, z1, course=3.0, length=4.4):
    """Little brickwork: (the long lines, the short joints)."""
    rows, joints, k = [], [], 0
    while z0 + k * course <= z1 + 1e-6:
        z = z0 + k * course
        rows.append(LineString([(x0, z), (x1, z)]))
        x = x0 + (length / 2 if k % 2 else length)
        while x < x1 - 0.6 and z + course <= z1 + 1e-6:
            joints.append(LineString([(x, z), (x, z + course)]))
            x += length
        k += 1
    return rows, joints


_fonts = {}


def text(s, cap, x=0.0, y=0.0, font=SANS):
    """The outlines of a word with capitals `cap` mm tall, centred on (x, y)."""
    from fontTools.ttLib import TTFont
    from fontTools.pens.basePen import BasePen

    class Flat(BasePen):
        def __init__(self, glyphs):
            super().__init__(glyphs)
            self.rings, self.cur = [], []

        def _moveTo(self, p):
            self.cur = [p]

        def _lineTo(self, p):
            self.cur.append(p)

        def _qCurveToOne(self, c, p):
            self.cur += quad(self.cur[-1], c, p, 6)[1:]

        def _curveToOne(self, c1, c2, p):
            a = self.cur[-1]
            self.cur += [tuple((1 - t) ** 3 * a[k] + 3 * (1 - t) ** 2 * t * c1[k] + 3 * (1 - t) * t * t * c2[k] + t ** 3 * p[k] for k in (0, 1))
                         for t in (i / 8 for i in range(1, 9))]

        def _closePath(self):
            self.rings.append(self.cur)

        _endPath = _closePath

    if font not in _fonts:
        f = TTFont(font)
        _fonts[font] = (f.getGlyphSet(), f.getBestCmap(), f["hmtx"], f["OS/2"].sCapHeight)
    glyphs, cmap, hmtx, caph = _fonts[font]
    k, pen_x, word = cap / caph, 0.0, []
    for ch in s:
        name = cmap[ord(ch)]
        pen = Flat(glyphs)
        glyphs[name].draw(pen)
        letter = Polygon()
        for r in pen.rings:
            if len(r) >= 3:
                letter = letter.symmetric_difference(Polygon(r).buffer(0))      # counters punch through
        word.append(affinity.translate(affinity.scale(letter, k, k, origin=(0, 0)), pen_x, 0))
        pen_x += hmtx[name][0] * k
    word = unary_union(word)
    x0, y0, x1, y1 = word.bounds
    return affinity.translate(word, x - (x0 + x1) / 2, y - cap / 2)


def shift(p, dx, dy):
    """Part.moved, keeping the labels a decoration carries."""
    out = p.moved(dx, dy)
    for k, v in p.__dict__.items():
        if k not in ("cut", "lines", "engrave", "whole"):
            setattr(out, k, v)
    return out


# ------------------------------------------------------------------ house decoration, scaled down from the cottage
def swag(x0, x1, y, sag=4.4):
    n = max(2, round((x1 - x0) / 10)); st = (x1 - x0) / n
    pts = []
    for i in range(n):
        pts += quad((x0 + st * i, y), (x0 + st * (i + 0.5), y - sag), (x0 + st * (i + 1), y))
    return [stroke(pts, 0.9)] + [Point(x0 + st * i, y).buffer(1.1) for i in range(n + 1)]


def skirting(x0, x1, y):
    n = max(2, round((x1 - x0) / 6.4)); st = (x1 - x0) / n
    wave = []
    for i in range(n):
        wave += quad((x0 + st * i, y + 6.2), (x0 + st * (i + 0.25), y + 8.0), (x0 + st * (i + 0.5), y + 6.2))
        wave += quad((x0 + st * (i + 0.5), y + 6.2), (x0 + st * (i + 0.75), y + 4.4), (x0 + st * (i + 1), y + 6.2))
    out = [stroke(wave, 0.9)]
    for i in range(n):
        drop = Polygon(arc(x0 + st * (i + 0.5), y + 0.7, 1.9, 2.7, 0, math.pi))
        out.append(drop if i % 2 else drop.difference(drop.buffer(-0.6)))
    return out


def brick(x0, x1, y0, n):
    rows, joints = [], []
    for k in range(n + 1):
        y = y0 + k * COURSE
        rows.append(LineString([(x0, y), (x1, y)]))
        if k < n:
            x = x0 + (BRICK / 2 if k % 2 else 0)
            while x < x1:
                joints.append(LineString([(x, y), (x, y + COURSE)]))
                x += BRICK
    return rows, joints


def window(shape, bars, sill_w):
    """(holes to cut, engraving) for a window: panes between glazing bars, an icing frame, a snowy sill."""
    panes = polys_of(shape.difference(unary_union(bars)))
    x0, y0, x1, y1 = shape.bounds
    cx = (x0 + x1) / 2
    frame = shape.buffer(1.8, join_style=1).difference(shape.buffer(0.4))
    sill = unary_union([box(cx - sill_w / 2, y0 - 3.5, cx + sill_w / 2, y0 - 1.9)]
                       + [Point(cx + sill_w * f, y0 - 1.9).buffer(r) for f, r in ((-0.3, 1.1), (0.02, 1.3), (0.3, 1.0))])
    return panes, [frame, sill]


def arch_window(cx, cy, w, h, bar=1.0):
    y0, ys = cy - h / 2, cy + h / 2 - w / 2
    shape = Polygon([(cx - w / 2, y0), (cx + w / 2, y0)] + arc(cx, ys, w / 2, w / 2, 0, math.pi))
    return window(shape, [box(cx - bar, y0, cx + bar, cy + h / 2), box(cx - w / 2, ys - bar, cx + w / 2, ys + bar)], w + 5)


def square_window(cx, cy, w, bar=1.0):
    shape = box(cx - w / 2, cy - w / 2, cx + w / 2, cy + w / 2)
    return window(shape, [box(cx - bar, cy - w / 2, cx + bar, cy + w / 2), box(cx - w / 2, cy - bar, cx + w / 2, cy + bar)], w + 5)


def round_window(cx, cy, r, bar=1.0):
    shape = Point(cx, cy).buffer(r, 32)
    panes, ink = window(shape, [box(cx - bar, cy - r, cx + bar, cy + r), box(cx - r, cy - bar, cx + r, cy + bar)], 2 * r + 4)
    ink += [Point(cx + (r + 4.0) * math.cos(a), cy + (r + 4.0) * math.sin(a)).buffer(0.7) for a in [i * math.tau / 14 for i in range(14)]
            if math.sin(a) > -0.7]
    return panes, ink


# ------------------------------------------------------------------ house parts
def gable(front):
    cx = W / 2
    face = Polygon([(0, 0), (W, 0), (W, H), (cx, APEX), (0, H)])
    grip = box(cx - (T - KERF) / 2, APEX - RAIL_GRIP, cx + (T - KERF) / 2, APEX + 1)        # the rail presses into this
    body = face.difference(grip).intersection(box(-1, -1, W + 1, APEX - 2.6))               # and the two prongs beside it are blunted
    for a, b in FINGERS:                                               # corner notches
        body = body.difference(box(-1, a + k2, T, b - k2)).difference(box(W - T, a + k2, W + 1, b - k2))
    for a, b in GABLE_FEET:                                            # feet into the base plate
        body = body.union(box(a - k2, -T, b + k2, 0.01))
    for side in (-1, 1):                                               # tabs up through the roof
        dx, dy, nx, ny = side * C45, -C45, side * C45, C45
        for a, b in RAKE_TABS:
            a, b = a - k2, b + k2
            body = body.union(Polygon([(cx + dx * a - nx * 0.01, APEX + dy * a - ny * 0.01), (cx + dx * a + nx * T, APEX + dy * a + ny * T),
                                       (cx + dx * b + nx * T, APEX + dy * b + ny * T), (cx + dx * b - nx * 0.01, APEX + dy * b - ny * 0.01)]))
    p = Part("front gable" if front else "back gable", body)
    holes, ink, quiet = [], [], [grip.buffer(1.6)]
    if front:
        for x in (16, 64):
            h, i = arch_window(x, 22, 12, 18); holes += h; ink += i
        dw, dh = 16.0, 28.0
        door = Polygon([(cx - dw / 2, 0), (cx + dw / 2, 0)] + arc(cx, dh - dw / 2, dw / 2, dw / 2, 0, math.pi))
        ink += [door.buffer(2.6, join_style=1).difference(door.buffer(0.9)).intersection(box(0, 2.0, W, H)),       # icing arch
                box(cx - dw / 2 - 3.6, 0.3, cx + dw / 2 + 3.6, 2.0),                                              # doorstep
                Point(cx + dw * 0.3, dh * 0.42).buffer(1.05), heart(cx, dh * 0.74, 2.5)]
        for y in (dh * 0.22, dh * 0.6):                                                                          # strap hinges
            ink.append(stroke([(cx - dw / 2 + 0.5, y), (cx - dw / 2 + dw * 0.42, y)], 0.8))
        quiet.append(door.buffer(3.0))
    else:
        h, i = round_window(cx, 22, 9); holes += h; ink += i
    foot = skirting(5, W - 5, 0)
    if front:                                                          # the skirting stops either side of the door
        gap = door.buffer(3.6)
        foot = [foot[0].difference(gap).buffer(-0.3).buffer(0.3)] + [g for g in foot[1:] if not g.intersects(gap)]
    ink += swag(5, W - 5, H - 2.6) + foot
    p.cut = body.difference(unary_union(holes))
    p.engrave = ink
    rows, p.whole = brick(0, W, BRICK_Y0, BRICK_N)
    p.lines += rows + [LineString([(0, H), (W, H)])] + scales(0, W, H + 1.4, APEX, 5.6, 3.5)
    keep = unary_union([unary_union(holes).buffer(2.4), box(-1, 0, T + 1.0, H), box(W - T - 1.0, 0, W + 1, H)] + quiet)
    p.finish(keep, face)
    p.lines = [l for l in p.lines if l.length > 4.5 or l.coords[0][0] == l.coords[-1][0]]      # at this size a short scrap of course line is just a speck
    if front:                                                          # the door keeps its own outline and planks
        extra = [LineString(door.exterior.coords).intersection(box(0, 0.3, W, H))] + \
                [LineString([(cx - dw / 2 + dw * i / 4, 2.6), (cx - dw / 2 + dw * i / 4, dh - dw * 0.42)]) for i in (1, 2, 3)]
        inkb = unary_union(p.engrave).buffer(GAP)
        p.lines += [l for g in extra for l in lines_of(g.difference(inkb)) if l.length > 2.0]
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
    hw = (T - KERF + EASE + 0.05) / 2                                  # a bracket slips in, it is not a press fit
    hooks = [box(u - hw, HOOK_Z0 + k2, u + hw, HOOK_Z0 + HOOK_H - k2) for u in HOOK_U]
    p = Part("side wall", body)
    holes, ink = square_window(D / 2, 21, 16)
    ink += swag(6, D - 6, H - 2.6) + skirting(6, D - 6, 0)
    p.cut = body.difference(unary_union(holes + hooks))
    p.engrave = ink
    p.lines, p.whole = brick(0, D, BRICK_Y0, BRICK_N)
    keep = unary_union([unary_union(holes).buffer(2.4), unary_union(hooks).buffer(1.8), box(-1, 0, T + 1.0, H), box(D - T - 1.0, 0, D + 1, H)])
    p.finish(keep, face)
    p.lines = [l for l in p.lines if l.length > 4.5 or l.coords[0][0] == l.coords[-1][0]]
    return p


def roof():
    """Ridge edge at y = ROOF_S, eave at y = 0 with a scalloped edge hanging below it."""
    n = max(1, round(ROOF_L / 8)); sw = ROOF_L / n
    pts = [(0, ROOF_S), (ROOF_L, ROOF_S), (ROOF_L, 0)]
    for i in range(n):
        pts += arc(ROOF_L - sw * (i + 0.5), 0, sw / 2, sw / 2, 0, -math.pi, 10)[1:]
    slots = [box(u + k2, ROOF_S - (b - SET) + k2, u + T - k2, ROOF_S - (a - SET) - k2)       # one row of slots over each gable
             for u in (OV_END, ROOF_L - OV_END - T) for a, b in RAKE_TABS]
    p = Part("roof panel", Polygon(pts).difference(unary_union(slots)))
    y, k = ROOF_S - 7.4, 0
    while y > 1.5:
        x, row = -sw / 2 * (k % 2), []
        while x < ROOF_L + sw:
            row += arc(x + sw / 2, y, sw / 2, sw * 0.42, math.pi, 2 * math.pi, 8)
            x += sw
        p.lines.append(LineString(row))
        if k % 2 == 0:
            p.engrave += [Point(sw * (i + 0.5), y + 2.9).buffer(0.75) for i in range(n)]      # candy buttons
        y -= 6.8; k += 1
    nr = max(2, round(ROOF_L / 9)); rs = ROOF_L / nr                   # icing along the ridge
    cap = [(0, ROOF_S), (ROOF_L, ROOF_S), (ROOF_L, ROOF_S - 3.0)]
    for i in range(nr):
        x1 = ROOF_L - rs * i
        cap += quad((x1, ROOF_S - 3.0), (x1 - rs / 4, ROOF_S - 5.6), (x1 - rs / 2, ROOF_S - 3.4))[1:]
        cap += quad((x1 - rs / 2, ROOF_S - 3.4), (x1 - rs * 0.75, ROOF_S - 1.6), (x1 - rs, ROOF_S - 3.0))[1:]
    p.engrave.append(Polygon(cap))
    return p.finish(unary_union(slots).buffer(1.0))


def base_plate():
    body = box(0, 0, PLATE_W, PLATE_D).buffer(-6).buffer(6, resolution=12)
    feet = []
    for y in (PY, PY + D - T):
        feet += [box(PX + a + k2, y + k2, PX + b - k2, y + T - k2) for a, b in GABLE_FEET]
    for x in (PX, PX + W - T):
        feet += [box(x + k2, PY + a + k2, x + T - k2, PY + b - k2) for a, b in SIDE_FEET]
    e = (EASE - KERF) / 2
    yard = [box(x - TAB / 2 + k2, y - T / 2 - e, x + TAB / 2 - k2, y + T / 2 + e) for row in YARD.values() for x, y in row]
    light = Point(CX, PY + D / 2).buffer(LIGHT, 48)                    # room for a battery tea light
    p = Part("base plate", body.difference(unary_union(feet + yard + [light])))
    y, k = 3.4, 0
    while y < PY - 3.5:                                                # cobbled path to the door
        for dx in ((-5.4, 0, 5.4) if k % 2 else (-2.7, 2.7)):
            p.lines.append(LineString(arc(CX + dx, y, 2.4, 1.55, 0, math.tau, 18)))
        y += 3.9; k += 1
    flakes = [(26, PY + 11), (27, PY + 37), (26, PY + 59), (CX - 18, PLATE_D - 6), (CX - 32, 23), (7, 24), (6, PY + 56)]
    for fx, fy in flakes + [(PLATE_W - x, y) for x, y in flakes] + [(CX, PLATE_D - 7), (PLATE_W - 6, PY + 30)]:      # a scatter of snowflakes, clear of every slot
        p.lines += [LineString([(fx + 1.9 * math.cos(a), fy + 1.9 * math.sin(a)), (fx - 1.9 * math.cos(a), fy - 1.9 * math.sin(a))])
                    for a in (0, math.pi / 3, 2 * math.pi / 3)]
    return p.finish(unary_union(feet + yard).buffer(1.6))


def ridge_rail():
    """Stands along the ridge between the two roof panels. Drawn side on: along the ridge, then up from the apex."""
    full = ROOF_L + 2 * HOIST
    f0, f1 = HOIST + OV_END, full - HOIST - OV_END                     # outside faces of the two gables
    g0, g1 = f0 + T, f1 - T                                            # and their inside faces
    low = [(0, -HALF), (f0 + 0.1, -HALF), (f0 + 0.1, -RAIL_GRIP), (g0 + 0.15 - k2, -RAIL_GRIP), (g0 + 0.15 - k2, -KEEL),
           (g1 - 0.15 + k2, -KEEL), (g1 - 0.15 + k2, -RAIL_GRIP), (f1 - 0.1, -RAIL_GRIP), (f1 - 0.1, -HALF), (full, -HALF)]
    body = Polygon(low + [(full, HOIST_TOP), (full - HOIST, HOIST_TOP), (full - HOIST, RAIL_TOP), (HOIST, RAIL_TOP), (HOIST, HOIST_TOP), (0, HOIST_TOP)])
    notch = [HOIST + OV_END + d for d in RIDER_AT]
    stops = [HOIST] + notch + [full - HOIST]
    for a, b in zip(stops, stops[1:]):                                 # piped-icing dips between the notches
        body = body.difference(Point((a + b) / 2, RAIL_TOP + 1.4).buffer(4.6, 24))
    body = body.buffer(-0.5).buffer(0.5, 6)                            # ease every outside corner
    rw = (T - KERF + EASE) / 2                                         # an ornament slides on, it is not a press fit
    for y in notch:
        body = body.difference(box(y - rw, RIDER_SEAT, y + rw, RAIL_TOP + 2))
    for y0 in (HOIST_IN, full - HOIST_IN - (T + 0.2)):                 # the notch a hanging ornament drops into
        body = body.difference(box(y0, HOIST_TOP - HOIST_DROP, y0 + T + 0.2, HOIST_TOP + 2))
    return Part("ridge rail", body)


def bargeboard(t=6.0):
    """Icicle trim that glues flat onto a gable, tucked up under the roof overhang."""
    low = lambda x: RISE - abs(x - W / 2) - t                          # lower edge of the band before the drips
    pts = [(0, 0), (W / 2, RISE), (W, 0), (W, low(W))]
    n = 6; s = W / 2 / n
    lens = (5, 8.5, 3.5, 7, 4.2, 9)
    for half in (1, -1):
        for i in range(n):
            xa = W - i * s if half == 1 else W / 2 - i * s
            xb = xa - s; xm = (xa + xb) / 2; ym = low(xm); drip = lens[(i + (0 if half == 1 else 2)) % 6]
            pts += quad(pts[-1], (xm + s * 0.12, ym - drip * 0.25), (xm, ym - drip))[1:]
            pts += quad((xm, ym - drip), (xm - s * 0.12, ym - drip * 0.25), (xb, low(xb)))[1:]
    return Part("icicle bargeboard", Polygon(pts).buffer(0).intersection(box(-1, -60, W + 1, RISE - HALF - 0.2)))      # flat on top: the rail passes over it


# ------------------------------------------------------------------ decorations: the four mounts
def eave():
    """The roof panel over the right-hand wall, seen from the front, with the wall's outside face at x = 0 and the plate at y = 0."""
    reach = SET + ROOF_S + ROOF_L / max(1, round(ROOF_L / 8)) / 2      # down the slope to the tips of the scallops
    a, b = (SET * C45 - W / 2, APEX - SET * C45), (reach * C45 - W / 2, APEX - reach * C45)
    return Polygon([a, b, (b[0] + T * C45, b[1] + T * C45), (a[0] + T * C45, a[1] + T * C45)])


def piece(name, kind, body, ink=(), lines=(), holes=(), whole=(), qty=1):
    cut = body.difference(unary_union(list(holes))) if holes else body
    loose = sorted(polys_of(cut.buffer(0)), key=lambda g: g.area)
    assert sum(g.area for g in loose[:-1]) < 2.0, (name, "is drawn in more than one piece")
    cut = loose[-1]                                                    # one piece: any crumb the trimming left behind is dropped
    sturdy = polys_of(cut.buffer(-1.0, join_style=1).buffer(1.0, join_style=1))      # what is left without anything under 2 mm wide
    assert sum(g.area > 6.0 for g in sturdy) == 1, (name, "is held together by a neck under 2 mm wide")
    p = Part(name, cut)
    p.engrave, p.lines, p.whole = [g for g in ink if g is not None and not g.is_empty], list(lines), list(whole)
    p.finish()
    p.kind, p.qty, p.label = kind, qty, name
    return p


def yard(name, body, ink=(), lines=(), holes=(), whole=(), tabs=(0.0,), qty=1):
    """Stands in the base plate. Drawn with the ground at y = 0 and the tab under x = 0."""
    body = body.intersection(box(-200, 0, 200, 300))
    w = TAB + KERF - EASE
    feet = [Polygon([(x - w / 2, 0.5), (x - w / 2, -T + 1.1), (x - w / 2 + 0.8, -T + 0.3), (x + w / 2 - 0.8, -T + 0.3), (x + w / 2, -T + 1.1), (x + w / 2, 0.5)])
            for x in tabs]
    for x in tabs:
        assert body.covers(box(x - TAB / 2 - 1.8, 0.02, x + TAB / 2 + 1.8, 0.8)), (name, "needs a shoulder each side of its tab")
    p = piece(name, "yard", U(body, *feet), ink, lines, holes, whole, qty)
    p.tabs = tuple(tabs)
    return p


def roof_solid(grow=0.5):
    """The roof seen from the front, measured from the apex, with a little room to spare."""
    xa = HALF + 0.1 + T * C45
    return Polygon([(-80, ROOF_OUT - 80), (-xa, ROOF_TOP), (xa, ROOF_TOP), (80, ROOF_OUT - 80), (80, -120), (-80, -120)]).buffer(grow, join_style=2)


def ridge(name, body, ink=(), lines=(), holes=(), whole=(), qty=1):
    """Straddles the ridge rail. Drawn from the apex: x across the house, y up. Draw it down into the roof; the roof is trimmed off."""
    sw = (T - KERF + EASE + 0.05) / 2
    body = body.difference(roof_solid()).difference(box(-sw, -120, sw, RIDER_SEAT))
    assert body.covers(box(-4.5, RIDER_SEAT + 0.2, 4.5, RIDER_SEAT + 5)), (name, "needs 5 mm of wood above the rail")
    for f in (-1, 1):
        assert body.covers(box(min(f * (sw + 0.2), f * 4.2), ROOF_TOP + 0.7, max(f * (sw + 0.2), f * 4.2), RIDER_SEAT)), (name, "needs a leg each side of the rail")
    return piece(name, "ridge", body, ink, lines, holes, whole, qty)


def hang(name, body, ink=(), lines=(), holes=(), whole=(), qty=1):
    """Hangs from the end of the ridge rail. Drawn from the apex as it hangs: the tab and its hole are added here."""
    eye = box(-EYE_W / 2, EYE_TOP - EYE_H, EYE_W / 2, EYE_TOP)
    tab = R(-EYE_W / 2 - 3.2, LOOP_BOT, EYE_W / 2 + 3.2, EYE_TOP + 3.2, 1.6)
    body = U(body, tab)
    assert body.bounds[1] > HANG_LOW, (name, "hangs too low", body.bounds[1])
    assert body.covers(box(-3.5, LOOP_BOT - 1.5, 3.5, LOOP_BOT + 0.5)), (name, "is too thin where it meets its tab")
    return piece(name, "hang", body, ink, lines, list(holes) + [eye], whole, qty)


def wall(name, body, ink=(), lines=(), holes=(), whole=(), side=1, qty=1):
    """Hooks into a side wall. Drawn with the wall's outside face at x = 0 and y measured up from the base plate.
    side = -1 turns everything over for the left-hand wall, so the engraving still faces the front."""
    z = HOOK_Z0
    hook = Polygon([(1.0, z), (-HOOK_GAP, z), (-HOOK_GAP, z - HOOK_DROP), (-HOOK_GAP - HOOK_T + 0.7, z - HOOK_DROP), (-HOOK_GAP - HOOK_T, z - HOOK_DROP + 0.7),
                    (-HOOK_GAP - HOOK_T, z + HOOK_NECK - 0.7), (-HOOK_GAP - HOOK_T + 0.7, z + HOOK_NECK), (1.0, z + HOOK_NECK)])
    body = U(body.intersection(box(0, 0.8, 90, 90)), box(0, BACK[0], 4.2, BACK[1]), hook)
    up, out = affinity.translate(eave(), 0, -HOOK_DROP), affinity.translate(eave(), -HOOK_GAP - HOOK_T, -HOOK_DROP)
    way_in = U(U(eave(), up).convex_hull, U(up, out).convex_hull)      # a bracket goes in lifted and held out from the wall, then drops: the roof must miss it all the way
    assert not body.intersects(way_in.buffer(0.5)), (name, "would hit the eave on its way in")
    assert HOOK_NECK + HOOK_DROP < HOOK_H - 0.4
    if side < 0:
        body, ink, lines, holes, whole = flip(body), [flip(g) for g in ink], [flip(g) for g in lines], [flip(g) for g in holes], [flip(g) for g in whole]
    p = piece("%s (%s wall)" % (name, "right" if side > 0 else "left"), "wall", body, ink, lines, holes, whole, qty)
    p.side, p.label = side, name
    return p


# ------------------------------------------------------------------ decorations: the yard
DECOS = []


def deco(f):
    DECOS.append(f)
    return f


def pine(name, w, h, tiers, topper=False, qty=1):
    trunk = 5.0
    th = (h - trunk) / (tiers * 0.62 + 0.38)                           # the tiers overlap
    shapes, ink = [R(-2.1, 0, 2.1, trunk + 2)], []
    for i in range(tiers):
        z0, hw = trunk + i * th * 0.62, w / 2 * (1 - 0.6 * i / tiers)
        shapes.append(P((-hw, z0), (hw, z0), (0, z0 + th)))
        zg = z0 + th * 0.27
        ink.append(ln(quad((-hw, zg + 1.6), (0, zg - 2.4), (hw, zg + 1.6)), 0.7))             # a garland
        ink += [C(f * hw * 0.42, zg - 2.6, 0.9) for f in (-1, 1)] + [C(0, zg + 1.6, 0.8)]      # and baubles
    body = soft(U(*shapes), 0.7)
    if topper:                                                         # the star sits down over the tip, so the tree holds it by more than a point
        body = U(body, star(0, h - 2.4, 4.8, 2.2))
        ink.append(C(0, h - 2.4, 0.9))
    return yard(name, U(body, mound(max(15.0, w * 0.72), 2.6)), ink, qty=qty)


@deco
def tall_pine():
    return pine("tall pine", 24, 56, 4, topper=True)


@deco
def mid_pine():
    return pine("pine", 20, 44, 3, qty=2)


@deco
def little_pine():
    return pine("little pine", 16, 32, 3, qty=2)


@deco
def lollipop():
    b, bi = bow(0, 14.0, 4.4)
    turns, n = 2.6, 90
    swirl = [((0.8 + 7.4 * i / n) * math.cos(i / n * turns * math.tau), 27.5 + (0.8 + 7.4 * i / n) * math.sin(i / n * turns * math.tau)) for i in range(n + 1)]
    return yard("swirl lollipop", U(C(0, 27.5, 9.6), R(-1.9, 0, 1.9, 20), b, mound(15, 2.6)), [ln(swirl, 1.4)] + bi)


@deco
def star_pick():
    return yard("star pick", U(star(0, 28.5, 10.8, 4.7), R(-1.9, 0, 1.9, 25), mound(15, 2.6)), [loop(star(0, 28.5, 6.6, 2.9), 0.6), C(0, 28.5, 1.1)])


@deco
def heart_pick():
    icing = heart(0, 27.6, 7.0)
    dots = [C(*icing.exterior.interpolate(i / 14, normalized=True).coords[0], 0.6) for i in range(14)]
    return yard("heart pick", U(heart(0, 28, 10.2), R(-1.9, 0, 1.9, 21), mound(15, 2.6)), dots + [heart(0, 27.8, 3.2)])


@deco
def snowman():
    arms = U(ln([(5, 20.5), (11.8, 25)], 2.7), ln([(-5, 20.5), (-11.8, 25)], 2.7), C(12.2, 25.4, 2.1), C(-12.2, 25.4, 2.1))
    hat = U(R(-5.8, 33.2, 5.8, 35.0, 0.6), R(-3.8, 34, 3.8, 40, 0.7))
    body = U(C(0, 9.2, 8.6), C(0, 20.6, 6.4), C(0, 30, 4.9), arms, hat, mound(21, 3.0))
    ink = [R(-3.8, 35.4, 3.8, 40).difference(R(-3.8, 36.2, 3.8, 37.3)), C(-1.7, 31.0, 0.6), C(1.7, 31.0, 0.6), P((0, 30.2), (3.6, 29.5), (0, 28.9)),
           ln(arc(0, 29.6, 2.5, 1.9, math.radians(215), math.radians(325), 8), 0.5), R(-5.2, 24.8, 5.2, 26.6, 0.6), P((2.2, 25), (5.0, 25), (5.8, 19.2), (3.0, 19.2)),
           C(0, 21.6, 0.85), C(0, 18.2, 0.85), C(0, 11.6, 0.95), C(0, 7.6, 0.95), C(12.2, 25.4, 1.5), C(-12.2, 25.4, 1.5)]
    return yard("snowman", body, ink)


def biscuit(girl):
    limbs = [ln([(3.2, 17), (10.4, 15.4)], 4.8), ln([(-3.2, 17), (-10.4, 15.4)], 4.8)]
    ink = [C(-1.9, 25.4, 0.7), C(1.9, 25.4, 0.7), ln(arc(0, 24.6, 2.6, 2.0, math.radians(205), math.radians(335), 10), 0.6),
           ln(wig((8.3, 18.0), (8.3, 13.2), 0.55, 2), 0.6), ln(wig((-8.3, 18.0), (-8.3, 13.2), 0.55, 2), 0.6)]
    if girl:
        dress = P((-3.4, 20), (3.4, 20), (8.4, 6.5), (-8.4, 6.5))
        b, bi = bow(0, 0, 3.7)
        tilt = lambda g: affinity.translate(affinity.rotate(g, -32, origin=(0, 0)), 3.3, 29.0)
        limbs += [dress, ln([(2.8, 7), (3.6, 1.6)], 4.6), ln([(-2.8, 7), (-3.6, 1.6)], 4.6)]
        ink += [ln(wig((-7.2, 8.6), (7.2, 8.6), 0.7, 4), 0.6), heart(0, 15.4, 1.9), C(0, 11.4, 0.8), ln([(-2.6, 19.4), (0, 17.8), (2.6, 19.4)], 0.6)]
        ink += [tilt(g) for g in bi]
    else:
        limbs += [R(-4.6, 8, 4.6, 20, 2.0), ln([(2.5, 9), (5.3, 1.8)], 5.4), ln([(-2.5, 9), (-5.3, 1.8)], 5.4)]
        ink += [C(0, 16.2, 0.95), C(0, 12.6, 0.95), P((0.2, 19.6), (-2.6, 20.9), (-2.6, 18.3)), P((-0.2, 19.6), (2.6, 20.9), (2.6, 18.3)), C(0, 19.6, 0.55),
                ln(wig((2.6, 4.6), (7.4, 4.6), 0.5, 2), 0.6), ln(wig((-7.4, 4.6), (-2.6, 4.6), 0.5, 2), 0.6)]
    body = U(soft(U(C(0, 24.4, 5.3), *limbs), 0.6), tilt(b) if girl else None, mound(20, 2.4))
    return yard("gingerbread girl" if girl else "gingerbread man", body, ink)


@deco
def gingerbread_man():
    return biscuit(False)


@deco
def gingerbread_girl():
    return biscuit(True)


@deco
def candy_canes():
    out = []
    for s, name in ((1, "candy cane"), (-1, "candy cane (mirrored)")):
        shape, stripes = tube([(0, 0), (0, 24)] + arc(5.6, 24, 5.6, 5.6, math.pi, -0.2, 16)[1:], 5.2)
        stripes = [g for g in stripes if g.centroid.y > 3.4]
        body, ink = U(shape, mound(16, 2.6, 1.2)), stripes
        if s < 0:
            body, ink = flip(body), [flip(g) for g in ink]
        out.append(yard(name, body, ink))
    return out


@deco
def lamp_post():
    lantern = P((-3.4, 28.5), (3.4, 28.5), (5.6, 39), (-5.6, 39))
    shape = U(R(-1.9, 0, 1.9, 29), R(-3.4, 0, 3.4, 5.6, 0.8), R(-3.2, 26.4, 3.2, 28.8, 0.6), lantern, P((-7, 39), (7, 39), (2.4, 44), (-2.4, 44)), C(0, 45.2, 1.9))
    _, stripes = tube([(0, 6.6), (0, 26)], 3.8, 3.2, 1.4, 1.6)
    ink = stripes + [P((-6.3, 39.6), (6.3, 39.6), (2.1, 43.6), (-2.1, 43.6)), loop(lantern.buffer(-1.0), 0.5), blob((0, 36.4), (1.5, 33.6), (0, 31.2), (-1.5, 33.6)),
                     ln([(-2.6, 4.6), (2.6, 4.6)], 0.5)]
    return yard("lamp post", U(soft(shape, 0.4), mound(15, 2.4)), ink)


@deco
def mailbox():
    shape = U(R(-1.9, 0, 1.9, 14), R(-7.5, 13, 7.5, 20), Polygon(arc(0, 20, 7.5, 5.2, 0, math.pi)), R(2.6, 17, 5.2, 30.6), R(2.6, 26.2, 10.6, 30.6))
    ink = [R(3.1, 26.7, 10.1, 30.1), R(3.2, 18, 4.6, 26.8), loop(R(-5.8, 14.6, 0.8, 19.2), 0.5), ln([(-5.8, 19.2), (-2.5, 16.6), (0.8, 19.2)], 0.45), ln([(-1.3, 2.6), (1.3, 2.6)], 0.5)]
    return yard("mailbox", U(soft(shape, 0.5), mound(16, 2.5)), ink)


@deco
def north_pole():
    pole, stripes = tube([(0, 0), (0, 37.5)], 4.4)
    board = R(-11.2, 21.5, 11.2, 33.4, 1.2)
    snow = U(*[C(x, z, r) for x, z, r in ((-8.2, 33.2, 2.2), (-3.6, 33.8, 2.7), (1.6, 33.5, 2.5), (6.4, 33.6, 2.6), (9.2, 33.0, 1.7))])
    ink = [g for g in stripes if not g.intersects(board.buffer(0.8)) and 3.4 < g.centroid.y < 36.6]
    ink += [text("NORTH", 3.2, 0, 29.4), text("POLE", 3.2, 0, 24.6), loop(board.buffer(-1.0), 0.45)]
    return yard("North Pole sign", U(pole, C(0, 40, 3.5), board, snow, mound(15, 2.6)), ink)


@deco
def gifts():
    top, tb = bow(0.4, 23.6, 3.6)
    body = U(R(-8.6, 0, 8.6, 10), R(-5.2, 10, 7, 17.4), R(-3.6, 17.4, 4.4, 23), top)
    ink = [R(-1.1, 0.4, 1.1, 9.8), R(-8.4, 4.2, 8.4, 5.8), R(0.1, 10.3, 1.7, 17.2), R(-0.4, 17.6, 1.2, 22.8)] + tb
    ink += [C(x, z, 0.6) for x, z in ((-3.4, 12.2), (-2.2, 15.2), (3.8, 12.2), (5.2, 15.2), (-3.9, 14.0), (3.4, 15.6))]
    ink += [ln([(-8.2, 10), (8.2, 10)], 0.45), ln([(-4.8, 17.4), (6.6, 17.4)], 0.45)]
    return yard("gift stack", body, ink)


@deco
def reindeer():
    antler = U(ln([(9.4, 28), (8.2, 35.4)], 2.6), ln([(8.6, 31.2), (10.3, 34.9)], 2.4), ln([(8.4, 33.4), (5.0, 36.2)], 2.4))
    shape = U(E(0, 15.4, 8.8, 5.2), ln([(6, 17), (9.6, 24.6)], 5.0), E(11.6, 26.2, 4.4, 3.1, -14), E(7.9, 28.4, 1.2, 2.3, 32), antler,
              ln([(5.2, 12), (6.0, 1.5)], 3.6), ln([(-5.6, 12), (-6.4, 1.5)], 3.6), C(-8.8, 18.4, 1.8))
    ink = [C(12.4, 27.0, 0.55), C(15.3, 25.4, 1.05), ln([(6.4, 21.8), (10.2, 20.4)], 1.3), C(8.6, 19.9, 1.0),
           blob((-4.6, 19.6), (3.4, 19.6), (4.2, 15.6), (2.6, 13.6), (-3.8, 13.6), (-5.4, 15.6)).difference(C(-0.6, 16.6, 1.5)), C(-0.6, 16.6, 0.7)]
    return yard("reindeer", U(soft(shape, 0.5), mound(25, 3.2, 0.8)), ink)


@deco
def sleigh():
    hull = blob((-13, 4.6), (10.5, 4.6), (15.2, 7.4), (16.2, 12.4), (13.6, 15.4), (10.8, 13.6), (11.4, 10.8), (8.6, 9.8), (2, 10.4), (-4.4, 12.8),
                (-9, 18.4), (-12.4, 22.6), (-15.8, 22.2), (-16.2, 18.6), (-13.6, 17), (-15.2, 9.6))
    runner = U(ln([(-15.5, 1.3), (11.5, 1.3)], 2.6), ln(arc(11.5, 5.0, 3.7, 3.7, -math.pi / 2, math.pi * 0.35, 10), 2.6))
    load = U(R(-4.4, 11, 1.6, 17.4, 0.5), C(-2.6, 18.4, 1.7), C(-0.2, 18.4, 1.7), C(5.6, 12.6, 3.9))
    body = U(hull, runner, R(-5.4, 0, 5.4, 6), R(-14.6, 0, -11.6, 7), load)
    ink = [ln(curve((-13.2, 19.4), (-10.6, 15.6), (-5.4, 11), (2, 8.6), (9, 8), (13.6, 10.6)), 0.6), star(1.4, 6.6, 1.9, 0.85), C(-4.4, 7.4, 0.7), C(7, 6.2, 0.7),
           R(-1.9, 11.4, -0.9, 17.2), ln([(-4.2, 14.4), (1.4, 14.4)], 0.9), ln([(4.2, 14.2), (5.6, 15.6), (7.0, 14.2)], 0.5)]
    return yard("sleigh", body, ink)


@deco
def fence():
    pickets = [U(R(x - 2, 0, x + 2, 12.5), P((x - 2, 12.4), (x + 2, 12.4), (x, 15.6))) for x in (-12, -6, 0, 6, 12)]
    snow = [C(x, 2.0, 1.7) for x in (-9, -3, 3, 9)]
    body = U(R(-14.6, 0, 14.6, 2.4), R(-14.6, 6.6, 14.6, 9.4), *pickets, *snow)
    ink = [C(x, 8.0, 0.75) for x in (-12, -6, 6, 12)] + [heart(0, 8.3, 1.5)] + [ln([(x - 1.1, 12.6), (x, 13.9), (x + 1.1, 12.6)], 0.45) for x in (-12, -6, 0, 6, 12)]
    return yard("picket fence", body, ink, tabs=(-8.0, 8.0), qty=4)


@deco
def candy_arch():
    shape, stripes = tube([(-14, 0), (-14, 24)] + arc(0, 24, 14, 14, math.pi, 0, 30)[1:] + [(14, 0)], 5.0)
    b, bi = bow(0, 39.8, 6.6)
    b = b.difference(C(0, 24, 11.5))                                   # the ribbon ends stop at the inside of the arch
    body = U(shape, b, mound(12, 2.6, -14), mound(12, 2.6, 14))
    ink = [f for g in stripes if g.centroid.y > 3.4 for f in polys_of(g.difference(b.buffer(0.9))) if f.area > 1.5] + bi
    return yard("candy-cane arch", body, ink, tabs=(-14.0, 14.0))


@deco
def porch():
    posts = [tube([(x, 0), (x, 33)], 4.4, 3.4, 1.5, 1.6) for x in (-14, 14)]
    roof_ = P((-20, 31.5), (20, 31.5), (0, 45.5))
    braces = U(P((-11.9, 31.6), (-7.2, 31.6), (-11.9, 26.6)), P((11.9, 31.6), (7.2, 31.6), (11.9, 26.6)))
    body = U(soft(U(posts[0][0], posts[1][0], roof_, braces), 0.5), mound(12, 2.6, -14), mound(12, 2.6, 14))
    ink = [g for _, st in posts for g in st if 3.4 < g.centroid.y < 30.4] + [loop(C(0, 36.6, 2.7), 0.6), C(0, 36.6, 0.8)]
    p = yard("porch", body, ink, scales(-20, 20, 32.2, 45.5, 4.6, 3.0), tabs=(-14.0, 14.0))
    p.lines = [l for g in p.lines for l in lines_of(g.difference(C(0, 36.6, 4.2))) if l.length > 2.0]
    return p


@deco
def holly_bush():
    body = U(C(-5, 5.6, 5.3), C(0.6, 8.6, 6.3), C(6.2, 5.3, 5.1), C(-9, 3, 3.7), C(10.2, 2.8, 3.5), R(-9, 0, 10.2, 4))
    ink = []
    for x, z in ((-5.2, 6.2), (1, 10.2), (6.6, 5.4)):
        ink += [C(x - 0.95, z, 0.85), C(x + 0.95, z, 0.85), C(x, z + 1.6, 0.85), loop(leaf(x - 1.6, z - 1.0, 3.8, 2.0, 205), 0.45), loop(leaf(x + 1.6, z - 1.0, 3.8, 2.0, -25), 0.45)]
    return yard("holly bush", body, ink, qty=2)


@deco
def topiary():
    shape = U(P((-4.6, 0), (4.6, 0), (5.8, 7.5), (-5.8, 7.5)), R(-6.4, 6.6, 6.4, 8.6, 0.6), R(-1.7, 8, 1.7, 14), C(0, 19.6, 7.2), R(-1.6, 25, 1.6, 28.6), C(0, 31.4, 4.4))
    ink = [R(-5.4, 3.0, 5.4, 4.3), ln(quad((-6.4, 21.4), (0, 16.4), (6.4, 21.4)), 0.6), C(-3.2, 17.4, 0.8), C(3.2, 17.4, 0.8), C(0, 22.6, 0.8), C(-1.4, 31, 0.7), C(1.6, 32.6, 0.7),
           ln([(-5.8, 7.6), (5.8, 7.6)], 0.45)]
    return yard("topiary", U(soft(shape, 0.4), mound(15, 2.0)), ink)


@deco
def penguin():
    torso = blob((0, 22.4), (4.6, 20.6), (6.4, 15.6), (7.4, 9), (6.4, 3.4), (3, 0.8), (-3, 0.8), (-6.4, 3.4), (-7.4, 9), (-6.4, 15.6), (-4.6, 20.6))
    wings = U(E(7.4, 10.6, 1.9, 5.2, 14), E(-7.4, 10.6, 1.9, 5.2, -14))
    feet = U(E(3.4, 1.9, 3.2, 1.5), E(-3.4, 1.9, 3.2, 1.5))
    belly = U(E(0, 8.4, 4.7, 7.0), C(-2.0, 16.9, 2.5), C(2.0, 16.9, 2.5))
    scarf = R(-7.6, 12.3, 7.6, 14.3)
    tail = R(5.3, 7.4, 7.8, 12.8, 0.8)
    band = scarf.intersection(belly.buffer(0.3)).buffer(0.05, join_style=2)      # the scarf shows light on the dark coat and dark across the white front;
    coat = U(U(torso, wings).difference(U(belly, scarf, tail)), band)            # the dark band runs 0.3 mm under the coat so the two are joined, not corner to corner
    ink = [coat, C(-1.9, 17.3, 0.65), C(1.9, 17.3, 0.65), P((-1.3, 16.1), (1.3, 16.1), (0, 14.8))]
    return yard("penguin", U(torso, wings, feet, tail, mound(17, 2.8)), ink)


@deco
def cat():
    torso = blob((-5.6, 0.6), (5.6, 0.6), (6.3, 6), (4.9, 12), (2.6, 15), (-1.4, 14.6), (-5, 11), (-6.8, 5.6))
    ears = U(P((-2.3, 20.6), (-1.5, 25.8), (1.4, 22.4)), P((3.0, 22.6), (5.9, 25.8), (6.7, 20.8)))
    tail = ln(curve((-5.4, 2.8), (-10, 3.8), (-11.6, 8), (-9.6, 11.8)), 3.0)
    ink = [E(0.4, 18.9, 0.75, 1.05), E(4.0, 18.9, 0.75, 1.05), P((1.6, 17.3), (2.8, 17.3), (2.2, 16.6)), ln([(2.2, 16.6), (2.2, 15.9)], 0.4),
           ln([(-0.2, 16.8), (-2.4, 17.2)], 0.4), ln([(-0.2, 16.2), (-2.4, 15.9)], 0.4), ln([(4.6, 16.8), (6.8, 17.2)], 0.4), ln([(4.6, 16.2), (6.8, 15.9)], 0.4),
           ln([(-1.8, 13.6), (5.4, 13.2)], 1.3), C(2.4, 12.0, 1.0), ln([(-6.0, 8.2), (-3.4, 8.8)], 0.6), ln([(-6.2, 5.8), (-3.6, 6.2)], 0.6), ln([(-5.4, 10.6), (-3.0, 11.2)], 0.6),
           ln([(1.6, 1.4), (1.6, 7.6)], 0.5), ln([(4.0, 1.4), (4.0, 7.0)], 0.5)]
    return yard("cat", U(soft(U(torso, C(2.2, 18.2, 5.0), ears, tail), 0.4), mound(19, 2.4, -1.0)), ink)


def toadstool(x, s, lean=0.0):
    cap = Polygon(arc(0, 9.5, 9.5, 8.5, 0, math.pi))
    stem = P((-3.4, -1), (3.4, -1), (2.5, 9.8), (-2.5, 9.8))
    spots = U(C(-4.5, 13, 1.7), C(1, 15.3, 2.0), C(5.4, 12.2, 1.4), C(-1.2, 11.4, 1.1), C(-7, 10.9, 0.9), C(3, 11.0, 0.9))
    place = lambda g: affinity.translate(affinity.rotate(affinity.scale(g, s, s, origin=(0, 0)), lean, origin=(0, 0)), x, 0)
    return place(U(cap, stem)), [place(cap.difference(spots)), place(ln([(-2.3, 7.4), (0, 6.8), (2.3, 7.4)], 0.5 / s))]


@deco
def toadstool_one():
    shape, ink = toadstool(0, 1.0)
    return yard("toadstool", U(soft(shape, 0.5), mound(15, 2.2)), ink)


@deco
def toadstool_three():
    parts = [toadstool(-5.6, 0.78, 6), toadstool(3.6, 0.56, -8), toadstool(9.2, 0.4, -14)]
    return yard("toadstool patch", U(soft(U(*[s for s, _ in parts]), 0.4), mound(23, 2.4, 0.6)), [g for _, i in parts for g in i])


@deco
def nutcracker():
    shape = U(R(-6.6, 0, 6.6, 2.6), R(-4.8, 2.4, 4.8, 5.4), R(-4.2, 5, 4.2, 12.5), P((-5.2, 12), (5.2, 12), (5.6, 24.6), (-5.6, 24.6)), R(-8.0, 13.4, -5.2, 24, 1.0),
              R(5.2, 13.4, 8.0, 24, 1.0), C(-6.8, 24.2, 1.9), C(6.8, 24.2, 1.9), R(-4, 24.5, 4, 31.5, 0.8), R(-4.4, 31, 4.4, 39.6, 0.6), R(-5.3, 30.6, 5.3, 32.5, 0.6), C(0, 40.2, 1.9))
    ink = [R(-3.9, 33.0, 3.9, 39.1).difference(C(0, 36, 1.5)), C(-1.6, 29.2, 0.6), C(1.6, 29.2, 0.6), ln(quad((0, 27.6), (-1.6, 26.6), (-3.2, 27.8)), 0.7),
           ln(quad((0, 27.6), (1.6, 26.6), (3.2, 27.8)), 0.7), loop(R(-2.1, 24.9, 2.1, 26.3), 0.45), ln([(0, 24.9), (0, 26.3)], 0.4), R(-5.3, 12.4, 5.3, 13.9),
           R(-7.9, 15.0, -5.4, 16.1), R(5.4, 15.0, 7.9, 16.1), ln([(0, 5.8), (0, 12)], 0.45), R(-4.6, 2.9, -0.5, 5.2), R(0.5, 2.9, 4.6, 5.2)]
    for z in (16.2, 19.0, 21.8):
        ink += [C(-1.7, z, 0.6), C(1.7, z, 0.6), ln([(-1.7, z), (1.7, z)], 0.4)]
    return yard("nutcracker", shape, ink)


@deco
def santa():
    coat = blob((-8.6, -1), (8.6, -1), (8.2, 6), (6.4, 13.5), (4.5, 17), (-4.5, 17), (-6.4, 13.5), (-8.2, 6))
    hat = blob((-5.8, 22.8), (5.8, 22.8), (5.2, 27), (7.2, 31.2), (4.4, 31.6), (0.6, 29.6), (-3.6, 26.8))
    brim = R(-6.6, 21.6, 6.6, 24.4, 1.3)
    arms = U(E(-8.4, 10.6, 2.5, 5.6, -12), E(8.4, 10.6, 2.5, 5.6, 12), C(-9.6, 5.4, 2.3), C(9.6, 5.4, 2.3))
    ink = [hat.difference(brim.buffer(0.3)).difference(C(6.6, 31.6, 2.6)), C(-2, 20.6, 0.6), C(2, 20.6, 0.6), loop(C(0, 19.0, 1.0), 0.45),
           ln(curve((-5.2, 19.6), (-4.6, 15), (-2.6, 11.6), (0, 10.4), (2.6, 11.6), (4.6, 15), (5.2, 19.6)), 0.55), ln(quad((0, 17.9), (-1.8, 16.5), (-3.6, 17.7)), 0.55),
           ln(quad((0, 17.9), (1.8, 16.5), (3.6, 17.7)), 0.55), R(-8.4, 6.6, 8.4, 8.9).difference(R(-2.0, 6.2, 2.0, 9.3)), loop(R(-1.3, 6.9, 1.3, 8.6), 0.45),
           ln([(0, 0.8), (0, 6.0)], 0.5), C(-9.6, 5.4, 1.8), C(9.6, 5.4, 1.8), R(-6.6, 0.4, -1, 2.3), R(1, 0.4, 6.6, 2.3)]
    return yard("Santa", soft(U(coat, C(0, 20, 5.6), hat, C(6.6, 31.6, 2.3), brim, arms), 0.4), ink)


@deco
def angel():
    wing = blob((2.2, 16.5), (6.5, 22.5), (11.5, 23), (13.2, 18.5), (11.5, 13), (6, 10.2))
    body = soft(U(P((-9.5, -1), (9.5, -1), (3, 16.5), (-3, 16.5)), C(0, 20.6, 4.3), E(0, 25.9, 4.6, 1.5), wing, flip(wing)), 0.5)
    ink = [C(0, 20.6, 4.3).difference(C(0, 19.2, 4.5)), ln(arc(-1.6, 20.0, 0.9, 0.7, math.pi, math.tau, 6), 0.45), ln(arc(1.6, 20.0, 0.9, 0.7, math.pi, math.tau, 6), 0.45),
           ln(arc(0, 18.9, 1.2, 0.8, math.radians(200), math.radians(340), 6), 0.45), loop(E(0, 25.9, 3.3, 0.6), 0.45), ln(wig((-8.2, 2.8), (8.2, 2.8), 0.7, 5), 0.6),
           star(0, 7.6, 2.3, 1.0), loop(C(0, 12.6, 1.5), 0.5), ln([(-2.8, 15.6), (-1.0, 13.4)], 0.5), ln([(2.8, 15.6), (1.0, 13.4)], 0.5)]
    for f in (-1, 1):
        ink += [ln([(f * x, z) for x, z in curve((4.6, 17.2), (8, 20.6), (11.2, 19.8))], 0.5), ln([(f * x, z) for x, z in curve((5.6, 14.4), (8.8, 16.6), (11.4, 15.4))], 0.5)]
    return yard("angel", body, ink)


@deco
def cupcake():
    cup = P((-6, 0), (6, 0), (7.6, 8.8), (-7.6, 8.8))
    body = U(cup, E(0, 10.8, 8.6, 3.3), E(0, 14.4, 6.4, 2.9), E(0, 17.4, 4.2, 2.4), C(0, 19.6, 1.9), C(0, 21.6, 2.1))
    ink = [ln(wig((-7.2, 8.9), (7.2, 8.9), 0.6, 6), 0.6), C(0, 21.6, 1.7).difference(C(-0.5, 22.1, 0.45))]
    for x, z, a in ((-4.6, 11.4, 30), (0.6, 10.6, -20), (4.8, 11.5, 60), (-2.2, 14.7, -40), (2.6, 14.3, 20), (0, 17.5, 0)):
        ink.append(ln([(x - 0.8 * math.cos(math.radians(a)), z - 0.8 * math.sin(math.radians(a))), (x + 0.8 * math.cos(math.radians(a)), z + 0.8 * math.sin(math.radians(a)))], 0.55))
    lines = [LineString([(x * 0.82, 0.8), (x, 7.8)]) for x in (-5.4, -3.2, -1.1, 1.1, 3.2, 5.4)]
    return yard("cupcake", body, ink, lines)


@deco
def train():
    shape = U(R(-12, 3.5, -3, 16.5), R(-13.4, 15.8, -1.6, 18.2, 0.8), R(-3.5, 4.5, 10.5, 11.5, 1.0), R(5.6, 11, 8.6, 15.2), P((4.6, 15), (9.6, 15), (10.2, 17.4), (4.0, 17.4)),
              C(0.6, 11.6, 2.2), C(-7.5, 4.6, 3.9), C(3, 3.8, 3.1), C(9, 3.8, 3.1), P((10.5, 1.5), (15, 1.5), (10.5, 7.5)))
    ink = [loop(R(-10.4, 10.0, -4.6, 14.6), 0.55), loop(C(-7.5, 4.6, 2.7), 0.5), C(-7.5, 4.6, 0.9), loop(C(3, 3.8, 2.0), 0.5), C(3, 3.8, 0.7), loop(C(9, 3.8, 2.0), 0.5), C(9, 3.8, 0.7),
           ln([(0.6, 7.4), (0.6, 11)], 0.5), ln([(6.4, 7.4), (6.4, 11)], 0.5), P((4.5, 15.7), (9.7, 15.7), (9.9, 17), (4.3, 17)), ln([(11.4, 2.4), (11.4, 5.6)], 0.45),
           ln([(12.8, 2.4), (12.8, 3.8)], 0.45), ln([(-12.6, 17), (-2.4, 17)], 0.5)]
    return yard("toy train", U(soft(shape, 0.4), R(-15, 0, 15.6, 2.4, 0.5), R(-15, 0, 15.6, 1.2)), ink)


@deco
def igloo():
    dome = Polygon(arc(0, 0, 15.5, 16, 0, math.pi, 28))
    door = U(R(-3.0, 0, 3.0, 4.6), C(0, 4.6, 3.0))
    porch_ = U(R(-4.7, 0, 4.7, 4.6), C(0, 4.6, 4.7))
    ink = [door.buffer(-0.5).intersection(box(-9, 0.4, 9, 20)), porch_.difference(porch_.buffer(-0.55)).intersection(box(-9, 0.4, 9, 20))]
    tiers = (1.1, 4.3, 7.5, 10.6, 13.4)
    rows = [LineString([(-16, z), (16, z)]).difference(porch_.buffer(0.9)) for z in tiers[1:]]
    joints = []
    for k, (z0, z1) in enumerate(zip(tiers, tiers[1:])):
        half = 15.5 * math.sqrt(1 - (z1 / 16) ** 2) - 1.2              # how far out this course reaches at its top
        n = max(1, round(half / 2.3))
        xs = [half * (2 * i + 1 - (k % 2)) / (2 * n) for i in range(n + 1)]
        joints += [LineString([(f * x, z0), (f * x, z1)]) for x in xs for f in (-1, 1) if 0.4 < x < half and not porch_.buffer(1.2).intersects(Point(f * x, (z0 + z1) / 2))]
    snow = U(*[C(x, 0.2, r) for x, r in ((-15.2, 2.2), (15.4, 2.0), (-12.0, 1.5), (12.4, 1.4))]).intersection(box(-20, 0, 20, 9))
    return yard("igloo", U(dome, snow), ink, [l for g in rows for l in lines_of(g)], whole=joints)


@deco
def candle():
    _, stripes = tube([(0, 4.6), (0, 20.6)], 6.6, 4.2, 1.8, 2.4)
    hl, hr = leaf(-2.4, 3.2, 7.4, 3.4, 168), leaf(2.4, 3.2, 7.4, 3.4, 12)
    shape = U(R(-3.3, 2, 3.3, 22, 0.5), C(-1.9, 22, 1.5), C(1.3, 22.3, 1.9), R(1.5, 17.6, 3.3, 22), blob((0, 31.6), (2.6, 26.6), (1.8, 23.6), (0, 22.8), (-1.8, 23.6), (-2.6, 26.6)), hl, hr)
    ink = stripes + [blob((0, 29), (1.3, 26.4), (0, 24.2), (-1.3, 26.4)), ln([(-8.4, 3.4), (-3.8, 3.2)], 0.45), ln([(3.8, 3.2), (8.4, 3.4)], 0.45), C(-0.9, 3.4, 0.8), C(0.9, 3.4, 0.8)]
    return yard("candle", U(soft(shape, 0.3), R(-8.4, 0, 8.4, 2.4)), ink)


@deco
def teddy():
    shape = U(E(0, 8.2, 6.6, 7.0), C(0, 16.6, 5.3), C(-4.3, 20.7, 2.3), C(4.3, 20.7, 2.3), E(-6.8, 9.6, 2.3, 4.2, -20), E(6.8, 9.6, 2.3, 4.2, 20), C(-5.2, 2.8, 3.2), C(5.2, 2.8, 3.2))
    ink = [C(-1.9, 17.6, 0.65), C(1.9, 17.6, 0.65), loop(E(0, 15.3, 2.5, 1.9), 0.45), E(0, 15.9, 0.9, 0.6), C(-4.3, 20.7, 1.1), C(4.3, 20.7, 1.1), loop(E(0, 7.6, 3.6, 4.0), 0.5),
           C(-5.2, 2.8, 1.5), C(5.2, 2.8, 1.5), P((0, 11.9), (-2.8, 13.2), (-2.8, 10.6)), P((0, 11.9), (2.8, 13.2), (2.8, 10.6))]
    return yard("teddy bear", U(soft(shape, 0.4), mound(18, 2.2)), ink)


@deco
def stop_sign():
    pole, stripes = tube([(0, 0), (0, 22)], 4.4)
    plate = Polygon([(11.8 * math.cos(math.radians(22.5 + 45 * i)), 31 + 11.8 * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)])
    snow = U(*[C(x, 41.6, r) for x, r in ((-3.4, 1.9), (0.4, 2.3), (3.8, 1.8))])
    ink = [g for g in stripes if 3.4 < g.centroid.y < 18.6] + [loop(plate.buffer(-1.2), 0.5), text("SANTA", 2.4, 0, 35.7), text("STOP", 4.2, 0, 30.9), text("HERE", 2.4, 0, 26.0)]
    return yard("Santa stop sign", U(pole, plate, snow, mound(15, 2.6)), ink)


# ------------------------------------------------------------------ decorations: the roof ridge
S_ = RIDER_SEAT


@deco
def chimney():
    snow = U(*[C(x, S_ + z, r) for x, z, r in ((-5.2, 24.2, 2.6), (0, 25, 3.3), (5.2, 24.2, 2.6))])
    rows, joints = courses(-6.5, 6.5, S_ - 5.5, S_ + 20, 3.0, 4.4)
    return ridge("chimney", U(R(-6.5, -30, 6.5, S_ + 21), R(-8.2, S_ + 20.5, 8.2, S_ + 23.8, 0.8), snow), [], rows, whole=joints)


@deco
def stuck_santa():
    leg, stripes = tube([(2.4, S_ + 12.6), (5.6, S_ + 23.4)], 4.2, 3.0, 1.3, 1.2)
    boot = E(7.1, S_ + 25.4, 3.9, 2.5, 20)
    rows, joints = courses(-7.5, 7.5, S_ - 5.5, S_ + 10, 3.0, 5.0)
    body = U(R(-7.5, -30, 7.5, S_ + 11), R(-9.2, S_ + 10.5, 9.2, S_ + 13.6, 0.8), leg, flip(leg), boot, flip(boot))
    ink = [g for g in stripes if g.centroid.y > S_ + 14.6] + [boot.buffer(-0.5)]
    return ridge("boots in the chimney", body, ink + [flip(g) for g in ink], rows, whole=joints)


@deco
def star_finial():
    body = U(P((-5.5, -30), (5.5, -30), (5.5, S_ + 4.6), (3.2, S_ + 8), (-3.2, S_ + 8), (-5.5, S_ + 4.6)), R(-3.2, -30, 3.2, S_ + 15), star(0, S_ + 19.5, 12.5, 5.6))
    return ridge("star finial", body, [loop(star(0, S_ + 19.5, 8.0, 3.6), 0.6), C(0, S_ + 19.5, 1.3)])


@deco
def weathervane():
    z = S_ + 23
    rooster = blob((-2.5, z), (2.5, z), (5.6, z + 2.6), (6.6, z + 6.6), (9, z + 7.6), (7.2, z + 9), (6.6, z + 11.4), (4.8, z + 10), (3.6, z + 7), (1.2, z + 4.6), (-2, z + 5),
                   (-5, z + 8.6), (-9, z + 10.4), (-8, z + 5.6), (-6, z + 2))
    arrow = U(R(-15, S_ + 17, 15, S_ + 20), P((14, S_ + 14), (21.5, S_ + 18.5), (14, S_ + 23)),
              P((-12.5, S_ + 18.5), (-18, S_ + 23.6), (-21.5, S_ + 23.6), (-17.5, S_ + 18.5), (-21.5, S_ + 13.4), (-18, S_ + 13.4)))
    body = U(P((-6, -30), (6, -30), (6, S_ + 4.6), (2.2, S_ + 9), (-2.2, S_ + 9), (-6, S_ + 4.6)), R(-1.9, S_, 1.9, S_ + 24), C(0, S_ + 12.6, 3.1), arrow, rooster)
    ink = [C(6.5, z + 8.5, 0.5), ln(curve((-1.6, z + 2.4), (1.6, z + 1.6), (3.4, z + 4)), 0.5), loop(C(0, S_ + 12.6, 1.7), 0.5), ln([(-11, S_ + 18.5), (12.6, S_ + 18.5)], 0.5),
           ln([(-16.6, S_ + 21.4), (-14.6, S_ + 18.9)], 0.45), ln([(-16.6, S_ + 15.6), (-14.6, S_ + 18.1)], 0.45)]
    return ridge("weathervane", soft(body, 0.3), ink)


@deco
def bell_tower():
    bell_ = blob((-1.9, S_ + 19), (1.9, S_ + 19), (3, S_ + 15), (5.2, S_ + 11.2), (-5.2, S_ + 11.2), (-3, S_ + 15))
    body = U(R(-11.5, -30, 11.5, S_ + 6), R(-11.5, S_ + 5, -8.3, S_ + 22), R(8.3, S_ + 5, 11.5, S_ + 22), P((-14.5, S_ + 21), (14.5, S_ + 21), (0, S_ + 33)), C(0, S_ + 34, 1.9),
             R(-1.3, S_ + 18.5, 1.3, S_ + 21.5), bell_, C(0, S_ + 10.4, 1.5))
    ink = [ln([(-4.2, S_ + 12.5), (4.2, S_ + 12.5)], 0.6), heart(6.6, S_ + 2.8, 1.6), heart(-6.6, S_ + 2.8, 1.6)]
    return ridge("bell tower", body, ink, scales(-14.5, 14.5, S_ + 21.6, S_ + 33, 4.2, 2.8))


@deco
def doves():
    bird = U(E(7.6, S_ + 10.6, 5.4, 3.5, -14), C(3.2, S_ + 13.6, 2.6), P((11, S_ + 11.6), (17, S_ + 15.6), (16.2, S_ + 10.2), (12.5, S_ + 8.6)),
             P((1.0, S_ + 14.4), (-0.3, S_ + 13.6), (1.0, S_ + 12.8)))
    snow = U(*[C(x, S_ + 6.6, r) for x, r in ((-9, 2.4), (-3, 2.0), (3, 2.0), (9, 2.4))])
    body = U(R(-13, -30, 13, S_ + 6.5), snow, bird, flip(bird), heart(0, S_ + 18.4, 5.6))             # the heart rests on both their heads
    half = [loop(leaf(5.0, S_ + 11.4, 6.4, 3.0, -16), 0.5), C(2.7, S_ + 14.2, 0.45), ln([(13, S_ + 11.4), (15.6, S_ + 13.4)], 0.45), ln([(13.2, S_ + 10.4), (15.4, S_ + 11.2)], 0.45)]
    return ridge("two doves", body, half + [flip(g) for g in half] + [heart(0, S_ + 19.3, 2.6)])


@deco
def roof_bow():
    ribbon = blob((2.5, S_ + 8), (8, S_ + 14.5), (15.5, S_ + 15), (18, S_ + 9.5), (15, S_ + 4.5), (8, S_ + 4))
    tail = P((2, ROOF_OUT + 3.6), (19.5, ROOF_OUT - 13.9), (19.5, -40), (2, -40)).difference(P((19.8, ROOF_OUT - 13.2), (19.8, ROOF_OUT - 19.8), (16.6, ROOF_OUT - 13.6)))
    body = U(R(-4.6, -40, 4.6, S_ + 8), R(-4.6, S_ + 2, 4.6, S_ + 11.5, 1.6), ribbon, flip(ribbon), tail, flip(tail))
    half = [loop(ribbon.buffer(-1.9), 0.5), ln([(5.6, ROOF_OUT - 2.5), (15.6, ROOF_OUT - 12.5)], 0.5), ln([(2.2, S_ + 5.4), (3.0, S_ + 9.8)], 0.5)]
    return ridge("big bow", body, half + [flip(g) for g in half])


@deco
def moon():
    crescent = soft(C(-1, S_ + 18.5, 11.5).difference(C(4, S_ + 21.5, 9.6)), 0.6)
    body = U(P((-5.5, -30), (5.5, -30), (5.5, S_ + 4.6), (3, S_ + 8), (-3, S_ + 8), (-5.5, S_ + 4.6)), crescent, ln([(-1.7, S_ + 28.4), (1.9, S_ + 21.8)], 2.4),
             star(1.9, S_ + 21.8, 5.0, 2.3, rot=154.0))
    ink = [ln(arc(-6.6, S_ + 21.6, 1.6, 1.0, math.pi, math.tau, 8), 0.5), ln(arc(-5.6, S_ + 16.2, 2.6, 1.8, math.radians(215), math.radians(330), 8), 0.5), C(-8.6, S_ + 17.6, 0.7),
           C(1.9, S_ + 21.8, 0.9)]
    return ridge("moon and star", body, ink)


@deco
def ho_ho_ho():
    plaque = R(-18.5, S_ + 5.5, 18.5, S_ + 17, 1.6)
    snow = U(*[C(x, S_ + 17.2, r) for x, r in ((-14, 2.2), (-9, 2.8), (-3.5, 2.5), (2, 3.0), (8, 2.6), (13.5, 2.3))])
    return ridge("HO HO HO banner", U(R(-6.5, -30, 6.5, S_ + 7), plaque, snow), [text("HO HO HO", 4.2, 0, S_ + 11.2), loop(plaque.buffer(-1.1), 0.45)])


@deco
def owl():
    tufts = U(P((-6.4, S_ + 23.2), (-5.4, S_ + 29.4), (-1.4, S_ + 25.6)), P((6.4, S_ + 23.2), (5.4, S_ + 29.4), (1.4, S_ + 25.6)))
    snow = U(*[C(x, S_ + 5.4, r) for x, r in ((-8, 2.2), (-3, 1.8), (3, 1.8), (8, 2.2))])
    body = U(R(-10, -30, 10, S_ + 5.5), snow, soft(U(E(0, S_ + 12.6, 7.4, 8.6), E(0, S_ + 21.4, 6.9, 5.4), tufts), 0.5))
    ink = [loop(C(-2.9, S_ + 21.8, 2.3), 0.5), loop(C(2.9, S_ + 21.8, 2.3), 0.5), C(-2.9, S_ + 21.8, 0.9), C(2.9, S_ + 21.8, 0.9), P((-1.1, S_ + 20.3), (1.1, S_ + 20.3), (0, S_ + 18.4)),
           ln(curve((-6.6, S_ + 16.4), (-5.0, S_ + 11.6), (-5.8, S_ + 7.6)), 0.5), ln(curve((6.6, S_ + 16.4), (5.0, S_ + 11.6), (5.8, S_ + 7.6)), 0.5)]
    for z, xs in ((S_ + 15.4, (-1.8, 1.8)), (S_ + 12.6, (-3.2, 0, 3.2)), (S_ + 9.8, (-1.8, 1.8))):
        ink += [ln(arc(x, z + 1.0, 1.3, 1.3, math.radians(200), math.radians(340), 6), 0.45) for x in xs]
    return ridge("owl", body, ink)


# ------------------------------------------------------------------ decorations: hanging from the rail ends
@deco
def wreath():
    z = -18.5
    ringed = U(C(0, z, 11.0), *[C(10.2 * math.cos(i * math.tau / 14), z + 10.2 * math.sin(i * math.tau / 14), 2.7) for i in range(14)])
    b, bi = bow(0, z - 10.2, 5.0)
    ink = []
    for i in range(14):
        a = i * math.tau / 14 + 0.22
        x, y = 8.7 * math.cos(a), z + 8.7 * math.sin(a)
        ink.append(loop(leaf(x, y, 4.4, 2.2, math.degrees(a) + (55 if i % 2 else 125)), 0.45))
        if i % 3 == 0:
            ink += [C(x - 0.9, y, 0.75), C(x + 0.9, y, 0.75)]
    ink = [g for g in ink if not g.intersects(b.buffer(0.5)) and g.centroid.y < LOOP_BOT - 1.0]
    return hang("wreath", U(ringed, b), ink + bi, holes=[C(0, z, 6.2)])


@deco
def hanging_star():
    return hang("star", star(0, -13.4, 15, 6.6), [loop(star(0, -13.6, 10.2, 4.5), 0.6), C(0, -13.8, 1.4)])


@deco
def snowflake():
    z, arms, ink = -20.5, [], []
    for k in range(6):
        a = math.pi / 2 + k * math.pi / 3
        ux, uy = math.cos(a), math.sin(a)
        arms.append(ln([(0, z), (12.2 * ux, z + 12.2 * uy)], 3.2))
        for f, length in ((0.56, 4.6), (0.8, 3.2)):
            for sgn in (-1, 1):
                b = a + sgn * math.pi / 3
                arms.append(ln([(12.2 * f * ux, z + 12.2 * f * uy), (12.2 * f * ux + length * math.cos(b), z + 12.2 * f * uy + length * math.sin(b))], 2.6))
        ink.append(ln([(2.4 * ux, z + 2.4 * uy), (10.8 * ux, z + 10.8 * uy)], 0.5))
    hexa = Polygon([(5.4 * math.cos(i * math.pi / 3), z + 5.4 * math.sin(i * math.pi / 3)) for i in range(6)])
    top = EYE_W / 2 + 3.0                                              # the gusset under the tab starts just inside the tab's own width
    body = U(hexa, P((-top, LOOP_BOT + 0.8), (top, LOOP_BOT + 0.8), (1.6, -13), (-1.6, -13)), ln([(0, z), (0, -6)], 3.2), *arms)
    return hang("snowflake", body, ink + [loop(hexa.buffer(-1.7), 0.5)])


@deco
def hanging_heart():
    z = -15.8
    icing = heart(0, z - 0.3, 9.4)
    dots = [C(x, y, 0.6) for x, y in (icing.exterior.interpolate(i / 22, normalized=True).coords[0] for i in range(22)) if y < LOOP_BOT - 1.2]
    return hang("heart", U(heart(0, z, 12.2), R(-4.8, -13.5, 4.8, -7)), dots + [loop(heart(0, z - 0.9, 6.0), 0.55), heart(0, z - 1.0, 2.6)])


@deco
def bell():
    shape = blob((-3.2, -7.2), (3.2, -7.2), (5.4, -10.5), (6.8, -17), (8.2, -22.5), (12, -26.8), (11, -28.6), (-11, -28.6), (-12, -26.8), (-8.2, -22.5), (-6.8, -17), (-5.4, -10.5))
    ink = [R(-12.5, -28.3, 12.5, -26.6), ln([(-8.0, -23.8), (8.0, -23.8)], 0.55), loop(leaf(0, -12.8, 5.6, 2.8, 200), 0.45), loop(leaf(0, -12.8, 5.6, 2.8, -20), 0.45),
           C(-0.9, -12.0, 0.8), C(0.9, -12.0, 0.8), C(0, -13.6, 0.8), ln(curve((-4.6, -17), (-5.4, -20.4), (-7.0, -22.8)), 0.5), C(0, -30.2, 1.6)]
    return hang("bell", U(shape, C(0, -30.2, 2.5)), ink)


@deco
def peppermint():
    z, ink = -18.3, [C(0, -18.3, 1.3)]
    for k in range(6):
        a = k * math.pi / 3
        rr = [1.9 + (10.0 - 1.9) * i / 10 for i in range(11)]
        edge = lambda off: [(r * math.cos(a + off + 0.9 * r / 10.0), z + r * math.sin(a + off + 0.9 * r / 10.0)) for r in rr]
        ink.append(Polygon(edge(0) + edge(math.pi / 6)[::-1]).buffer(0))
    twist = P((10.2, z), (16.4, z + 4.2), (16.4, z - 4.2))
    half = [ln([(12.0, z), (15.8, z + 2.2)], 0.45), ln([(12.0, z), (15.8, z - 2.2)], 0.45), ln([(12.0, z), (15.9, z)], 0.45)]
    return hang("peppermint", U(C(0, z, 11.3), twist, flip(twist), R(-4.4, -10.5, 4.4, -7)), ink + half + [flip(g) for g in half])


@deco
def bauble():
    zig = [(-11 + 2.2 * i, -19.6 if i % 2 else -22.8) for i in range(11)]
    ink = [ln(zig, 0.6), ln([(-11, -18.0), (11, -18.0)], 0.5), ln([(-11, -24.4), (11, -24.4)], 0.5)] + [C(x, -15.2, 0.7) for x in (-6, -3, 0, 3, 6)]
    ink += [star(x, -27.8, 1.5, 0.7) for x in (-4.4, 0, 4.4)] + [ln([(x, -10.4), (x, -8.6)], 0.4) for x in (-1.9, 0, 1.9)]
    return hang("bauble", U(C(0, -21.2, 11.2), R(-3.6, -11.2, 3.6, -6.5)), ink)


@deco
def noel():
    plaque = R(-15.5, -25.5, 15.5, -11.5, 3.2)
    ink = [text("NOEL", 5.6, 0, -18.5), loop(plaque.buffer(-1.3), 0.5), C(-12.9, -18.5, 0.6), C(12.9, -18.5, 0.6)]
    return hang("NOEL sign", U(plaque, R(-4.8, -12.5, 4.8, -7)), ink)


@deco
def mitten():
    hand = blob((-6.6, -12), (6.6, -12), (7.4, -20), (6.6, -27.4), (3.0, -32.6), (-2.0, -33.0), (-5.8, -29.6), (-7.2, -22))
    thumb = E(8.6, -20.4, 2.9, 4.8, -26)
    cuff = R(-8.2, -15.2, 8.2, -9.2, 1.4)
    flake = [ln([(2.0 + 3.6 * math.cos(a), -23.4 + 3.6 * math.sin(a)), (2.0 - 3.6 * math.cos(a), -23.4 - 3.6 * math.sin(a))], 0.55) for a in (math.pi / 2, math.pi / 6, -math.pi / 6)]
    ink = [R(-7.8, -11.6, 7.8, -10.5), R(-7.8, -13.9, 7.8, -12.8), ln(wig((-5.4, -17.2), (5.8, -17.2), 0.6, 4), 0.55), C(2.0, -23.4, 1.0)] + flake
    ink += [C(x, z, 0.6) for x, z in ((-3.6, -21.2), (-3.2, -27.4), (0.6, -29.8), (-4.6, -24.6))]
    return hang("mitten", U(soft(U(hand, thumb), 0.5), cuff, R(-4.8, -10, 4.8, -7)), ink)


@deco
def crossed_canes():
    line = [(-8.5, -33.4), (5.2, -14.2)] + arc(9.25, -17.1, 5.0, 5.0, math.radians(144.4), math.radians(-48), 14)[1:]
    cane, stripes = tube(line, 4.4, 3.2, 1.4, 1.5)
    b, bi = bow(0, -21.6, 4.4)
    under = [f for g in stripes for f in polys_of(flip(g).difference(cane.buffer(0.7))) if f.area > 1.0]        # the left-hand cane lies behind the other
    ink = [f for g in stripes + under for f in polys_of(g.difference(b.buffer(0.8))) if f.area > 1.0 and f.centroid.y < -11.5] + bi
    return hang("crossed candy canes", U(cane, flip(cane), b, R(-4.8, -18.5, 4.8, -7)), ink)


# ------------------------------------------------------------------ decorations: hooked on the side walls
# Each bracket is cut once for each wall, turned over for the left one so its engraving still faces the front.
@deco
def lantern_arm():
    def make(side):
        glass = P((14.2, 18.4), (20.4, 18.4), (19.6, 9.6), (15.0, 9.6))
        cap = P((13.2, 18.2), (21.4, 18.2), (19.0, 21.0), (15.6, 21.0))
        body = U(R(0, 22.6, 19.5, 25.6), C(19.6, 24.1, 2.3), ln(arc(12.5, 11.5, 10.5, 10.5, math.pi, math.pi / 2, 12), 2.6), R(16.2, 19.8, 18.4, 23), cap, glass,
                 R(14.4, 8.2, 20.2, 9.8, 0.4), C(17.3, 7.4, 1.4))
        ink = [cap.buffer(-0.5), loop(glass.buffer(-1.0), 0.5), blob((17.3, 16.4), (18.5, 13.8), (17.3, 11.8), (16.1, 13.8)), ln([(1.4, 24.1), (15, 24.1)], 0.5)]
        return wall("lantern arm", body, ink, side=side)
    return [make(1), make(-1)]


@deco
def stockings():
    def make(side):
        shapes, ink = [R(0, 22.8, 21.5, 25.6), C(22, 24.2, 2.3)], []
        for i, x in enumerate((9.5, 19.0)):
            foot = E(x + 1.5, 10.2, 3.9, 2.5)
            shapes += [R(x - 2.9, 18.6, x + 2.9, 22.9, 0.7), R(x - 2.3, 10.5, x + 2.3, 19), foot]
            ink += [foot.intersection(box(x + 2.4, 0, 99, 99)), C(x - 1.0, 10.1, 1.2)]
            ink += [R(x - 2.3, z, x + 2.3, z + 1.1) for z in (15.6, 13.2)] if i == 0 else [C(x + dx, z, 0.6) for dx, z in ((-0.9, 16.6), (0.9, 14.8), (-0.8, 13.0))]
        return wall("stockings", U(*shapes), ink, side=side)
    return [make(1), make(-1)]


@deco
def robin():
    def make(side):
        d = 1.6
        breast = E(19 + d, 31.6, 5.2, 3.9, 12)
        bird = U(breast, C(22.6 + d, 34.6, 2.8), P((25 + d, 35.2), (27.6 + d, 34.4), (25 + d, 33.6)), P((15.2 + d, 32.6), (12.7 + d, 34.6), (12.9 + d, 31.2), (15 + d, 30.2)),
                 R(18 + d, 26.6, 20.6 + d, 29))
        leaves = U(leaf(8, 21.9, 7.6, 3.6, 235), leaf(8.6, 21.9, 7.6, 3.6, 300))
        body = U(P((0, 19.5), (0, 23.5), (26.6, 28.5), (27.8, 26.5)), bird, leaves, C(8.3, 21.0, 1.6))
        ink = [breast.intersection(E(21.6 + d, 30.4, 3.2, 2.7)), C(23.3 + d, 35.1, 0.5), ln(curve((15.6 + d, 32.4), (18.8 + d, 30.6), (21.2 + d, 31.6)), 0.5),
               ln([(8, 21.4), (5.2, 17.4)], 0.45), ln([(8.8, 21.4), (11.4, 17.0)], 0.45), C(7.6, 21.6, 0.75), C(9.2, 21.6, 0.75), ln([(4, 21.6), (12, 23.2)], 0.45),
               ln([(14, 24.8), (23, 26.6)], 0.45)]
        return wall("robin on a branch", body, ink, side=side)
    return [make(1), make(-1)]


@deco
def shop_sign():
    def make(side):
        board = R(7, 8, 25.5, 20.2, 1.2)
        body = U(R(0, 22.6, 26, 25.4), C(26.2, 24, 2.3), P((4.2, 22.8), (7.4, 22.8), (4.2, 19.6)), R(9.4, 19.6, 11.6, 23), R(21, 19.6, 23.2, 23), board)
        ink = [loop(board.buffer(-1.0), 0.45)] + [Polygon(arc(16.25 + dx, 10.4, 1.1, 1.5, 0, math.pi)) for dx in (-4, 0, 4)]
        word = "CANDY" if side > 0 else "COCOA"
        p = wall("%s shop sign" % word, body, ink, side=side)
        p.engrave += polys_of(text(word, 2.8, side * 16.25, 15.6))     # lettering is never mirrored
        return p
    return [make(1), make(-1)]


@deco
def bird_house():
    def make(side):
        house = P((13.2, 8.6), (21.8, 8.6), (21.8, 16.8), (17.5, 21.0), (13.2, 16.8))
        eaves = P((11.8, 15.0), (17.5, 20.4), (23.2, 15.0), (23.2, 16.8), (17.5, 22.2), (11.8, 16.8))
        hole = C(17.5, 13.3, 1.9)
        body = U(R(0, 22.6, 19.5, 25.6), C(19.6, 24.1, 2.3), ln(arc(12.5, 11.5, 10.5, 10.5, math.pi, math.pi / 2, 12), 2.6), R(16.4, 20.6, 18.6, 23), house, eaves,
                 R(12.2, 7.2, 22.8, 9.0, 0.6))
        ink = [eaves.buffer(-0.45), loop(hole.buffer(0.95), 0.45), C(17.5, 10.2, 0.6), ln([(1.4, 24.1), (15, 24.1)], 0.5)]
        return wall("birdhouse", body, ink, holes=[hole], side=side)
    return [make(1), make(-1)]


@deco
def tree_shelf():
    def make(side):
        cx = 20.5
        tiers = [P((cx - hw, z0), (cx + hw, z0), (cx, z0 + 8.4)) for hw, z0 in ((6.4, 30.2), (5.2, 34.6), (4.0, 39.0))]
        pot = P((cx - 2.9, 25.2), (cx + 2.9, 25.2), (cx + 3.7, 30.6), (cx - 3.7, 30.6))
        body = U(R(0, 22.6, 28, 25.4, 0.6), R(0, 22.6, 6, 25.4), ln(arc(14.5, 11.4, 12.5, 12.5, math.pi, math.pi / 2, 12), 2.6), pot, soft(U(*tiers), 0.5),
                 C(cx, 47.6, 1.5), C(27, 25.6, 1.5))
        ink = [R(cx - 3.3, 27.4, cx + 3.3, 28.5), C(cx, 47.6, 0.8), ln([(1.4, 24.0), (12.5, 24.0)], 0.5)]
        for hw, z0 in ((6.4, 30.2), (5.2, 34.6), (4.0, 39.0)):
            ink += [ln(quad((cx - hw * 0.62, z0 + 2.6), (cx, z0 + 0.6), (cx + hw * 0.62, z0 + 2.6)), 0.55), C(cx, z0 + 3.9, 0.7)]
        return wall("little tree on a shelf", body, ink, side=side)
    return [make(1), make(-1)]


def decorations():
    """Every design once, in catalogue order."""
    out = []
    for f in DECOS:
        made = f()
        out += made if isinstance(made, list) else [made]
    return out


def house_section(y):
    """The house cut through at depth y on the plate and seen from the front (x across the plate, z up from it):
    what a decoration standing there has to keep clear of."""
    solid = []
    if PY - OV_END - T / 2 < y < PY + D + OV_END + T / 2:              # under the roof
        solid += [affinity.translate(eave(), PX + W, 0), affinity.translate(flip(eave()), PX, 0)]
    if PY - T / 2 < y < PY + D + T / 2:
        solid += [box(PX, 0, PX + T, H), box(PX + W - T, 0, PX + W, H)]
    return U(*solid) if solid else Polygon()


def side_misfits(designs, room=0.5):
    """Yard pieces that would touch the eaves in the slots beside the house: (those on the left, those on the right)."""
    out = []
    for row in ("left side", "right side"):
        x, y = YARD[row][0]
        eaves = house_section(y).buffer(room)
        out.append([p.name for p in designs if p.kind == "yard" and len(p.tabs) == 1
                    and affinity.translate(p.cut, x, 0).intersects(eaves)])
    return out


# ------------------------------------------------------------------ output
MARGIN = 6.0                         # bare wood kept all round a sheet
APART = 6.0                          # bare wood kept between two parts; a sheet too full for that gets the widest spacing it has room for
CLOSEST = 2.5                        # but never less than this: decorations that need less run on to another sheet
ROOM = SHEET - 2 * MARGIN
BOARD = (600.0, 300.0)               # the one board that takes the whole kit in a single job: it fits a 615 x 320 mm bed
SNUG = 3.0                           # bare wood kept between two parts on that board, where they are packed close


def spacings(most=APART):
    """The spacings to try on a sheet: the one asked for, then narrower ones, a tenth of a millimetre at a time."""
    return [round(most - 0.1 * i, 1) for i in range(int(round((most - CLOSEST) * 10)) + 1)]


def span(parts):
    """Width and height of the box round one part or several."""
    b = [p.cut.bounds for p in parts]
    return max(q[2] for q in b) - min(q[0] for q in b), max(q[3] for q in b) - min(q[1] for q in b)


# A sheet is drawn up as blocks: a cell is a part, across() is blocks side by side, down() is blocks one above the other.
def cell(*parts):
    """One part, or parts already fitted against one another, laid out as a single block."""
    return ("cell", list(parts))


def across(*kids):
    """Blocks side by side. A block that is not there (None) is left out."""
    kids = [k for k in kids if k]
    return ("row", kids) if kids else None


def down(*kids):
    """Blocks one above the other, the first at the top."""
    kids = [k for k in kids if k]
    return ("col", kids) if kids else None


def measure(node, gap):
    """Width and height a block needs with `gap` between its parts."""
    if node[0] == "cell":
        return span(node[1])
    sizes = [measure(k, gap) for k in node[1]]
    i = 0 if node[0] == "row" else 1                                   # the way its blocks run: 0 across, 1 down
    run, reach = sum(s[i] for s in sizes) + gap * (len(sizes) - 1), max(s[1 - i] for s in sizes)
    return (run, reach) if i == 0 else (reach, run)


def arrange(node, x, y, w, h, gap, out, most=None):
    """Place a block in the box whose lower left corner is (x, y). A row or a column shares the room it has to spare equally
    between its blocks: the first and the last reach the ends of the box and every space is `gap` or more.
    `most` caps those spaces, for a sheet with too little on it to fill; what is left over is split between the two ends."""
    kind, kids = node
    if kind == "cell":                                                 # centred across its box, standing on the bottom of it
        b = [p.cut.bounds for p in kids]
        x0, x1, y0 = min(q[0] for q in b), max(q[2] for q in b), min(q[1] for q in b)
        out += [shift(p, x + (w - (x1 - x0)) / 2 - x0, y - y0) for p in kids]
        return
    sizes = [measure(k, gap) for k in kids]
    i = 0 if kind == "row" else 1
    room = (w, h)[i] - sum(s[i] for s in sizes)
    step = room / (len(kids) - 1) if len(kids) > 1 else 0.0
    if most is not None:
        step = min(step, most)
    at = (room - step * (len(kids) - 1)) / 2
    for k, s in zip(kids, sizes) if kind == "row" else zip(kids[::-1], sizes[::-1]):           # a column is placed from the bottom up
        if kind == "row":
            arrange(k, x + at, y, s[0], h, gap, out, most)
        else:
            arrange(k, x, y + at, w, s[1], gap, out, most)
        at += s[i] + step


def spread(tree, gap, most=None, wide=ROOM, tall=ROOM):
    """The parts of a sheet, placed: the blocks fill a box `wide` by `tall` that starts at the margin."""
    placed = []
    arrange(tree, MARGIN, MARGIN, wide, tall, gap, placed, most)
    return placed


def nest(top, base, gap):
    """`top`, centred over `base` and lowered until the two are `gap` apart: for a part whose outline fits over another's."""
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
    return shift(top, dx, hi)


def columns_of(parts, gap, like, wide=ROOM):
    """Small parts sorted into columns, the tallest first, a row `wide` long at a time. A column is one part, or two of much
    the same width (within `like`) one above the other, whichever fills the height of its row best."""
    size = {id(p): span([p]) for p in parts}
    left = sorted(parts, key=lambda p: (-size[id(p)][1], -size[id(p)][0]))
    cols = []
    while left:
        height, x, pick = size[id(left[0])][1], 0.0, (0,)              # the tallest part left starts a row and sets its height
        while pick:
            cols.append([left[i] for i in pick])
            x += max(size[id(p)][0] for p in cols[-1]) + gap
            left = [p for i, p in enumerate(left) if i not in pick]
            pick, share = None, 0.0
            fit = [i for i, p in enumerate(left) if size[id(p)][1] <= height + 1e-9 and x + size[id(p)][0] <= wide + 1e-9]
            for group in itertools.chain(((i,) for i in fit), itertools.combinations(fit, 2)):
                ws, hs = [size[id(left[i])][0] for i in group], [size[id(left[i])][1] for i in group]
                if sum(hs) + gap * (len(group) - 1) <= height + 1e-9 and max(ws) - min(ws) <= like:
                    filled_share = sum(a * b for a, b in zip(ws, hs)) / (max(ws) * height)
                    if filled_share > share + 1e-9:
                        pick, share = group, filled_share
    return cols


def even_rows(cols, gap, wide=ROOM, tall=ROOM):
    """Columns cut into rows that reach from side to side of a box `wide` by `tall`, the tallest columns in the top row, so
    that the widest space between two neighbours is as narrow as it can be. Returns (the rows, that widest space), or
    (None, None) when the box has not the room."""
    size = lambda col: (max(span([p])[0] for p in col), sum(span([p])[1] for p in col) + gap * (len(col) - 1))
    cols = sorted(cols, key=lambda col: (-size(col)[1], -size(col)[0]))
    dims, n = [size(col) for col in cols], len(cols)
    step = {}                                                          # step[i, j]: the space between neighbours if columns i to j - 1 share a row
    for i in range(n):
        width = -gap
        for j in range(i + 1, n + 1):
            width += dims[j - 1][0] + gap
            if width > wide + 1e-9:
                break
            step[i, j] = gap + (wide - width) / max(j - i - 1, 1)     # a column alone in a row counts the room beside it

    def rows_within(limit):                                            # the lowest stack of rows with no space wider than `limit`
        high, cut = [0.0] + [math.inf] * n, [0] * (n + 1)
        for j in range(1, n + 1):
            for i in range(j):
                if step.get((i, j), math.inf) <= limit + 1e-9 and high[i] + dims[i][1] + gap < high[j]:
                    high[j], cut[j] = high[i] + dims[i][1] + gap, i
        if high[n] - gap > tall + 1e-9:
            return None
        rows, j = [], n
        while j:
            rows.insert(0, cols[cut[j]:j])
            j = cut[j]
        return rows

    limits = sorted(set(step.values()))
    if not limits or not rows_within(limits[-1]):
        return None, None
    lo, hi = 0, len(limits) - 1                                        # the narrowest limit that still gets everything on
    while lo < hi:
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if rows_within(limits[mid]) else (mid + 1, hi)
    return rows_within(limits[lo]), limits[lo]


def rows_block(rows):
    """Rows of columns as one block. In a column of two the shorter part is the top one."""
    return down(*[across(*[cell(col[0]) if len(col) == 1 else down(*[cell(p) for p in sorted(col, key=lambda p: span([p])[1])])
                           for col in row]) for row in rows])


def decoration_sheets(parts):
    """The small parts in even rows: (the placed parts of each sheet, the spacing kept)."""
    def sheet(rows, gap):
        return spread(rows_block(rows), gap, 3 * gap)                  # a sheet with little on it keeps its parts together

    for gap in spacings():                                             # one sheet, at the widest spacing it has room for
        tries = [even_rows(columns_of(parts, gap, like), gap) for like in (1.0, 2.0, 3.0, 4.0)]
        tries = [t for t in tries if t[0]]
        if tries:
            return [sheet(min(tries, key=lambda t: t[1])[0], gap)], gap
    gap, sheets = APART, []                                            # too many for one sheet: fill a sheet, then start the next
    cols = sorted(columns_of(parts, gap, 2.0), key=lambda col: -sum(span([p])[1] + gap for p in col))
    while cols:
        lo, hi = 0, len(cols)                                          # the most columns, tallest first, that one sheet takes
        while lo < hi:
            mid = (lo + hi + 1) // 2
            lo, hi = (mid, hi) if even_rows(cols[:mid], gap)[0] else (lo, mid - 1)
        assert lo, "a decoration is too big for a sheet"
        sheets.append(sheet(even_rows(cols[:lo], gap)[0], gap))
        cols = cols[lo:]
    return sheets, gap


def weld(shapes, top):
    """filled(), with proof that the result reads the same under either fill rule: no engraved outline touches or crosses another."""
    d, welded = filled(shapes, top)
    rings = [LineString(r.coords) for g in polys_of(welded) if g.area >= 0.05
             for r in [g.exterior] + [h for h in g.interiors if Polygon(h).area > 0.03]]
    tree = STRtree(rings)
    for i, a in enumerate(rings):
        for j in tree.query(a):
            assert j <= i or not a.intersects(rings[j]), ("two engraved outlines meet at", a.intersection(rings[j]).bounds)
    return d, welded


def write_sheet(name, placed, gap, wide=SHEET, tall=SHEET):
    for p in placed:
        x0, y0, x1, y1 = p.cut.bounds
        assert min(x0, y0) >= MARGIN - 1e-6 and x1 <= wide - MARGIN + 1e-6 and y1 <= tall - MARGIN + 1e-6, (p.name, p.cut.bounds)
    near = min(((a.cut.distance(b.cut), a.name, b.name) for i, a in enumerate(placed) for b in placed[i + 1:]), default=(gap, "", ""))
    assert near[0] >= gap - 1e-6, ("parts closer than the spacing of their sheet", near)
    wood = unary_union([p.cut for p in placed])
    cut = "".join(outlines(p.cut, tall) for p in placed)
    solid = [g for p in placed for g in p.engrave]
    strips = [l.buffer(LINE / 2, cap_style=2, join_style=1, resolution=4) for p in placed for l in p.lines]
    both, burnt = weld(solid + strips, tall)
    assert burnt.difference(wood.buffer(-0.25)).area < 1e-6, "engraving runs off the wood"
    write_svg(os.path.join(OUT, name), wide, tall, [("engrave", both), ("cut", cut)])
    x0, y0, x1, y1 = wood.bounds
    print(f"{name}: {len(placed)} parts, design measures {x1 - x0:.1f} x {y1 - y0:.1f} mm, parts {math.floor(near[0] * 10 + 1e-6) / 10:.1f} mm apart or more")
    return name


def write_singles(designs):
    """Every decoration again in a file of its own, for cutting spares or just a favourite."""
    where = os.path.join(OUT, "singles")
    os.makedirs(where, exist_ok=True)
    for f in os.listdir(where):
        if f.endswith(".svg"):
            os.remove(os.path.join(where, f))
    slug = lambda t: re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")
    for p in designs:
        x0, y0, x1, y1 = p.cut.bounds
        q, top = p.moved(2 - x0, 2 - y0), y1 - y0 + 4
        strips = [l.buffer(LINE / 2, cap_style=2, join_style=1, resolution=4) for l in q.lines]
        ink = weld(list(q.engrave) + strips, top)[0] if (q.engrave or strips) else ""
        name = f"wall_{slug(p.label)}_{'right' if p.side > 0 else 'left'}" if p.kind == "wall" else f"{p.kind}_{slug(p.name)}"
        write_svg(os.path.join(where, name + ".svg"), round(x1 - x0 + 4, 2), round(top, 2), [("engrave", ink), ("cut", outlines(q.cut, top))])
    print(f"singles/: {len(designs)} decorations, one file each")


def write_fit_test():
    """The three kinds of fit in the kit, on two scraps, to try before cutting a whole sheet."""
    e, top = (EASE - KERF) / 2, 46.0
    yard_slot = box(9 - TAB / 2 + k2, 8.5 - T / 2 - e, 9 + TAB / 2 - k2, 8.5 + T / 2 + e)          # a yard slot, as in the base plate
    press = box(24 - (T - KERF) / 2, 17 - RAIL_GRIP, 24 + (T - KERF) / 2, 18)                     # the slot in a gable peak: the plywood should press in and stay
    rw = (T - KERF + EASE) / 2
    slide = box(38 - rw, 17 - RIDER_DEPTH, 38 + rw, 18)                                           # a notch in the ridge rail: the plywood should slide in and lift out
    strip = Part("fit test strip", box(0, 0, 47, 17).difference(U(yard_slot, press, slide)))
    strip.engrave = [text("YARD", 2.2, 9, 3.6), text("PRESS", 2.2, 24, 4.4), text("SLIDE", 2.2, 38, 5.6)]
    strip.finish()
    key = yard("fit test piece", R(-9, 0, 9, 11.5, 1.6), [heart(0, 6.2, 2.6)])
    placed = [strip.moved(6, 24), key.moved(30, 6)]
    cut = "".join(outlines(p.cut, top) for p in placed)
    write_svg(os.path.join(OUT, "mini_fit_test.svg"), 60, top, [("engrave", weld([g for p in placed for g in p.engrave], top)[0]), ("cut", cut)])
    print(f"mini_fit_test.svg: yard tab {TAB + KERF - EASE:.2f} mm into a slot {TAB - KERF:.2f} x {T - KERF + EASE:.2f} mm, "
          f"press slot {T - KERF:.2f} mm, sliding notch {T - KERF + EASE:.2f} mm")


def check_fit():
    g, s, plate, r, rail = gable(True), side_wall(), base_plate(), roof(), ridge_rail()
    for a, b in FINGERS:                                               # a gable notch is where a side wall finger is
        mid = (a + b) / 2
        assert not g.cut.contains(Point(T / 2, mid)) and s.cut.contains(Point(T / 2, mid))
    for z in (FINGERS[0][0] / 2, (FINGERS[0][1] + FINGERS[1][0]) / 2, (FINGERS[-1][1] + H) / 2):
        assert g.cut.contains(Point(T / 2, z)) and not s.cut.contains(Point(T / 2, z))
    for a, b in GABLE_FEET:
        assert g.cut.contains(Point((a + b) / 2, -T / 2))
        for y in (PY + T / 2, PY + D - T / 2):
            assert not plate.cut.contains(Point(PX + (a + b) / 2, y))
    for a, b in SIDE_FEET:
        assert s.cut.contains(Point((a + b) / 2, -T / 2))
        for x in (PX + T / 2, PX + W - T / 2):
            assert not plate.cut.contains(Point(x, PY + (a + b) / 2))
    for a, b in RAKE_TABS:                                             # roof tabs: same distance from the ridge on both parts
        m = (a + b) / 2
        assert g.cut.contains(Point(W / 2 - C45 * m - C45 * T / 2, APEX - C45 * m + C45 * T / 2))
        for u in (OV_END + T / 2, ROOF_L - OV_END - T / 2):
            assert not r.cut.contains(Point(u, ROOF_S - (m - SET)))
    assert RAKE_TABS[-1][1] < W / 2 / C45 and ROOF_S > RAKE_TABS[-1][1] and RAKE_TABS[0][0] * C45 > RAIL_GRIP
    # the rail: it drops into the gable slots, hangs lower between them, and passes over the bargeboards
    assert not g.cut.contains(Point(W / 2, APEX - RAIL_GRIP + 0.5)) and g.cut.contains(Point(W / 2, APEX - RAIL_GRIP - 0.5))
    mid_gable = HOIST + OV_END + T / 2
    assert rail.cut.contains(Point(mid_gable, -RAIL_GRIP + 0.5)) and not rail.cut.contains(Point(mid_gable, -RAIL_GRIP - 0.3))
    assert rail.cut.contains(Point(HOIST + OV_END + T + 2, -KEEL + 0.6)) and not rail.cut.contains(Point(HOIST + OV_END - T / 2, -HALF - 0.3))
    for d in RIDER_AT:
        assert not rail.cut.contains(Point(HOIST + OV_END + d, RIDER_SEAT + 1)) and rail.cut.contains(Point(HOIST + OV_END + d, RIDER_SEAT - 1))
    assert RIDER_SEAT > ROOF_TOP + 2 and HOIST_TOP - HOIST_DROP > -HALF + 3
    # every slot in the plate is clear of the house, of the edge and of its neighbours
    walls = box(PX, PY, PX + W, PY + D)
    spots = [box(x - TAB / 2, y - T / 2, x + TAB / 2, y + T / 2) for row in YARD.values() for x, y in row]
    for i, slot in enumerate(spots):
        x0, y0, x1, y1 = slot.bounds
        assert slot.distance(walls) > 3 and x0 >= 4 and x1 <= PLATE_W - 4 and y0 >= 4 and y1 <= PLATE_D - 4, slot.bounds
        assert all(slot.distance(o) > 3 for o in spots[i + 1:]), slot.bounds
    print("joint check passed: corner fingers, feet, roof tabs, ridge rail and yard slots all line up")


def house_sheet(brackets):
    """The house in three rows, with the wall brackets in the room beside it: (the parts placed, the brackets left over, the
    spacing kept). Each bargeboard is tucked over the peak of a gable, the shape it was drawn to fit."""
    front, back, side, r, b, plate, rail = gable(True), gable(False), side_wall(), roof(), bargeboard(), base_plate(), ridge_rail()

    def tree(gap):
        spare = list(brackets)

        def a(label):                                                  # a bracket of this design, if there is one left
            for p in spare:
                if p.label == label:
                    spare.remove(p)
                    return cell(p)

        top = across(cell(side), cell(side), a("little tree on a shelf"), a("little tree on a shelf"), a("robin on a branch"))
        middle = across(cell(front, nest(b, front, gap)), cell(back, nest(b, back, gap)),
                        down(across(cell(r), down(a("robin on a branch"), a("CANDY shop sign"))),
                             across(a("stockings"), a("stockings"), a("COCOA shop sign"))))
        bottom = across(cell(plate), down(cell(rail), cell(r)),
                        down(a("lantern arm"), a("lantern arm"), a("birdhouse"), a("birdhouse")))
        return down(top, middle, bottom), spare

    for gap in spacings():
        rows, spare = tree(gap)
        if max(measure(rows, gap)) <= ROOM + 1e-9:
            return spread(rows, gap), spare, gap
    raise AssertionError("the house and its brackets do not fit one sheet")


def one_board(brackets, small):
    """The whole kit packed close on one board, for a single job: the house in two columns with most of the brackets, and
    the small parts in even rows beside it. The rows are as short as they can be with the spaces in them still much alike,
    so the design stops short of the end of the board. Returns (the parts placed, the spacing kept), or (None, None) once
    the kit has outgrown the board."""
    wide, tall = BOARD[0] - 2 * MARGIN, BOARD[1] - 2 * MARGIN
    front, back, side, r, b, plate, rail = gable(True), gable(False), side_wall(), roof(), bargeboard(), base_plate(), ridge_rail()
    parts_of = lambda node: list(node[1]) if node[0] == "cell" else [p for k in node[1] for p in parts_of(k)]

    def rows_in(parts, gap, width):                                    # even rows `width` long, if the parts go in rows that short
        tries = [even_rows(columns_of(parts, gap, like, width), gap, width, tall) for like in (1.0, 2.0, 3.0, 4.0)]
        tries = [t for t in tries if t[0] and t[1] <= 2.5 * gap]
        return min(tries, key=lambda t: t[1])[0] if tries else None

    for gap in spacings(SNUG):
        spare = list(brackets)

        def a(label):                                                  # a bracket of this design, if there is one left
            for p in spare:
                if p.label == label:
                    spare.remove(p)
                    return cell(p)

        cols = [[cell(plate), across(cell(r), cell(r)), across(cell(side), cell(side)),
                 across(cell(rail), a("lantern arm"), a("birdhouse")),
                 across(a("robin on a branch"), a("robin on a branch"), a("CANDY shop sign"), a("COCOA shop sign"))],
                [cell(front, nest(b, front, gap)), cell(back, nest(b, back, gap)),
                 across(a("little tree on a shelf"), a("little tree on a shelf")), across(a("stockings"), a("stockings"))]]
        for col in cols:                                               # a column too tall for the board gives its last rows to the small parts
            while len(col) > 1 and measure(down(*col), gap)[1] > tall + 1e-9:
                spare += parts_of(col.pop())
        house, rest = across(*[down(*col) for col in cols]), small + spare
        most = wide - measure(house, gap)[0] - gap                     # the length left for the small parts
        width = math.floor(sum((span([p])[0] + gap) * (span([p])[1] + gap) for p in rest) / (tall + gap) - gap)        # by area, no rows are shorter
        if measure(house, gap)[1] > tall + 1e-9 or width > most:
            continue
        while width < most and not rows_in(rest, gap, width):
            width = min(width + 4.0, most)
        while rows_in(rest, gap, width - 1.0):
            width -= 1.0
        rows = rows_in(rest, gap, width)
        if rows or not rest:
            block = across(house, rows_block(rows)) if rest else house
            return spread(block, gap, None, measure(block, gap)[0], tall), gap
    return None, None


# ------------------------------------------------------------------ preview drawings (pictures for the README, not cut files)
WOOD, EDGE, BURN, SHADE, GLOW, PAPER = "#e9c98f", "#8a5a2c", "#56320f", "#c59a5c", "#ffd465", "#fbf6ea"
FONT = 'font-family="Liberation Sans, Arial, sans-serif"'


def art(p, top=0.0):
    strips = [l.buffer(LINE / 2, cap_style=2, join_style=1, resolution=4) for l in p.lines]
    return outlines(p.cut, top), (filled(list(p.engrave) + strips, top)[0] if (p.engrave or strips) else "")


def picture(p, wood=WOOD, top=0.0):
    cut, ink = art(p, top)
    return (f'<path d="{cut}" fill="{wood}" fill-rule="evenodd" stroke="{EDGE}" stroke-width="0.25" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
            + (f'<path d="{ink}" fill="{BURN}" fill-rule="evenodd"/>' if ink else ""))


def clipped(p, region):
    cut = p.cut.intersection(region)
    if cut.is_empty:
        return None
    q = Part(p.name, cut)
    q.engrave = [g2 for g in p.engrave for g2 in polys_of(g.intersection(region))]
    q.lines = [l for g in p.lines for l in lines_of(g.intersection(region))]
    return q


def save(path, w, h, body, paper=PAPER):
    open(path, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}mm" height="{h:g}mm" viewBox="0 0 {w:g} {h:g}">'
                          f'<rect width="{w:g}" height="{h:g}" fill="{paper}"/>{body}</svg>\n')


def catalogue(path, designs):
    groups = (("yard", "Yard decorations", f"stand in any of the {N_YARD} slots in the base plate"),
              ("ridge", "Roof ornaments", "sit astride the ridge rail, in any of its 3 notches"),
              ("hang", "Hanging ornaments", "slip onto either end of the ridge rail"),
              ("wall", "Wall brackets", "hook into the 4 slits in the side walls; each is cut once for the left wall and once for the right"))
    width, y, body = 326.0, 7.0, ""
    for kind, title, how in groups:
        items = [p for p in designs if p.kind == kind and getattr(p, "side", 1) > 0 and "mirrored" not in p.name]
        body += f'<text x="6" y="{y + 4.2:.1f}" {FONT} font-size="4.6" font-weight="bold" fill="#3b2a1a">{title} ({len(items)})'
        body += f'<tspan font-weight="normal" font-size="3.4" fill="#6b5a48">   {how}</tspan></text>'
        y += 9.0
        cells = [(p, max(p.cut.bounds[2] - p.cut.bounds[0] + 5.0, 25.0)) for p in items]
        want = 1
        while True:                                                    # as few rows as fit, and those of even length
            rows, row, used, target = [], [], 0.0, sum(c for _, c in cells) / want
            for p, cell in cells:
                if row and (used + cell > width - 10 or (used + cell / 2 > target and len(rows) < want - 1)):
                    rows.append(row); row, used = [], 0.0
                row.append((p, 6.0 + used, cell)); used += cell
            rows.append(row)
            if len(rows) <= want:
                break
            want += 1
        for row in rows:
            tall = max(p.cut.bounds[3] - p.cut.bounds[1] for p, _, _ in row)
            for p, x, cell in row:
                x0, y0, x1, y1 = p.cut.bounds
                body += picture(shift(p, x + cell / 2 - (x0 + x1) / 2, -(y + tall) - y0))
                body += f'<text x="{x + cell / 2:.1f}" y="{y + tall + 4.0:.1f}" {FONT} font-size="2.5" text-anchor="middle" fill="#4a3a2a">{p.label}</text>'
            y += tall + 9.5
        y += 3.0
    save(path, width, y, body)


def slot_map(path):
    k, ox, oy = 1.5, 12.0, 20.0
    X = lambda x: ox + k * x
    Y = lambda y: oy + k * (PLATE_D + 12 - y)
    rect = lambda x0, y0, x1, y1, more: f'<rect x="{X(x0):.2f}" y="{Y(y1):.2f}" width="{k * (x1 - x0):.2f}" height="{k * (y1 - y0):.2f}" {more}/>'
    yard_c, ridge_c, hang_c, wall_c = "#2f8f5b", "#c8402f", "#2f6fc0", "#e08a00"
    b = f'<text x="{ox}" y="11" {FONT} font-size="6" font-weight="bold" fill="#3b2a1a">Where decorations plug in (seen from above)</text>'
    b += rect(0, 0, PLATE_W, PLATE_D, f'rx="{k * 6}" fill="{WOOD}" stroke="{EDGE}" stroke-width="0.4"')
    b += rect(PX - OV_EAVE - 2.8, PY - OV_END, PX + W + OV_EAVE + 2.8, PY + D + OV_END, f'fill="#f4e3c0" stroke="{EDGE}" stroke-width="0.4" stroke-dasharray="2 1.5"')
    for x0, y0, x1, y1 in ((PX, PY, PX + W, PY + T), (PX, PY + D - T, PX + W, PY + D), (PX, PY, PX + T, PY + D), (PX + W - T, PY, PX + W, PY + D)):
        b += rect(x0, y0, x1, y1, f'fill="{SHADE}" stroke="{EDGE}" stroke-width="0.25"')
    b += f'<circle cx="{X(CX):.2f}" cy="{Y(PY + D / 2):.2f}" r="{k * LIGHT:.2f}" fill="{GLOW}" stroke="{EDGE}" stroke-width="0.3"/>'
    b += f'<text x="{X(CX - 22):.1f}" y="{Y(PY + D / 2 - 26):.1f}" {FONT} font-size="3.6" text-anchor="middle" fill="#6b5a48">tea light</text>'
    b += rect(CX - HALF, PY - OV_END - HOIST, CX + HALF, PY + D + OV_END + HOIST, f'fill="#f7efe0" stroke="{EDGE}" stroke-width="0.3"')
    for d in RIDER_AT:
        b += rect(CX - 4, PY + d - 2.2, CX + 4, PY + d + 2.2, f'rx="1" fill="{ridge_c}"')
    for y in (PY - OV_END - HOIST + HOIST_IN + 1.6, PY + D + OV_END + HOIST - HOIST_IN - 1.6):
        b += f'<circle cx="{X(CX):.2f}" cy="{Y(y):.2f}" r="{k * 3.0:.2f}" fill="{hang_c}"/>'
    for x in (PX + T / 2, PX + W - T / 2):
        for u in HOOK_U:
            b += rect(x - 3.2, PY + u - 2.2, x + 3.2, PY + u + 2.2, f'rx="1" fill="{wall_c}"')
    for row in YARD.values():
        for x, y in row:
            b += rect(x - TAB / 2, y - T / 2, x + TAB / 2, y + T / 2, f'fill="{yard_c}"')
    b += f'<text x="{X(PLATE_W / 2):.1f}" y="{Y(-7):.1f}" {FONT} font-size="4.2" text-anchor="middle" fill="#6b5a48">front (door side)</text>'
    b += f'<text x="{X(PLATE_W / 2):.1f}" y="{Y(PLATE_D + 3.5):.1f}" {FONT} font-size="4.2" text-anchor="middle" fill="#6b5a48">back</text>'
    lx, ly = X(PLATE_W) + 12, oy + 22
    for colour, head, sub in ((yard_c, f"{N_YARD} yard slots", "trees, figures, fences, the arch and porch"), (ridge_c, "3 ridge notches", "chimney, star, bell tower, owl, banner ..."),
                              (hang_c, "2 rail ends", "wreath, bell, mitten, NOEL sign ..."), (wall_c, "4 wall slits", "lantern, stockings, robin, birdhouse ...")):
        b += f'<rect x="{lx:.1f}" y="{ly - 4.6:.1f}" width="9" height="5.4" rx="1" fill="{colour}"/>'
        b += f'<text x="{lx + 12:.1f}" y="{ly:.1f}" {FONT} font-size="4.6" font-weight="bold" fill="#3b2a1a">{head}</text>'
        b += f'<text x="{lx + 12:.1f}" y="{ly + 5.4:.1f}" {FONT} font-size="3.4" fill="#6b5a48">{sub}</text>'
        ly += 17
    b += f'<text x="{lx:.1f}" y="{ly + 4:.1f}" {FONT} font-size="3.4" fill="#6b5a48">Dashed line: the roof. Pale strip: the ridge rail.</text>'
    b += f'<text x="{lx:.1f}" y="{ly + 9.4:.1f}" {FONT} font-size="3.4" fill="#6b5a48">Base plate {PLATE_W:g} x {PLATE_D:g} mm, house {W:g} x {D:g} mm.</text>'
    save(path, lx + 92, Y(-12) + 4, b)


OBX, OBZ = 0.45, 0.26                # how far a step back moves a point across and up in the assembled picture


def assembled(path, designs, dressed=True):
    """The kit put together, drawn back to front the way an oblique drawing is: everything that faces the front keeps its true shape.
    Every decoration shown stands in a real slot, and the scene is checked so that no two things share the same space."""
    by = {p.name: p for p in designs}
    mx, top = 8.0, 142.0
    out, scene = [], []                                                # scene: (name, the y of its middle, its outline as it stands)

    def g(part, m, wood=WOOD):
        a11, a12, a21, a22, x0, z0 = m
        return f'<g transform="matrix({a11:.4f},{-a21:.4f},{-a12:.4f},{a22:.4f},{x0 + mx:.3f},{top - z0:.3f})">{picture(part, wood)}</g>'

    def flat(part, x, depth, z=0.0, clip=None):
        """A piece that faces the front, with its front face `depth` back from the front of the plate."""
        if clip is not None:
            part = clipped(part, clip)
        return g(Part("", part.cut), (1, 0, 0, 1, x + OBX * (depth + T), z + OBZ * (depth + T)), SHADE) + g(part, (1, 0, 0, 1, x + OBX * depth, z + OBZ * depth))

    front, side, r, plate, rail, barge = gable(True), side_wall(), roof(), base_plate(), ridge_rail(), bargeboard()
    y_roof, full, ground = PY - OV_END, ROOF_L + 2 * HOIST, box(-200, 0, 200, 300)
    m_rail = (OBX, 0, OBZ, 1, CX + HALF + OBX * (y_roof - HOIST), APEX + OBZ * (y_roof - HOIST))
    slot = lambda row, i: YARD[row][i]
    pair = lambda row, i: ((YARD[row][i][0] + YARD[row][i + 1][0]) / 2, YARD[row][i][1])       # a two-tab piece stands in two neighbouring slots

    def stand(name, spot):
        scene.append((name, spot[1], affinity.translate(by[name].cut.intersection(ground), spot[0], 0)))
        return spot[1], flat(by[name], spot[0], spot[1] - T / 2, 0.0, ground)

    def bracket(name, i):
        part = by[name]
        x, y, outside = (PX + W if part.side > 0 else PX), PY + HOOK_U[i], (box(0, 0, 99, 99) if part.side > 0 else box(-99, 0, 0, 99))
        scene.append((name, y, affinity.translate(part.cut.intersection(outside), x, 0)))
        return y, flat(part, x, y - T / 2, 0.0, outside)

    def rider(name, i):
        scene.append((name, PY + RIDER_AT[i], affinity.translate(by[name].cut, CX, APEX)))
        return flat(by[name], CX, PY + RIDER_AT[i] - T / 2, APEX)

    def hanger(name, at_front):
        y = y_roof - HOIST + HOIST_IN + 0.1 if at_front else y_roof + ROOF_L + HOIST - HOIST_IN - T - 0.1
        scene.append((name, y + T / 2, affinity.translate(by[name].cut, CX, APEX)))
        return y, flat(by[name], CX, y, APEX)

    behind, left, right, ahead, riders = [], [], [], [], []
    if dressed:
        behind = [stand("pine", slot("back row", 3)), stand("pine", slot("back row", 2)), stand("little pine", slot("back row", 0)), hanger("star", False)]
        left = [bracket("stockings (left wall)", 0), bracket("robin on a branch (left wall)", 1), stand("little pine", slot("left side", 1))]
        right = [bracket("lantern arm (right wall)", 0), bracket("CANDY shop sign (right wall)", 1), stand("reindeer", slot("right side", 0)),
                 stand("holly bush", slot("right side", 2))]
        ahead = [stand("candy-cane arch", pair("by the door", 0)), stand("tall pine", slot("front row B", 0)), stand("snowman", slot("front row B", 2)),
                 stand("gingerbread man", slot("front row B", 3)), stand("North Pole sign", slot("front row B", 5))]
        ahead += [stand("picket fence", pair("front row A", i)) for i in (0, 2, 4, 6)]
        y_hung, wreath_ = hanger("wreath", True)
        ahead.append((y_hung, wreath_ + g(clipped(rail, box(-1, -9, HOIST_IN, 30)), m_rail)))        # the tip of the rail shows in front of its tab
        riders = [("chimney", 2), ("two doves", 0)]

    # the base plate
    out.append(g(Part("", Polygon(plate.cut.exterior)), (1, OBX, 0, OBZ, 0, -T), SHADE))
    out.append(g(Part("", Polygon(plate.cut.exterior)), (1, OBX, 0, OBZ, 0, 0), "#6f4f2c"))
    out.append(g(plate, (1, OBX, 0, OBZ, 0, 0)))
    for _, pic in sorted(behind, key=lambda t: -t[0]):
        out.append(pic)
    # the far roof slope from underneath, then whatever is on the left of the house
    out.append(g(Part("", r.cut), (OBX, C45, OBZ, C45, CX - (SET + ROOF_S) * C45 + OBX * y_roof, APEX - (SET + ROOF_S) * C45 + OBZ * y_roof), "#b08a52"))
    for _, pic in sorted(left, key=lambda t: -t[0]):
        out.append(pic)
    # the right-hand wall and the front, lit from inside
    for part, m in ((side, (OBX, 0, OBZ, 1, PX + W + OBX * PY, OBZ * PY)), (front, (1, 0, 0, 1, PX + OBX * PY, OBZ * PY))):
        seen = clipped(part, box(-1, 0, 200, 200))
        out.append(g(Part("", Polygon(seen.cut.exterior).convex_hull if part is side else Polygon([(0, 0), (W, 0), (W, H), (W / 2, APEX - 2.6), (0, H)])), m, SHADE))
        out.append(g(Part("", unary_union([Polygon(i) for i in seen.cut.interiors])), m, GLOW))
        out.append(g(seen, m))
    out.append(flat(barge, PX, PY - T, H))
    # roof: the two end grains, then the near slope
    for f in (-1, 1):
        a = (CX + f * SET * C45, APEX - SET * C45)
        end = Polygon([a, (a[0] + f * T * C45, a[1] + T * C45), (a[0] + f * (T + ROOF_S) * C45, a[1] + (T - ROOF_S) * C45), (a[0] + f * ROOF_S * C45, a[1] - ROOF_S * C45)])
        out.append(g(Part("", end), (1, 0, 0, 1, OBX * y_roof, OBZ * y_roof), SHADE))
    out.append(g(r, (OBX, -C45, OBZ, C45, CX + (SET + ROOF_S + T) * C45 + OBX * y_roof, APEX - (SET + ROOF_S - T) * C45 + OBZ * y_roof)))
    # the ridge rail, cut where each roof ornament straddles it, so that rail and ornaments go down in order from the back
    shown = clipped(rail, unary_union([box(-1, -HALF - 0.1, HOIST, 30), box(HOIST - 0.1, ROOF_TOP, full - HOIST + 0.1, 30), box(full - HOIST, -HALF - 0.1, full + 1, 30)]))

    def length_of_rail(a, b):
        part = clipped(shown, box(a, -99, b, 99))
        return g(Part("", part.cut), (OBX, 0, OBZ, 1, m_rail[4] - T, m_rail[5]), SHADE) + g(part, m_rail)

    far = full + 1
    for name, i in sorted(riders, key=lambda t: -t[1]):
        here = HOIST + OV_END + RIDER_AT[i]
        out += [length_of_rail(here, far), rider(name, i)]
        far = here
    out.append(length_of_rail(-1, far))
    for _, pic in sorted(right, key=lambda t: -t[0]) + sorted(ahead, key=lambda t: -t[0]):
        out.append(pic)
    for i, (n1, y1, s1) in enumerate(scene):                           # an honest picture: nothing drawn where something else already is
        assert not s1.buffer(-0.15).intersects(house_section(y1)), (n1, "is drawn inside the house")
        for n2, y2, s2 in scene[i + 1:]:
            assert abs(y1 - y2) > T - 0.05 or not s1.buffer(-0.15).intersects(s2.buffer(-0.15)), (n1, n2, "are drawn in the same place")
    save(path, PLATE_W + OBX * PLATE_D + 2 * mx + 6, top + 8, "".join(out))


def sheets_picture(path, files):
    """Cut sheets of one size side by side, with the hairlines thickened so they show."""
    cols = 2 if len(files) == 4 else len(files)
    body = ""
    for i, f in enumerate(files):
        text = open(os.path.join(OUT, f)).read()
        wide, tall = (float(v) for v in re.search(r'width="([\d.]+)mm" height="([\d.]+)mm"', text).groups())
        inner = re.sub(r"<\?xml[^>]*\?>|<svg[^>]*>|</svg>", "", text)
        inner = inner.replace('id="engrave"', "").replace('id="cut"', "").replace('stroke-width="0.1"', 'stroke-width="0.45"').replace("stroke-width:0.1", "stroke-width:0.45")
        x, y = 6 + (i % cols) * (wide + 8), 6 + (i // cols) * (tall + 16)
        body += f'<g transform="translate({x:g},{y:g})"><rect width="{wide:g}" height="{tall:g}" fill="#e9d3a6"/>{inner}'
        body += f'<text x="0" y="{tall + 8.5:g}" {FONT} font-size="7" fill="#4a3a2a">{f}</text></g>'
    rows = (len(files) + cols - 1) // cols
    save(path, 4 + cols * (wide + 8), 4 + rows * (tall + 16), body, "#ffffff")


def main():
    check_fit()
    designs = decorations()
    count = {}
    for p in designs:
        count[p.kind] = count.get(p.kind, 0) + 1
    print("decorations drawn:", ", ".join(f"{n} {k}" for k, n in count.items()))
    stock = [p for p in designs for _ in range(p.qty)]
    house, spilt, gap = house_sheet([p for p in stock if p.kind == "wall"])           # the wall brackets use up the spare wood beside the house
    files = [write_sheet("mini_sheet_1_house_and_wall_brackets.svg", house, gap)]
    sheets, gap = decoration_sheets([p for p in stock if p.kind != "wall"] + spilt)
    for i, placed in enumerate(sheets):
        files.append(write_sheet(f"mini_sheet_{i + 2}_decorations{'_' + 'abc'[i] if len(sheets) > 1 else ''}.svg", placed, gap))
    whole, gap = one_board([p for p in stock if p.kind == "wall"], [p for p in stock if p.kind != "wall"])
    one = "mini_whole_kit_one_board.svg"
    if whole:
        write_sheet(one, whole, gap, *BOARD)
    else:                                                              # the sheets above still hold every part
        print(f"{one}: not written, the kit has outgrown one {BOARD[0]:g} x {BOARD[1]:g} mm board; cut the sheets instead")
        if os.path.exists(os.path.join(OUT, one)):
            os.remove(os.path.join(OUT, one))
    for f in os.listdir(OUT):                                          # sheets left over from an earlier layout
        if re.fullmatch(r"mini_sheet_.*\.svg", f) and f not in files:
            os.remove(os.path.join(OUT, f))
    write_singles(designs)
    write_fit_test()
    assert side_misfits(designs) == [[], []], ("too close to the eaves in the slots beside the house", side_misfits(designs))
    print(f"yard check passed: every one-tab piece clears the eaves in all {N_YARD} slots")
    if "--previews" in sys.argv:
        where = sys.argv[sys.argv.index("--previews") + 1]
        os.makedirs(where, exist_ok=True)
        catalogue(os.path.join(where, "mini_decorations.svg"), designs)
        slot_map(os.path.join(where, "mini_slots.svg"))
        assembled(os.path.join(where, "mini_assembled.svg"), designs)
        assembled(os.path.join(where, "mini_bare.svg"), designs, dressed=False)
        sheets_picture(os.path.join(where, "mini_sheets_preview.svg"), files)
        if whole:
            sheets_picture(os.path.join(where, "mini_whole_kit_preview.svg"), [one])
        print("preview drawings written to", where)


if __name__ == "__main__":
    main()
