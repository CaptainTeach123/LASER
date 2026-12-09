"""Garden City, KS street-map seal for a 4 in slate coaster (engrave only; engraved = light on slate).

Real street geometry from OpenStreetMap (data/garden_city_osm.json.gz), lettering on arcs, all one
black engrave layer. Usage: make_garden_city_map.py
"""
import math
import os
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
import make_coasters as mc

ROOT = mc.ROOT
OUT = os.path.join(ROOT, "coasters", "garden_city_map")
SIZE, C = 100.0, 50.0
LAT0, LON0 = 37.9735, -100.8660
SPAN_M = 9600.0                      # ground distance across the map circle
R_MAP = 31.0
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
ITALIC = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"

# line widths in mm at this scale (about 1 mm = 155 m); nothing thinner than the laser can hold cleanly
mc.WIDTHS = {"motorway": 0.7, "trunk": 0.7, "primary": 0.6, "secondary": 0.48, "tertiary": 0.4,
             "residential": 0.22, "unclassified": 0.22, "living_street": 0.22,
             "motorway_link": 0.4, "trunk_link": 0.4, "primary_link": 0.35, "secondary_link": 0.3, "tertiary_link": 0.3}
mc.WATERLINE = {"river": 1.0, "canal": 0.4, "stream": 0.25}
mc.RAIL = 0.22


class Face:
    def __init__(self, path):
        f = TTFont(path)
        self.gs, self.cmap, self.upm = f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm
        self.cap = f["OS/2"].sCapHeight

    def glyphs(self, s, cap_mm, tracking):
        """[(advance_mm, [(op, [(u, v), ...]), ...])] with u along the baseline, v up, in mm."""
        k = cap_mm / self.cap
        out = []
        for ch in s:
            g = self.gs[self.cmap[ord(ch)]]
            pen = RecordingPen(); g.draw(pen)
            ops = []
            for op, args in pen.value:
                if op == "qCurveTo":            # TrueType splines: split into plain quadratic segments
                    ops += [("qCurveTo", [(x * k, y * k) for x, y in seg]) for seg in decomposeQuadraticSegment(args)]
                else:
                    ops.append((op, [(x * k, y * k) for x, y in args]))
            out.append(((g.width + tracking * self.upm) * k, ops))
        return out


OPS = {"moveTo": "M", "lineTo": "L", "curveTo": "C", "qCurveTo": "Q", "closePath": "Z", "endPath": "Z"}


def arc_text(face, s, r, cap_mm, tracking=0.03, top=True):
    """Text centred on the top (or bottom) of a circle of baseline radius r. Returns (path, half-angle in degrees)."""
    gl = face.glyphs(s, cap_mm, tracking)
    total = sum(a for a, _ in gl)
    pos, d = -total / 2, []
    for adv, ops in gl:
        phi = (pos + adv / 2) / r
        sn, cs = math.sin(phi), math.cos(phi)
        for op, pts in ops:
            xy = []
            for u, v in pts:
                u -= adv / 2
                if top:
                    xy.append((C + (r + v) * sn + u * cs, C - (r + v) * cs + u * sn))
                else:
                    xy.append((C + (r - v) * sn + u * cs, C + (r - v) * cs - u * sn))
            d.append(OPS[op] + " ".join(f"{x:.3f},{y:.3f}" for x, y in xy))
        pos += adv
    return "".join(d), math.degrees(total / 2 / r)


def line_text(face, s, cx, cy, cap_mm, angle_deg=0.0, tracking=0.04):
    gl = face.glyphs(s, cap_mm, tracking)
    total = sum(a for a, _ in gl)
    a = math.radians(angle_deg); cs, sn = math.cos(a), math.sin(a)
    pos, d = -total / 2, []
    for adv, ops in gl:
        for op, pts in ops:
            d.append(OPS[op] + " ".join(f"{cx + (pos + u) * cs + v * sn:.3f},{cy + (pos + u) * sn - v * cs:.3f}" for u, v in pts))
        pos += adv
    return "".join(d), total


def ring(r_out, r_in):
    return Point(C, C).buffer(r_out, resolution=96).difference(Point(C, C).buffer(r_in, resolution=96))


def star(angle_deg, r, big=2.3, small=0.62):
    a = math.radians(angle_deg)
    cx, cy = C + r * math.cos(a), C - r * math.sin(a)
    return Polygon([(cx + (big if i % 2 == 0 else small) * math.cos(i * math.pi / 4),
                     cy + (big if i % 2 == 0 else small) * math.sin(i * math.pi / 4)) for i in range(8)])


def main():
    serif, italic = Face(SERIF), Face(ITALIC)
    md = mc.MapData(os.path.join(ROOT, "data", "garden_city_osm.json.gz"), LAT0, LON0)
    md.raw["roads"] = [r for r in md.raw["roads"] if r[0] != "service"]
    mm_per_m = 2 * R_MAP / SPAN_M
    window = Point(C, C).buffer(R_MAP, resolution=96)
    roads, _ = md.build(mm_per_m, C, C, 1.0, window)

    # river label: follow the river where it passes below the town centre, with a clear halo round it
    river = LineString(md.xy(md.raw["waterlines"][0][1], mm_per_m, C, C)).intersection(window)
    river = max(getattr(river, "geoms", [river]), key=lambda g: g.length)
    p0, p1 = river.interpolate(0.42, normalized=True), river.interpolate(0.58, normalized=True)
    if p0.x > p1.x:
        p0, p1 = p1, p0
    ang = math.degrees(math.atan2(p1.y - p0.y, p1.x - p0.x))
    mx, my = (p0.x + p1.x) / 2, (p0.y + p1.y) / 2
    off = 2.6                                               # label sits just south of the river
    lx, ly = mx - off * math.sin(math.radians(ang)) * -1, my + off * math.cos(math.radians(ang))
    label_d, lw = line_text(italic, "Arkansas River", lx, ly + 0.6, 1.25, ang)
    halo = LineString([(lx - lw / 2 * math.cos(math.radians(ang)), ly - lw / 2 * math.sin(math.radians(ang))),
                       (lx + lw / 2 * math.cos(math.radians(ang)), ly + lw / 2 * math.sin(math.radians(ang)))]).buffer(1.25)
    # north arrow in the upper right of the map
    nx, ny = C + 22.5, C - 17.0
    arrow = Polygon([(nx, ny - 2.2), (nx + 1.15, ny + 1.5), (nx, ny + 0.7), (nx - 1.15, ny + 1.5)])
    n_d, _ = line_text(serif, "N", nx, ny - 2.9, 1.5)
    roads = roads.difference(halo).difference(arrow.buffer(0.7)).difference(Point(nx, ny - 3.6).buffer(1.6))

    frame = unary_union([ring(47.0, 46.3), ring(45.5, 45.15), ring(33.2, 32.6), ring(31.9, 31.6),
                         star(162, 39.3), star(18, 39.3), arrow])
    top_d, top_a = arc_text(serif, "GARDEN CITY, KS", 36.7, 5.4, tracking=0.05, top=True)
    bot_d, bot_a = arc_text(serif, "NEIGHBORHOOD & DEVELOPMENT SERVICES", 41.2, 3.4, tracking=0.02, top=False)
    print(f"top text spans +/-{top_a:.1f} deg, bottom text +/-{bot_a:.1f} deg")
    mc.write_svg(os.path.join(OUT, "garden_city_map_slate.svg"), SIZE, SIZE,
                 mc.poly_d(roads) + mc.poly_d(frame), top_d + bot_d + label_d + n_d, None)


if __name__ == "__main__":
    main()
