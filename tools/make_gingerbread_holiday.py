#!/usr/bin/env python3
"""Holiday detail pieces for the modular gingerbread kit (same sheets, colours and options).

    pip install shapely fonttools
    python3 tools/make_gingerbread_holiday.py [--thickness 3.0] [--fit 0.1]

Stand-up scenery has a 10 mm bottom tab that plugs into the slots of the yard plates; the yard
plates have the same key sockets as the house base plates.  Trim pieces are glue-on.
"""
import json, math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_gingerbread_kit as K
from make_gingerbread_kit import Part, T, FIT, CREAM, OUT, PREV
from shapely.geometry import Point, Polygon, LineString, MultiLineString, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely import affinity
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

GREEN, WHITE, RED, GINGER = "#cfe0c0", "#f6ecd6", "#e8b0a0", "#c98f5a"
TAB = 10.0
C = lambda x, y, r: Point(x, y).buffer(r, 16)
stroke = lambda pts, w: LineString(pts).buffer(w / 2, 8)
U_ = unary_union


# ------------------------------------------------------------------ text (engraved)
class _Flat(BasePen):
    def __init__(s, gs):
        super().__init__(gs)
        s.polys, s.cur = [], []

    def _moveTo(s, p):
        s.cur = [p]

    def _lineTo(s, p):
        s.cur.append(p)

    def _curveToOne(s, a, b, c):
        p0 = s.cur[-1]
        for i in range(1, 7):
            t = i / 6
            s.cur.append(tuple((1 - t) ** 3 * p0[k] + 3 * (1 - t) ** 2 * t * a[k] + 3 * (1 - t) * t * t * b[k] + t ** 3 * c[k] for k in (0, 1)))

    def _closePath(s):
        s.polys.append(s.cur)
        s.cur = []


_font = TTFont("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf")
_gs, _cmap = _font.getGlyphSet(), _font.getBestCmap()
_pen = _Flat(_gs)
_gs["H"].draw(_pen)
_cap = max(y for pl in _pen.polys for _, y in pl)          # capital height in font units


def text(s, cx, y, cap, max_w=None):
    """Glyph outlines for s, centred on cx with the baseline at y; cap = capital height in mm."""
    polys, x = [], 0.0
    for ch in s:
        g = _gs[_cmap[ord(ch)]]
        pen = _Flat(_gs)
        g.draw(pen)
        polys += [[(px + x, py) for px, py in pl] for pl in pen.polys]
        x += g.width
    k = cap / _cap
    if max_w and x * k > max_w:
        k = max_w / x
    return [[(cx + (px - x / 2) * k, y + py * k) for px, py in pl] for pl in polys]


# ------------------------------------------------------------------ shapely -> Part
def part(name, shape, color=WHITE, tabs=(), dots=(), scores=(), clip=0.9, engr=()):
    """tabs: x centres of bottom tabs; dots: engraved (x, y, r); scores: polylines clipped to the shape."""
    solid = shape
    if tabs:
        shape = U_([shape] + [box(x - TAB / 2, -T, x + TAB / 2, 0.5) for x in tabs])
    assert shape.geom_type == "Polygon", (name, shape.geom_type)
    shape = orient(shape.simplify(0.03), 1.0)
    p = Part(name, color)
    p.outline = list(shape.exterior.coords)[:-1]
    p.holes = [list(r.coords)[:-1] for r in shape.interiors]
    p.tabs = [K.rect(x - TAB / 2, -T, x + TAB / 2, 0) for x in tabs]
    inner = solid.buffer(-clip)
    for line in scores:
        g = LineString(line).intersection(inner)
        for seg in ([g] if g.geom_type == "LineString" else getattr(g, "geoms", [])):
            if seg.geom_type == "LineString" and seg.length > 0.6:
                p.scores.append(list(seg.coords))
    p.engr = [K.circle(x, y, r, 12) for x, y, r in dots] + list(engr)
    return p


def wave(x0, x1, y, amp, n, step=0.5):
    return [(x0 + i * step, y - amp * abs(math.sin(math.pi * n * i * step / (x1 - x0)))) for i in range(int((x1 - x0) / step) + 1)]


def star(cx, cy, r, n=5, inner=0.45):
    return Polygon([(cx + (r if i % 2 == 0 else r * inner) * math.sin(math.pi * i / n),
                     cy + (r if i % 2 == 0 else r * inner) * math.cos(math.pi * i / n)) for i in range(2 * n)])


# ------------------------------------------------------------------ stand-up scenery
def snowman():
    s = U_([C(0, 11, 11), C(0, 26, 8.5), C(0, 37.5, 6), box(-8, 0, 8, 4), box(-7.5, 42, 7.5, 44), box(-4.8, 43, 4.8, 50.5),
            stroke([(-7, 27), (-15, 33)], 2.4), stroke([(7, 27), (15, 33)], 2.4), stroke([(-12.5, 31), (-14.5, 28.5)], 2),
            stroke([(12.5, 31), (14.5, 28.5)], 2)])
    sc = [[(-6.5, 32.2), (6.5, 32.2)], [(-7.5, 30.2), (7.5, 30.2)], [(3, 31), (5.5, 22), (8, 23), (6, 31)],
          [(0.5, 37.6), (6, 36.4), (0.5, 35.9), (0.5, 37.6)], [(-4.8, 45.5), (4.8, 45.5)], wave(-9, 9, 7, 2, 3)]
    dots = [(-2.2, 39.6, 0.75), (2.2, 39.6, 0.75), (0, 27.5, 0.85), (0, 23.5, 0.85), (0, 17, 0.85), (0, 12.5, 0.85)] + \
           [(2.6 * math.sin(a), 34.6 - 1.1 * math.cos(a) * 0.5 - 0.4 * abs(math.sin(a)), 0.45) for a in (-0.9, -0.45, 0, 0.45, 0.9)]
    return part("Snowman", s, WHITE, [0], dots, sc)


def lamp_post():
    s = U_([box(-2.2, 0, 2.2, 48), box(-7, 0, 7, 3), box(-4.5, 3, 4.5, 7), box(-3.2, 7, 3.2, 10), box(-3.8, 45.5, 3.8, 48),
            Polygon([(-4.2, 48), (4.2, 48), (6.8, 60), (-6.8, 60)]), Polygon([(-8.5, 60), (8.5, 60), (0, 67)]), C(0, 68, 1.8),
            stroke([(-2, 40), (-9, 40)], 2.2), stroke([(2, 40), (9, 40)], 2.2)])
    s = s.difference(Polygon([(-2.6, 50), (-0.7, 50), (-0.7, 58), (-4.3, 58)])).difference(Polygon([(2.6, 50), (0.7, 50), (0.7, 58), (4.3, 58)]))
    wr = U_([C(4.2 * math.cos(a), 33 + 4.2 * math.sin(a), 1.9) for a in [i * math.tau / 10 for i in range(10)]]).difference(C(0, 33, 2.4))
    s = U_([s, wr, Polygon([(0, 28.6), (-3.2, 26), (-3.2, 30)]), Polygon([(0, 28.6), (3.2, 26), (3.2, 30)])])
    sc = [[(-4.5, 5), (4.5, 5)], [(-3.2, 8.5), (3.2, 8.5)], [(-7, 62), (7, 62)]]
    return part("Street lamp with wreath", s, "#b9b3a5", [0], [(0, 28.6, 0.8)], sc)


def flat_tree(Hh, name):
    k = Hh / 60.0
    tiers = [(6, 20, 24), (20, 15, 22), (33, 10, 20)]
    s = U_([box(-3 * k, 0, 3 * k, 8 * k), box(-6, 0, 6, 2.5)] +
           [Polygon([(-w * k, y * k), (w * k, y * k), (0, (y + h) * k)]) for y, w, h in tiers] + [star(0, 54 * k, 5 * k), C(0, 51.5 * k, max(2.0, 2.2 * k))])
    sc, dots = [], []
    for y, w, h in tiers:
        sc.append([(q[0], q[1]) for q in wave(-w * k, w * k, (y + 7) * k, -3.5 * k, 3)])
        dots += [(-w * 0.45 * k, (y + 4) * k, 0.8), (w * 0.4 * k, (y + 4.5) * k, 0.8), (0, (y + 13) * k, 0.8)]
    return part(name, s, GREEN, [0], dots, sc)


def gingerbread(woman=False):
    s = U_([C(0, 26.5, 5.5), stroke([(0, 11), (0, 20)], 11), stroke([(-10.5, 18), (10.5, 18)], 5.2),
            stroke([(-2.6, 11), (-5.5, 3)], 5.6), stroke([(2.6, 11), (5.5, 3)], 5.6), box(-9, 0, 9, 2.5)] +
           ([Polygon([(-10, 5), (10, 5), (3, 17), (-3, 17)])] if woman else []))
    zig = lambda x0, x1, y: [(x0 + i * (x1 - x0) / 4, y + (0.9 if i % 2 else -0.9)) for i in range(5)]
    sc = [zig(-11, -7.5, 18), zig(7.5, 11, 18), [(2.8 * math.cos(math.radians(a)), 26.2 + 2.8 * math.sin(math.radians(a))) for a in range(210, 331, 15)]]
    sc += [wave(-9, 9, 7.5, 1.6, 4)] if woman else [zig(-7.5, -3.5, 5), zig(3.5, 7.5, 5)]
    dots = [(-2, 27.8, 0.7), (2, 27.8, 0.7), (0, 19.5, 0.85), (0, 15.5, 0.85)] + ([] if woman else [(0, 11.5, 0.85)])
    return part("Gingerbread " + ("woman" if woman else "man"), s, GINGER, [0], dots, sc)


def presents():
    s = U_([box(-13, 0, -1, 10), box(-1, 0, 12, 13), box(-7, 10, 3, 17), C(-8.3, 11.2, 1.8), C(-5.7, 11.2, 1.8),
            C(4.2, 14.2, 1.9), C(6.8, 14.2, 1.9), C(-3.3, 18.2, 1.7), C(-0.7, 18.2, 1.7)])
    sc = [[(-7, 0), (-7, 10)], [(-13, 5), (-1, 5)], [(5.5, 0), (5.5, 13)], [(-1, 6.5), (12, 6.5)], [(-2, 10), (-2, 17)], [(-1, 0), (-1, 10)],
          [(-7, 10), (-1, 10)], [(-1, 13), (3, 13)], [(3, 10), (3, 13)]]
    return part("Stack of presents", s, RED, [0], [], sc, 0.3)


def sign():
    plaque = box(-27, 22, 27, 42).buffer(2.5, 6).buffer(-1.0)
    s = U_([plaque, C(0, 43, 7), box(-22, 0, -18.5, 24), box(18.5, 0, 22, 24), box(-26, 0, 26, 3)])
    sc = [list(box(-26.5, 22.5, 26.5, 41.5).exterior.coords)]
    eng = text("WELCOME TO", 0, 35.2, 3.0, 40) + text("BEDFORD FALLS", 0, 26.6, 4.6, 48)
    p = part("Town sign", s, "#e9d2a6", [0], [], sc, 0.2, eng)
    return p


def candy_cane():
    path = [(0, 1), (0, 30)] + [(5.5 + 5.5 * math.cos(math.radians(a)), 30 + 5.5 * math.sin(math.radians(a))) for a in range(170, -1, -10)] + [(11, 26)]
    s = U_([stroke(path, 4.6), box(-6, 0, 6, 3)])
    sc = [[(-4, y), (16, y + 9)] for y in range(-6, 40, 5)]
    return part("Candy cane", s, WHITE, [0], [], sc, 0.3)


def snowdrift(L=60.0):
    top = [(x, 8 + 2.5 * math.sin(x / 9.0) + 1.5 * math.sin(x / 4.1 + 1)) for x in [i * 1.0 for i in range(int(L) + 1)]]
    s = Polygon([(0, 0)] + top + [(L, 0)])
    return part("Snowdrift", s, WHITE, [L / 2], [], [])


def fence_tab(L=80.0):
    n = 10
    g = (L - 5 * n) / (n - 1)
    s = U_([box(0, 0, L, 3), box(0, 6, L, 8.5), box(0, 12, L, 14.5)] +
           [Polygon([(i * (5 + g), 0), (i * (5 + g) + 5, 0), (i * (5 + g) + 5, 17), (i * (5 + g) + 2.5, 21), (i * (5 + g), 17)]) for i in range(n)])
    return part("Picket fence (tabs for yard plate)", s, WHITE, [20, 60])


def gate_arch():
    s = U_([box(-16, 0, -12, 34), box(12, 0, 16, 34), box(-20, 0, 20, 3)] +
           [C(14 * math.cos(math.radians(a)), 34 + 14 * math.sin(math.radians(a)), 3.2) for a in range(0, 181, 12)])
    s = s.difference(box(-12, 3, 12, 30))
    dots = [(14 * math.cos(math.radians(a)), 34 + 14 * math.sin(math.radians(a)), 0.8) for a in range(12, 180, 24)]
    return part("Garden arch with garland", s, GREEN, [0], dots)


# ------------------------------------------------------------------ glue-on trim
def bow(cx, cy, k=1.0):
    return U_([Polygon([(cx, cy), (cx - 5 * k, cy + 2.6 * k), (cx - 5 * k, cy - 2.6 * k)]), Polygon([(cx, cy), (cx + 5 * k, cy + 2.6 * k), (cx + 5 * k, cy - 2.6 * k)]),
               Polygon([(cx, cy), (cx - 3.6 * k, cy - 6 * k), (cx - 1 * k, cy - 6 * k)]), Polygon([(cx, cy), (cx + 3.6 * k, cy - 6 * k), (cx + 1 * k, cy - 6 * k)]),
               C(cx, cy, 1.5 * k)])


def wreath_bow(R, name):
    r = R * 0.36
    ring = U_([C(R * math.cos(a), R * math.sin(a), r) for a in [i * math.tau / 14 for i in range(14)]]).difference(C(0, 0, R - r * 0.75))
    s = U_([ring, bow(0, -R, R / 7.5)])
    sc = [[((R - r * 0.5) * math.cos(a), (R - r * 0.5) * math.sin(a)), ((R + r * 0.5) * math.cos(a + 0.25), (R + r * 0.5) * math.sin(a + 0.25))]
          for a in [i * math.tau / 14 + 0.1 for i in range(14)]]
    dots = [(R * math.cos(a), R * math.sin(a), 0.7) for a in (0.5, 1.6, 2.7)]
    return part(name, s, GREEN, [], dots, sc, 0.4)


def garland(L, span=20.0):
    n = int(round(L / span))
    pts = []
    for i in range(n):
        pts += [(i * span + span * j / 10, -5.0 * math.sin(math.pi * j / 10)) for j in range(10)]
    pts.append((L, 0))
    s = U_([stroke(pts, 4.2)] + [bow(i * span, 0.5, 0.62) for i in range(n + 1)])
    sc = [[(x + 1, y - 1.4), (x + 2.2, y + 1.4)] for x, y in pts[2::2]]
    return part(f"Garland swag {L:.0f}", s, GREEN, [], [], sc, 0.3)


def post_wrap():
    s = box(0, 0, 7, 52)
    return part("Candy-stripe porch post cover", s, WHITE, [], [], [[(-1, y), (8, y + 6)] for y in range(-6, 54, 5)], 0.25)


def snowflake(r):
    w = max(1.7, r * 0.2)
    segs = []
    for i in range(6):
        a = i * math.pi / 3
        d = lambda t, da=0.0, l=0.0: (t * r * math.cos(a) + l * r * math.cos(a + da), t * r * math.sin(a) + l * r * math.sin(a + da))
        segs += [stroke([(0, 0), d(1)], w)]
        for t, l in ((0.5, 0.3), (0.78, 0.2)):
            segs += [stroke([d(t), d(t, math.pi / 3, l)], w), stroke([d(t), d(t, -math.pi / 3, l)], w)]
    return part(f"Snowflake {2 * r:.0f} mm", U_(segs + [C(0, 0, r * 0.22)]), WHITE)


def window_box(L):
    s = U_([box(0, 0, L, 5)] + [C(2.5 + i * (L - 5) / (round(L / 4.2) - 1), 5.6, 2.6) for i in range(round(L / 4.2))])
    dots = [(4 + i * 7.3, 6.3, 0.7) for i in range(int((L - 6) / 7.3) + 1)]
    return part(f"Window box with greenery {L:.0f}", s, GREEN, [], dots, [[(0, 2.5), (L, 2.5)], [(0, 4.6), (L, 4.6)]], 0.3)


def plaque(msg, w, cap):
    s = box(-w / 2, 0, w / 2, 9).buffer(1.5, 6).buffer(-0.5)
    return part(f'Plaque "{msg}"', s, "#e9d2a6", [], [], [], 0.2, text(msg, 0, 4.5 - cap / 2, cap, w - 4))


def ridge_snow(L):
    top = [(x, 5.5 + 1.2 * math.sin(x / 6.0)) for x in [i * 1.0 for i in range(int(L) + 1)]]
    drops = [3, 1.5, 4, 2, 3.5, 1, 2.5]
    bot, x, i = [], L, 0
    while x > 0.1:
        w = min(9.0, x)
        d = drops[i % len(drops)]
        bot += [(x, 2), (x - w * 0.3, 2 - d * 0.6), (x - w * 0.5, 2 - d), (x - w * 0.7, 2 - d * 0.6)]
        x -= w
        i += 1
    return part(f"Snow cap for eave or ridge {L:.0f}", Polygon(top + bot + [(0, 2)]), WHITE)


# ------------------------------------------------------------------ yard plates
def yard(W, D):
    def slots(p):
        for j in range(int(W / 40)):
            p.slot(15 + 40 * j, 11, 25 + 40 * j, 11 + T)                     # fence row along the front
            for y in range(34, int(D) - 14, 40):
                p.slot(15 + 40 * j, y, 25 + 40 * j, y + T)
        for j in range(int(W / 40) - 1):
            for y in range(54, int(D) - 14, 40):
                p.slot(35 + 40 * j, y, 45 + 40 * j, y + T)
    return K.base(f"Yard plate {W:.0f} x {D:.0f}", W, D, slots)


def sheet_map(title, placed):
    """Like the kit's sheet map, but also shows the engraving."""
    svg = K.sheet_map(title, placed)
    eng = "".join(K.path(e, True, lambda q, dx=dx, dy=dy: (q[0] + dx, dy - q[1])) for p, dx, dy in placed for e in p.engr)
    svg = re.sub(r'r="5.5" fill="#24282c"/><text x="([\d.-]+)" y="([\d.-]+)" font-size="7.5"',
                 lambda m: f'r="3.4" fill="#24282c"/><text x="{m[1]}" y="{float(m[2]) - 1:.1f}" font-size="4.6"', svg)
    marks = svg.index("<circle")
    return svg[:marks] + f'<path d="{eng}" fill="#4a2a10"/>' + svg[marks:]


def main():
    sheets = [
        ("18_holiday_scenery", "Holiday scenery (stands in the yard plates)",
         [sign(), snowman(), snowman(), lamp_post(), lamp_post(), flat_tree(84, "Christmas tree, tall"), flat_tree(84, "Christmas tree, tall"),
          flat_tree(60, "Christmas tree, medium"), flat_tree(60, "Christmas tree, medium"), flat_tree(42, "Christmas tree, small"),
          flat_tree(42, "Christmas tree, small"), gate_arch(), gingerbread(), gingerbread(True), gingerbread(), gingerbread(True), presents(), presents(),
          candy_cane(), candy_cane(), candy_cane(), candy_cane(), fence_tab(), fence_tab(), fence_tab(), fence_tab(),
          snowdrift(), snowdrift(), snowdrift()]),
        ("19_holiday_trim", "Holiday trim (glue-on)",
         [garland(140), garland(120), garland(120), garland(60), garland(60), ridge_snow(140), ridge_snow(140), ridge_snow(180), ridge_snow(180)] +
         [wreath_bow(7.5, "Door wreath with bow")] * 4 + [wreath_bow(5.2, "Window wreath with bow")] * 8 +
         [snowflake(10)] * 3 + [snowflake(7.5)] * 4 + [part("Star", star(0, 0, 5.5), "#f3d98a")] * 5 + [part("Bow", bow(0, 0, 1.0), RED)] * 6 +
         [post_wrap()] * 8 + [window_box(30)] * 6 + [window_box(60)] * 2 +
         [plaque("MERRY CHRISTMAS", 46, 3.4), plaque("NOEL", 20, 3.6), plaque("JOY", 16, 3.6), plaque("BAKERY", 26, 3.6), plaque("LIBRARY", 28, 3.6)]),
        ("20_yard_plates", "Yard plates (key onto the house bases)", [yard(160, 80), yard(160, 80), yard(80, 80), yard(160, 40)] + [K.key()] * 10),
    ]
    manifest, maps = [], []
    for fname, title, parts in sheets:
        for n, placed in enumerate(K.pack(parts)):
            fn = fname + ("" if n == 0 else f"_{chr(97 + n)}") + ".svg"
            open(os.path.join(OUT, fn), "w").write(K.sheet_svg(placed))
            manifest.append({"file": fn, "title": title, "parts": [p.name for p, _, _ in placed]})
            maps.append(sheet_map(f"{fn}  ·  {title}", placed))
            print(fn, len(placed), "parts")
    json.dump({"thickness_mm": T, "fit_mm": FIT, "sheets": manifest}, open(os.path.join(OUT, "manifest_holiday.json"), "w"), indent=1)
    json.dump(maps, open(os.path.join(PREV, "holiday_maps.json"), "w"))


if __name__ == "__main__":
    main()
