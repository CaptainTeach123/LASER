"""Garden City Police badge for a slate coaster, from the mock-up (assets/gcpd_mockup.png).

The eagle, wings, rays, laurel and shield are traced from the mock-up and tidied for slate (solid shapes,
minimum line and gap widths). Everything regular is redrawn clean: the three rings, the stars, the banner
tabs and all the lettering (real type). The motto is re-set so HONOR sits on the centre line.

Outputs in coasters/garden_city_pd/:
  gcpd_slate.svg     one black engrave layer - the file to burn
  gcpd_LASER.png     the same thing as a bitmap (black = engrave), 2400 px
"""
import math
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from make_gck_vector import trace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "coasters", "garden_city_pd")
SIZE_MM, UP = 95.0, 4
X0, Y0, SIDE = 17, 6, 1200            # square crop of the mock-up, centred on the badge
MM = SIZE_MM / SIDE                   # mm per mock-up pixel; all measurements below are in crop pixels
C = (600.74, 600.42)                  # centre of the rings
RINGS = [(480, 502), (459, 469)]      # outer rings, full circles
INNER = (351.5, 364.5)                # inner ring
INNER_ARCS = (67.0, 98.0, 157.5)      # it runs from the top to the wings, then from the wings to the tail (degrees from the top)
BAND = (371, 454)                     # lettering band between the inner and thin rings
TEXT_R = (388, 438)                   # foot / head radii of the ring lettering
TOP_TEXT, TOP_SPAN = "GARDEN CITY, KS", 54.5       # half-angle the top line is spread over
MOTTO, MOTTO_TRACK, MOTTO_GAP = ("DUTY", "HONOR", "COURAGE"), -1.6, 9.2    # tracking in px, word gap in degrees
BULLET_R = 10.5
TABS = (375, 448, 58.5, 68.5)         # banner tabs: radii and angles either side of the top
STAR_R, STAR_IN = 18.0, 0.45
POLICE = ((605.5, 483.0), 1094.0, 86.0, 247.0)     # apex of the baseline, arc radius, cap height, half-width
SHIELD = (606, 800)                   # a point inside the shield
SHIELD_TEXT = [("est.", (565, 748, 646, 777)), ("1923", (551, 790, 662, 829))]
SERIF, CAP = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf", 0.655
T_LIGHT = 110
MIN_LINE_MM, MIN_GAP_MM = 0.30, 0.26


def glyph(n, ch, cap, x, y, angle):
    """One character, baseline centre at (x, y), cap height cap (all in output pixels), turned anticlockwise."""
    font = ImageFont.truetype(SERIF, int(round(cap / CAP)))
    sz = int(font.size * 2.4) | 1
    patch = Image.new("L", (sz, sz), 0)
    ImageDraw.Draw(patch).text((sz // 2, sz // 2), ch, font=font, fill=255, anchor="ms")
    patch = patch.rotate(angle, resample=Image.BICUBIC)
    full = Image.new("L", (n, n), 0)
    full.paste(patch, (int(round(x)) - sz // 2, int(round(y)) - sz // 2))
    return np.asarray(full) > 127


def width(text, cap, track):
    font = ImageFont.truetype(SERIF, int(round(cap / CAP)))
    return sum(font.getlength(ch) for ch in text) + track * (len(text) - 1)


def arc_text(n, text, centre, r, cap, mid, track, top=True):
    """Type on a circle. mid = angle of the middle of the text, degrees clockwise from straight up.
    top: feet towards the centre, reading clockwise. Otherwise heads towards the centre, reading anticlockwise."""
    font = ImageFont.truetype(SERIF, int(round(cap / CAP)))
    pos, m = -width(text, cap, track) / 2, np.zeros((n, n), bool)
    for ch in text:
        a = font.getlength(ch)
        ang = mid + math.degrees((pos + a / 2) / r) * (1 if top else -1)
        s, c = math.sin(math.radians(ang)), math.cos(math.radians(ang))
        m |= glyph(n, ch, cap, centre[0] + r * s, centre[1] - r * c, -ang if top else 180 - ang)
        pos += a + track
    return m


def fit_text(n, text, box):
    """Text stretched to fill box = (x0, y0, x1, y1) in output pixels."""
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    font = ImageFont.truetype(SERIF, int(round((y1 - y0) / CAP)))
    patch = Image.new("L", (font.size * (len(text) + 2), font.size * 3), 0)
    ImageDraw.Draw(patch).text((font.size, font.size * 2), text, font=font, fill=255, anchor="ls")
    patch = patch.crop(patch.getbbox()).resize((x1 - x0, y1 - y0), Image.LANCZOS)
    full = Image.new("L", (n, n), 0)
    full.paste(patch, (x0, y0))
    return np.asarray(full) > 127


def levels():
    g = cv2.imread(os.path.join(ROOT, "assets", "gcpd_mockup.png"), cv2.IMREAD_GRAYSCALE)
    g = g[Y0:Y0 + SIDE, X0:X0 + SIDE]
    n = SIDE * UP
    ppm = n / SIZE_MM
    U = float(UP)
    disc = lambda mm: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(int(round(mm * ppm)), 1) + 1,) * 2)
    up = lambda im: cv2.resize(im, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC).astype("float32")
    # solid: heavy denoise, plain threshold - used to find the stars, POLICE and the shield
    heavy = up(cv2.medianBlur(cv2.bilateralFilter(g, 9, 60, 5), 5))
    solid = (cv2.GaussianBlur(heavy, (0, 0), 1.0 * UP) > T_LIGHT).astype("uint8")
    solid = cv2.morphologyEx(solid, cv2.MORPH_CLOSE, disc(0.10))
    # light: gentle denoise, threshold relative to the surroundings - keeps the dark lines between the feathers
    soft = up(cv2.bilateralFilter(g, 7, 45, 4))
    fine = cv2.GaussianBlur(soft, (0, 0), 2.5)
    light = ((fine > 100) & (fine > cv2.GaussianBlur(soft, (0, 0), 24) * 0.85)).astype("uint8")

    yy, xx = np.mgrid[0:n, 0:n]
    dx, dy = xx / U - C[0], yy / U - C[1]
    rr = np.hypot(dx, dy)
    ang = np.degrees(np.arctan2(dx, -dy)) % 360                      # clockwise from straight up
    off = np.minimum(ang, 360 - ang)                                 # angle away from straight up

    def drop_small(mask, mm2):
        c, l, st_, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        keep = np.zeros(c, bool); keep[1:] = st_[1:, cv2.CC_STAT_AREA] >= mm2 * ppm * ppm
        return keep[l].astype("uint8")

    def filled(mask):
        out = np.zeros_like(mask)
        cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(out, cs, -1, 1, -1)
        return out

    ring_here = (off < INNER_ARCS[0]) | ((off > INNER_ARCS[1]) & (off < INNER_ARCS[2]))

    # --- traced part: wipe everything that gets redrawn ---
    wings = (off > TABS[3] + 2) & (off < 100)                        # the wings are the only tracing kept outside the inner ring
    light[(rr > BAND[0]) & ~wings] = 0
    light[rr > BAND[1]] = 0
    light[(rr > INNER[0] - 3) & (rr < INNER[1] + 3) & ring_here] = 0
    c, lab, st_, cen = cv2.connectedComponentsWithStats(solid, connectivity=8)
    X, Y, area = cen[:, 0] / U, cen[:, 1] / U, st_[:, cv2.CC_STAT_AREA] / U / U
    Rc = np.hypot(X - C[0], Y - C[1])
    stars = [i for i in range(1, c) if Y[i] < 395 and Rc[i] < 345 and 250 < area[i] < 800]
    assert len(stars) == 24, len(stars)
    police = [i for i in range(1, c) if 420 < Y[i] < 480 and abs(X[i] - 605) < 260 and area[i] > 1500]
    assert len(police) == 6, len(police)
    light[cv2.dilate(np.isin(lab, stars + police).astype("uint8"), disc(0.3)) == 1] = 0
    # shield lettering: every light bit lying inside the shield's dark interior
    dc, dl = cv2.connectedComponents(1 - solid, connectivity=4)
    inside = filled((dl == dl[int(SHIELD[1] * U), int(SHIELD[0] * U)]).astype("uint8"))
    assert inside.sum() < (200 * U) ** 2, "shield interior leaked"
    light[inside == 1] = 0

    # --- tidy the tracing for slate ---
    light = (cv2.GaussianBlur(light.astype("float32"), (0, 0), 0.10 * ppm) > 0.5).astype("uint8")
    light = drop_small(light, 0.10)
    light = 1 - drop_small(1 - light, 0.08)
    ribbon = (rr > INNER[1] + 2).astype("uint8")                      # the ribbon folds under the wings: solid, no stipple
    light |= (1 - drop_small(1 - light, 0.7)) & ribbon
    thin = light & (1 - cv2.morphologyEx(light, cv2.MORPH_OPEN, disc(MIN_LINE_MM / 2)))
    light |= cv2.dilate(thin, disc(MIN_LINE_MM / 4))
    dark = 1 - light
    hair = dark & (1 - cv2.morphologyEx(dark, cv2.MORPH_OPEN, disc(MIN_GAP_MM / 2)))
    light &= 1 - cv2.dilate(hair, disc(MIN_GAP_MM / 4))
    light = (cv2.GaussianBlur(light.astype("float32"), (0, 0), 0.07 * ppm) > 0.5).astype("uint8")

    # --- redrawn parts ---
    for r0, r1 in RINGS:
        light[(rr >= r0) & (rr <= r1)] = 1
    lap = 0.8                                                         # run on a touch into the traced ends: no seam
    light[(rr >= INNER[0]) & (rr <= INNER[1]) & ((off < INNER_ARCS[0] + lap) | ((off > INNER_ARCS[1] - lap) & (off < INNER_ARCS[2] + lap)))] = 1
    tabs = ((rr >= TABS[0]) & (rr <= TABS[1]) & (off >= TABS[2]) & (off <= TABS[3])).astype("uint8")

    for i in stars:
        pts = [(X[i] * U + (STAR_R if k % 2 == 0 else STAR_R * STAR_IN) * U * math.sin(k * math.pi / 5),
                Y[i] * U - (STAR_R if k % 2 == 0 else STAR_R * STAR_IN) * U * math.cos(k * math.pi / 5)) for k in range(10)]
        cv2.fillPoly(light, [np.round(pts).astype(np.int32)], 1)

    Cu, cap = (C[0] * U, C[1] * U), (TEXT_R[1] - TEXT_R[0]) * U
    r_top, r_bot = TEXT_R[0] * U, TEXT_R[1] * U
    track = (2 * math.radians(TOP_SPAN) * r_top - width(TOP_TEXT, cap, 0)) / (len(TOP_TEXT) - 1)
    light[arc_text(n, TOP_TEXT, Cu, r_top, cap, 0, track)] = 1
    # motto: HONOR on the centre line, the other two words the same gap either side, a bullet in each gap
    deg = lambda t: math.degrees(width(t, cap, MOTTO_TRACK * U) / r_bot)
    half = deg(MOTTO[1]) / 2
    light[arc_text(n, MOTTO[1], Cu, r_bot, cap, 180, MOTTO_TRACK * U, top=False)] = 1
    for word, side in ((MOTTO[0], 1), (MOTTO[2], -1)):                # DUTY to the left (angles past 180), COURAGE right
        mid = 180 + side * (half + MOTTO_GAP + deg(word) / 2)
        light[arc_text(n, word, Cu, r_bot, cap, mid, MOTTO_TRACK * U, top=False)] = 1
        b = math.radians(180 + side * (half + MOTTO_GAP / 2))
        rb = (TEXT_R[0] + TEXT_R[1]) / 2 * U
        cv2.circle(light, (int(round(Cu[0] + rb * math.sin(b))), int(round(Cu[1] - rb * math.cos(b)))), int(BULLET_R * U), 1, -1)
        print(f"{word}: ends {mid + side * deg(word) / 2:.1f} deg")

    (px, py), pr, pcap, phalf = POLICE
    pc = (px * U, (py + pr) * U)
    ptrack = (2 * phalf * U - width("POLICE", pcap * U, 0)) / 5
    light[arc_text(n, "POLICE", pc, pr * U, pcap * U, 0, ptrack)] = 1
    for text, box in SHIELD_TEXT:
        light[fit_text(n, text, [v * U for v in box])] = 1

    return light | tabs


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

    save("gcpd_slate.svg", [("engrave", "#000000", trace(lvl == 1, k, min_mm=0.15, eps=1.0))])

    px = 2400
    small = cv2.resize(lvl, (px, px), interpolation=cv2.INTER_NEAREST)
    dpi = px / (SIZE_MM / 25.4)
    Image.fromarray(np.where(small > 0, 0, 255).astype("uint8")).save(os.path.join(OUT, "gcpd_LASER.png"), dpi=(dpi, dpi))

    base, lit = np.array([50, 53, 56.0]), np.array([196, 198, 197.0])
    s = cv2.resize((lvl * 255).astype("uint8"), (1200, 1200), interpolation=cv2.INTER_AREA) / 255.0
    Image.fromarray((base + (lit - base) * s[..., None]).astype("uint8")).save(os.path.join(ROOT, "previews", "gcpd_slate.png"))
    Image.fromarray(np.where(small > 0, 0, 255).astype("uint8")).resize((1600, 1600), Image.LANCZOS).save(
        os.path.join(ROOT, "previews", "gcpd_slate_zoom.png"))


if __name__ == "__main__":
    main()
