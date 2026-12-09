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
SLAB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts", "Sancreek-Regular.ttf")   # Tuscan wood type, OFL


def mural(w, h, ppm):
    """The Windsor mural, copied from the real one and drawn fresh at engraving sharpness: a tall round-cornered
    dark panel on the white wall, black slab lettering climbing to the right and spilling past the panel's edges
    (rimmed in light where it crosses the panel), the 1887 roundel sitting on its rolled scroll, the two gate
    posts hanging below, and pale elephant-ear leaves packed over the rest. Returns a w x h array, 1 = engraved."""
    mm = lambda v: int(round(v * ppm))
    W, H = w / ppm, h / ppm
    gap, rim = mm(0.28), mm(0.27)
    px0, px1, py0, py1 = 0.15 * W, 0.83 * W, 0.015 * H, 0.958 * H           # the painted panel
    lit = Image.new("L", (w, h), 255)                                        # 255 = engraved
    dl = ImageDraw.Draw(lit)
    dl.rounded_rectangle([mm(px0), mm(py0), mm(px1), mm(py1)], radius=mm(0.8), fill=0)
    for x in (px0 + 0.75, px1 - 0.75):                                         # gate posts hanging below the panel
        dl.line([(mm(x), mm(py1)), (mm(x), mm(py1 + 0.15))], fill=0, width=mm(0.3))
        dl.polygon([(mm(x - 0.3), mm(py1 + 0.1)), (mm(x + 0.3), mm(py1 + 0.1)), (mm(x), h - 1)], fill=0)
    keep = Image.new("L", (w, h), 255)                                       # 255 = no leaf may touch this
    ImageDraw.Draw(keep).rounded_rectangle([mm(px0) + gap // 2, mm(py0) + gap // 2, mm(px1) - gap // 2, mm(py1) - gap // 2],
                                           radius=mm(0.7), fill=0)

    def grow(mask, by):
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * by + 1, 2 * by + 1))
        return Image.fromarray(cv2.dilate(np.asarray(mask), k))

    def place(tile, cx, cy):
        layer = Image.new("L", (w, h), 0)
        layer.paste(255, (mm(cx) - tile.width // 2, mm(cy) - tile.height // 2), tile)
        return layer

    def lettering(s, font, cap, width, angle, thicken=0.0):
        """A word drawn to an exact cap height and width (mm), so a display face can be squeezed as tall as the mural's."""
        f = ImageFont.truetype(font, 400)
        l, t, r, b = f.getbbox(s)
        tile = Image.new("L", (r - l, b - t), 0)
        ImageDraw.Draw(tile).text((-l, -t), s, font=f, fill=255)
        tile = tile.resize((mm(width), mm(cap)), Image.LANCZOS).point(lambda v: 255 * (v > 127))
        pad = Image.new("L", (tile.width + 16, tile.height + 16), 0)
        pad.paste(tile, (8, 8))
        if thicken:
            pad = grow(pad, mm(thicken))
        return pad.rotate(angle, expand=True, resample=Image.BICUBIC).point(lambda v: 255 * (v > 127))

    # the scroll: a pale ribbon sagging behind the roundel, each end rolled up
    cx, cy, rad = (px0 + px1) / 2, 0.713 * H, 2.1
    x0, x1 = px0 + 0.8, px1 - 0.8
    band = [(x0 + (x1 - x0) * i / 40.0, cy + 0.75 - 0.75 * abs(i / 20.0 - 1) ** 1.5) for i in range(41)]
    pts = [(mm(x), mm(y)) for x, y in band]
    scroll = Image.new("L", (w, h), 0)
    ds = ImageDraw.Draw(scroll)
    ds.line(pts, fill=255, width=mm(1.1), joint="curve")
    rolls = [[mm(x - 0.42), mm(y - 0.95), mm(x + 0.42), mm(y + 0.8)] for x, y in (band[0], band[-1])]
    for box in rolls:
        ds.rounded_rectangle(box, radius=mm(0.4), fill=255)
    lit.paste(255, (0, 0), scroll)
    keep.paste(255, (0, 0), grow(scroll, gap))

    # the roundel with the date, a dark ring parting it from the scroll
    disc = Image.new("L", (w, h), 0)
    ImageDraw.Draw(disc).ellipse([mm(cx - rad), mm(cy - rad), mm(cx + rad), mm(cy + rad)], fill=255)
    lit.paste(0, (0, 0), grow(disc, mm(0.3)))
    lit.paste(255, (0, 0), disc)
    keep.paste(255, (0, 0), grow(disc, mm(0.3) + gap))
    lit.paste(0, (0, 0), place(lettering("1887", SANS, 1.6, 3.8, 0, thicken=0.02), cx, cy))

    # lettering last, so it sits in front of everything as on the wall
    for word in (place(lettering("WINDSOR", SLAB, 3.5, 10.1, 10), 0.5 * W, 0.315 * H),
                 place(lettering("THE", SLAB, 1.5, 3.4, 10, thicken=0.05), px0 + 1.75, 0.10 * H)):
        lit.paste(255, (0, 0), grow(word, rim))
        lit.paste(0, (0, 0), word)
        keep.paste(255, (0, 0), grow(word, rim + gap))

    # elephant ears: long arrowhead leaves with two pointed back lobes, packed in wherever they fit
    def ear(length, angle):
        size = mm(length * 1.25) | 1
        tile = Image.new("L", (size, size), 0)
        rib = Image.new("L", (size, size), 0)
        a = math.radians(angle); cs, sn = math.cos(a), math.sin(a)
        put = lambda u, v: (size / 2 + (u * cs - v * sn) * length * ppm, size / 2 + (u * sn + v * cs) * length * ppm)
        half = [(0, 0.58), (0.10, 0.38), (0.21, 0.16), (0.29, -0.08), (0.32, -0.30), (0.27, -0.52), (0.15, -0.38), (0.06, -0.26), (0, -0.16)]
        ImageDraw.Draw(tile).polygon([put(u, v) for u, v in half] + [put(-u, v) for u, v in reversed(half[1:-1])], fill=255)
        return tile, rib

    rng = np.random.RandomState(1887)
    busy = np.asarray(keep).copy()
    step = mm(0.12)
    for size in (1.7, 1.45, 1.25, 1.05, 0.95):
        for y in range(0, h, step):
            for x in range(0, w, step):
                if busy[min(h - 1, y + mm(size * 0.6)), min(w - 1, x + mm(size * 0.6))]:
                    continue
                for _ in range(4):                                        # a few tilts before giving the spot up
                    tile, rib = ear(size, rng.uniform(-70, 70) + (180 if rng.rand() < 0.15 else 0))
                    if y + tile.height > h or x + tile.width > w:
                        continue
                    spot = np.asarray(grow(tile, gap // 2 + 1)) > 0
                    if (busy[y:y + tile.height, x:x + tile.width][spot] > 0).any():
                        continue
                    lit.paste(255, (x, y), tile)
                    lit.paste(0, (x, y), rib)
                    busy[y:y + tile.height, x:x + tile.width][spot] = 255
                    break
    for box in rolls:                                                        # the turn of each roll
        dl.line([(box[0] + mm(0.42), box[1] + mm(0.42)), (box[0] + mm(0.42), box[3] - mm(0.42))], fill=0, width=mm(0.26))
    return (np.asarray(lit) > 127).astype("uint8")


def street(big):
    """Touch-ups to the drawing, in drawing pixels, to match the photo: the nearest signal is seen from behind, the
    centre line is a solid double line all the way and stops across the junction between the two crosswalk bands, and the
    stray kerb outline at the lower left becomes one clean kerb line."""
    q = lambda *v: tuple(int(round(c * UP)) for c in v)
    box = lambda x0, y0, x1, y1, tone: cv2.rectangle(big, q(x0, y0), q(x1, y1), tone, -1)
    rule = lambda x0, y0, x1, y1, wide=3.6: cv2.line(big, q(x0, y0), q(x1, y1), 0, int(round(wide * UP)), cv2.LINE_AA)
    box(569.5, 504.5, 586.5, 541.5, 0)                               # back of the nearest signal head: no lamps
    box(608, 342, 666, 371, 255)                                     # the third signal, far down the road, is left out
    box(666, 352, 681, 360, 0)
    (l, t), (r, b), dx = q(601.5, 445), q(620.5, 479), int(round(37.5 * UP))
    head = big[t:b, l:r].copy()                                      # the second signal gets a shorter arm, so its head
    big[t:b, l:r] = 255                                              # hangs clear of the centre line
    box(620, 455, 638.5, 466, 255)
    big[t:b, l + dx:r + dx] = head
    box(622.4, 276, 633.5, 480, 255)                                 # far centre line: the dashes become a double line too
    for x in (621.3, 628.7):
        rule(x, 291, x, 484)
    arm = [(716, 463), (781, 463)] + [(781 + 10.5 * math.sin(a), 473.5 - 10.5 * math.cos(a)) for a in np.linspace(0.2, math.pi / 2, 8)] + [(791.5, 488)]
    arm = np.array([q(*pt) for pt in arm], dtype=np.int32)           # the signal arm stays dark through the tree, in a
    cv2.polylines(big, [arm], False, 255, int(round(13 * UP)), cv2.LINE_AA)   # light channel, right to its pole
    cv2.polylines(big, [np.vstack([[q(700, 463)], arm, [q(791.5, 492)]])], False, 0, int(round(5.2 * UP)), cv2.LINE_AA)
    box(609, 487, 641, 553, 255)                                     # near centre line: wipe, then draw it as a pair
    box(609, 565, 641, 631, 255)                                     # that spreads and thickens toward the viewer
    box(609, 645, 641, 712, 255)
    off = lambda y: 3.7 + (y - 481) / 231.0 * 3.3
    wide = lambda y: 3.5 + (y - 481) / 231.0 * 2.5
    for y0, y1 in ((481, 553), (646, 712)):
        for side in (-1, 1):
            cv2.fillPoly(big, [np.array([q(625 + side * (off(y0) - wide(y0) / 2), y0), q(625 + side * (off(y0) + wide(y0) / 2), y0),
                                         q(625 + side * (off(y1) + wide(y1) / 2), y1), q(625 + side * (off(y1) - wide(y1) / 2), y1)],
                                        dtype=np.int32)], 0, cv2.LINE_AA)
    box(513, 553, 764, 565, 0)                                       # far crosswalk band, a little broader
    cv2.fillPoly(big, [np.array([q(468, 622), q(504, 622), q(504, 668), q(476, 690), q(462, 684)], dtype=np.int32)], 255)
    rule(500, 628, 472, 684)                                         # left kerb
    box(499, 631, 768, 645, 0)                                      # near crosswalk band, kerb to kerb


def art_path():
    g = cv2.imread(ART, cv2.IMREAD_GRAYSCALE)
    ppm = ART_R * UP / R                                             # pixels per mm after enlarging
    big = cv2.resize(g, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    street(big)
    big = big.astype("float32")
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
