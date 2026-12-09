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
from shapely.ops import substring, unary_union
import make_coasters as mc

ROOT = mc.ROOT
OUT = os.path.join(ROOT, "coasters", "garden_city_map")
SIZE, C = 100.0, 50.0
LAT0, LON0 = 37.9712, -100.8700
SPAN_M = 8000.0                      # ground distance across the map circle
R_MAP = 31.0
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
ITALIC = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"

# line widths in mm at this scale (about 1 mm = 155 m); nothing thinner than the laser can hold cleanly
# slate holds a light line down to about 0.3 mm and a dark gap down to about 0.26 mm, so nothing is finer than that
MIN_LINE, MIN_GAP = 0.30, 0.26
mc.WIDTHS = {"motorway": 1.0, "trunk": 1.0, "primary": 0.92, "secondary": 0.55, "tertiary": 0.44,
             "residential": 0.28, "unclassified": 0.28, "living_street": 0.28,
             "motorway_link": 0.44, "trunk_link": 0.44, "primary_link": 0.4, "secondary_link": 0.34, "tertiary_link": 0.34}
mc.WATERLINE = {"river": 1.1, "canal": 0.42, "stream": 0.3}
mc.RAIL = 0.3
MAIN, WALL = ("trunk", "primary"), 0.32  # cased main roads: wall width either side of the dark centre strip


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
    rails, md.raw["rails"] = md.raw["rails"], []
    # water and roads are built apart so each can be tidied its own way
    keep = {k: md.raw[k] for k in ("roads", "waterlines", "water_outer", "water_inner")}
    md.raw["roads"] = []
    water, _ = md.build(mm_per_m, C, C, 1.0, window)
    md.raw.update(keep, waterlines=[], water_outer=[], water_inner=[])
    roads, lines = md.build(mm_per_m, C, C, 1.0, window)
    md.raw.update(keep)

    def no_pinholes(geom, mm2):
        """Fill dark holes too small to read as anything."""
        polys = [Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area >= mm2])
                 for p in getattr(geom, "geoms", [geom]) if p.geom_type == "Polygon"]
        return unary_union(polys)

    # river: banks rounded off, slivers and islets too small to hold filled in
    water = no_pinholes(water.buffer(0.35, resolution=4).buffer(-0.35, resolution=4), 1.0).intersection(window)
    # main roads as cased double lines: one dark strip down the middle of each trunk and primary road, a wall of
    # constant width either side. Divided highways get a single strip between their two carriageways.
    band = unary_union([ln.buffer(mc.WIDTHS[c] / 2, resolution=4) for c, ln in lines if c in MAIN])
    band = band.buffer(0.2, resolution=3).buffer(-0.2, resolution=3)
    cores = band.buffer(-WALL, resolution=3).intersection(window.buffer(-0.01))
    # railway as a dashed line
    dashes = []
    for g in rails:
        ln = LineString(md.xy(g, mm_per_m, C, C)).intersection(window)
        for part in getattr(ln, "geoms", [ln]):
            if part.geom_type == "LineString":
                dashes += [substring(part, d, min(d + 1.1, part.length)) for d in
                           [i * 1.7 for i in range(int(part.length / 1.7) + 1)]]
    rail = unary_union([d.buffer(0.19, cap_style=2) for d in dashes if d.length > 0.5])
    rail = rail.difference(unary_union([roads, water]).buffer(MIN_GAP))
    rail = unary_union([g for g in getattr(rail, "geoms", [rail]) if g.area > 0.25])      # whole dashes only
    # parks are solid (no fine hatching on slate) and keep a dark gap to the roads
    green = unary_union([Polygon(md.xy(g, mm_per_m, C, C)).buffer(0) for g in md.raw["green"]]).intersection(window)
    green = green.difference(unary_union([roads, water]).buffer(MIN_GAP + 0.04))
    green = green.buffer(-0.3).buffer(0.3)                             # no slivers
    net = unary_union([roads, green])
    net = net.buffer(MIN_GAP / 2, resolution=3).buffer(-MIN_GAP / 2, resolution=3)   # gaps too fine to stay dark: closed
    net = no_pinholes(net, 0.14)
    net = unary_union([g for g in getattr(net, "geoms", [net]) if g.area > 2.5])     # no stray scraps
    roads = unary_union([net, water]).difference(cores)
    roads = unary_union([roads, rail])

    # north arrow in the open ground south of the river
    nx, ny = C - 15.0, C + 20.0
    arrow = Polygon([(nx, ny - 2.2), (nx + 1.15, ny + 1.5), (nx, ny + 0.7), (nx - 1.15, ny + 1.5)])
    n_d, _ = line_text(serif, "N", nx, ny - 2.9, 2.1)
    roads = roads.difference(arrow.buffer(0.7)).difference(Point(nx, ny - 3.9).buffer(2.0))

    frame = unary_union([ring(47.0, 46.3), ring(45.5, 45.1), ring(33.2, 32.6), ring(31.95, 31.6),
                         star(162, 39.3), star(18, 39.3), arrow])
    top_d, top_a = arc_text(serif, "GARDEN CITY, KS", 36.7, 5.4, tracking=0.05, top=True)
    bot_d, bot_a = arc_text(serif, "NEIGHBORHOOD & DEVELOPMENT SERVICES", 41.2, 3.4, tracking=0.02, top=False)
    print(f"top text spans +/-{top_a:.1f} deg, bottom text +/-{bot_a:.1f} deg")
    mc.write_svg(os.path.join(OUT, "garden_city_map_slate.svg"), SIZE, SIZE,
                 mc.poly_d(roads) + mc.poly_d(frame), top_d + bot_d + n_d, None)


# --- edge-to-edge street map, no lettering: bold solid main roads over a fine street grid ---
FULL_LAT0, FULL_LON0, FULL_SPAN_M = 37.9712, -100.8695, 7800.0     # the whole bypass loop fits
FULL_SIDE, FULL_CORNER = 96.0, 6.0                                 # map square on the 100 mm slate, corner radius
FULL_WIDTHS = {"motorway": 1.0, "trunk": 1.0, "primary": 0.95, "secondary": 0.72, "tertiary": 0.5,
               "residential": 0.3, "unclassified": 0.3, "living_street": 0.3,
               "motorway_link": 0.5, "trunk_link": 0.5, "primary_link": 0.5, "secondary_link": 0.45, "tertiary_link": 0.4}


def full_map():
    from shapely.geometry import box
    md = mc.MapData(os.path.join(ROOT, "data", "garden_city_osm.json.gz"), FULL_LAT0, FULL_LON0)
    md.raw["roads"] = [r for r in md.raw["roads"] if r[0] != "service"]
    rails = md.raw["rails"]
    md.raw.update(rails=[], waterlines=[], water_outer=[], water_inner=[])       # streets only; the river stays dark
    mm_per_m = FULL_SIDE / FULL_SPAN_M
    h = FULL_SIDE / 2 - FULL_CORNER
    window = box(C - h, C - h, C + h, C + h).buffer(FULL_CORNER, resolution=24)
    saved, mc.WIDTHS = mc.WIDTHS, FULL_WIDTHS
    roads, _ = md.build(mm_per_m, C, C, 1.0, window)
    mc.WIDTHS = saved
    roads = roads.buffer(MIN_GAP / 2, resolution=3).buffer(-MIN_GAP / 2, resolution=3)   # gaps too fine to stay dark: closed
    roads = unary_union([Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area >= 0.14])
                         for p in getattr(roads, "geoms", [roads])])
    roads = unary_union([g for g in getattr(roads, "geoms", [roads]) if g.area > 2.0])   # no stray scraps
    # railway: a fine dashed line, clear of the streets
    dashes = []
    for g in rails:
        ln = LineString(md.xy(g, mm_per_m, C, C)).intersection(window)
        for part in getattr(ln, "geoms", [ln]):
            if part.geom_type == "LineString":
                dashes += [substring(part, d, min(d + 1.3, part.length)) for d in
                           [i * 2.0 for i in range(int(part.length / 2.0) + 1)]]
    rail = unary_union([d.buffer(0.17, cap_style=2) for d in dashes if d.length > 0.6]).difference(roads.buffer(MIN_GAP))
    rail = unary_union([g for g in getattr(rail, "geoms", [rail]) if g.area > 0.3])
    mc.write_svg(os.path.join(OUT, "garden_city_map_full_slate.svg"), SIZE, SIZE, mc.poly_d(unary_union([roads, rail])), "", None)


if __name__ == "__main__":
    main()
    full_map()
