#!/usr/bin/env python3
"""Vector (SVG) version of the Garden City airport slate coaster.

Traces the light areas of gck_airport_preview.png into filled shapes. Black fill = ENGRAVE
(comes out light on slate). Tones are reduced to pure on/off, which is all slate can show anyway.
"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "coasters", "garden_city")
SIZE_MM, UP, THRESH = 95.0, 4, 0.47


def main():
    g = Image.open(os.path.join(OUT, "gck_airport_preview.png")).convert("L")
    big = g.resize((g.width * UP, g.height * UP), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2))
    mask = np.asarray(big) > 255 * THRESH                     # True = engrave
    k = SIZE_MM / big.width
    min_area = (0.12 / k) ** 2                                # drop specks smaller than ~0.12 mm across
    contours, _ = cv2.findContours(mask.astype("uint8"), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    d = []
    for c in contours:                                        # outer rings and holes alike; even-odd fill sorts them out
        if cv2.contourArea(c) < min_area:
            continue
        c = cv2.approxPolyDP(c, 0.7, True)[:, 0, :]
        if len(c) >= 3:
            d.append("M" + "L".join(f"{x * k:.2f},{y * k:.2f}" for x, y in c) + "Z")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE_MM}mm" height="{SIZE_MM}mm" viewBox="0 0 {SIZE_MM} {SIZE_MM}">\n'
           f'<g id="engrave"><path fill="#000000" fill-rule="evenodd" stroke="none" d="{"".join(d)}"/></g></svg>')
    path = os.path.join(OUT, "gck_airport_vector.svg")
    open(path, "w").write(svg)
    print(path, f"{os.path.getsize(path) / 1024:.0f} kB, engraved area {mask.mean() * 100:.0f}%")


if __name__ == "__main__":
    main()
