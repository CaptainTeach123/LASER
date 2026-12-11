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
DIAMETER = 86.0                      # outside diameter of the seal; line widths stay the same at any size
K = DIAMETER / 94.0                  # the layout below was drawn at 94 mm
R_MAP = 31.0 * K
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
ITALIC = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"

# line widths in mm at this scale (about 1 mm = 140 m)
# a dark gap under about 0.26 mm does not survive on slate, so gaps between roads that fine are closed up.
# The fine street grid of the seal is drawn at 0.2 mm on purpose, close to the 0.175 mm spot, so that it reads
# as a lighter texture under the bold main roads.
MIN_GAP = 0.26
MIN_BLOCK = 0.12                      # blocks smaller than this (mm2, street centre to centre) are opened up
EDGE_STUB = 0.8                       # scraps shorter than this (mm) that only poke in from the map edge are cut
MAIN_WELD = 0.30                      # notches and slivers in the main roads narrower than twice this (mm) are filled
HIGHWAY_WELD = 0.5                    # same for the trunk highway, whose twin carriageways leave long slivers
MAIN_STUB = 3.0                       # main-road tails shorter than this (mm) that end in the open are cut
DEAD_END = 0.45                        # minor streets that dead-end within this length (mm) are cut back to the junction
STUB = 0.45                           # minor dead ends shorter than this (mm) are left out
STREET_SPACING = 0.47                # minor streets closer than this (mm) to a parallel road are left out
# bold solid main roads over a fine street grid
mc.WIDTHS = {"motorway": 0.85, "trunk": 0.85, "primary": 0.8, "secondary": 0.6, "tertiary": 0.44,
             "residential": 0.2, "unclassified": 0.2, "living_street": 0.2, "service": 0.2,
             "motorway_link": 0.44, "trunk_link": 0.44, "primary_link": 0.42, "secondary_link": 0.36, "tertiary_link": 0.34}
mc.WATERLINE = {"river": 1.1, "canal": 0.42, "stream": 0.3}
mc.RAIL = 0.3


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


def thin_streets(roads, xy, spacing):
    """Drop minor streets that run alongside another road closer than `spacing` mm, so the grid stays open.
    Main roads are always kept; minor streets are taken longest first. roads = [(class, [(lon, lat), ...])]."""
    import numpy as np
    minor = ("residential", "unclassified", "living_street", "service")

    def pieces(pts):
        """Midpoints and unit directions of the line chopped into steps of about 0.3 mm."""
        p = np.array(xy(pts))
        seg = np.diff(p, axis=0)
        ln = np.hypot(seg[:, 0], seg[:, 1])
        mids, dirs = [], []
        for a, d, l in zip(p[:-1], seg, ln):
            if l < 1e-6:
                continue
            k = max(1, int(round(l / 0.3)))
            for j in range(k):
                mids.append(a + d * (j + 0.5) / k); dirs.append(d / l)
        return np.array(mids).reshape(-1, 2), np.array(dirs).reshape(-1, 2), float(ln.sum())

    todo, M, D, kept = [], [np.zeros((0, 2))], [np.zeros((0, 2))], []
    for r in roads:
        m, d, length = pieces(r[1])
        if r[0] in minor:
            todo.append((length, r, m, d))
        else:
            kept.append(r); M.append(m); D.append(d)
    M, D = np.vstack(M), np.vstack(D)
    for length, r, m, d in sorted(todo, key=lambda t: (t[1][0] == "service", -t[0])):   # named streets first, then service lanes
        if len(m) == 0:
            continue
        crowded = 0
        for p, u in zip(m, d):
            v = M - p
            near = (np.abs(v[:, 0]) < spacing) & (np.abs(v[:, 1]) < spacing)
            if not near.any():
                continue
            v, w = v[near], D[near]
            along, across = v @ u, np.abs(v[:, 0] * u[1] - v[:, 1] * u[0])
            parallel = np.abs(w @ u) > 0.85
            crowded += bool((parallel & (np.abs(along) < 0.35) & (across > 0.15) & (across < spacing)).any())
        if crowded > 0.5 * len(m):
            continue
        kept.append(r); M = np.vstack([M, m]); D = np.vstack([D, d])
    return kept


def prune_stubs(roads, xy, stub, tol=0.12):
    """Drop minor streets that are short dead ends (under `stub` mm with a loose end) or touch nothing at all,
    and straighten the small wobbles out of the rest. Repeats until nothing more falls off."""
    from shapely.geometry import LineString, Point as Pt
    from shapely.strtree import STRtree
    minor = ("residential", "unclassified", "living_street", "service")
    roads = [r for r in roads if len(r[1]) >= 2]
    while True:
        lines = [LineString(xy(r[1])) for r in roads]
        tree = STRtree(lines)
        drop = set()
        for i, (r, ln) in enumerate(zip(roads, lines)):
            if r[0] not in minor:
                continue
            ends = [Pt(ln.coords[0]), Pt(ln.coords[-1])]
            loose = sum(not any(j != i and lines[j].distance(e) < tol for j in tree.query(e.buffer(tol)))
                        for e in ends)
            closed = ends[0].distance(ends[1]) < tol
            if closed and ln.length < 4 * stub:
                drop.add(i)                                   # tiny loops and turning circles
            elif loose == 2 and ln.length < 6 * stub:
                drop.add(i)
            elif loose >= 1 and ln.length < stub:
                drop.add(i)
        if not drop:
            return roads
        roads = [r for i, r in enumerate(roads) if i not in drop]


def open_small_blocks(roads, xy, min_area):
    """Where streets enclose a block smaller than `min_area` mm2 (it would engrave as a blob or a pinhole),
    take out the longest minor street on its edge so the block joins its neighbour. Repeats until none are left."""
    from shapely.geometry import LineString, Polygon as Pg
    from shapely.ops import polygonize, linemerge
    from shapely.strtree import STRtree
    minor = ("residential", "unclassified", "living_street", "service")
    main = [r for r in roads if r[0] not in minor and len(r[1]) >= 2]
    mains = unary_union([LineString(r[1]) for r in main])
    net = unary_union([LineString(r[1]) for r in roads if r[0] in minor and len(r[1]) >= 2])
    mm = lambda g: LineString(xy(list(g.coords))).length
    for _ in range(40):
        segs = list(getattr(unary_union([net, mains]), "geoms", []))
        is_minor = [mains.distance(g.interpolate(0.5, normalized=True)) > 1e-9 for g in segs]
        tree = STRtree(segs)
        gone = set()
        for face in polygonize(segs):
            if Pg(xy(list(face.exterior.coords))).area >= min_area:
                continue
            edge = [i for i in tree.query(face) if is_minor[i]
                    and face.exterior.distance(segs[i].interpolate(0.5, normalized=True)) < 1e-9]
            if edge and not gone.intersection(edge):
                gone.add(max(edge, key=lambda i: mm(segs[i])))
        if not gone:
            break
        net = unary_union([g for i, g in enumerate(segs) if is_minor[i] and i not in gone])
    net = linemerge(net) if net.geom_type != "LineString" else net
    return main + [("residential", list(e.coords)) for e in getattr(net, "geoms", [net])]


def trim_spurs(roads, xy, classes, stub, r_edge, tied=None):
    """Join the roads of `classes` into one network and snip off every dead-end spur shorter than `stub` mm.
    An end counts as tied down when it meets any other road or runs out past `r_edge` mm from the centre."""
    from shapely.geometry import LineString, Point as Pt
    from shapely.ops import linemerge
    mine = [r for r in roads if r[0] in classes and len(r[1]) >= 2]
    rest = [r for r in roads if r[0] not in classes and len(r[1]) >= 2]
    if not mine:
        return roads
    net = unary_union([LineString(r[1]) for r in mine])
    others = unary_union([LineString(r[1]) for r in rest])
    disc = Pt(C, C).buffer(r_edge + 0.3, resolution=64)
    while True:
        net = linemerge(net) if net.geom_type != "LineString" else net
        edges = list(getattr(net, "geoms", [net]))
        deg = {}
        for e in edges:
            for c in (e.coords[0], e.coords[-1]):
                deg[c] = deg.get(c, 0) + 1
        def end(c):
            """'tied' to another road, 'open' (loose inside the map) or 'out' (runs off the map edge)."""
            x, y = xy([c])[0]
            if math.hypot(x - C, y - C) >= r_edge:
                return "out"
            if deg[c] > 1 or others.distance(Pt(c)) <= 1e-7:
                return "tied"
            if tied is not None and tied.intersects(Pt(x, y)):
                return "tied"
            return "open"
        def spur(e):
            ends = {end(e.coords[0]), end(e.coords[-1])}
            inside = LineString(xy(list(e.coords))).intersection(disc).length
            return ("open" in ends and inside < stub) or ("out" in ends and inside < min(stub, EDGE_STUB))
        keep = [e for e in edges if not spur(e)]
        if len(keep) == len(edges) or not keep:
            break
        net = unary_union(keep)
    return rest + [(mine[0][0], list(e.coords)) for e in edges]


def ring(r_out, r_in):
    return Point(C, C).buffer(r_out, resolution=96).difference(Point(C, C).buffer(r_in, resolution=96))


def star(angle_deg, r, big=2.3 * K, small=0.62):
    a = math.radians(angle_deg)
    cx, cy = C + r * math.cos(a), C - r * math.sin(a)
    return Polygon([(cx + (big if i % 2 == 0 else small) * math.cos(i * math.pi / 4),
                     cy + (big if i % 2 == 0 else small) * math.sin(i * math.pi / 4)) for i in range(8)])


def build_streets(lat0, lon0, mm_per_m, window, r_edge, side_streets=True):
    """Streets and river as one engrave polygon, cleaned for slate, clipped to `window` (mm, centred on C, C).
    r_edge: beyond this distance from the centre a road end counts as leaving the map."""
    md = mc.MapData(os.path.join(ROOT, "data", "garden_city_osm.json.gz"), lat0, lon0)
    md.raw["roads"] = [r for r in md.raw["roads"] if not r[0].endswith("_link")]   # service lanes stay, ramps go
    if not side_streets:
        md.raw["roads"] = [r for r in md.raw["roads"] if r[0] in ("motorway", "trunk", "primary", "secondary", "tertiary")]
    n0 = len(md.raw["roads"])
    to_mm = lambda pts: md.xy(pts, mm_per_m, C, C)
    minor = ("residential", "unclassified", "living_street", "service")
    md.raw["rails"] = []                                                  # no railway
    md.raw["roads"] = [r for r in md.raw["roads"] if len(r[1]) >= 2]
    keep = {k: md.raw[k] for k in ("roads", "waterlines", "water_outer", "water_inner")}

    def no_pinholes(geom, mm2):
        """Fill dark holes too small to read as anything."""
        return unary_union([Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area >= mm2])
                            for p in getattr(geom, "geoms", [geom]) if p.geom_type == "Polygon"])

    # the river is built apart from the streets so its banks can be smoothed
    md.raw["roads"] = []
    md.raw["waterlines"] = [w for w in md.raw["waterlines"] if w[0] == "river"]   # no ditches or canals
    water, _ = md.build(mm_per_m, C, C, 1.0, window)
    # the main roads on their own: twin carriageways and their slivers are welded into one clean band
    md.raw.update(keep, waterlines=[], water_outer=[], water_inner=[])
    md.raw["roads"] = [r for r in keep["roads"] if r[0] not in minor]
    mains, _ = md.build(mm_per_m, C, C, 1.0, window)
    mains = mains.buffer(MAIN_WELD, resolution=4).buffer(-MAIN_WELD, resolution=4)

    # streets that run along the river bank or tight beside a main road would only smear into it
    bank, verge = water.buffer(0.55), mains.buffer(0.45)
    def hugs(r):
        ln = LineString(to_mm(r[1]))
        if r[0] in minor and ln.length > 2.0 and ln.intersection(verge).length > 0.6 * ln.length:
            return True
        return r[0] in minor + ("tertiary",) and ln.intersection(bank).length > 0.4 * ln.length
    roads = [r for r in keep["roads"] if not hugs(r)]
    roads = thin_streets(roads, to_mm, STREET_SPACING)
    roads = prune_stubs(roads, to_mm, STUB)
    roads = open_small_blocks(roads, to_mm, MIN_BLOCK)
    for cls in ("tertiary", "secondary", "primary", "trunk", "motorway"):       # main roads: no short tails
        roads = trim_spurs(roads, to_mm, (cls,), MAIN_STUB, r_edge)
    # the main roads again, now without their tails; the streets are cut off where they meet a main road's edge,
    # so nothing can run hidden inside one and leave a frayed end sticking out
    md.raw["roads"] = [r for r in roads if r[0] not in minor]
    mains, _ = md.build(mm_per_m, C, C, 1.0, window)
    mains = no_pinholes(mains.buffer(MAIN_WELD, resolution=4).buffer(-MAIN_WELD, resolution=4), 0.35)
    md.raw["roads"] = [r for r in roads if r[0] in ("trunk", "motorway")]
    if md.raw["roads"]:
        hwy, _ = md.build(mm_per_m, C, C, 1.0, window)
        hwy = no_pinholes(hwy.buffer(HIGHWAY_WELD, resolution=4).buffer(-HIGHWAY_WELD, resolution=4), 1.0)
        mains = unary_union([mains, hwy.intersection(window)])
    back = lambda pts: [((x - C) / (md.kx * mm_per_m) + md.lon0, md.lat0 - (y - C) / (md.ky * mm_per_m)) for x, y in pts]
    body, cut = mains.buffer(0.02), []
    for r in roads:
        if r[0] not in minor:
            cut.append(r)
            continue
        rest = LineString(to_mm(r[1])).difference(body)
        cut += [("residential", back(list(g.coords))) for g in getattr(rest, "geoms", [rest])
                if g.geom_type == "LineString" and g.length > 0.3]
    verge = mains.buffer(0.45)
    shoulder = mains.buffer(0.75)                 # a piece that never leaves the shoulder is a sliver beside the road
    cut = [r for r in cut if not (r[0] in minor and LineString(to_mm(r[1])).length > 2.0
                                  and shoulder.contains(LineString(to_mm(r[1]))))]   # short cross streets are fine
    roads = trim_spurs(cut, to_mm, minor, DEAD_END, r_edge, tied=mains.buffer(0.1))
    print(f"streets: kept {len(roads)} of {n0} ways")
    md.raw["roads"] = roads
    roads, _ = md.build(mm_per_m, C, C, 1.0, window)
    roads = unary_union([roads, mains])
    md.raw.update(keep)

    water = no_pinholes(water.buffer(0.35, resolution=4).buffer(-0.35, resolution=4), 1.0).intersection(window)
    water = unary_union([g for g in getattr(water, "geoms", [water]) if g.area > 4.0])   # the river only, no ponds
    roads = roads.buffer(MIN_GAP / 2, resolution=3).buffer(-MIN_GAP / 2, resolution=3)   # gaps too fine to stay dark: closed
    roads = no_pinholes(roads, 0.14)
    roads = max(getattr(roads, "geoms", [roads]), key=lambda g: g.area)     # one connected network, no islands
    roads = unary_union([roads, water])
    return roads


def main():
    serif = Face(SERIF)
    roads = build_streets(LAT0, LON0, 2 * R_MAP / SPAN_M, Point(C, C).buffer(R_MAP, resolution=96), R_MAP - 0.3)

    # north arrow in the open ground south of the river
    nx, ny = C - 15.0 * K, C + 20.0 * K
    arrow = Polygon([(nx, ny - 2.2), (nx + 1.15, ny + 1.5), (nx, ny + 0.7), (nx - 1.15, ny + 1.5)])
    n_d, _ = line_text(serif, "N", nx, ny - 2.9, 2.1)
    roads = roads.difference(arrow.buffer(0.7)).difference(Point(nx, ny - 3.9).buffer(2.0))

    rk = lambda r, w: ring(r * K, r * K - w)                           # radius scales, line width does not
    frame = unary_union([rk(47.0, 0.7), rk(45.5, 0.4), rk(33.2, 0.6), rk(31.95, 0.35),
                         star(162, 39.3 * K), star(18, 39.3 * K), arrow])
    top_d, top_a = arc_text(serif, "GARDEN CITY, KS", 36.7 * K, 5.4 * K, tracking=0.05, top=True)
    bot_d, bot_a = arc_text(serif, "NEIGHBORHOOD & DEVELOPMENT SERVICES", 41.2 * K, 3.4 * K, tracking=0.02, top=False)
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
