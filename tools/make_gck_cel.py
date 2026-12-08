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
UP = 6                      # work at 6x the source picture: about 70 px per mm on the coaster


def keep_big(mask, min_area):
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask.astype("uint8"), connectivity=8)
    ok = np.zeros(n, bool); ok[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_area
    return ok[lab]


def smooth_mask(score, px_per_mm, sigma_mm, min_mm2, level=0.5):
    """Upscale a soft 0..1 score map, round off its boundary and drop small islands and pinholes."""
    big = cv2.resize(score.astype("float32"), None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    big = cv2.GaussianBlur(big, (0, 0), sigma_mm * px_per_mm)
    m = keep_big(big > level, min_mm2 * px_per_mm ** 2)
    return ~keep_big(~m, min_mm2 * px_per_mm ** 2)


def cel_levels():
    """0 = bare slate, 1 = mid tone, 2 = light, at UP x the source resolution."""
    g = cv2.imread(os.path.join(OUT, "gck_airport_preview.png"), cv2.IMREAD_GRAYSCALE)
    ppm = g.shape[1] * UP / SIZE_MM
    # flat tones: wipe out the stipple and texture, keep the region edges
    s = cv2.medianBlur(g, 11)
    for _ in range(4):
        s = cv2.bilateralFilter(s, 11, 40, 9)
    s = s.astype("float32") / 255
    soft = lambda t: np.clip((s - t) / 0.10 + 0.5, 0, 1)      # soft step around threshold t
    light = smooth_mask(soft(0.56), ppm, 0.10, 0.35)
    mid = smooth_mask(soft(0.20), ppm, 0.10, 0.35) | light
    lvl = mid.astype("uint8") + light.astype("uint8")
    # line work from the original picture: thin light lines and thin dark lines, minus the speckle
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    gd = cv2.GaussianBlur(g, (0, 0), 0.6)
    top = cv2.morphologyEx(gd, cv2.MORPH_TOPHAT, k).astype("float32") / 255
    blk = cv2.morphologyEx(gd, cv2.MORPH_BLACKHAT, k).astype("float32") / 255
    step = lambda r, t: np.clip((r - t) / 0.12 + 0.5, 0, 1)
    lines_light = smooth_mask(step(top, 0.26), ppm, 0.035, 0.05)
    lines_dark = smooth_mask(step(blk, 0.30), ppm, 0.035, 0.035)
    lvl[lines_light] = 2
    lvl[lines_dark] = 0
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
    save("gck_airport_cel.svg", [("engrave", "#000000", trace(engrave, k, min_mm=0.2, eps=1.2))])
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
    full = simulate(engrave.astype("float32"))
    f = full.shape[0] / 1200
    Image.fromarray(full[int(430 * f):int(800 * f), int(660 * f):int(1190 * f)]).save(os.path.join(ROOT, "previews", "gck_airport_cel_zoom.png"))


if __name__ == "__main__":
    main()
