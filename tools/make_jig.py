"""Drop-in jig for 4 x 4 inch (101.6 mm) square coasters on the xTool X1 (615 x 320 mm bed).

Cut the jig from any flat sheet (3 mm plywood, MDF or cardboard). Red = cut, blue = score.
Each pocket is the coaster size plus a little clearance, with a finger notch for lifting coasters out.
Usage: make_jig.py [coaster_mm] [clearance_mm] [wide_border_mm]
"""
import os
import sys
import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COASTER = float(sys.argv[1]) if len(sys.argv) > 1 else 101.6
CLEAR = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5      # total extra width of the pocket
WEB, NOTCH = 12.0, 7.0
BORDER = float(sys.argv[3]) if len(sys.argv) > 3 else 30.0   # outer margin of the wide versions
MARK = 8.0        # ArUco marker size, mm (4x4 dictionary, ids 0-3 clockwise from top-left)


def aruco(i, x, y):
    """Black cells of marker i as a path, top-left at x, y."""
    img = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), i, 6)
    c = MARK / 6
    return "".join(f"M{x + q * c:.3f},{y + r * c:.3f}h{c:.3f}v{c:.3f}h{-c:.3f}Z"
                   for r in range(6) for q in range(6) if img[r, q] == 0)


def jig(cols, rows, name, markers=False, border=WEB):
    s = COASTER + CLEAR
    w, h = cols * s + (cols - 1) * WEB + 2 * border, rows * s + (rows - 1) * WEB + 2 * border
    cut = [f"M0,0H{w:.2f}V{h:.2f}H0Z"]
    for r in range(rows):
        for c in range(cols):
            x, y = border + c * (s + WEB), border + r * (s + WEB)
            cx = x + s / 2
            cut.append(f"M{x:.2f},{y:.2f}H{cx - NOTCH:.2f}A{NOTCH},{NOTCH} 0 0 1 {cx + NOTCH:.2f},{y:.2f}"
                       f"H{x + s:.2f}V{y + s:.2f}H{x:.2f}Z")
    mark = "M3,3H9L3,9Z"                                         # corner mark: this corner goes top-left
    eng = ""
    if markers:
        o = (WEB - MARK) / 2
        pos = [(o, o), (w - o - MARK, o), (w - o - MARK, h - o - MARK), (o, h - o - MARK)]
        eng = '<g id="engrave" fill="#000000" stroke="none"><path d="' + "".join(aruco(i, x, y) for i, (x, y) in enumerate(pos)) + '"/></g>\n'
        mark = ""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.2f}mm" height="{h:.2f}mm" viewBox="0 0 {w:.2f} {h:.2f}">\n'
           f'<g id="score" fill="none" stroke="#0000ff" stroke-width="0.1"><path d="{mark}"/></g>\n{eng}'
           f'<g id="cut" fill="none" stroke="#ff0000" stroke-width="0.1"><path d="{"".join(cut)}"/></g>\n</svg>')
    open(os.path.join(ROOT, "jigs", name), "w").write(svg)
    print(f"{name:28s} {w:.1f} x {h:.1f} mm, {cols * rows} pockets of {s:.1f} mm")


if __name__ == "__main__":
    jig(5, 2, "coaster_4x4_jig_10up.svg")
    jig(2, 2, "coaster_4x4_jig_4up.svg")
    jig(1, 1, "coaster_4x4_jig_1up.svg")
    # wide-border versions: room around the pockets for the ArUco codes xTool Studio adds in jig mode
    jig(4, 2, "coaster_4x4_jig_8up_wide.svg", border=BORDER)
    jig(2, 2, "coaster_4x4_jig_4up_wide.svg", border=BORDER)
    jig(1, 1, "coaster_4x4_jig_1up_wide.svg", border=BORDER)
