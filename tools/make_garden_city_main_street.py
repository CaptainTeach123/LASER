"""Garden City seal with the Main Street view in the centre, for slate (engraved = light).

The centre art is assets/gc_main_street_lineart.png, a two-tone redraw of assets/gc_main_street_photo.jpg.
Its white areas (sky, street, walls) are engraved; its black areas stay dark slate, so it reads like the photo.
The lettered border is the same one as the street-map seal (make_garden_city_map.py).
"""
import os
import cv2
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Point
from shapely.ops import unary_union
import make_coasters as mc
import make_garden_city_map as gm

ROOT = mc.ROOT
OUT = os.path.join(ROOT, "coasters", "garden_city_main_street")
ART = os.path.join(ROOT, "assets", "gc_main_street_lineart.png")
ART_C, ART_R = (637.5, 362.0), 352.0      # centre and radius (px) of the part of the drawing used
UP = 6                                    # the drawing is enlarged this much before its edges are smoothed
MIN_LINE, MIN_GAP = 0.26, 0.28            # mm: thinnest light line / thinnest dark gap that survive on slate
C, K, R = gm.C, gm.K, gm.R_MAP
MURAL = (824, 254, 955, 392)              # the mural panel on the hotel wall, in drawing pixels (left, top, right, bottom)
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
SLAB = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"


def mural(w, h, ppm):
    """The Windsor mural, copied from the real one and drawn fresh at engraving sharpness: a tall round-cornered
    dark panel on the white wall, black slab lettering climbing to the right and spilling past the panel's edges
    (rimmed in light where it crosses the panel), the 1887 roundel sitting on its scroll, and pale elephant-ear
    leaves scattered over the rest. Returns a w x h array, 1 = engraved (light)."""
    mm = lambda v: int(round(v * ppm))
    W, H = w / ppm, h / ppm
    gap, rim = mm(0.28), mm(0.30)
    px0, px1, py0, py1 = 0.13 * W, 0.80 * W, 0.02 * H, 0.985 * H            # the painted panel
    lit = Image.new("L", (w, h), 255)                                        # 255 = engraved
    dl = ImageDraw.Draw(lit)
    dl.rounded_rectangle([mm(px0), mm(py0), mm(px1), mm(py1)], radius=mm(0.7), fill=0)
    keep = Image.new("L", (w, h), 255)                                       # 255 = no leaf may touch this
    ImageDraw.Draw(keep).rounded_rectangle([mm(px0) + gap // 2, mm(py0) + gap // 2, mm(px1) - gap // 2, mm(py1) - gap // 2], radius=mm(0.6), fill=0)

    def grow(mask, by):
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * by + 1, 2 * by + 1))
        return Image.fromarray(cv2.dilate(np.asarray(mask), k))

    def place(tile, cx, cy):
        layer = Image.new("L", (w, h), 0)
        layer.paste(255, (mm(cx) - tile.width // 2, mm(cy) - tile.height // 2), tile)
        return layer

    def lettering(s, font, cap, ratio, width, angle, thicken=0.0):
        f = ImageFont.truetype(font, int(round(cap * ppm / ratio)))
        l, t, r, b = f.getbbox(s)
        tile = Image.new("L", (r - l + 8, b - t + 8), 0)
        ImageDraw.Draw(tile).text((4 - l, 4 - t), s, font=f, fill=255)
        tile = tile.resize((mm(width), tile.height), Image.LANCZOS)
        if thicken:
            tile = grow(tile.point(lambda v: 255 * (v > 127)), mm(thicken))
        return tile.rotate(angle, expand=True, resample=Image.BICUBIC).point(lambda v: 255 * (v > 127))

    # the scroll: a pale band sagging under the roundel, its ends curling up
    cx, cy, rad = 0.465 * W, 0.585 * H, 1.6
    band = [(px0 + 0.95 + (px1 - px0 - 1.9) * i / 40.0, cy + 1.5 - 1.1 * abs(i / 20.0 - 1) ** 1.6) for i in range(41)]
    pts = [(mm(x), mm(y)) for x, y in band]
    scroll = Image.new("L", (w, h), 0)
    ds = ImageDraw.Draw(scroll)
    ds.line(pts, fill=255, width=mm(0.9), joint="curve")
    for x, y in (band[0], band[-1]):
        ds.ellipse([mm(x) - mm(0.5), mm(y) - mm(0.5), mm(x) + mm(0.5), mm(y) + mm(0.5)], fill=255)
    lit.paste(255, (0, 0), scroll)
    keep.paste(255, (0, 0), grow(scroll, gap))
    for x, y in (band[0], band[-1]):
        dl.ellipse([mm(x) - mm(0.17), mm(y) - mm(0.17), mm(x) + mm(0.17), mm(y) + mm(0.17)], fill=0)

    # the roundel with the date, a dark ring parting it from the scroll
    disc = Image.new("L", (w, h), 0)
    ImageDraw.Draw(disc).ellipse([mm(cx - rad), mm(cy - rad), mm(cx + rad), mm(cy + rad)], fill=255)
    lit.paste(0, (0, 0), grow(disc, rim))
    lit.paste(255, (0, 0), disc)
    keep.paste(255, (0, 0), grow(disc, rim + gap))
    lit.paste(0, (0, 0), place(lettering("1887", SANS, 0.98, 0.716, 2.3, 8, thicken=0.03), cx, cy))

    # lettering last, so it sits in front of everything as on the wall
    for word in (place(lettering("WINDSOR", SLAB, 0.215 * H, 0.729, 0.95 * W, 11, thicken=0.05), 0.50 * W, 0.305 * H),
                 place(lettering("THE", SLAB, 0.085 * H, 0.729, 0.19 * W, 11, thicken=0.04), 0.25 * W, 0.105 * H)):
        lit.paste(255, (0, 0), grow(word, rim))
        lit.paste(0, (0, 0), word)
        keep.paste(255, (0, 0), grow(word, rim + gap))

    # elephant ears: arrowhead leaves with two back lobes and a dark midrib, hanging tip-down wherever there is room
    def ear(length, angle):
        size = mm(length * 1.3) | 1
        tile = Image.new("L", (size, size), 0)
        rib = Image.new("L", (size, size), 0)
        a = math.radians(angle); cs, sn = math.cos(a), math.sin(a)
        put = lambda u, v: (size / 2 + (u * cs - v * sn) * length * ppm, size / 2 + (u * sn + v * cs) * length * ppm)
        half = [(0, 0.56), (0.13, 0.36), (0.27, 0.12), (0.35, -0.12), (0.36, -0.30), (0.30, -0.42), (0.20, -0.47), (0.10, -0.40), (0, -0.24)]
        ImageDraw.Draw(tile).polygon([put(u, v) for u, v in half] + [put(-u, v) for u, v in reversed(half[1:-1])], fill=255)
        if length >= 1.2:
            ImageDraw.Draw(rib).line([put(0, -0.24), put(0, 0.34)], fill=255, width=mm(0.26))
        return tile, rib

    rng = np.random.RandomState(1887)
    busy = np.asarray(keep).copy()
    for size, tries in ((1.7, 3000), (1.4, 8000), (1.2, 8000), (1.0, 8000)):
        for _ in range(tries):
            tile, rib = ear(size, rng.uniform(-40, 40) + (180 if rng.rand() < 0.12 else 0))
            x, y = rng.randint(0, w - tile.width), rng.randint(0, h - tile.height)
            spot = np.asarray(grow(tile, gap // 2 + 1)) > 0
            if (busy[y:y + tile.height, x:x + tile.width][spot] > 0).any():
                continue
            lit.paste(255, (x, y), tile)
            lit.paste(0, (x, y), rib)
            busy[y:y + tile.height, x:x + tile.width][spot] = 255
    return (np.asarray(lit) > 127).astype("uint8")


def art_path():
    g = cv2.imread(ART, cv2.IMREAD_GRAYSCALE)
    ppm = ART_R * UP / R                                             # pixels per mm after enlarging
    big = cv2.resize(g, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC).astype("float32")
    light = (cv2.GaussianBlur(big, (0, 0), 0.35 * UP) > 140).astype("uint8")
    disc = lambda mm: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(int(round(mm * ppm)), 1) + 1,) * 2)
    # hairline dark strokes are thickened, hairline light slivers too, then specks are dropped
    dark = 1 - light
    hair = dark & (1 - cv2.morphologyEx(dark, cv2.MORPH_OPEN, disc(MIN_GAP / 2)))
    light &= 1 - cv2.dilate(hair, disc(MIN_GAP / 4))
    thin = light & (1 - cv2.morphologyEx(light, cv2.MORPH_OPEN, disc(MIN_LINE / 2)))
    light |= cv2.dilate(thin, disc(MIN_LINE / 4))
    light = (cv2.GaussianBlur(light.astype("float32"), (0, 0), 0.06 * ppm) > 0.5).astype("uint8")
    yy, xx = np.mgrid[:light.shape[0], :light.shape[1]]
    light[(xx - ART_C[0] * UP) ** 2 + (yy - ART_C[1] * UP) ** 2 > (ART_R * UP) ** 2] = 0
    for mask, fill in ((light, 0), (1 - light, 1)):                  # light specks, then dark specks
        n, lab, st, _ = cv2.connectedComponentsWithStats(mask, connectivity=4)
        small = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] < 0.10 * ppm * ppm])
        light[small] = fill
    light[(xx - ART_C[0] * UP) ** 2 + (yy - ART_C[1] * UP) ** 2 > (ART_R * UP) ** 2] = 0
    l, t, r, b = (v * UP for v in MURAL)
    light[t:b, l:r] = mural(r - l, b - t, ppm)
    contours, _ = cv2.findContours(light, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    d = []
    for c in contours:
        c = cv2.approxPolyDP(c, 1.2, True)[:, 0, :]
        if len(c) >= 3:
            d.append("M" + "L".join(f"{C + (x - ART_C[0] * UP) / ppm:.3f},{C + (y - ART_C[1] * UP) / ppm:.3f}" for x, y in c) + "Z")
    return "".join(d)


def main():
    os.makedirs(OUT, exist_ok=True)
    serif = gm.Face(gm.SERIF)
    rk = lambda r, w: gm.ring(r * K, r * K - w)
    frame = unary_union([rk(47.0, 0.7), rk(45.5, 0.4), rk(33.2, 0.6), rk(31.95, 0.35),
                         gm.star(162, 39.3 * K), gm.star(18, 39.3 * K)])
    top_d, _ = gm.arc_text(serif, "GARDEN CITY, KS", 36.7 * K, 5.4 * K, tracking=0.05, top=True)
    bot_d, _ = gm.arc_text(serif, "NEIGHBORHOOD & DEVELOPMENT SERVICES", 41.2 * K, 3.4 * K, tracking=0.02, top=False)
    mc.write_svg(os.path.join(OUT, "gc_main_street_slate.svg"), gm.SIZE, gm.SIZE,
                 mc.poly_d(frame) + art_path(), top_d + bot_d, None)
    print("wrote", os.path.join(OUT, "gc_main_street_slate.svg"))


if __name__ == "__main__":
    main()
