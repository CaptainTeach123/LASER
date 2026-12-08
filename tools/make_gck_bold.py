#!/usr/bin/env python3
"""Bold, cleaned-up version of the Garden City airport coaster for slate, plus a laser simulation.

Slate at 95 mm with a 0.175 mm spot cannot hold the fine stipple of the original picture, so this
version removes the speckle, keeps solid shapes and lines, and drops anything thinner than the
laser can draw. Output: gck_airport_bold.svg (black = engrave) and gck_airport_bold_LASER.png.
"""
import os, sys
import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_gck_vector import trace, save, OUT, SIZE_MM

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE, LIT = np.array([50, 53, 56.0]), np.array([196, 198, 197.0])


def bold_mask(up=3):
    g = cv2.imread(os.path.join(OUT, "gck_airport_preview.png"), cv2.IMREAD_GRAYSCALE)
    g = cv2.bilateralFilter(g, 9, 60, 5)                      # flatten the stipple, keep the edges
    g = cv2.medianBlur(g, 5)
    big = cv2.resize(g, None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC)
    big = cv2.GaussianBlur(big, (0, 0), 1.5)
    m = (big > 255 * 0.5).astype("uint8")
    px = big.shape[1] / SIZE_MM                               # pixels per mm
    k = lambda mm: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, int(mm * px) | 1),) * 2)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k(0.22))          # remove engraved specks thinner than ~0.22 mm
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k(0.22))         # and unengraved pinholes of the same size
    return m.astype(bool)


def simulate(engrave, spot_mm=0.175, pitch_mm=0.1):
    """Rough look on slate: laser grid at pitch_mm, each dot spread to the spot size."""
    n = int(SIZE_MM / pitch_mm)
    grid = cv2.resize(engrave.astype("float32"), (n, n), interpolation=cv2.INTER_AREA)
    if grid.max() <= 1.0 and ((grid > 0.02) & (grid < 0.98)).mean() > 0.2:     # greyscale input: dither it
        img = Image.fromarray((grid * 255).astype("uint8")).convert("1")
        grid = np.asarray(img).astype("float32")
    else:
        grid = (grid > 0.5).astype("float32")
    hi = cv2.resize(grid, (n * 2, n * 2), interpolation=cv2.INTER_NEAREST)
    hi = cv2.GaussianBlur(hi, (0, 0), spot_mm / 2.355 / (pitch_mm / 2))
    hi = np.clip(hi * 1.25, 0, 1)[..., None]
    tex = np.random.default_rng(3).normal(0, 4, hi.shape)
    return np.clip(BASE + (LIT - BASE) * hi + tex, 0, 255).astype("uint8")


def main():
    m = bold_mask()
    k = SIZE_MM / m.shape[1]
    save("gck_airport_bold.svg", [("engrave", "#000000", trace(m, k, min_mm=0.25, eps=0.9))])
    dpi = 1200 / (SIZE_MM / 25.4)
    Image.fromarray(np.where(cv2.resize(m.astype("uint8"), (1200, 1200), interpolation=cv2.INTER_AREA) > 0, 0, 255).astype("uint8")
                    ).save(os.path.join(OUT, "gck_airport_bold_LASER.png"), dpi=(dpi, dpi))
    # side-by-side simulation of the candidates at laser resolution
    grey = np.asarray(Image.open(os.path.join(OUT, "gck_airport_preview.png")).convert("L")) / 255.0
    sims = [("ORIGINAL IMAGE, DITHERED", simulate(grey)), ("ON/OFF VECTOR", simulate((cv2.GaussianBlur(grey, (0, 0), 0.4) > 0.47).astype("float32"))),
            ("NEW BOLD VERSION", simulate(m.astype("float32")))]
    h = sims[0][1].shape[0]
    sheet = Image.new("RGB", (h * 3 + 80 * 4, h + 200), (233, 228, 220))
    from PIL import ImageDraw, ImageFont
    d = ImageDraw.Draw(sheet); f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 46)
    for i, (label, s) in enumerate(sims):
        x = 80 + i * (h + 80)
        sheet.paste(Image.fromarray(s), (x, 60))
        d.text((x + h / 2, h + 120), label, font=f, fill=(70, 70, 70), anchor="mm")
    sheet.resize((sheet.width // 2, sheet.height // 2), Image.LANCZOS).save(os.path.join(ROOT, "previews", "gck_airport_laser_simulation.png"))
    # zoomed crop of the sign area for judging legibility
    c = (int(h * 0.60), int(h * 0.38), int(h * 0.97), int(h * 0.64))
    zoom = Image.new("RGB", ((c[2] - c[0]) * 3 + 40 * 4, c[3] - c[1] + 80), (233, 228, 220))
    for i, (_, s) in enumerate(sims):
        zoom.paste(Image.fromarray(s).crop(c), (40 + i * (c[2] - c[0] + 40), 40))
    zoom.save(os.path.join(ROOT, "previews", "gck_airport_laser_simulation_zoom.png"))


if __name__ == "__main__":
    main()
