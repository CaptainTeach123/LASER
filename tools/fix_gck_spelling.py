#!/usr/bin/env python3
"""The airport rendering spells the right-hand banner "DEPAITURES".  Repaint it as "DEPARTURES".

Writes assets/gck_airport_render_fixed.png, which tools/make_slate_engraving.py uses by default.
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
im = Image.open(os.path.join(ROOT, "assets/gck_airport_render.webp")).convert("L")
X0, X1, Y0, Y1 = 862, 889, 581, 733          # the dark strip that carries the lettering (above the bollard)
K = 8                                         # work at 8x and scale down for smooth letters
d = ImageDraw.Draw(im)
d.rectangle((X0, Y0, X1 - 1, Y1 - 1), fill=14)
d.rectangle((877, Y1, X1 - 1, 752), fill=14)  # the rest of the old last letter, either side of the bollard
d.rectangle((X0, Y1, X1 - 1, 739), fill=14)

font = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", 200)
word, length, cap = "DEPARTURES", (Y1 - Y0 - 9) * K, 14.5 * K
widths = [font.getlength(c) for c in word]
scale = cap / (font.getbbox("D")[3] - font.getbbox("D")[1])
font = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", round(200 * scale))
widths = [font.getlength(c) for c in word]
gap = (length - sum(widths)) / (len(word) - 1)
top, bot = font.getbbox("D")[1], font.getbbox("D")[3]
line = Image.new("L", (round(length) + 8, (X1 - X0) * K), 0)
ld, x = ImageDraw.Draw(line), 4.0
for c, w in zip(word, widths):
    ld.text((x, (line.height - (bot - top)) / 2 - top), c, font=font, fill=232)
    x += w + gap
vert = line.rotate(-90, expand=True).resize((X1 - X0, round(line.width / K)), Image.LANCZOS)   # reads top to bottom
im.paste(Image.composite(vert, im.crop((X0, Y0 + 4, X1, Y0 + 4 + vert.height)), vert), (X0, Y0 + 4))
im.save(os.path.join(ROOT, "assets/gck_airport_render_fixed.png"))
print("gap between letters (source px): %.1f" % (gap / K))
