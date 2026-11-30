#!/usr/bin/env python3
"""Turn a rendering of an engraved slate coaster into a raster engrave file.

    python3 tools/make_slate_engraving.py [image] [name] [x0 y0 x1 y1]

On slate the laser makes LIGHT marks, and xTool Studio burns the DARK pixels of a bitmap, so the
artwork is inverted: whatever is light in the rendering is dark in the file.
Writes coasters/<name>/<name>_engrave.png (greyscale), _dither.png (1-bit, 100 lines/cm),
_engrave.svg (the greyscale image at 100 x 100 mm) and previews/<name>_slate_coaster.png.
"""
import base64, io, os, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "assets/gck_airport_render_fixed.png")
name = sys.argv[2] if len(sys.argv) > 2 else "gck"
box = tuple(int(v) for v in sys.argv[3:7]) if len(sys.argv) > 6 else (86, 88, 1176, 1172)   # artwork area in the source
SIZE_MM, ART_MM, PX = 100.0, 94.0, 1200          # coaster, artwork width, pixels across the coaster (about 305 dpi)
BLACK, WHITE, GAMMA = 48, 228, 0.9               # levels: below BLACK = bare slate, above WHITE = full burn

art = Image.open(src).convert("L").crop(box)
art = art.filter(ImageFilter.MedianFilter(3))                       # calm the slate texture in the rendering
n = round(PX * ART_MM / SIZE_MM)
art = art.resize((n, round(n * art.height / art.width)), Image.LANCZOS)
a = (np.asarray(art, float) - BLACK) / (WHITE - BLACK)
a = np.clip(a, 0, 1) ** GAMMA                                       # 0 = bare slate, 1 = fully lasered
mask = Image.new("L", art.size, 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, art.width - 1, art.height - 1), radius=round(n * 0.07), fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(3))
a *= np.asarray(mask, float) / 255
a[:round(n * 0.045), :] = 0                                         # stray highlights from the slate's chipped edge
a[:round(n * 0.10), :round(n * 0.12)] = 0
burn = np.zeros((PX, PX))
oy, ox = (PX - art.height) // 2, (PX - art.width) // 2
burn[oy:oy + art.height, ox:ox + art.width] = a

out = os.path.join(ROOT, "coasters", name)
os.makedirs(out, exist_ok=True)
grey = Image.fromarray((255 - burn * 255).astype(np.uint8))
grey = grey.filter(ImageFilter.UnsharpMask(1.2, 60, 2))
dpi = PX / SIZE_MM * 25.4
grey.save(os.path.join(out, f"{name}_engrave.png"), dpi=(dpi, dpi))

d = grey.resize((1000, 1000), Image.LANCZOS).convert("1", dither=Image.FLOYDSTEINBERG)    # 100 lines/cm
d.save(os.path.join(out, f"{name}_dither.png"), dpi=(254, 254))

buf = io.BytesIO()
grey.save(buf, "PNG", optimize=True)
open(os.path.join(out, f"{name}_engrave.svg"), "w").write(
    f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{SIZE_MM}mm" height="{SIZE_MM}mm" '
    f'viewBox="0 0 {SIZE_MM} {SIZE_MM}"><image width="{SIZE_MM}" height="{SIZE_MM}" '
    f'xlink:href="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"/></svg>')

# preview: light laser marks on dark slate (greyscale result, and the dithered one)
def slate(img):
    b = 1 - np.asarray(img.convert("L").resize((PX, PX)), float) / 255
    rng = np.random.default_rng(1)
    base = 34 + rng.normal(0, 3, (PX, PX))
    return Image.fromarray(np.clip(base + b * 185, 0, 255).astype(np.uint8))
both = Image.new("L", (PX * 2 + 60, PX + 40), 20)
both.paste(slate(grey), (20, 20))
both.paste(slate(d), (PX + 40, 20))
both.save(os.path.join(ROOT, "previews", f"{name}_slate_coaster.png"))
print("wrote", out)
