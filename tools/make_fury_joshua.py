"""Tyson Fury v Anthony Joshua medallion for a slate coaster.

The artwork is `assets/fury_joshua_revised_slate.svg`, a one-tone tracing made for slate: one black shape, which is
what the laser engraves and what comes out pale on the stone. This script changes nothing in the drawing. It rewrites
the outline in millimetres at the size it was drawn (about 87.9 mm across) and centres it on a 100 mm sheet, so the
file matches the other slate coasters here: real size, one filled engrave shape, no cut line.

Run from the repository root:  python3 tools/make_fury_joshua.py
Writes coasters/fury_joshua/fury_joshua_slate.svg
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "fury_joshua_revised_slate.svg")
OUT = os.path.join(ROOT, "coasters", "fury_joshua")
SHEET = 100.0                         # mm: about the size of a 4 in slate coaster


def main():
    src = open(SRC, encoding="utf-8").read()
    wide = float(re.search(r'width="([\d.]+)mm"', src).group(1))
    box = [float(v) for v in re.search(r'viewBox="([^"]+)"', src).group(1).split()]
    scale = wide / box[2]                                            # millimetres for one unit of the drawing
    d = re.search(r'\sd="([^"]+)"', src).group(1)
    assert set(re.findall(r"[A-Za-z]", d)) == {"M", "L", "Z"}, "the outline should be straight closed rings only"
    rings = [[(float(x), float(y)) for x, y in re.findall(r"(-?[\d.]+),(-?[\d.]+)", ring)] for ring in re.findall(r"M([^MZ]+)Z", d)]
    assert len(rings) == d.count("M") == d.count("Z")
    xs = [x for ring in rings for x, _ in ring]
    ys = [y for ring in rings for _, y in ring]
    art = ((max(xs) - min(xs)) * scale, (max(ys) - min(ys)) * scale)
    dx = (SHEET - art[0]) / 2 - min(xs) * scale                      # centred on the sheet
    dy = (SHEET - art[1]) / 2 - min(ys) * scale
    path = "".join("M" + "L".join(f"{x * scale + dx:.3f},{y * scale + dy:.3f}" for x, y in ring) + "Z" for ring in rings)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "fury_joshua_slate.svg"), "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{SHEET}mm" height="{SHEET}mm" viewBox="0 0 {SHEET} {SHEET}">\n'
                f'<g id="engrave"><path fill="#000000" fill-rule="evenodd" stroke="none" d="{path}"/></g>\n</svg>\n')
    print(f"fury_joshua_slate.svg: {len(rings)} closed shapes, {len(xs)} points, artwork {art[0]:.2f} x {art[1]:.2f} mm "
          f"on a {SHEET:g} mm sheet")


if __name__ == "__main__":
    main()
