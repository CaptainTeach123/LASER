#!/usr/bin/env python3
"""Layered wood art: vintage gas pump in a desert sunset (after assets/gas_pump_render.webp).

    pip install shapely fonttools
    python3 tools/make_gas_pump_layers.py

Five layers of 3 mm plywood, each on its own 300 x 300 mm sheet with the pieces already in their
assembled positions.  Red = cut, blue = score, black = engrave.  Paint the pieces, then glue the
layers on top of each other, layer 1 at the back.  Coordinates below are pixels of the rendering.
"""
import math, os
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import unary_union as U, split
from shapely import affinity
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "layered", "gas_pump")
S, X0, Y0, SHEET = 0.235, 38.0, 32.0, 300.0           # mm per pixel, origin, sheet size
CX, CY = 590.0, 640.0
C = lambda x, y, r: Point(x, y).buffer(r, 48)
rr = lambda x0, y0, x1, y1, r: box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, 16)
stroke = lambda pts, w: LineString(pts).buffer(w / 2, 12)
smooth = lambda pts, n=12: list(LineString(pts).simplify(0).coords) if n == 0 else _spline(pts, n)


def _spline(p, n):
    """Catmull-Rom through the points."""
    q = [p[0]] + list(p) + [p[-1]]
    out = []
    for i in range(1, len(q) - 2):
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * ((2 * q[i][k]) + (-q[i - 1][k] + q[i + 1][k]) * t + (2 * q[i - 1][k] - 5 * q[i][k] + 4 * q[i + 1][k] - q[i + 2][k]) * t * t
                                    + (-q[i - 1][k] + 3 * q[i][k] - 3 * q[i + 1][k] + q[i + 2][k]) * t ** 3) for k in (0, 1)))
    return out + [p[-1]]


class _Flat(BasePen):
    def __init__(s, gs):
        super().__init__(gs)
        s.polys, s.cur = [], []

    def _moveTo(s, p): s.cur = [p]
    def _lineTo(s, p): s.cur.append(p)

    def _curveToOne(s, a, b, c):
        p0 = s.cur[-1]
        for i in range(1, 7):
            t = i / 6
            s.cur.append(tuple((1 - t) ** 3 * p0[k] + 3 * (1 - t) ** 2 * t * a[k] + 3 * (1 - t) * t * t * b[k] + t ** 3 * c[k] for k in (0, 1)))

    def _closePath(s):
        s.polys.append(s.cur)
        s.cur = []


_font = TTFont("/usr/share/fonts/opentype/inter/Inter-Bold.otf")
_gs, _cmap = _font.getGlyphSet(), _font.getBestCmap()
_cap = _font["OS/2"].sCapHeight


def text(s, cx, base, cap, track=0.0):
    polys, x = [], 0.0
    for ch in s:
        g = _gs[_cmap[ord(ch)]]
        pen = _Flat(_gs)
        g.draw(pen)
        polys += [[(px + x, py) for px, py in pl] for pl in pen.polys]
        x += g.width + track * _cap
    x -= track * _cap
    k = cap / _cap
    return [[(cx + (px - x / 2) * k, base - py * k) for px, py in pl] for pl in polys]


class Piece:
    def __init__(s, name, shape, color, scores=(), engr=(), dots=()):
        s.name, s.shape, s.color = name, shape, color
        inner = shape.buffer(-2.5)
        s.scores = []
        for ln in scores:
            g = LineString(ln).intersection(inner)
            s.scores += [list(x.coords) for x in ([g] if g.geom_type == "LineString" else getattr(g, "geoms", [])) if x.geom_type == "LineString" and x.length > 3]
        s.engr = list(engr) + [list(C(x, y, r).exterior.coords) for x, y, r in dots]


# ------------------------------------------------------------------ layer 3: pump body, sun, ring
front = U([box(420, 143, 712, 1128), box(515, 48, 617, 143), C(515, 143, 95), C(617, 143, 95)])
side = U([box(712, 95, 765, 1112), box(712, 150, 815, 1112), C(765, 150, 55)])
left = U([box(397, 125, 425, 1128), C(420, 125, 23)])
body = U([front, side, left])
screw = lambda pts, r=6: [(x, y, r) for x, y in pts]
pump = Piece("Pump body", body, "#b3161c",
             [[(712, 100), (712, 1110)], [(425, 150), (425, 1126)], [(765, 215), (765, 1050)], [(790, 215), (790, 1050)],
              list(rr(735, 180, 800, 1080, 20).exterior.coords)],
             dots=screw([(470, 100), (670, 98), (428, 268), (712, 262), (428, 988), (712, 990)], 7))
sun = Piece("Sun", C(290, 475, 96), "#f0a92c")
ring = Piece("Frame ring", C(CX, CY, 545).difference(C(CX, CY, 515)).difference(body.buffer(1.5)), "#e9cf9c")

# ------------------------------------------------------------------ layer 2: sky and dunes (one disc cut into bands)
disc = C(CX, CY, 518)
curves = [smooth(p) for p in (
    [(30, 578), (150, 572), (250, 558), (330, 578), (450, 585), (700, 575), (830, 562), (950, 536), (1040, 552), (1150, 548)],
    [(30, 640), (160, 600), (250, 585), (360, 630), (500, 650), (700, 640), (830, 600), (930, 590), (1030, 620), (1150, 610)],
    [(30, 690), (200, 668), (390, 628), (520, 660), (700, 690), (830, 640), (980, 628), (1150, 690)],
    [(30, 765), (200, 735), (390, 672), (520, 720), (700, 760), (830, 700), (960, 672), (1150, 745)],
    [(30, 800), (100, 772), (250, 744), (390, 748), (600, 792), (830, 766), (1000, 732), (1150, 792)])]
bands, rest = [], disc
for cv in curves:
    parts = sorted(split(rest, LineString(cv)).geoms, key=lambda g: g.centroid.y)
    bands.append(parts[0])
    rest = U(parts[1:])
bands.append(rest)
ripples = []
for k in range(1, 16):
    ripples.append([(x, y + 26 * k + 0.00009 * k * (x - 420) ** 2 - 0.02 * k * (x - 420)) for x, y in curves[-1]])
names = ["Sky", "Far hills", "Dune band 1", "Dune band 2", "Dune band 3", "Rippled sand"]
cols = ["#3f7fa6", "#8a5a3a", "#d9a45a", "#b9793a", "#e8c47c", "#d9a550"]
scene = [Piece(n, g, c, ripples if n == "Rippled sand" else ()) for n, g, c in zip(names, bands, cols)]

# ------------------------------------------------------------------ layer 4: clouds, mound, panels, hose


def cloud(x0, x1, yb, bumps, h=16):
    return U([rr(x0, yb - h, x1, yb, h / 2 - 0.01)] + [C(x, yb - h * 0.6 - r * 0.25, r * 1.45) for x, r in bumps])


clouds = [cloud(246, 395, 338, [(318, 15), (345, 19), (372, 13)]), cloud(172, 300, 372, [], 11),
          cloud(62, 300, 498, [(120, 15), (150, 20), (182, 14)]), cloud(300, 395, 528, [(352, 10), (374, 8)], 12),
          cloud(852, 1082, 412, [(905, 17), (935, 22), (968, 15)])]
mound_top = smooth([(52, 1218), (110, 1178), (230, 1142), (330, 1120), (400, 1128), (600, 1132), (830, 1136), (900, 1150),
                    (1000, 1166), (1090, 1196), (1134, 1222)])
mound = Polygon(mound_top + [(1122, 1246), (1010, 1250), (905, 1263), (285, 1263), (252, 1246), (92, 1242), (54, 1228)])
mound_sc = [smooth([(90, 1222), (230, 1178), (360, 1168), (470, 1190), (300, 1215), (130, 1230)]),
            smooth([(620, 1228), (790, 1190), (930, 1180), (1050, 1210), (1100, 1232)]),
            smooth([(300, 1245), (500, 1232), (700, 1245), (880, 1240)])]
panel = rr(445, 340, 690, 672, 38)
eng = text("THIS SALE", 578, 428, 21, 0.03) + text("$", 512, 474, 30) + text("GALLONS", 576, 542, 21, 0.03)
for y in (440, 552):
    for i in range(3):
        eng += text("0", 548 + i * 32, y + 31, 23)
panel_sc = [list(rr(459, 354, 676, 658, 28).exterior.coords), list(box(529, 438, 632, 480).exterior.coords), list(box(529, 550, 628, 592).exterior.coords),
            [(561, 438), (561, 480)], [(596, 438), (596, 480)], [(561, 550), (561, 592)], [(595, 550), (595, 592)], [(525, 487), (625, 487)]]
window_sc = [list(rr(470, 228, 668, 302, 22).exterior.coords), [(520, 296), (560, 234)], [(545, 296), (580, 242)], [(600, 296), (640, 234)], [(625, 290), (652, 248)]]
hose = stroke(smooth([(800, 590), (792, 760), (790, 940), (800, 1020), (850, 1062), (900, 1020), (912, 930), (900, 780), (872, 660), (858, 590)]), 30)
L4 = [Piece(f"Cloud {i + 1}", c, "#f0dcb4") for i, c in enumerate(clouds)] + [
    Piece("Sand mound", mound, "#d9a550", mound_sc),
    Piece("Meter panel", panel, "#efe0bd", panel_sc, eng, screw([(487, 385), (650, 385), (487, 627), (650, 627)])),
    Piece("Window frame", rr(447, 205, 692, 322, 35), "#e6d3a8", window_sc, dots=screw([(428 + 30, 265), (680, 263)], 0.01)[:0]),
    Piece("Lamp bezel", C(570, 135, 52), "#d8c7a0", [list(C(570, 135, 43).exterior.coords)]),
    Piece("Hose", hose, "#3b3a3a")]

# ------------------------------------------------------------------ layer 5: plinth, grass, nozzle, lens


def tuft(cx, cy, n, lmin, lmax, spread=62):
    blades = []
    for i in range(n):
        a = math.radians(-90 - spread + 2 * spread * i / (n - 1))
        ln = lmin + (lmax - lmin) * (0.55 + 0.45 * math.cos(1.7 * i)) * (1 - 0.35 * abs(i - (n - 1) / 2) / ((n - 1) / 2))
        tip = (cx + ln * math.cos(a), cy + ln * math.sin(a))
        nx, ny = -math.sin(a) * 9, math.cos(a) * 9
        mid = (cx + 0.55 * ln * math.cos(a) + 0.1 * ln * math.cos(a + 1.2), cy + 0.55 * ln * math.sin(a) + 0.1 * ln * math.sin(a + 1.2))
        blades.append(Polygon([(cx - nx, cy - ny), (mid[0] - nx * 0.6, mid[1] - ny * 0.6), tip, (mid[0] + nx * 0.6, mid[1] + ny * 0.6), (cx + nx, cy + ny)]))
    return U(blades + [affinity.scale(C(cx, cy + 6, 30), 1.0, 0.55)])


plinth = Polygon([(385, 1122), (742, 1122), (830, 1130), (838, 1206), (746, 1216), (372, 1212), (368, 1136)]).buffer(5).buffer(-5)
nozzle = U([stroke(smooth([(772, 322), (800, 332), (828, 368), (846, 420)], 6), 34),
            Polygon([(800, 400), (880, 398), (886, 470), (862, 482), (866, 600), (824, 600), (824, 545), (790, 532), (790, 430)]).buffer(4).buffer(-4),
            rr(764, 540, 832, 602, 8)]).difference(Polygon([(812, 452), (846, 448), (846, 520), (818, 512)]).buffer(3))
L5 = [Piece("Pump plinth", plinth, "#cdbb95", [[(744, 1124), (746, 1214)], [(372, 1140), (742, 1136)], [(742, 1136), (834, 1142)]],
            dots=screw([(435, 1172), (682, 1176)], 7)),
      Piece("Grass, left", tuft(278, 1146, 11, 110, 215), "#e3c58a"), Piece("Grass, small", tuft(165, 1178, 7, 45, 95), "#e3c58a"),
      Piece("Grass, right", tuft(955, 1160, 10, 95, 185), "#e3c58a"),
      Piece("Nozzle", nozzle, "#a9a9a4", [[(826, 430), (880, 426)], [(790, 500), (824, 505)], [(840, 600), (842, 540)]]),
      Piece("Lamp lens", C(570, 135, 33), "#f3ead2", [list(C(570, 135, 22).exterior.coords)])]

L3 = [ring, sun, pump]
everything = U([p.shape for L in (scene, L3, L4, L5) for p in L])
backer = Piece("Backer", everything.buffer(10).buffer(-4), "#f0dcb4")
layers = [("layer1_backer", [backer]), ("layer2_sky_and_dunes", scene), ("layer3_ring_sun_pump", L3),
          ("layer4_clouds_panels_hose", L4), ("layer5_plinth_grass_nozzle", L5)]

for nm, L in layers[2:]:                                  # pieces of one layer must not overlap
    for i, a in enumerate(L):
        for b in L[i + 1:]:
            assert a.shape.intersection(b.shape).area < 1, (nm, a.name, b.name)

# ------------------------------------------------------------------ output
mm = lambda p: ((p[0] - X0) * S + 2, (p[1] - Y0) * S + 2)
path = lambda pts, close=True: "M" + "L".join("%.2f,%.2f" % mm(p) for p in pts) + ("Z" if close else "")


def rings(g):
    for poly in ([g] if g.geom_type == "Polygon" else g.geoms):
        yield list(poly.exterior.coords)[:-1]
        for r in poly.interiors:
            yield list(r.coords)[:-1]


os.makedirs(OUT, exist_ok=True)
b = everything.buffer(10).bounds
assert (b[2] - X0) * S + 2 < SHEET - 1 and (b[3] - Y0) * S + 2 < SHEET - 1 and mm((b[0], b[1]))[0] > 1 and mm((b[0], b[1]))[1] > 1, b
for nm, L in layers:
    if nm.startswith("layer2"):                           # shared edges are cut once
        cut = [path(list(disc.exterior.coords)[:-1])] + [path(list(x.coords), False) for cv in curves
                                                          for x in getattr(LineString(cv).intersection(disc), "geoms", [LineString(cv).intersection(disc)])]
    else:
        cut = [path(r) for p in L for r in rings(p.shape)]
    score = "".join(path(s, False) for p in L for s in p.scores)
    engr = "".join(path(e) for p in L for e in p.engr)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{SHEET}mm" height="{SHEET}mm" viewBox="0 0 {SHEET} {SHEET}">']
    if engr:
        svg.append(f'<g id="engrave"><path fill="#000000" stroke="none" d="{engr}"/></g>')
    if score:
        svg.append(f'<g id="score"><path fill="none" stroke="#0000ff" stroke-width="0.1" d="{score}"/></g>')
    svg.append('<g id="cut" fill="none" stroke="#ff0000" stroke-width="0.1">' + "".join(f'<path d="{d}"/>' for d in cut) + "</g></svg>")
    open(os.path.join(OUT, nm + ".svg"), "w").write("\n".join(svg))
    print(nm, len(L), "pieces:", ", ".join(p.name for p in L))


def draw(L, shadow=True):
    out = []
    for p in L:
        d = "".join(path(r) for r in rings(p.shape))
        if shadow:
            out.append(f'<path d="{d}" fill="#000" opacity=".35" fill-rule="evenodd" transform="translate(1.1,1.4)"/>')
        out.append(f'<path d="{d}" fill="{p.color}" fill-rule="evenodd" stroke="#5a3a1c" stroke-width="0.35"/>')
        out.append(f'<path d="{"".join(path(s, False) for s in p.scores)}" fill="none" stroke="#5a3a1c" stroke-width="0.4" opacity=".7"/>')
        out.append(f'<path d="{"".join(path(e) for e in p.engr)}" fill="#2a1a0c"/>')
    return "".join(out)


W = SHEET * 2 + 30
pv = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {SHEET + 240}" font-family="Inter,Arial,sans-serif">',
      f'<rect width="{W}" height="{SHEET + 240}" fill="#3a2a1e"/>',
      f'<g transform="translate(10,6)">{"".join(draw(L) for _, L in layers)}</g>',
      f'<text x="{SHEET + 30}" y="22" font-size="13" font-weight="800" fill="#f3e9d2">VINTAGE GAS PUMP · 5 LAYERS</text>']
y = 44
for i, (nm, L) in enumerate(layers):
    pv.append(f'<text x="{SHEET + 30}" y="{y}" font-size="8.5" font-weight="700" fill="#f3e9d2">{nm}.svg</text>')
    y += 11
    for p in L:
        pv.append(f'<rect x="{SHEET + 32}" y="{y - 6.5}" width="8" height="8" fill="{p.color}" stroke="#000" stroke-width=".3"/>'
                  f'<text x="{SHEET + 45}" y="{y}" font-size="7.5" fill="#d8d2c4">{p.name}</text>')
        y += 10
    y += 5
for i, (nm, L) in enumerate(layers):
    k = 0.38
    pv.append(f'<g transform="translate({10 + i * (SHEET * k + 8)},{SHEET + 110}) scale({k})"><rect width="{SHEET}" height="{SHEET}" fill="#2a1d14"/>{draw(L, False)}</g>')
    pv.append(f'<text x="{10 + i * (SHEET * k + 8)}" y="{SHEET + 105}" font-size="8" font-weight="700" fill="#f3e9d2">Layer {i + 1}</text>')
open(os.path.join(ROOT, "previews", "gas_pump_layers.svg"), "w").write("".join(pv) + "</svg>")
print("size %.0f x %.0f mm" % ((b[2] - b[0]) * S, (b[3] - b[1]) * S))
