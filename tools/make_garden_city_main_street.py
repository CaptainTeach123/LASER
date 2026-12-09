"""Garden City seal with the Main Street view in the centre, for slate (engraved = light).

The centre art is assets/gc_main_street_lineart.png, a two-tone redraw of assets/gc_main_street_photo.jpg.
Its white areas (sky, street, walls) are engraved; its black areas stay dark slate, so it reads like the photo.
The lettered border is the same one as the street-map seal (make_garden_city_map.py).
"""
import os
import cv2
import numpy as np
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
