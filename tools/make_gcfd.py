"""Garden City Fire Department badge for a slate coaster.

Solid shapes only (no hatching): on slate every engraved area comes out about equally bright,
so the design is drawn as clean light shapes with dark gaps wide enough to survive the burn.

Outputs in coasters/garden_city_fd/:
  gcfd_slate.svg          one black engrave layer (light parts only) - the safe single-pass file
  gcfd_tones_LASER.png    greyscale bitmap: black = full power, grey = mid tone inside the cross arms
  gcfd_mid_only.svg       the mid tone on its own, if run as a second low-power pass
"""
import math
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Point, Polygon
from shapely.affinity import scale as sh_scale
from shapely.ops import unary_union
from make_gck_vector import trace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "coasters", "garden_city_fd")
SIZE_MM, N = 95.0, 5700
PPM = N / SIZE_MM
C = SIZE_MM / 2
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
CAP = 0.655                                   # cap height / em of the serif face

R_CROSS, NOTCH_C, NOTCH_R = 31.5, 29.5, 15.8  # cross = disc with four round notches on the diagonals
RING_OUT, RING_IN = 18.2, 13.8
GAP = 0.3                                     # smallest dark gap kept between engraved shapes
KEY = 0.26                                    # dark keyline between mid tone and light


def raster(geom):
    m = np.zeros((N, N), "uint8")
    geoms = getattr(geom, "geoms", [geom])
    for g in geoms:
        if g.is_empty:
            continue
        cv2.fillPoly(m, [np.round(np.array(g.exterior.coords) * PPM).astype(np.int32)], 1)
        for h in g.interiors:
            cv2.fillPoly(m, [np.round(np.array(h.coords) * PPM).astype(np.int32)], 0)
    return m.astype(bool)


def disc_k(mm):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(mm * PPM)) + 1,) * 2)


def grow(mask, mm):
    return cv2.dilate(mask.astype("uint8"), disc_k(mm)) == 1


def glyph(ch, cap_mm, x, y, angle=0.0):
    """One character, baseline centre at (x, y) mm, rotated anticlockwise by angle degrees. Returns a full mask."""
    font = ImageFont.truetype(SERIF, int(round(cap_mm * PPM / CAP)))
    s = int(font.size * 2.4) | 1
    patch = Image.new("L", (s, s), 0)
    ImageDraw.Draw(patch).text((s // 2, s // 2), ch, font=font, fill=255, anchor="ms")
    patch = patch.rotate(angle, resample=Image.BICUBIC)
    full = Image.new("L", (N, N), 0)
    full.paste(patch, (int(round(x * PPM)) - s // 2, int(round(y * PPM)) - s // 2))
    return np.asarray(full) > 127


def advance(s, cap_mm, tracking):
    font = ImageFont.truetype(SERIF, int(round(cap_mm * PPM / CAP)))
    return [font.getlength(ch) / PPM + tracking * cap_mm for ch in s]


def line_text(s, cx, cy, cap_mm, tracking=0.08):
    adv = advance(s, cap_mm, tracking)
    pos, m = cx - sum(adv) / 2, np.zeros((N, N), bool)
    for ch, a in zip(s, adv):
        m |= glyph(ch, cap_mm, pos + a / 2, cy + cap_mm / 2)
        pos += a
    return m


def arc_text(s, r, cap_mm, top=True, tracking=0.12):
    adv = advance(s, cap_mm, tracking)
    pos, m = -sum(adv) / 2, np.zeros((N, N), bool)
    for ch, a in zip(s, adv):
        phi = (pos + a / 2) / r
        if top:
            m |= glyph(ch, cap_mm, C + r * math.sin(phi), C - r * math.cos(phi), -math.degrees(phi))
        else:
            m |= glyph(ch, cap_mm, C + r * math.sin(phi), C + r * math.cos(phi), math.degrees(phi))
        pos += a
    return m


def axe(mirror=False):
    """Axe with its head upper-left (handle runs to lower-right). Returns (body, dark detail lines)."""
    p0, p1 = np.array([C + 26.0, C + 31.0]), np.array([C - 30.0, C - 27.0])
    L = np.linalg.norm(p1 - p0)
    u = (p1 - p0) / L
    v = np.array([u[1], -u[0]])
    if v[0] > 0:
        v = -v                                 # blade points to the lower-left
    w = lambda a, b: tuple(p0 + u * a + v * b)
    handle = Polygon([w(0, -1.35), w(L - 2, -1.35), w(L - 2, 1.35), w(0, 1.35)])
    knob = Point(w(0.4, 0)).buffer(2.0)
    edge = [w(L + 3.5, 14.0), w(L - 1.5, 15.3), w(L - 6.5, 15.6), w(L - 11.5, 15.0), w(L - 15.0, 13.8)]
    head = Polygon([w(L - 8.5, -2.7), w(L - 1.0, -2.7), w(L - 1.0, 2.4)] + edge + [w(L - 8.5, 2.4)])
    body = unary_union([handle, knob, head]).buffer(0.4).buffer(-0.4)
    bevel = Polygon([w(L + 2.6, 11.2), w(L - 5.8, 12.6), w(L - 13.9, 11.0),
                     w(L - 13.8, 10.6), w(L - 5.8, 12.2), w(L + 2.5, 10.8)]).buffer(0.08)
    eye = Polygon([w(L - 8.7, 2.2), w(L - 0.8, 2.2), w(L - 0.8, 2.6), w(L - 8.7, 2.6)])
    detail = unary_union([bevel, eye])
    if mirror:
        body, detail = (sh_scale(g, xfact=-1, origin=(C, C)) for g in (body, detail))
    return body, detail


def helmet(light, hx, hy):
    px = lambda x, y: (int(round((hx + x) * PPM)), int(round((hy + y) * PPM)))
    ax = lambda a, b: (int(round(a * PPM)), int(round(b * PPM)))
    t = int(round(0.42 * PPM))
    m = light.astype("uint8")
    cv2.ellipse(m, px(-0.9, 2.6), ax(7.9, 1.5), 4, 0, 360, 1, t)            # brim, longer at the back
    cv2.ellipse(m, px(0.9, 2.2), ax(4.3, 4.7), 0, 180, 360, 0, -1)          # dome hides the back of the brim
    cv2.ellipse(m, px(0.9, 2.2), ax(4.3, 4.7), 0, 180, 360, 1, t)
    cv2.ellipse(m, px(0.9, 2.2), ax(1.5, 4.7), 0, 180, 360, 1, t)           # ribs
    cv2.ellipse(m, px(-0.9, 2.6), ax(7.9, 1.5), 4, 0, 180, 1, t)            # front of the brim
    cv2.ellipse(m, px(0.9, -2.7), ax(1.5, 0.55), 0, 0, 360, 1, -1)          # crest
    return m == 1


def main():
    os.makedirs(OUT, exist_ok=True)
    centre = Point(C, C)
    cross = centre.buffer(R_CROSS, 256)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cross = cross.difference(Point(C + sx * NOTCH_C, C + sy * NOTCH_C).buffer(NOTCH_R, 128))
    inner = cross.buffer(-2.7)
    light = raster(cross.difference(cross.buffer(-1.3))) | raster(cross.buffer(-2.1).difference(inner))
    arms = raster(inner.difference(centre.buffer(RING_OUT + 0.7, 256)))

    # crossed axes behind the cross
    for mirror in (False, True):
        body, detail = axe(mirror)
        light |= raster(body.difference(cross.buffer(0.8))) & ~raster(detail)

    # name ring: light band, dark lettering
    band = raster(centre.buffer(RING_OUT, 256).difference(centre.buffer(RING_IN, 256)))
    cap = 2.7
    mid_r = (RING_OUT + RING_IN) / 2
    words = arc_text("GARDEN CITY", mid_r - cap / 2, cap) | arc_text("KANSAS", mid_r + cap / 2, cap, top=False)
    light |= band & ~words
    light |= raster(centre.buffer(13.1, 256).difference(centre.buffer(12.65, 256)))

    # GC monogram: the C sits in front, with a dark gap where it crosses the G
    g = glyph("G", 11.5, C - 3.6, C + 2.4)
    c = glyph("C", 11.5, C + 3.6, C + 9.4)
    light |= (g & ~grow(c, 0.55)) | c

    # arm lettering and helmet
    art = line_text("F", C - 24.3, C, 9.0) | line_text("D", C + 24.3, C, 9.0) | line_text("1887", C, C + 23.9, 5.6)
    art = helmet(art, C, C - 24.6)
    light |= art

    # every light line at least 0.3 mm; mid tone keeps a dark keyline from anything light
    mid = arms & ~grow(light, KEY)
    mid = cv2.morphologyEx(mid.astype("uint8"), cv2.MORPH_OPEN, disc_k(0.2)) == 1

    k = SIZE_MM / N
    def save(name, layers, dots=False):
        dot = "".join(f"M{x - .15},{y - .15}h.3v.3h-.3Z" for x in (1, SIZE_MM - 1) for y in (1, SIZE_MM - 1)) if dots else ""
        body = "\n".join(f'<g id="{n}"><path fill="{col}" fill-rule="evenodd" stroke="none" d="{d}{dot}"/></g>'
                         for n, col, d in layers)
        open(os.path.join(OUT, name), "w").write(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE_MM}mm" height="{SIZE_MM}mm" '
            f'viewBox="0 0 {SIZE_MM} {SIZE_MM}">\n{body}\n</svg>')
        print(name, os.path.getsize(os.path.join(OUT, name)) // 1024, "kB")

    save("gcfd_slate.svg", [("engrave", "#000000", trace(light, k, min_mm=0.15, eps=0.9))])
    save("gcfd_light_only.svg", [("light-FULL-POWER", "#000000", trace(light, k, min_mm=0.15, eps=0.9))], dots=True)
    save("gcfd_mid_only.svg", [("mid-LOW-POWER", "#000000", trace(mid, k, min_mm=0.15, eps=0.9))], dots=True)

    lvl = np.where(light, 2, np.where(mid, 1, 0)).astype("uint8")
    px = 2400
    small = cv2.resize(lvl, (px, px), interpolation=cv2.INTER_NEAREST)
    dpi = px / (SIZE_MM / 25.4)
    Image.fromarray((255 - small.astype(int) * 255 // 2).astype("uint8")).save(
        os.path.join(OUT, "gcfd_tones_LASER.png"), dpi=(dpi, dpi))

    # preview: single tone (left) and with the mid tone (right), slate colours
    base, lit = np.array([50, 53, 56.0]), np.array([196, 198, 197.0])
    s = cv2.resize(lvl, (1200, 1200), interpolation=cv2.INTER_AREA if False else cv2.INTER_NEAREST)
    one = (base + (lit - base) * (s == 2)[..., None]).astype("uint8")
    two = (base + (lit - base) * np.array([0, 0.42, 1.0])[s][..., None]).astype("uint8")
    sheet = np.full((1320, 2580, 3), (233, 228, 220), "uint8")
    sheet[60:1260, 60:1260] = one; sheet[60:1260, 1320:2520] = two
    Image.fromarray(sheet).save(os.path.join(ROOT, "previews", "gcfd_slate.png"))


if __name__ == "__main__":
    main()
