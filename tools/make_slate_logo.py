#!/usr/bin/env python3
"""Rebuild a flat logo from a slate-coaster rendering as clean vector + raster engrave files.

    pip install potracer scipy pillow numpy
    python3 tools/make_slate_logo.py gcfd | gcpd | gccourt | gcnds | <name> <image> <x0 y0 x1 y1>

The slate texture is removed: the picture is reduced to "fully lasered" areas and a lighter
"half tone" for the dark-grey fills enclosed by the artwork.  Outputs in coasters/<name>/:
  <name>_engrave.svg   vector, 100 x 100 mm: black = engrave (full), grey #808080 = engrave (light)
  <name>_engrave.png   the same as a greyscale bitmap (dark = lasered)
"""
import os, sys
import numpy as np
import potrace
from scipy import ndimage
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Per-coaster settings.  box = artwork square in the source; blur = smoothing in source pixels (less keeps finer
# lines); clear = areas to blank and solid = areas whose mottled shading is filled in (fractions of the box);
# circle = (cx, cy, r) outside which everything is blanked; speck = smallest bright mark kept, in source pixels.
PRESETS = {
    "gcfd": dict(src="assets/gcfd_render.webp", box=(87, 72, 1167, 1152), blur=1.6, speck=60, hole=14,
                 clear=[(0, 0, 1, 0.09), (0, 0, 0.055, 0.18)], solid=[(0.04, 0.12, 0.31, 0.46), (0.69, 0.12, 0.97, 0.46)]),
    "gcpd": dict(src="assets/gcpd_render.webp", box=(80, 85, 1160, 1165), blur=0.8, speck=10, hole=3,
                 circle=(0.5, 0.5, 0.478), half=False),
    "gccourt": dict(src="assets/gccourt_render.webp", box=(82, 75, 1162, 1155), blur=0.8, speck=10, hole=3,
                    circle=(0.5, 0.5, 0.478), half=False),
    "gcnds": dict(src="assets/gcnds_render.webp", box=(55, 55, 1183, 1183), blur=0.6, speck=6, hole=2, full=96,
                  circle=(0.5, 0.5, 0.497), half=False),
}
name = sys.argv[1] if len(sys.argv) > 1 else "gcfd"
P = PRESETS.get(name, {})
src = os.path.join(ROOT, P["src"]) if "src" in P else sys.argv[2]
box = P.get("box") or tuple(int(v) for v in sys.argv[3:7])
SIZE_MM, ART_MM, UP = 100.0, 92.0, 4
FULL, FILL = 102, 43          # brightness above FULL = lasered; enclosed areas brighter than FILL = half tone

g = Image.open(src).convert("L").crop(box)
big = g.resize((g.width * UP, g.height * UP), Image.BICUBIC)
a = ndimage.gaussian_filter(np.asarray(big, float), P.get('blur', 1.2) * UP)
full = a > P.get('full', FULL)
if P.get('blur', 1.2) > 1:
    full = ndimage.binary_opening(full, iterations=UP // 2)


def drop_small(mask, min_area):
    lab, n = ndimage.label(mask)
    areas = ndimage.sum(mask, lab, range(1, n + 1))
    return mask & ~np.isin(lab, [i + 1 for i, ar in enumerate(areas) if ar < min_area])


full = drop_small(full, P.get('speck', 30) * UP * UP)                 # stray bright flecks of slate
full = ~drop_small(~full, P.get('hole', 8) * UP * UP)               # pin-holes inside the lasered areas
H_, W_ = full.shape
for x0, y0, x1, y1 in P.get("clear", []):             # highlights on the slate's chipped edge
    full[int(y0 * H_):int(y1 * H_), int(x0 * W_):int(x1 * W_)] = False
if "circle" in P:
    yy, xx = np.ogrid[:H_, :W_]
    cx, cy, rx, ry = (list(P["circle"]) + [P["circle"][2]])[:4]          # (cx, cy, r) or (cx, cy, rx, ry)
    full &= ((xx - cx * W_) / (rx * W_)) ** 2 + ((yy - cy * H_) / (ry * W_)) ** 2 < 1
for x0, y0, x1, y1 in P.get("solid", []):             # mottled shading: fill the holes so these areas burn evenly
    sl = (slice(int(y0 * H_), int(y1 * H_)), slice(int(x0 * W_), int(x1 * W_)))
    full[sl] = ~drop_small(~full[sl], 1500 * UP * UP)

# dark-grey fills: regions enclosed by the artwork that are lighter than bare slate
lab, n = ndimage.label(~full)
outside = lab[0, 0]
soft = ndimage.gaussian_filter(np.asarray(big, float), 5 * UP)
half = np.zeros_like(full)
for i in range(1, n + 1):
    if i == outside:
        continue
    reg = lab == i
    if P.get('half', True) and reg.sum() > 150 * UP * UP and np.median(soft[reg]) > FILL:
        half |= reg
print(f"lasered {full.mean():.1%} of the square, half tone {half.mean():.1%}")


def trace(mask):
    d = []
    for c in potrace.Bitmap(mask).trace(turdsize=UP * UP, alphamax=1.0, opttolerance=0.3):
        k = ART_MM / mask.shape[1]
        o = (SIZE_MM - ART_MM) / 2
        f = lambda p: f"{o + p.x * k:.3f},{o + p.y * k:.3f}"
        d.append("M" + f(c.start_point))
        for s in c.segments:
            d.append("L" + f(s.c) + "L" + f(s.end_point) if s.is_corner else "C" + " ".join(f(p) for p in (s.c1, s.c2, s.end_point)))
        d.append("Z")
    return "".join(d)


out = os.path.join(ROOT, "coasters", name)
os.makedirs(out, exist_ok=True)
open(os.path.join(out, f"{name}_engrave.svg"), "w").write(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE_MM}mm" height="{SIZE_MM}mm" viewBox="0 0 {SIZE_MM} {SIZE_MM}">\n'
    f'<g id="engrave-light"><path fill="#808080" fill-rule="evenodd" stroke="none" d="{trace(half)}"/></g>\n'
    f'<g id="engrave"><path fill="#000000" fill-rule="evenodd" stroke="none" d="{trace(full)}"/></g>\n</svg>')

PX = 1200
n_ = round(PX * ART_MM / SIZE_MM)
burn = np.where(full, 1.0, np.where(half, 0.32, 0.0))
art = Image.fromarray((255 - burn * 255).astype(np.uint8)).resize((n_, n_), Image.LANCZOS)
png = Image.new("L", (PX, PX), 255)
png.paste(art, ((PX - n_) // 2, (PX - n_) // 2))
dpi = PX / SIZE_MM * 25.4
png.save(os.path.join(out, f"{name}_engrave.png"), dpi=(dpi, dpi))

b = 1 - np.asarray(png, float) / 255                 # preview: light marks on dark slate
base = 34 + np.random.default_rng(1).normal(0, 3, (PX, PX))
Image.fromarray(np.clip(base + b * 185, 0, 255).astype(np.uint8)).save(os.path.join(ROOT, "previews", f"{name}_slate_coaster.png"))
print("wrote", out)
