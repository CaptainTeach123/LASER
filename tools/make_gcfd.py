"""Garden City Fire Department badge for a slate coaster, traced from the mock-up (assets/gcfd_mockup.png).

Same recipe as the airport coaster: threshold into dark / mid / light, clean up for slate
(no hatching, solid shapes, minimum line and gap widths), then trace to vectors.

Outputs in coasters/garden_city_fd/:
  gcfd_slate.svg          one black engrave layer (light parts only) - the safe single-pass file
  gcfd_tones_LASER.png    greyscale bitmap: black = full power, grey = mid tone inside the cross arms
  gcfd_light_only.svg / gcfd_mid_only.svg   the two tones as separate passes, corner dots for alignment
"""
import os
import cv2
import numpy as np
from PIL import Image
from make_gck_vector import trace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "coasters", "garden_city_fd")
SIZE_MM, UP = 95.0, 4
CX, CY, HALF = 627, 610, 600          # square crop of the mock-up, centred on the badge
BADGE = (627 - 27, 660 - 10)          # badge centre inside the crop (px)
ARM_R = (150, 340)                    # arm panels sit this far from the centre (px)
AXE_LINE_MM, AXE_GAP_MM = 0.42, 0.32
T_LIGHT, T_MID = 115, 47
MIN_LINE_MM, MIN_GAP_MM, KEY_MM = 0.30, 0.26, 0.24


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
    inside = [i for i in range(1, c) if st_[i, 0] < bx < st_[i, 0] + st_[i, 2] and st_[i, 1] < by < st_[i, 1] + st_[i, 3]]
    cross = filled((l == max(inside, key=lambda i: st_[i, 2] * st_[i, 3])).astype("uint8"))

    # the axes are redrawn clean: solid silhouette -> light outline, dark gap, solid light inside (no mottled shading)
    zone = 1 - cv2.dilate(cross, disc(0.3))
    sil = ((soft > 80).astype("uint8")) & zone
    sil = filled(cv2.morphologyEx(sil, cv2.MORPH_CLOSE, disc(0.3)))
    sil = drop_small(cv2.morphologyEx(sil, cv2.MORPH_OPEN, disc(0.3)), 2.0) & zone
    axes = (sil & (1 - cv2.erode(sil, disc(AXE_LINE_MM)))) | cv2.erode(sil, disc(AXE_LINE_MM + AXE_GAP_MM))
    light = (light & cv2.dilate(cross, disc(0.05))) | axes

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

    # mid tone fills each arm panel flat, with a dark keyline to anything light
    arms &= 1 - cv2.dilate(light, disc(KEY_MM))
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
