#!/usr/bin/env python3
"""Layered wood art: vintage gas pump in a desert sunset, built from assets/gas_pump_render.webp.

    pip install shapely fonttools scipy pillow numpy
    python3 tools/make_gas_pump_layers.py

Five layers of 3 mm plywood, each on its own 300 x 300 mm sheet with the pieces already in their
assembled positions.  Red = cut, blue = score, black = engrave.  Each layer also carries a
greyscale engraving taken from the rendering (rust, screws, sand ripples, grain), embedded in the
SVG and saved beside it as a PNG of the same 300 x 300 mm size.
The sky and dune pieces of layer 2 are traced from the colours of the rendering.
Coordinates below are pixels of the rendering.
"""
import base64, io, math, os
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import unary_union as U, split
from shapely import affinity
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "layered", "gas_pump")
S, X0, Y0, SHEET = 0.235, 38.0, 32.0, 300.0           # mm per pixel, origin, sheet size
CX, CY = 586.0, 629.0                                  # centre of the frame ring, measured on the rendering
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
pump = Piece("Pump body", body, "#b3161c")
sun = Piece("Sun", C(290, 475, 96), "#f0a92c")
ring = Piece("Frame ring", C(CX, CY, 536).difference(C(CX, CY, 508)).difference(body.buffer(1.5)), "#e9cf9c")
L3 = [ring, sun, pump]

# ------------------------------------------------------------------ layer 4: clouds, mound, panels, hose


def cloud(x0, x1, yb, bumps, h=16):
    return U([rr(x0, yb - h, x1, yb, h / 2 - 0.01)] + [C(x, yb - h * 0.6 - r * 0.25, r * 1.45) for x, r in bumps])


clouds = [cloud(246, 395, 344, [(312, 13), (340, 19), (368, 14)]), cloud(172, 352, 372, [], 13),
          cloud(62, 300, 500, [(118, 14), (150, 19), (182, 14)]), cloud(290, 395, 528, [(350, 11), (374, 9)], 13),
          cloud(852, 1082, 416, [(905, 16), (938, 21), (972, 15)])]
mound_top = smooth([(52, 1218), (110, 1178), (230, 1142), (330, 1120), (400, 1128), (600, 1132), (830, 1136), (900, 1150),
                    (1000, 1166), (1090, 1196), (1134, 1222)])
mound = Polygon(mound_top + [(1122, 1246), (1010, 1250), (905, 1263), (285, 1263), (252, 1246), (92, 1242), (54, 1228)])
panel = rr(445, 340, 690, 672, 38)
eng = text("THIS SALE", 578, 428, 21, 0.03) + text("$", 512, 474, 30) + text("GALLONS", 576, 542, 21, 0.03)
for y in (440, 552):
    for i in range(3):
        eng += text("0", 548 + i * 32, y + 31, 23)
panel_sc = [list(box(529, 438, 632, 480).exterior.coords), list(box(529, 550, 628, 592).exterior.coords),
            [(561, 438), (561, 480)], [(596, 438), (596, 480)], [(561, 550), (561, 592)], [(595, 550), (595, 592)], [(525, 487), (625, 487)]]
TEXT_BOX = (495, 398, 645, 602)                           # the rendering's own (soft) lettering is not engraved here
hose = stroke(smooth([(800, 590), (790, 700), (776, 850), (784, 1000), (812, 1058), (850, 1072), (888, 1050), (908, 980),
                      (900, 850), (872, 700), (852, 590)]), 30)
L4 = [Piece(f"Cloud {i + 1}", c, "#f0dcb4") for i, c in enumerate(clouds)] + [
    Piece("Sand mound", mound, "#d9a550"),
    Piece("Meter panel", panel, "#efe0bd", panel_sc, eng),
    Piece("Window frame", rr(447, 205, 692, 322, 35), "#e6d3a8", [list(rr(470, 228, 668, 302, 22).exterior.coords)]),
    Piece("Lamp bezel", C(570, 135, 52), "#d8c7a0"),
    Piece("Hose", hose, "#3b3a3a")]

# ------------------------------------------------------------------ layer 5: plinth, grass, nozzle, lens


def tuft(base, tips, w=17):
    """Grass: one blade from the base to each tip (positions read off the rendering)."""
    bx, by = base
    blades = []
    for i, (tx, ty) in enumerate(tips):
        ox = bx + (i - len(tips) / 2) * 2.2                  # blades start slightly apart
        mid = (ox + 0.40 * (tx - ox), by + 0.64 * (ty - by))  # rise first, then lean out
        ln = math.hypot(tx - ox, ty - by)
        nx, ny = -(ty - by) / ln * w / 2, (tx - ox) / ln * w / 2
        blades.append(Polygon(smooth([(ox - nx, by - ny), (mid[0] - nx * 0.75, mid[1] - ny * 0.75), (tx, ty)], 8)
                              + smooth([(tx, ty), (mid[0] + nx * 0.75, mid[1] + ny * 0.75), (ox + nx, by + ny)], 8)[1:]).buffer(0))
    return U(blades + [affinity.scale(C(bx, by + 4, 34), 1.0, 0.5)])


plinth = Polygon([(385, 1122), (742, 1122), (830, 1130), (838, 1206), (746, 1216), (372, 1212), (368, 1136)]).buffer(5).buffer(-5)
nozzle = U([stroke(smooth([(768, 322), (792, 326), (820, 352), (838, 398)], 6), 32),
            Polygon([(796, 392), (862, 378), (884, 462), (862, 474), (868, 548), (820, 548), (822, 500), (792, 492), (790, 420)]).buffer(4).buffer(-4),
            rr(764, 540, 872, 604, 8)]).difference(Polygon([(812, 448), (840, 440), (846, 500), (824, 498)]).buffer(3))
L5 = [Piece("Pump plinth", plinth, "#cdbb95"),
      Piece("Grass, left", tuft((272, 1118), [(143, 1068), (155, 1033), (195, 997), (233, 978), (270, 948), (317, 955), (348, 988),
                                              (378, 1005), (385, 1033), (387, 1058), (380, 1088)]), "#e3c58a"),
      Piece("Grass, small", tuft((168, 1148), [(110, 1125), (138, 1103), (187, 1098), (210, 1117)], 13), "#e3c58a"),
      Piece("Grass, right", tuft((952, 1160), [(851, 1131), (840, 1102), (867, 1077), (899, 1055), (917, 1012), (995, 995), (997, 1037),
                                               (1040, 1045), (1060, 1066), (1042, 1096), (1075, 1106), (1061, 1132)]), "#e3c58a"),
      Piece("Nozzle", nozzle, "#a9a9a4"),
      Piece("Lamp lens", C(570, 135, 33), "#f3ead2")]
for nm, L in (("layer 3", L3), ("layer 4", L4), ("layer 5", L5)):          # pieces of one layer must not overlap
    for i, a in enumerate(L):
        for b in L[i + 1:]:
            assert a.shape.intersection(b.shape).area < 1, (nm, a.name, b.name)

# ------------------------------------------------------------------ the rendering as data
photo = Image.open(os.path.join(ROOT, "assets", "gas_pump_render.webp")).convert("RGB")
PW, PH = photo.size


def raster(shapes, grow=0.0):
    """Boolean image (rendering pixels) of a list of shapes."""
    im = Image.new("L", (PW, PH), 0)
    d = ImageDraw.Draw(im)
    for g in shapes:
        g = g.buffer(grow) if grow else g
        for poly in ([g] if g.geom_type == "Polygon" else g.geoms):
            d.polygon(list(poly.exterior.coords), fill=255)
            for r in poly.interiors:
                d.polygon(list(r.coords), fill=0)
    return np.asarray(im) > 0


upper = [p.shape for L in (L3, L4, L5) for p in L]
yy, xx = np.mgrid[:PH, :PW]
rad = np.hypot(xx - CX, yy - CY)

# ------------------------------------------------------------------ layer 2: sky and dunes, traced from the colours
RD = 511.0
soft = np.asarray(photo.filter(ImageFilter.MedianFilter(13)).filter(ImageFilter.GaussianBlur(3)), float)
seeds = np.array([(62, 122, 160), (112, 62, 38), (176, 110, 52), (214, 158, 84), (236, 200, 138)], float)   # sky, dark, brown, tan, light
valid = (rad < RD - 4) & ~raster(upper, 9)
px = soft[valid]
for _ in range(12):                                       # k-means on colour
    lab = np.argmin(((px[:, None, :] - seeds[None]) ** 2).sum(2), 1)
    seeds = np.array([px[lab == k].mean(0) if (lab == k).any() else seeds[k] for k in range(len(seeds))])
labels = np.full((PH, PW), -1)
labels[valid] = lab


def fill(lbl):
    """Give unlabelled pixels the label of the nearest labelled one (pieces continue under whatever covers them)."""
    idx = ndimage.distance_transform_edt(lbl < 0, return_distances=False, return_indices=True)
    return lbl[tuple(idx)]


labels = fill(labels)
for _ in range(3):                                        # smooth the borders, absorb small islands
    votes = np.stack([ndimage.gaussian_filter((labels == k).astype(float), 5) for k in range(len(seeds))])
    labels = votes.argmax(0)
    for k in range(len(seeds)):
        comp, n = ndimage.label(labels == k)
        area = ndimage.sum(np.ones_like(comp), comp, range(1, n + 1))
        labels[np.isin(comp, [i + 1 for i, a_ in enumerate(area) if a_ < 3500])] = -1
    labels = fill(labels)
labels[rad > RD + 7] = -1
disc = C(CX, CY, RD)

# cut lines = borders between differently labelled pixels, chained into polylines so every border is cut once
adj = {}


def link(a, b):
    adj.setdefault(a, []).append(b)
    adj.setdefault(b, []).append(a)


h = (labels[:, 1:] != labels[:, :-1]) & (labels[:, 1:] >= 0) & (labels[:, :-1] >= 0)
for y, x in zip(*np.nonzero(h)):
    link((x + 1, y), (x + 1, y + 1))
v = (labels[1:, :] != labels[:-1, :]) & (labels[1:, :] >= 0) & (labels[:-1, :] >= 0)
for y, x in zip(*np.nonzero(v)):
    link((x, y + 1), (x + 1, y + 1))
used, chains = set(), []


def walk(a, b):
    ch = [a, b]
    used.add(frozenset((a, b)))
    while len(adj[ch[-1]]) == 2:
        nxt = [n for n in adj[ch[-1]] if n != ch[-2]]
        if not nxt or frozenset((ch[-1], nxt[0])) in used:
            break
        used.add(frozenset((ch[-1], nxt[0])))
        ch.append(nxt[0])
    return ch


for a in [n for n in adj if len(adj[n]) != 2] + list(adj):
    for b in adj[a]:
        if frozenset((a, b)) not in used:
            chains.append(walk(a, b))
dividers = []
for ch in chains:
    p = np.array(ch, float)
    closed = ch[0] == ch[-1]
    if len(p) > 12:
        k = 9
        if closed:
            q = np.concatenate([p[-k - 1:-1], p, p[1:k + 1]])
            p = np.stack([np.convolve(q[:, i], np.ones(2 * k + 1) / (2 * k + 1), "valid") for i in (0, 1)], 1)
        else:
            q = np.concatenate([np.repeat(p[:1], k, 0), p, np.repeat(p[-1:], k, 0)])
            sm = np.stack([np.convolve(q[:, i], np.ones(2 * k + 1) / (2 * k + 1), "valid") for i in (0, 1)], 1)
            w = np.clip(np.minimum(np.arange(len(p)), np.arange(len(p))[::-1]) / k, 0, 1)[:, None]
            p = sm * w + p * (1 - w)                       # ends stay on their junctions
    if len(p) > 6:
        dividers.append(list(LineString(p).simplify(0.5).coords))
comp_count = sum(ndimage.label((labels == k) & (rad < RD))[1] for k in range(len(seeds)))
scene_rgb = np.zeros((PH, PW, 3))
arr = np.asarray(photo, float)
for k in range(len(seeds)):
    comp, n = ndimage.label(labels == k)
    for i in range(1, n + 1):
        m = comp == i
        vis = m & valid
        scene_rgb[m] = arr[vis].mean(0) if vis.sum() > 50 else seeds[k]

everything = U(upper + [disc])
backer = Piece("Backer", everything.buffer(10).buffer(-4), "#f0dcb4")
scene_piece = Piece("Sky and dunes (%d pieces)" % comp_count, disc, "#d9a550")
layers = [("layer1_backer", [backer]), ("layer2_sky_and_dunes", [scene_piece]), ("layer3_ring_sun_pump", L3),
          ("layer4_clouds_panels_hose", L4), ("layer5_plinth_grass_nozzle", L5)]

# ------------------------------------------------------------------ engraving taken from the rendering
lum = np.asarray(photo.convert("L"), float)
hp = lum - ndimage.gaussian_filter(lum, 18)               # local contrast: lines, screws, rust, grain
burn_all = np.clip((-hp - 7) / 50, 0, 1) ** 0.9
tb = np.zeros((PH, PW), bool)
tb[TEXT_BOX[1]:TEXT_BOX[3], TEXT_BOX[0]:TEXT_BOX[2]] = True
PXMM = 2000 / SHEET                                        # engraving canvas: 2000 px across the 300 mm sheet


def engraving(i):
    """Greyscale engraving for layer i: only where the layer shows, clear of the shadows cast by the layers above."""
    own = raster([p.shape for p in layers[i][1]], -3)
    above = raster([p.shape for _, L in layers[i + 1:] for p in L], 7)
    b = burn_all * (own & ~above)
    if i == 3:
        b = b * ~tb
    if i == 0:
        b = b * 0
    if i == 2:
        b = b * ~raster([ring.shape], 2)                  # the ring is left plain: its edges in the rendering are not quite round
    im = Image.fromarray((255 - b * 255).astype(np.uint8))
    k = S * PXMM
    im = im.resize((round(PW * k), round(PH * k)), Image.LANCZOS)
    canvas = Image.new("L", (2000, 2000), 255)
    canvas.paste(im, (round((2 - X0 * S) * PXMM), round((2 - Y0 * S) * PXMM)))
    return canvas, b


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
burns = []
for i, (nm, L) in enumerate(layers):
    cut = [path(r) for p in L for r in rings(p.shape)]
    if i == 1:
        cut += [path(d, d[0] == d[-1]) for d in dividers]
    score = "".join(path(s, False) for p in L for s in p.scores)
    engr = "".join(path(e) for p in L for e in p.engr)
    canvas, bn = engraving(i)
    burns.append(bn)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{SHEET}mm" height="{SHEET}mm" viewBox="0 0 {SHEET} {SHEET}">']
    if i:
        canvas.save(os.path.join(OUT, nm + "_engrave.png"), dpi=(PXMM * 25.4, PXMM * 25.4), optimize=True)
        buf = io.BytesIO()
        canvas.save(buf, "PNG", optimize=True)
        svg.append(f'<image id="engrave-image" width="{SHEET}" height="{SHEET}" xlink:href="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"/>')
    if engr:
        svg.append(f'<g id="engrave"><path fill="#000000" stroke="none" d="{engr}"/></g>')
    if score:
        svg.append(f'<g id="score"><path fill="none" stroke="#0000ff" stroke-width="0.1" d="{score}"/></g>')
    svg.append('<g id="cut" fill="none" stroke="#ff0000" stroke-width="0.1">' + "".join(f'<path d="{d}"/>' for d in cut) + "</g></svg>")
    open(os.path.join(OUT, nm + ".svg"), "w").write("\n".join(svg))
    print(nm, "-", ", ".join(p.name for p in L))

# preview: the rendering beside a simulation of the painted, engraved stack
K = 2
sim = Image.new("RGB", (PW * K, PH * K), "#3a2a1e")
d = ImageDraw.Draw(sim)
hexrgb = lambda c: tuple(int(c[j:j + 2], 16) for j in (1, 3, 5))
for i, (nm, L) in enumerate(layers):
    shadow = Image.new("L", sim.size, 0)
    sd = ImageDraw.Draw(shadow)
    for p in L:
        for r in rings(p.shape):
            sd.polygon([((x + 3) * K, (y + 4) * K) for x, y in r], fill=110)
    sim.paste((0, 0, 0), mask=shadow.filter(ImageFilter.GaussianBlur(4)))
    d = ImageDraw.Draw(sim)
    if i == 1:
        tile = Image.fromarray(scene_rgb.astype(np.uint8)).resize(sim.size, Image.NEAREST)
        m = Image.fromarray(((rad < RD) * 255).astype(np.uint8)).resize(sim.size, Image.LANCZOS)
        sim.paste(tile, mask=m)
        d = ImageDraw.Draw(sim)
        for dv in dividers:
            d.line([(x * K, y * K) for x, y in dv], fill=(70, 44, 22), width=2)
    else:
        for p in L:
            for j, r in enumerate(rings(p.shape)):
                d.polygon([(x * K, y * K) for x, y in r], fill=hexrgb(p.color) if j == 0 or p.shape.geom_type != "Polygon" else None, outline=(70, 44, 22))
            for sc in p.scores:
                d.line([(x * K, y * K) for x, y in sc], fill=(70, 44, 22), width=2)
            area = lambda e: sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(e, e[1:] + e[:1]))
            sign = area(max(p.engr, key=lambda e: abs(area(e)))) if p.engr else 1
            for e in p.engr:                              # letter counters are wound the other way
                d.polygon([(x * K, y * K) for x, y in e], fill=(40, 24, 10) if area(e) * sign > 0 else hexrgb(p.color))
    dark = Image.fromarray((burns[i] * 200).astype(np.uint8)).resize(sim.size, Image.LANCZOS)
    sim.paste((52, 30, 12), mask=dark)
both = Image.new("RGB", (PW * K * 2 + 60, PH * K + 40), "#24282c")
both.paste(photo.resize((PW * K, PH * K), Image.LANCZOS), (20, 20))
both.paste(sim, (PW * K + 40, 20))
both.resize((both.width // 2, both.height // 2), Image.LANCZOS).save(os.path.join(ROOT, "previews", "gas_pump_layers.png"))
print("layer 2: %d pieces, %d cut lines; size %.0f x %.0f mm" % (comp_count, len(dividers), (b[2] - b[0]) * S, (b[3] - b[1]) * S))
