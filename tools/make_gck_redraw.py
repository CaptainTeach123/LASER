"""Garden City airport coaster from the clean three-tone redraw (assets/gck_airport_redraw.png).

Outputs in coasters/garden_city/:
  gck_airport_tones.svg, _light_only.svg, _mid_only.svg, gck_airport_tones_LASER.png, grey_test_strip_LASER.png
      the solid-tone version with no hatching: the one to burn
  gck_airport_redraw.svg, gck_airport_redraw_LASER.png
      the earlier version: a single engrave layer with the mid tone as fine hatching, and a 3-level bitmap
Slate engraves light, so engraved = the light parts of the picture.

    python3 make_gck_redraw.py          everything
    python3 make_gck_redraw.py tones    the solid-tone files only
"""
import math
import os
import cv2
import numpy as np
from PIL import Image
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from make_gck_vector import trace, save, OUT, SIZE_MM
from make_gck_bold import simulate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UP = 2                       # 5760 px across: about 60 px per mm
HATCH_MM, LINE_MM = 0.60, 0.20   # mid tone about one third lit, so it sits clearly below the solid light areas
MID_GREY = 128                    # pixel value of the mid tone in the greyscale bitmap (0 = full power)
MIN_LINE_MM = 0.32                # light lines thinner than this are fattened up to it (hairlines vanish on slate)
SLIVER_MM, KEYLINE_MM = 0.75, 0.13
SIGN = [(2250, 1780), (2250, 1241), (2783, 1094), (2783, 1780)]      # sign panel outline in the redraw, px
SIGN_SHADOW = [(2252, 1241), (2781, 1094), (2781, 1125), (2252, 1462)]   # canopy shadow that used to cross the sign
CEILING_END = [(2145, 1090), (2792, 1090), (2252, 1234), (2145, 1240)]   # ceiling next to the sign, up to its edge
CEILINGS = [[(1296, 1088), (2800, 1088), (2800, 1256), (1296, 1256)],  # flat canopy underside
            [(757, 1433), (1300, 1090), (1300, 1236), (884, 1470)],    # sloped canopy underside, to its lower tip
            [(422, 1436), (758, 1434), (884, 1470), (872, 1480), (470, 1480), (440, 1452)]]  # soffit by ARRIVALS
# the real building has ONE straight row of downlights along the sloped soffit (photo), not the redraw's two rows
SLOPE_LAMPS = [(x, 1402 - 0.5975 * (x - 900)) for x in (960, 1090, 1220)]
SLOPE_LAMP = (17, 10, -31)                     # semi-axes px, angle
# the same single row carries on along the flat canopy (none over the sign)
FLAT_LAMPS = [(1450, 1158)]
FLAT_LAMP = (20, 8, -3)
LAMP_GROW_MM, LAMP_RING_MM = 0.08, 0.17       # light fittings: a little larger, with one thin dark outline


# Lettering is set fresh from a real font instead of using the redraw's hand-drawn letters.
# (text, centre x, baseline y, cap height, max width, angle) in redraw pixels; angle 90 reads top to bottom.
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
SIGN_TEXT = [("GARDEN CITY", 2512, 1531, 50, 470, 0), ("REGIONAL AIRPORT", 2512, 1592, 36, 470, 0), ("GCK", 2512, 1666, 44, 200, 0)]
BANNER_TEXT = [("DEPARTURES", 2075, 1540, 48, 392, 90), ("ARRIVALS", 346, 1542, 48, 380, 90)]
SIGN_BOX = (2262, 2770, 1468, 1680)                           # x0, x1, y0, y1 wiped to solid light
BANNER_BOXES = [(2066, 2131, 1330, 1748), (334, 402, 1338, 1742), (360, 402, 1742, 1794)]   # wiped to dark
DASH = (2512, 1650, 62, 7, 150)                                # centre x, y, length, thickness, offset of the GCK dashes

_f = TTFont(FONT)
_gs, _cmap, _upm, _cap = _f.getGlyphSet(), _f.getBestCmap(), _f["head"].unitsPerEm, _f["OS/2"].sCapHeight


def set_text(s, cx, base, cap, maxw, angle, tracking=0.04):
    """One line of text. Returns (SVG path in mm, list of flattened contours in redraw px)."""
    k = cap / _cap
    width = sum(_gs[_cmap[ord(c)]].width + tracking * _upm for c in s) * k
    if width > maxw:
        k *= maxw / width; width = maxw
    a = math.radians(angle); cs, sn = math.cos(a), math.sin(a)
    T = lambda u, v: (cx + u * cs + v * sn, base + u * sn - v * cs) if angle == 0 else (cx + v, base + u)
    mm = SIZE_MM / 2880
    pos, d, polys = -width / 2, [], []
    for c in s:
        g = _gs[_cmap[ord(c)]]
        pen = RecordingPen(); g.draw(pen)
        cur, start, poly = None, None, []
        for op, args in pen.value:
            pts = [T(pos + x * k, y * k) for x, y in args]
            if op == "moveTo":
                cur = start = pts[0]; poly = [cur]
                d.append(f"M{cur[0] * mm:.3f},{cur[1] * mm:.3f}")
            elif op == "lineTo":
                cur = pts[0]; poly.append(cur)
                d.append(f"L{cur[0] * mm:.3f},{cur[1] * mm:.3f}")
            elif op == "curveTo":
                p0, (p1, p2, p3) = cur, pts
                for i in range(1, 13):
                    t = i / 12; m = 1 - t
                    poly.append(tuple(m ** 3 * p0[j] + 3 * m * m * t * p1[j] + 3 * m * t * t * p2[j] + t ** 3 * p3[j] for j in (0, 1)))
                cur = p3
                d.append("C" + " ".join(f"{x * mm:.3f},{y * mm:.3f}" for x, y in pts))
            else:
                d.append("Z"); polys.append(poly)
        pos += (g.width + tracking * _upm) * k
    return "".join(d), polys


def lettering():
    sign = [set_text(*t) for t in SIGN_TEXT]
    cx, cy, ln, th, off = DASH
    mm = SIZE_MM / 2880
    for sx in (-1, 1):
        x0, x1 = cx + sx * off - ln / 2, cx + sx * off + ln / 2
        r = [(x0, cy - th / 2), (x1, cy - th / 2), (x1, cy + th / 2), (x0, cy + th / 2)]
        sign.append(("M" + "L".join(f"{x * mm:.3f},{y * mm:.3f}" for x, y in r) + "Z", [r]))
    banner = [set_text(*t) for t in BANNER_TEXT]
    return sign, banner


def fill(shape, polys):
    m = np.zeros(shape, "uint8")
    cv2.fillPoly(m, [np.round(np.array(p) * UP * 16).astype(np.int32) for p in polys], 1, lineType=cv2.LINE_8, shift=4)
    return m.astype(bool)


def levels(sliver_mm=SLIVER_MM, keyline_mm=KEYLINE_MM, min_gap_mm=0.0):
    g = cv2.imread(os.path.join(ROOT, "assets", "gck_airport_redraw.png"), cv2.IMREAD_GRAYSCALE)
    big = cv2.resize(g, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    big = cv2.GaussianBlur(big, (0, 0), 1.6)            # rounds off the pixel stair-steps only
    lvl = (big > 60).astype("uint8") + (big > 205).astype("uint8")
    poly = lambda pts: cv2.fillPoly(np.zeros(lvl.shape, "uint8"), [np.array(pts, np.int32) * UP], 1).astype(bool)
    # canopy ceiling: drop the thin plank lines so it is one flat mid tone with clean bright light fittings
    # no canopy shadow across the sign: the ceiling ends on one straight edge and the dark triangle below it goes light
    lvl[poly(CEILING_END) & (lvl == 0)] = 1
    lvl[poly(SIGN_SHADOW)] = 2
    ceiling = np.zeros(lvl.shape, bool)
    for pts in CEILINGS:
        ceiling |= poly(pts)
    kk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11 * UP + 1,) * 2)
    filled = cv2.morphologyEx((lvl == 1).astype("uint8"), cv2.MORPH_CLOSE, kk)
    lvl[ceiling & (filled == 1) & (lvl == 0)] = 1
    # light fittings: the small bright ovals in the ceiling, kept as solid shapes
    k5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5 * UP + 1,) * 2)
    bright = cv2.morphologyEx(((big > 150) & ceiling).astype("uint8"), cv2.MORPH_CLOSE, k5)
    n, lab, st, _ = cv2.connectedComponentsWithStats(bright, connectivity=8)
    lamps, glints = np.zeros(lvl.shape, "uint8"), np.zeros(lvl.shape, "uint8")
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if not (w < 80 * UP and h < 45 * UP and a > 60 * UP * UP):
            continue
        pad = 8 * UP
        sl = (slice(max(y - pad, 0), y + h + pad), slice(max(x - pad, 0), x + w + pad))
        comp = (lab[sl] == i).astype("uint8")
        rim = (cv2.dilate(comp, k5) == 1) & (comp == 0)
        if (big[sl][rim] < 90).mean() > 0.5:            # a real fitting has a drawn outline; a glint does not
            lamps[sl] |= comp
        else:
            glints[sl] |= comp
    lamps = cv2.morphologyEx(lamps, cv2.MORPH_CLOSE, kk)
    slope = cv2.erode(poly(CEILINGS[1]).astype("uint8"), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (16 * UP + 1,) * 2)) == 1
    lvl[slope] = 1                                      # drawn fittings out, plain ceiling
    lamps[slope] = 0
    flat = poly(CEILINGS[0]) | poly(CEILINGS[2])       # drawn fittings out everywhere: one sparse row only
    old = (lamps == 1) & flat
    grown = cv2.dilate(old.astype("uint8"), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19 * UP + 1,) * 2)) == 1
    lvl[(grown & flat & (lvl == 0)) | old] = 1
    lamps[flat] = 0
    for pts, (a, b, ang) in ((SLOPE_LAMPS, SLOPE_LAMP), (FLAT_LAMPS, FLAT_LAMP)):
        for x, y in pts:
            cv2.ellipse(lamps, (int(x * UP), int(y * UP)), (a * UP, b * UP), ang, 0, 360, 1, -1)
    lvl[(cv2.dilate(glints, kk) == 1) & ceiling & (lamps == 0)] = 1      # stray highlights: plain ceiling
    solid = cv2.morphologyEx((lvl >= 1).astype("uint8"), cv2.MORPH_CLOSE, kk) == 1
    # the sign panel goes solid light so its dark lettering stays readable (only the panel, not the ceiling above it)
    lvl[poly(SIGN) & (lvl == 1)] = 2
    x0, x1, y0, y1 = (v * UP for v in SIGN_BOX)
    lvl[y0:y1, x0:x1] = 2                               # old sign lettering out
    for box in BANNER_BOXES:
        x0, x1, y0, y1 = (v * UP for v in box)
        lvl[y0:y1, x0:x1] = 0                           # old banner lettering out
    ppm = lvl.shape[0] / SIZE_MM
    disc = lambda mm: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(mm * ppm) + 1,) * 2)
    white = (lvl == 2).astype("uint8")
    thin = white & (1 - cv2.morphologyEx(white, cv2.MORPH_OPEN, disc(MIN_LINE_MM / 2)))
    lvl[cv2.dilate(thin, disc(MIN_LINE_MM / 4)) == 1] = 2
    grey, white = (lvl == 1).astype("uint8"), (lvl == 2).astype("uint8")
    # grey slivers too narrow to hold hatching (stripes, gaps between lines) go dark: no moire, cleaner line work
    wide = cv2.morphologyEx(grey, cv2.MORPH_OPEN, disc(sliver_mm / 2))
    wide = cv2.dilate(wide, disc(sliver_mm / 4)) & grey
    # a thin dark keyline between hatched areas and solid light shapes keeps the light shapes crisp
    wide &= 1 - cv2.dilate(white, disc(keyline_mm))
    lvl[(grey == 1) & (wide == 0)] = 0
    # fittings last: solid light, slightly enlarged, one thin outline, flat ceiling right up to it
    lamps = cv2.dilate(lamps, disc(LAMP_GROW_MM)) == 1
    near = cv2.dilate(lamps.astype("uint8"), disc(LAMP_RING_MM + keyline_mm + 0.2)) == 1
    ring = (cv2.dilate(lamps.astype("uint8"), disc(LAMP_RING_MM)) == 1) & ~lamps
    lvl[near & ceiling & solid & (lvl == 0)] = 1
    lvl[ring] = 0
    lvl[lamps] = 2
    if min_gap_mm:      # dark lines between engraved areas: fatten hairlines so the burn does not close them up
        dark = (lvl == 0).astype("uint8")
        hair = dark & (1 - cv2.morphologyEx(dark, cv2.MORPH_OPEN, disc(min_gap_mm / 2)))
        lvl[(cv2.dilate(hair, disc(min_gap_mm / 4)) == 1) & ~near] = 0
    return lvl


def main():
    lvl = levels()
    n = lvl.shape[0]
    k = SIZE_MM / n
    yy, xx = np.mgrid[0:n, 0:n]
    period, width = HATCH_MM / k * 1.4142, LINE_MM / k * 1.4142
    hatch = ((xx + yy) % period) < width
    engrave = (lvl == 2) | ((lvl == 1) & hatch)
    # true vector lettering: on the light sign it punches out (even-odd), on the dark banners it adds
    sign, banner = lettering()
    text_d = "".join(d for d, _ in sign + banner)
    save("gck_airport_redraw.svg", [("engrave", "#000000", trace(engrave, k, min_mm=0.15, eps=1.0) + text_d)])
    sign_m = fill(lvl.shape, [p for _, ps in sign for p in ps])
    banner_m = fill(lvl.shape, [p for _, ps in banner for p in ps])
    lvl[sign_m] = 0; lvl[banner_m] = 2
    engrave = (engrave & ~sign_m) | banner_m
    px = 2400
    small = cv2.resize(lvl, (px, px), interpolation=cv2.INTER_NEAREST)
    dpi = px / (SIZE_MM / 25.4)
    Image.fromarray((255 - small.astype(int) * 255 // 2).astype("uint8")).save(
        os.path.join(OUT, "gck_airport_redraw_LASER.png"), dpi=(dpi, dpi))
    base, lit = np.array([50, 53, 56.0]), np.array([196, 198, 197.0])
    s12 = cv2.resize(lvl, (1200, 1200), interpolation=cv2.INTER_NEAREST)
    flat = (base + (lit - base) * np.array([0, 0.45, 1.0])[s12][..., None]).astype("uint8")
    full = simulate(engrave.astype("float32"))
    sim = cv2.resize(full, (1200, 1200), interpolation=cv2.INTER_AREA)
    sheet = np.full((1320, 2580, 3), (233, 228, 220), "uint8")
    sheet[60:1260, 60:1260] = flat; sheet[60:1260, 1320:2520] = sim
    Image.fromarray(sheet).save(os.path.join(ROOT, "previews", "gck_airport_redraw.png"))
    f = full.shape[0] / 1200
    Image.fromarray(full[int(430 * f):int(800 * f), int(660 * f):int(1190 * f)]).save(
        os.path.join(ROOT, "previews", "gck_airport_redraw_zoom.png"))


def tones():
    """No hatching: the mid tone is its own solid layer, to be engraved at lower power than the light layer."""
    lvl = levels(sliver_mm=0.3, keyline_mm=0.24, min_gap_mm=0.26)
    k = SIZE_MM / lvl.shape[0]
    sign, banner = lettering()
    text_d = "".join(d for d, _ in sign + banner)
    light = trace(lvl == 2, k, min_mm=0.15, eps=1.0) + text_d
    mid = trace(lvl == 1, k, min_mm=0.2, eps=1.0)
    save("gck_airport_tones.svg", [("mid-LOW-POWER", "#ff8000", mid), ("light-FULL-POWER", "#000000", light)])
    # separate files carry the same four tiny corner dots, so both import with an identical outline
    # and line up exactly when given the same position (or centre-aligned to each other)
    dots = "".join(f"M{x},{y}h0.3v0.3h-0.3Z" for x in (0, SIZE_MM - 0.3) for y in (0, SIZE_MM - 0.3))
    save("gck_airport_tones_light_only.svg", [("light-FULL-POWER", "#000000", light + dots)])
    save("gck_airport_tones_mid_only.svg", [("mid-LOW-POWER", "#ff8000", mid + dots)])
    lvl[fill(lvl.shape, [p for _, ps in sign for p in ps])] = 0
    lvl[fill(lvl.shape, [p for _, ps in banner for p in ps])] = 2
    # greyscale bitmap for xTool Studio's Grayscale mode: darker pixel = more power = lighter mark on slate
    px = 2400
    g = np.array([255, MID_GREY, 0], "uint8")[cv2.resize(lvl, (px, px), interpolation=cv2.INTER_NEAREST)]
    dpi = px / (SIZE_MM / 25.4)
    Image.fromarray(g).save(os.path.join(OUT, "gck_airport_tones_LASER.png"), dpi=(dpi, dpi))
    # test strip: ten patches from 10% to 100% black, 8 mm each, to find which grey gives the mid tone you want
    n, pp = 10, 200
    strip = np.full((pp + 40, n * pp + 40), 255, "uint8")
    for i in range(n):
        strip[20:20 + pp, 20 + i * pp + 10:20 + (i + 1) * pp - 10] = 255 - int(255 * (i + 1) / n)
    sd = pp / (8 / 25.4)
    Image.fromarray(strip).save(os.path.join(OUT, "grey_test_strip_LASER.png"), dpi=(sd, sd))
    small = cv2.resize(lvl, (1600, 1600), interpolation=cv2.INTER_AREA)
    base, lit = np.array([50, 53, 56.0]), np.array([196, 198, 197.0])
    flat = (base + (lit - base) * np.array([0, 0.42, 1.0])[small][..., None]).astype("uint8")
    sheet = np.full((1720, 1720, 3), (233, 228, 220), "uint8")
    sheet[60:1660, 60:1660] = flat
    Image.fromarray(sheet).save(os.path.join(ROOT, "previews", "gck_airport_tones.png"))
    one = np.where((small > 0)[..., None], np.array([150, 120, 85], "uint8"), np.array([190, 190, 190], "uint8"))
    Image.fromarray(one.astype("uint8")).save(os.path.join(ROOT, "previews", "gck_airport_tones_studio_style.png"))


if __name__ == "__main__":
    import sys
    if "tones" not in sys.argv:
        main()
    tones()
