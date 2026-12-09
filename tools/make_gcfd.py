"""Garden City Fire Department badge for a slate coaster, traced from the mock-up (assets/gcfd_mockup.png).

Same recipe as the airport coaster: threshold into dark / mid / light, clean up for slate
(no hatching, solid shapes, minimum line and gap widths), then trace to vectors.

Outputs in coasters/garden_city_fd/:
  gcfd_slate.svg          one black engrave layer (light parts only) - the safe single-pass file
  gcfd_tones_LASER.png    greyscale bitmap: black = full power, grey = mid tone inside the cross arms
  gcfd_light_only.svg / gcfd_mid_only.svg   the two tones as separate passes, corner dots for alignment
"""
import math
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from make_gck_vector import trace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "coasters", "garden_city_fd")
SIZE_MM, UP = 95.0, 4
CX, CY, HALF = 627, 610, 600          # square crop of the mock-up, centred on the badge
BADGE = (627 - 27, 660 - 10)          # badge centre inside the crop (px)
ARM_R = (150, 340)                    # arm panels sit this far from the centre (px)
AXE_LINE_MM, AXE_GAP_MM = 0.42, 0.32
SERIF, CAP = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf", 0.655
RING_C = (47.34, 48.91)               # centre of the name ring (mm)
# text, on top?, band filled solid between these radii, foot/head radii of the letters, fill and text half-angles
RING_WORDS = [("GARDEN CITY", True, (16.0, 19.85), (16.7, 19.4), 50, 47.5),
              ("KANSAS", False, (15.6, 19.8), (16.2, 19.25), 34, 30.5)]


def glyph(n, ppm, ch, cap_mm, x, y, angle):
    """One character, baseline centre at (x, y) mm, turned anticlockwise by angle degrees, as a full-size mask."""
    font = ImageFont.truetype(SERIF, int(round(cap_mm * ppm / CAP)))
    sz = int(font.size * 2.4) | 1
    patch = Image.new("L", (sz, sz), 0)
    ImageDraw.Draw(patch).text((sz // 2, sz // 2), ch, font=font, fill=255, anchor="ms")
    patch = patch.rotate(angle, resample=Image.BICUBIC)
    full = Image.new("L", (n, n), 0)
    full.paste(patch, (int(round(x * ppm)) - sz // 2, int(round(y * ppm)) - sz // 2))
    return np.asarray(full) > 127


def arc_text(n, ppm, text, r, cap_mm, half_span, top):
    """Real type on a circle about RING_C: baseline radius r, spread to fill +-half_span radians."""
    font = ImageFont.truetype(SERIF, int(round(cap_mm * ppm / CAP)))
    adv = [font.getlength(ch) / ppm for ch in text]
    track = (2 * half_span * r - sum(adv)) / (len(text) - 1)
    pos, m = -half_span * r, np.zeros((n, n), bool)
    for i, (ch, a) in enumerate(zip(text, adv)):
        phi = (pos + a / 2) / r
        sgn = -1 if top else 1
        m |= glyph(n, ppm, ch, cap_mm, RING_C[0] + r * math.sin(phi), RING_C[1] + sgn * r * math.cos(phi),
                   -math.degrees(phi) if top else math.degrees(phi))
        pos += a + track
    return m


def ring_lettering(light, ppm):
    """Swap the traced ring lettering (dark letters on the light band) for real type of the same size and spread."""
    n = light.shape[0]
    yy, xx = np.mgrid[0:n, 0:n]
    dx, dy = xx / ppm - RING_C[0], yy / ppm - RING_C[1]
    rr = np.hypot(dx, dy)
    for text, top, zone, tr, wipe, span in RING_WORDS:
        ang = np.degrees(np.arctan2(dx, -dy if top else dy))          # 0 = straight up (or down)
        light[(rr > zone[0]) & (rr < zone[1]) & (np.abs(ang) < wipe)] = 1          # band solid: old letters gone
        light[arc_text(n, ppm, text, tr[0] if top else tr[1], tr[1] - tr[0], math.radians(span), top)] = 0
    return light
T_LIGHT, T_MID = 115, 47
MIN_LINE_MM, MIN_GAP_MM, KEY_MM = 0.30, 0.26, 0.24


def fit_glyph(n, ppm, ch, box):
    """Character stretched to fill box = (x0, y0, x1, y1) in mm, as a full-size mask."""
    x0, y0, x1, y1 = (int(round(v * ppm)) for v in box)
    font = ImageFont.truetype(SERIF, int(round((y1 - y0) / CAP)))
    sz = int(font.size * 2.4) | 1
    patch = Image.new("L", (sz, sz), 0)
    ImageDraw.Draw(patch).text((sz // 2, sz // 2), ch, font=font, fill=255, anchor="mm")
    patch = patch.crop(patch.getbbox()).resize((x1 - x0, y1 - y0), Image.LANCZOS)
    full = Image.new("L", (n, n), 0)
    full.paste(patch, (x0, y0))
    return np.asarray(full) > 127


def big_type(light, ppm):
    """F and D: traced letters out, real type in, same place and size. GC and 1887: traced shapes, smoothed."""
    n = light.shape[0]
    c, lab, st, cen = cv2.connectedComponentsWithStats(light, connectivity=8)
    X, Y = cen[:, 0] / ppm - RING_C[0], cen[:, 1] / ppm - RING_C[1]
    R, area = np.hypot(X, Y), st[:, cv2.CC_STAT_AREA] / ppm / ppm
    box = lambda ids: (min(st[i, 0] for i in ids) / ppm, min(st[i, 1] for i in ids) / ppm,
                       max(st[i, 0] + st[i, 2] for i in ids) / ppm, max(st[i, 1] + st[i, 3] for i in ids) / ppm)
    pick = lambda cond: [i for i in range(1, c) if cond(i)]
    groups = {"F": pick(lambda i: -29 < X[i] < -20 and abs(Y[i]) < 6 and 20 < area[i] < 90),
              "D": pick(lambda i: 20 < X[i] < 29 and abs(Y[i]) < 6 and 20 < area[i] < 90),
              "GC": pick(lambda i: R[i] < 9 and 80 < area[i] < 200),
              "1887": pick(lambda i: 19.5 < R[i] < 27.5 and Y[i] > 0 and abs(X[i]) < 12 and 1 < area[i] < 25)}
    assert [len(v) for v in groups.values()] == [1, 1, 1, 4], {k: len(v) for k, v in groups.items()}
    for ch in "FD":
        light[np.isin(lab, groups[ch])] = 0
        light[fit_glyph(n, ppm, ch, box(groups[ch]))] = 1
    # the monogram and the date keep the mock-up's own letter shapes (no font matches them); just smooth their edges
    for name in ("GC", "1887"):
        m = np.isin(lab, groups[name])
        light[m] = 0
        light[cv2.GaussianBlur(m.astype("float32"), (0, 0), 0.2 * ppm) > 0.5] = 1
    return light


# left axe, in mm on the 95 mm sheet, read off the mock-up; the right axe is its mirror image
AXE_HEAD = [(29.9, 15.2), (28.6, 16.6), (27.4, 18.0), (26.2, 19.3), (25.0, 20.5), (24.2, 21.6),     # hook, inner curve
            (26.6, 24.0), (27.2, 25.0), (26.3, 26.6),
            (17.8, 35.3), (17.1, 37.6), (16.4, 41.3), (15.2, 41.6), (10.1, 37.5), (5.7, 32.6), (5.6, 31.9),
            (19.5, 17.8), (21.0, 16.3), (22.6, 15.2), (24.5, 14.5), (26.5, 14.2), (28.5, 14.3)]          # hook, top curve
AXE_BEVEL = [(10.3, 28.9), (18.7, 37.1)]                 # line dividing the blade from the flat of the head
# the handle shows in two places, as in the mock-up: a thick neck under the head, and the far end, which runs up
# the slot between two arms of the cross and tapers to a point there
AXE_NECK = ((23.2, 29.7), (0.69, 0.72), 3.1)             # point on the head's lower edge, direction, half-width
AXE_TIP, AXE_DIR = (72.78, 79.0), (-0.568, -0.823)       # far end and the direction back up the slot
AXE_BULB, AXE_BULB_W = 3.2, 3.6                          # rounded end: length and half-width
AXE_TAPER = [(3.2, 3.6), (12.0, 1.7), (18.0, 0.85), (34.0, 0.75)]       # distance from the end, half-width
AXE_FRONT_R = 20.2                                       # the far end lies in front of the cross out to this radius


def axes_mask(n, ppm):
    from shapely.geometry import LineString, Polygon
    from shapely.affinity import scale
    from shapely.ops import unary_union

    def raster(geom):
        out = np.zeros((n, n), "uint8")
        for g in getattr(geom, "geoms", [geom]):
            if g.is_empty:
                continue
            m = np.zeros((n, n), "uint8")                # each piece on its own, so one piece's hole cannot erase another
            cv2.fillPoly(m, [np.round(np.array(g.exterior.coords) * ppm).astype(np.int32)], 1)
            for hole in g.interiors:
                cv2.fillPoly(m, [np.round(np.array(hole.coords) * ppm).astype(np.int32)], 0)
            out |= m
        return out

    def outlined(shape, cut=None):
        """Light outline, dark gap, solid light inside."""
        inner = shape.buffer(-(AXE_LINE_MM + AXE_GAP_MM))
        if cut is not None:
            inner = inner.difference(cut)
        return unary_union([shape.difference(shape.buffer(-AXE_LINE_MM)), inner])

    head = Polygon(AXE_HEAD).buffer(0.25).buffer(-0.5).buffer(0.25)        # corners rounded off a little
    (nx, ny), (dx, dy), hw = AXE_NECK
    neck = LineString([(nx - 4 * dx, ny - 4 * dy), (nx + 12 * dx, ny + 12 * dy)]).buffer(hw, cap_style=2)
    neck = neck.difference(head.buffer(AXE_GAP_MM))                        # the head sits in front of the handle
    (tx, ty), (ux, uy) = AXE_TIP, AXE_DIR

    def half_width(t):
        if t < AXE_BULB:                                                   # rounded bulb end
            return AXE_BULB_W * (1 - ((AXE_BULB - t) / AXE_BULB) ** 2.4) ** (1 / 2.4)
        for (t0, w0), (t1, w1) in zip(AXE_TAPER, AXE_TAPER[1:]):           # smooth taper
            if t <= t1:
                return w1 + (w0 - w1) * (0.5 + 0.5 * math.cos(math.pi * (t - t0) / (t1 - t0)))
        return AXE_TAPER[-1][1]

    ts = [34 - i * 34 / 400 for i in range(400)] + [0.03]
    side = lambda sgn: [(tx + ux * t - sgn * uy * half_width(t), ty + uy * t + sgn * ux * half_width(t)) for t in ts]
    end = Polygon(side(1) + side(-1)[::-1]).buffer(0)
    bevel = LineString(AXE_BEVEL).buffer(0.18, cap_style=2)
    both = lambda g: raster(unary_union([g, scale(g, xfact=-1, origin=(RING_C[0], 0))]))
    return both(unary_union([outlined(head, bevel), outlined(neck)])), both(outlined(end)), both(end)


def levels():
    g = cv2.imread(os.path.join(ROOT, "assets", "gcfd_mockup.png"), cv2.IMREAD_GRAYSCALE)
    g = g[CY - HALF:CY + HALF, CX - HALF:CX + HALF]
    g = cv2.medianBlur(cv2.bilateralFilter(g, 9, 60, 5), 5)          # slate texture out, edges kept
    box = np.zeros_like(g); box[178 - (CY - HALF):1045 - (CY - HALF), 92 - (CX - HALF):1170 - (CX - HALF)] = 1
    g = g * box                                                      # only the badge: no slate edge, no table
    big = cv2.resize(g, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    n = big.shape[0]
    ppm = n / SIZE_MM
    disc = lambda mm: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(int(round(mm * ppm)), 1) + 1,) * 2)
    light = (cv2.GaussianBlur(big, (0, 0), 1.0 * UP) > T_LIGHT).astype("uint8")
    soft = cv2.GaussianBlur(big, (0, 0), 2.5 * UP)
    light = cv2.morphologyEx(light, cv2.MORPH_CLOSE, disc(0.12))

    def drop_small(mask, mm2):
        c, l, st_, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        keep = np.zeros(c, bool); keep[1:] = st_[1:, cv2.CC_STAT_AREA] >= mm2 * ppm * ppm
        return keep[l].astype("uint8")

    def filled(mask):
        out = np.zeros_like(mask)
        cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(out, cs, -1, 1, -1)
        return out

    # the cross: the largest light shape around the badge centre, as a filled silhouette
    c, l, st_, _ = cv2.connectedComponentsWithStats(light, connectivity=8)
    bx, by = BADGE[0] * UP, BADGE[1] * UP
    # thin lines are opened away first so the traced axe outlines, which touch the cross, do not count as part of it
    stout = cv2.morphologyEx(light, cv2.MORPH_OPEN, disc(0.3))
    c, l, st_, cen = cv2.connectedComponentsWithStats(stout, connectivity=8)
    central = np.zeros(c, bool)                 # everything on the centre line belongs to the cross; the axes sit either side
    central[1:] = np.abs(cen[1:, 0] / UP - BADGE[0]) < 160
    body = cv2.dilate(central[l].astype("uint8"), disc(0.12)) & light
    cross = filled(body)
    # the heavy cross outline gets a stronger smoothing than the fine detail can take
    big_i = 1 + int(np.argmax(st_[1:, cv2.CC_STAT_AREA]))               # the outline itself, not the helmet or letters
    frame = cv2.dilate((l == big_i).astype("uint8"), disc(0.12)) & light
    light = (light & (1 - frame)) | (cv2.GaussianBlur(frame.astype("float32"), (0, 0), 0.26 * ppm) > 0.5).astype("uint8")

    # the axes are drawn from clean geometry laid over the mock-up's axes (no traced wobble, no mottled shading)
    cross = (cv2.GaussianBlur(cross.astype("float32"), (0, 0), 0.2 * ppm) > 0.5).astype("uint8")
    # heads and necks sit behind the cross; the far ends lie in front of it, with the cross outline cut back around them
    behind, ends, ends_sil = axes_mask(n, ppm)
    yy, xx = np.mgrid[0:n, 0:n]
    front = (np.hypot(xx / ppm - RING_C[0], yy / ppm - RING_C[1]) > AXE_FRONT_R).astype("uint8")
    room = cv2.dilate(ends_sil, disc(AXE_GAP_MM)) & front
    light = (light & cross & (1 - room)) | (behind & (1 - cv2.dilate(cross, disc(AXE_GAP_MM)))) | (ends & front)

    # mid tone: the dark panels of the four arms, found by shape (the mock-up's shading is too faint to threshold)
    c, l, st_, cen = cv2.connectedComponentsWithStats((1 - light) & cross, connectivity=8)
    arms = np.zeros_like(light)
    for i in range(1, c):
        d = np.hypot(cen[i][0] / UP - BADGE[0], cen[i][1] / UP - BADGE[1])
        if ARM_R[0] < d < ARM_R[1] and st_[i, cv2.CC_STAT_AREA] > 9.0 * ppm * ppm:
            arms[l == i] = 1

    # round off the wobble left by the mock-up's slate texture
    light = (cv2.GaussianBlur(light.astype('float32'), (0, 0), 0.13 * ppm) > 0.5).astype('uint8')
    # tidy: specks out, pinholes filled, thin light lines thickened, dark hairlines fattened
    light = drop_small(light, 0.12)
    light = 1 - drop_small(1 - light, 0.10)
    thin = light & (1 - cv2.morphologyEx(light, cv2.MORPH_OPEN, disc(MIN_LINE_MM / 2)))
    light |= cv2.dilate(thin, disc(MIN_LINE_MM / 4))
    dark = 1 - light
    hair = dark & (1 - cv2.morphologyEx(dark, cv2.MORPH_OPEN, disc(MIN_GAP_MM / 2)))
    light &= 1 - cv2.dilate(hair, disc(MIN_GAP_MM / 4))
    light = (cv2.GaussianBlur(light.astype('float32'), (0, 0), 0.07 * ppm) > 0.5).astype('uint8')   # no nicks

    light = big_type(ring_lettering(light, ppm), ppm)
    arms = filled(arms)                                  # panels whole again where the old letters were
    # mid tone fills each arm panel flat, with a dark keyline to anything light
    arms &= 1 - cv2.dilate(light, disc(KEY_MM))
    arms &= 1 - room
    arms = drop_small(cv2.morphologyEx(arms, cv2.MORPH_OPEN, disc(0.2)), 0.5)
    return np.where(light == 1, 2, np.where(arms == 1, 1, 0)).astype("uint8")


def main():
    os.makedirs(OUT, exist_ok=True)
    lvl = levels()
    n = lvl.shape[0]
    k = SIZE_MM / n

    def save(name, layers, dots=False):
        dot = "".join(f"M{x - .15},{y - .15}h.3v.3h-.3Z" for x in (1, SIZE_MM - 1) for y in (1, SIZE_MM - 1)) if dots else ""
        body = "\n".join(f'<g id="{nm}"><path fill="{col}" fill-rule="evenodd" stroke="none" d="{d}{dot}"/></g>'
                         for nm, col, d in layers)
        open(os.path.join(OUT, name), "w").write(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE_MM}mm" height="{SIZE_MM}mm" '
            f'viewBox="0 0 {SIZE_MM} {SIZE_MM}">\n{body}\n</svg>')
        print(name, os.path.getsize(os.path.join(OUT, name)) // 1024, "kB")

    light_d = trace(lvl == 2, k, min_mm=0.15, eps=1.0)
    save("gcfd_slate.svg", [("engrave", "#000000", light_d)])
    save("gcfd_light_only.svg", [("light-FULL-POWER", "#000000", light_d)], dots=True)
    save("gcfd_mid_only.svg", [("mid-LOW-POWER", "#000000", trace(lvl == 1, k, min_mm=0.15, eps=1.0))], dots=True)

    px = 2400
    small = cv2.resize(lvl, (px, px), interpolation=cv2.INTER_NEAREST)
    dpi = px / (SIZE_MM / 25.4)
    Image.fromarray((255 - small.astype(int) * 255 // 2).astype("uint8")).save(
        os.path.join(OUT, "gcfd_tones_LASER.png"), dpi=(dpi, dpi))

    base, lit = np.array([50, 53, 56.0]), np.array([196, 198, 197.0])
    s = cv2.resize(lvl, (1200, 1200), interpolation=cv2.INTER_NEAREST)
    one = (base + (lit - base) * (s == 2)[..., None]).astype("uint8")
    two = (base + (lit - base) * np.array([0, 0.42, 1.0])[s][..., None]).astype("uint8")
    sheet = np.full((1320, 2580, 3), (233, 228, 220), "uint8")
    sheet[60:1260, 60:1260] = one; sheet[60:1260, 1320:2520] = two
    Image.fromarray(sheet).save(os.path.join(ROOT, "previews", "gcfd_slate.png"))
    Image.fromarray(255 - (small * 127).astype("uint8")).resize((1600, 1600), Image.LANCZOS).save(
        os.path.join(ROOT, "previews", "gcfd_slate_zoom.png"))


if __name__ == "__main__":
    main()
