#!/usr/bin/env python3
"""Vector (SVG) versions of the Garden City airport slate coaster.

gck_airport_vector_tones.svg  four grey tones as separate colour layers, each meant for its own power
                              (blue = weakest, green, orange, black = strongest); xTool Studio did not
                              split them on import, so this file is kept for reference only
gck_airport_vector.svg        single on/off layer (pen-and-ink look), black = engrave
"""
import os
import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "coasters", "garden_city")
SIZE_MM, UP = 95.0, 3
# (layer name, fill colour in the file, lower bound of brightness 0..1)
# Strongly different hues, because xTool Studio merged four shades of grey into one layer.
TONES = [("tone1-faint", "#0000ff", 0.14), ("tone2-light", "#00a000", 0.36),
         ("tone3-strong", "#ff8000", 0.58), ("tone4-full", "#000000", 0.80)]


def trace(mask, k, min_mm=0.12, eps=0.8):
    contours, _ = cv2.findContours(mask.astype("uint8"), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    d = []
    for c in contours:                       # outer rings and holes alike; even-odd fill sorts them out
        if cv2.contourArea(c) < (min_mm / k) ** 2:
            continue
        c = cv2.approxPolyDP(c, eps, True)[:, 0, :]
        if len(c) >= 3:
            d.append("M" + "L".join(f"{x * k:.3f},{y * k:.3f}" for x, y in c) + "Z")
    return "".join(d)


def save(name, layers):
    body = "\n".join(f'<g id="{n}"><path fill="{col}" fill-rule="evenodd" stroke="none" d="{d}"/></g>' for n, col, d in layers)
    path = os.path.join(OUT, name)
    open(path, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE_MM}mm" height="{SIZE_MM}mm" '
                          f'viewBox="0 0 {SIZE_MM} {SIZE_MM}">\n{body}\n</svg>')
    print(f"{name:32s} {os.path.getsize(path) / 1024:6.0f} kB")


def main():
    g = Image.open(os.path.join(OUT, "gck_airport_preview.png")).convert("L")
    big = g.resize((g.width * UP, g.height * UP), Image.BICUBIC)
    k = SIZE_MM / big.width
    a = np.asarray(big.filter(ImageFilter.GaussianBlur(1.0))) / 255.0
    save("gck_airport_vector.svg", [("engrave", "#000000", trace(a > 0.47, k))])
    # tones: slightly more smoothing so the bands are clean shapes rather than confetti
    a = np.asarray(big.filter(ImageFilter.GaussianBlur(1.6))) / 255.0
    bounds = [t[2] for t in TONES] + [9.0]
    save("gck_airport_vector_tones.svg",
         [(n, col, trace((a >= lo) & (a < hi), k, min_mm=0.15)) for (n, col, lo), hi in zip(TONES, bounds[1:])])
    # the same four tones as one greyscale bitmap, for a power-modulated "grayscale" engrave mode
    small = np.asarray(g.filter(ImageFilter.GaussianBlur(0.55))) / 255.0
    level = sum((small >= t[2]).astype(int) for t in TONES)            # 0 = untouched ... 4 = full
    dpi = g.width / (SIZE_MM / 25.4)
    Image.fromarray((255 - level * 255 // 4).astype("uint8")).save(os.path.join(OUT, "gck_airport_4tone_LASER.png"), dpi=(dpi, dpi))


if __name__ == "__main__":
    main()
