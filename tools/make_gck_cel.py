#!/usr/bin/env python3
"""Cel-shaded version of the Garden City airport slate coaster.

Three flat tones (untouched slate / mid / light) plus the picture's fine line work.
Outputs in coasters/garden_city/:
  gck_airport_cel.svg        single engrave layer; the mid tone is drawn as diagonal hatching,
                             so it needs no per-layer power settings (black = engrave)
  gck_airport_cel_LASER.png  the same picture as a 3-level greyscale bitmap, inverted for slate
"""
import os, sys
import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_gck_vector import trace, save, OUT, SIZE_MM
from make_gck_bold import simulate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UP = 3


def keep_big(mask, min_area):
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask.astype("uint8"), connectivity=8)
    ok = np.zeros(n, bool); ok[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_area
    return ok[lab]


def cel_levels():
    """0 = bare slate, 1 = mid tone, 2 = light, at UP x the source resolution."""
    g = cv2.imread(os.path.join(OUT, "gck_airport_preview.png"), cv2.IMREAD_GRAYSCALE)
    # flat tones: wipe out the stipple, keep region edges
    s = cv2.medianBlur(g, 9)
    for _ in range(3):
        s = cv2.bilateralFilter(s, 9, 45, 7)
    big = lambda im: cv2.GaussianBlur(cv2.resize(im, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC), (0, 0), 1.6)
    sb, gb = big(s).astype(float) / 255, big(g).astype(float) / 255
    lvl = (sb > 0.2).astype("uint8") + (sb > 0.56).astype("uint8")
    k = lambda px: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (px, px))
    for v in (2, 1):                                           # tidy each tone into clean patches
        m = cv2.morphologyEx((lvl >= v).astype("uint8"), cv2.MORPH_OPEN, k(13))
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k(13))
        lvl = np.where(m > 0, np.maximum(lvl, v), np.minimum(lvl, v - 1)).astype("uint8")
    # line work from the original: thin light lines and thin dark lines, minus the speckle
    g8 = (gb * 255).astype("uint8")
    light = keep_big(cv2.morphologyEx(g8, cv2.MORPH_TOPHAT, k(19)) > 70, 150)
    dark = keep_big(cv2.morphologyEx(g8, cv2.MORPH_BLACKHAT, k(19)) > 80, 110)
    lvl[light] = 2
    lvl[dark] = 0
    return lvl


def main():
    lvl = cel_levels()
    n = lvl.shape[0]
    k = SIZE_MM / n
    # mid tone as 45-degree hatching: 0.26 mm lines every 0.55 mm
    yy, xx = np.mgrid[0:n, 0:n]
    period, width = 0.55 / k * 1.4142, 0.26 / k * 1.4142
    hatch = ((xx + yy) % period) < width
    engrave = (lvl == 2) | ((lvl == 1) & hatch)
    save("gck_airport_cel.svg", [("engrave", "#000000", trace(engrave, k, min_mm=0.2, eps=0.8))])
    small = cv2.resize(lvl, (1200, 1200), interpolation=cv2.INTER_NEAREST)
    dpi = 1200 / (SIZE_MM / 25.4)
    Image.fromarray((255 - small.astype(int) * 255 // 2).astype("uint8")).save(os.path.join(OUT, "gck_airport_cel_LASER.png"), dpi=(dpi, dpi))
    # previews: flat-tone look, and the hatched vector simulated at laser resolution
    base, lit = np.array([50, 53, 56.0]), np.array([196, 198, 197.0])
    tone = np.array([0, 0.45, 1.0])[small][..., None]
    flat = (base + (lit - base) * tone).astype("uint8")
    sim = cv2.resize(simulate(engrave.astype("float32")), (1200, 1200), interpolation=cv2.INTER_AREA)
    sheet = np.full((1200 + 120, 2400 + 180, 3), (233, 228, 220), "uint8")
    sheet[60:1260, 60:1260] = flat; sheet[60:1260, 1320:2520] = sim
    Image.fromarray(sheet).save(os.path.join(ROOT, "previews", "gck_airport_cel.png"))
    c = sim[430:800, 660:1190]
    Image.fromarray(cv2.resize(c, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)).save(os.path.join(ROOT, "previews", "gck_airport_cel_zoom.png"))


if __name__ == "__main__":
    main()
