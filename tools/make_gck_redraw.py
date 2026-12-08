"""Garden City airport coaster from the clean three-tone redraw (assets/gck_airport_redraw.png).

Outputs a single-layer engrave vector (mid tone as fine hatching) and a 3-level bitmap.
Slate engraves light, so engraved = the light parts of the picture.
"""
import os
import cv2
import numpy as np
from PIL import Image
from make_gck_vector import trace, save, OUT, SIZE_MM
from make_gck_bold import simulate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UP = 2                       # 5760 px across: about 60 px per mm
HATCH_MM, LINE_MM = 0.45, 0.22
SLIVER_MM, KEYLINE_MM = 0.75, 0.13
SIGN = (2250, 2785, 1100, 1780)   # x0, x1, y0, y1 of the sign panel in the redraw, px


def levels():
    g = cv2.imread(os.path.join(ROOT, "assets", "gck_airport_redraw.png"), cv2.IMREAD_GRAYSCALE)
    big = cv2.resize(g, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    big = cv2.GaussianBlur(big, (0, 0), 1.6)            # rounds off the pixel stair-steps only
    lvl = (big > 60).astype("uint8") + (big > 205).astype("uint8")
    # the sign panel goes solid light so its dark lettering stays readable (hatching would break it up)
    x0, x1, y0, y1 = (v * UP for v in SIGN)
    panel = lvl[y0:y1, x0:x1]
    panel[panel == 1] = 2
    ppm = lvl.shape[0] / SIZE_MM
    disc = lambda mm: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(mm * ppm) + 1,) * 2)
    grey, white = (lvl == 1).astype("uint8"), (lvl == 2).astype("uint8")
    # grey slivers too narrow to hold hatching (stripes, gaps between lines) go dark: no moire, cleaner line work
    wide = cv2.morphologyEx(grey, cv2.MORPH_OPEN, disc(SLIVER_MM / 2))
    wide = cv2.dilate(wide, disc(SLIVER_MM / 4)) & grey
    # a thin dark keyline between hatched areas and solid light shapes keeps the light shapes crisp
    wide &= 1 - cv2.dilate(white, disc(KEYLINE_MM))
    lvl[(grey == 1) & (wide == 0)] = 0
    return lvl


def main():
    lvl = levels()
    n = lvl.shape[0]
    k = SIZE_MM / n
    yy, xx = np.mgrid[0:n, 0:n]
    period, width = HATCH_MM / k * 1.4142, LINE_MM / k * 1.4142
    hatch = ((xx + yy) % period) < width
    engrave = (lvl == 2) | ((lvl == 1) & hatch)
    save("gck_airport_redraw.svg", [("engrave", "#000000", trace(engrave, k, min_mm=0.15, eps=1.0))])
    px = 2400
    small = cv2.resize(lvl, (px, px), interpolation=cv2.INTER_NEAREST)
    dpi = px / (SIZE_MM / 25.4)
    Image.fromarray((255 - small.astype(int) * 255 // 2).astype("uint8")).save(
        os.path.join(OUT, "gck_airport_redraw_LASER.png"), dpi=(dpi, dpi))
    base, lit = np.array([50, 53, 56.0]), np.array([196, 198, 197.0])
    s12 = cv2.resize(lvl, (1200, 1200), interpolation=cv2.INTER_NEAREST)
    flat = (base + (lit - base) * np.array([0, 0.45, 1.0])[s12][..., None]).astype("uint8")
    full = simulate(engrave.astype("float32"))
    sim = cv2.resize(full, (1200, 1200), interpolation=cv2.INTER_AREA)
    sheet = np.full((1320, 2580, 3), (233, 228, 220), "uint8")
    sheet[60:1260, 60:1260] = flat; sheet[60:1260, 1320:2520] = sim
    Image.fromarray(sheet).save(os.path.join(ROOT, "previews", "gck_airport_redraw.png"))
    f = full.shape[0] / 1200
    Image.fromarray(full[int(430 * f):int(800 * f), int(660 * f):int(1190 * f)]).save(
        os.path.join(ROOT, "previews", "gck_airport_redraw_zoom.png"))


if __name__ == "__main__":
    main()
