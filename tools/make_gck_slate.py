#!/usr/bin/env python3
"""Garden City Regional Airport slate coaster: fix the DEPARTURES sign and export laser-ready bitmaps.

Outputs (coasters/garden_city/):
  gck_airport_preview.png  - how it should look on slate (light = engraved)
  gck_airport_LASER.png    - inverted for the laser (dark = engraved), 95 x 95 mm
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "gck_airport_original.webp")
OUT = os.path.join(ROOT, "coasters", "garden_city")
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
SIZE_MM = 95.0


def fix_sign(im):
    """Repaint the vertical banner that read DEPATTURES."""
    x0, x1, y0, y1 = 862, 887, 581, 739          # dark banner interior (x1/y1 exclusive)
    tx0, tx1, ty0, ty1 = 866, 885, 584, 737      # where the lettering sits
    ss = 8
    font = ImageFont.truetype(FONT, 200)
    l, t, r, b = font.getbbox("DEPARTURES")
    txt = Image.new("L", (r - l + 40, b - t), 0)
    d = ImageDraw.Draw(txt)
    x = 0
    for ch in "DEPARTURES":                      # manual tracking so letters do not touch when small
        d.text((x - font.getbbox(ch)[0], -t), ch, font=font, fill=255)
        x += font.getlength(ch) + 4
    txt = txt.crop(txt.getbbox()).rotate(-90, expand=True)
    txt = txt.resize(((tx1 - tx0) * ss, (ty1 - ty0) * ss), Image.LANCZOS)
    patch = Image.new("L", ((x1 - x0) * ss, (y1 - y0) * ss), 21)
    patch.paste(248, ((tx0 - x0) * ss, (ty0 - y0) * ss), txt)
    patch = patch.resize((x1 - x0, y1 - y0), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.35))
    im.paste(patch, (x0, y0))
    im.paste(21, (875, 739, 887, 748))           # leftover tail of the old last letter, beside the bollard
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    g = fix_sign(Image.open(SRC).convert("L"))
    a = np.asarray(g).astype(float)
    # the picture is a mock-up of a coaster on a table: keep only the artwork
    x0, y0, x1, y1 = 76, 76, 1178, 1178
    a = a[y0:y1, x0:x1]
    # levels: bare slate (dark, speckled) -> pure black so it is not engraved; lift the highlights
    lo, hi = 62.0, 235.0
    a = np.clip((a - lo) / (hi - lo), 0, 1) ** 0.9
    # soft rounded-corner mask so nothing is engraved right at the rough slate edge
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w]
    r, m = 125, 8
    dx = np.maximum(np.maximum(m + r - xx, xx - (w - 1 - m - r)), 0)
    dy = np.maximum(np.maximum(m + r - yy, yy - (h - 1 - m - r)), 0)
    edge = np.clip((r - np.hypot(dx, dy)) / 6.0, 0, 1)
    a *= edge
    # the mock-up's slate rim leaves a few bright streaks along the top and in the top-left corner
    a *= np.clip((yy - 62) / 12.0, 0, 1)
    a *= np.maximum(np.clip((yy - 104) / 12.0, 0, 1), np.clip((xx - 70) / 12.0, 0, 1))
    look = Image.fromarray((a * 255).astype("uint8"))
    dpi = w / (SIZE_MM / 25.4)
    look.save(os.path.join(OUT, "gck_airport_preview.png"), dpi=(dpi, dpi))
    Image.fromarray(255 - np.asarray(look)).save(os.path.join(OUT, "gck_airport_LASER.png"), dpi=(dpi, dpi))
    print(f"{w} x {h} px, {SIZE_MM} mm, {dpi:.0f} dpi")
    return g


if __name__ == "__main__":
    main()
