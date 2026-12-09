"""d8_lines.py : lines plan of the Azores Express on one A3 sheet (hull form, with the hydrostatics check).

    python d8_ship.py        first (d8_layout.json)
    python d8_3d.py          first, for the check against the 3D mesh (3d/d8_mesh_hydrostatics.json)
    python d8_lines.py       writes LINES_plan.dxf/.pdf/.png

Sheer plan with buttocks and half-breadth plan at 1:500, body plan at 1:150: stations 0 to 20 of L_BP (and the
half stations at the ends), waterlines 1 m apart up to the deck plus the design waterline, buttocks 2 m apart.
The hull is the program's (make_hull.py: the KCS parent by Lackenby to the ship's C_B and LCB, then scaled).
"""
import csv
import json
import os

import numpy as np
from skimage.measure import find_contours

import d8_ship
from d8_sheet import Sheet, View
from make_hull import hull_y

HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(HERE, "d8_layout.json")))
L, B, D, T = A["L"], A["B"], A["D"], A["T"]

STATIONS = [0, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 18.5, 19, 19.5, 20]
WATERLINES = [0.5, 1, 2, 3, 4, 5, 6, T, 8, 9, 10, 11, 12, 13, 14]
BUTTOCKS = [2, 4, 6, 8, 10, 12]


def station_x(s):
    return s * L / 20


def sheer_plan(s, hull):
    v = View(s, origin=(24.0, 236.0), scale=500)
    v.title(-4.0, D + 5.0, "SHEER PLAN (buttocks)")
    v.line(A["lines"]["profile"], "HULL", closed=True)
    for st in STATIONS:
        if st == int(st):
            x = station_x(st)
            v.line([(x, 0), (x, D)], "GRID")
            v.text(x, -1.6, f"{st:g}", 1.4)
    for z in WATERLINES:
        v.line([(A["x_min"], z), (A["x_max"], z)], "WATERLINE" if z == T else "GRID")
    # buttocks: where the half-breadth equals y_b, a contour of the offsets in (x, z)
    xs = np.arange(A["x_min"] - 0.5, A["x_max"] + 0.5, 0.2)
    zs = np.arange(0.0, D + 1e-9, 0.05)
    Y = hull_y(hull, *np.meshgrid(xs, zs, indexing="ij"))
    for yb in BUTTOCKS:
        for c in find_contours(Y, yb):
            pts = [(float(np.interp(i, range(len(xs)), xs)), float(np.interp(j, range(len(zs)), zs))) for i, j in c]
            if len(pts) > 5:
                v.line(pts, "LINES")
    v.text(A["x_max"] + 1.0, T, f"DWL {T:.2f}", 1.4, "ML")
    v.text(A["x_max"] + 1.0, D, f"deck {D:.2f}", 1.4, "ML")
    return v


def half_breadth_plan(s, hull):
    v = View(s, origin=(24.0, 178.0), scale=500)
    v.title(-4.0, 13.54 + 6.0, "HALF-BREADTH PLAN (waterlines)")
    xs = np.arange(A["x_min"], A["x_max"] + 0.01, 0.2)
    for z in WATERLINES + [D]:
        y = hull_y(hull, xs, np.full_like(xs, z))
        pts = [(float(x), float(yy)) for x, yy in zip(xs, y) if yy > 0.005]
        layer = "HULL" if z == D else ("WATERLINE" if z == T else "LINES")
        v.line(pts, layer)
    v.line([(A["x_min"] - 1.0, 0.0), (A["x_max"] + 1.0, 0.0)], "CENTRELINE")
    for st in STATIONS:
        if st == int(st):
            x = station_x(st)
            v.line([(x, 0), (x, B / 2)], "GRID")
            v.text(x, -1.6, f"{st:g}", 1.4)
    for yb in BUTTOCKS:
        v.line([(A["x_min"], yb), (A["x_max"], yb)], "GRID")
        v.text(A["x_min"] - 0.6, yb, f"B{yb:g}", 1.3, "MR")
    v.text(A["x_max"] + 1.0, 0.0, "CL", 1.4, "ML")
    return v


def body_plan(s, hull):
    v = View(s, origin=(133.0, 24.0), scale=150, axes="yz")
    v.title(-B / 2 - 2.0, D + 5.2, "BODY PLAN  (aft body left, fore body right)")
    zs = np.linspace(0.0, D, 150)
    tops = {-1: [], 1: []}
    for st in STATIONS:
        x = station_x(st)
        y = hull_y(hull, np.full_like(zs, x), zs)
        sgn = -1 if st < 10 else 1
        pts = [(sgn * float(yy), float(z)) for yy, z in zip(y, zs) if yy > 0.005]
        if st == 10:                                   # midship: both halves
            v.line([(-p[0], p[1]) for p in pts], "HULL")
            v.line(pts, "HULL")
            continue
        if len(pts) > 1:
            v.line(pts, "LINES")
            tops[sgn].append((st, pts))
    # station numbers at the lower end of each section: on the flat of bottom the ends are spread along the base
    # line, below it; a section that starts higher up (stern, bulb) gets its number beside its lowest point
    # where two numbers would touch on the base line, the second goes to the top end of its section (fore body,
    # where the sections spread at the deck) or beside the section 4.5 m up (aft body)
    placed = []
    for sgn, items in tops.items():
        for st, pts in sorted(items, key=lambda t: abs(t[1][0][0]), reverse=True):
            y, z = pts[0]
            if z >= 0.2:
                v.text(y + sgn * 0.35, z - 0.2, f"{st:g}", 1.3, "TL" if sgn > 0 else "TR")
            elif all(abs(y - q) > 0.5 for q in placed):
                v.text(y, -0.9, f"{st:g}", 1.3, "TC")
                placed.append(y)
            elif sgn > 0:
                yt, zt = pts[-1]
                v.text(yt, zt + 0.6, f"{st:g}", 1.3, "BC")
            else:
                yt, zt = min(pts, key=lambda p_: abs(p_[1] - 4.5))
                v.text(yt + 0.3, zt, f"{st:g}", 1.3, "ML")
    for z in WATERLINES:
        v.line([(-B / 2 - 0.5, z), (B / 2 + 0.5, z)], "WATERLINE" if z == T else "GRID")
        v.text(B / 2 + 1.0, z, f"{z:.2f}" if z == T else f"{z:g}", 1.2, "ML")
    for yb in BUTTOCKS:
        for sgn in (-1, 1):
            v.line([(sgn * yb, 0.0), (sgn * yb, D)], "GRID")
    v.line([(0.0, -0.8), (0.0, D + 1.2)], "CENTRELINE")
    v.line([(-B / 2, D), (B / 2, D)], "DECK")
    v.hdim(-B / 2, B / 2, at=-3.4, ref=0.0, text=f"B = {B:.2f}")
    v.vdim(0.0, D, at=-B / 2 - 3.5, ref=-B / 2)
    v.vdim(0.0, T, at=-B / 2 - 1.8, ref=-B / 2)
    return v


def hydro_table(s, x, y_top):
    prog = {}
    with open(os.path.join(HERE, "..", "program", "results", "D8_hydrostatics.csv")) as f:
        for r in csv.DictReader(f):
            prog[r["quantity"]] = r
    mesh = json.load(open(os.path.join(HERE, "3d", "d8_mesh_hydrostatics.json")))
    g = lambda k, col="hull": float(prog[k][col]) if prog[k][col] else None          # noqa: E731
    rows = [["at T = %.2f m" % T, "design", "hull", "3D mesh", "diff."]]

    def row(name, d, h, m, fmt="{:.3f}"):
        diff = f"{(m - h) / h * 100:+.2f} %" if h else ""
        rows.append([name, fmt.format(d) if d is not None else "-", fmt.format(h), fmt.format(m), diff])

    row("Displacement, t", g("displacement [t]", "design"), g("displacement [t]"), mesh["Delta"], "{:,.0f}")
    row("C_B", g("C_B", "design"), g("C_B"), mesh["C_B"], "{:.4f}")
    row("LCB, % L from L/2", g("LCB [% L, + fwd]", "design"), g("LCB [% L, + fwd]"), mesh["LCB_pct"], "{:+.2f}")
    row("KB, m", g("KB [m]", "design"), g("KB [m]"), mesh["KB"])
    row("BM, m", g("BM [m]", "design"), g("BM [m]"), mesh["BM"])
    row("C_WP", None, g("C_WP"), mesh["C_WP"], "{:.4f}")
    row("LCF, % L from L/2", None, g("LCF"), mesh["LCF_pct"], "{:+.2f}")
    row("TPC, t/cm", None, g("TPC"), mesh["TPC"], "{:.2f}")
    rows.append(["C_M / C_P", "-", f"{g('C_M'):.3f} / {g('C_P'):.3f}", "", ""])
    rows.append(["MCT 1 cm, t m", "-", f"{g('MCT'):.1f}", "", ""])
    s.text(x, y_top + 2.6, "HYDROSTATICS CHECK AT THE DESIGN DRAUGHT", 2.2, "BL")
    y = s.table(x, y_top, rows, [34, 18, 18, 18, 16], h=1.7, row_h=3.6, right=(1, 2, 3, 4))
    notes = ["design: values the ship was closed with (Stage 3, Stage 4 formulas)",
             "hull: integrated on the offsets by the program (make_hull)",
             "3D mesh: closed 3D hull below the DWL (3d/hull.stl)",
             "Displacement and TPC with 1.030 t/m3, as the program"]
    for i, n in enumerate(notes):
        s.text(x, y - 2.8 - 3.0 * i, n, 1.5, "BL")


def particulars(s, x, y_top):
    p = A["particulars"]
    rows = [["MAIN DIMENSIONS", ""], ["Length overall", f"{p['L_OA']:.2f} m"], ["Length b.p.", f"{p['L_BP']:.2f} m"],
            ["Breadth, moulded", f"{p['B']:.3f} m"], ["Depth, main deck", f"{p['D']:.3f} m"],
            ["Draught, design", f"{p['T']:.3f} m"], ["Block coefficient", f"{p['C_B']:.4f}"],
            ["Station spacing", f"{L / 20:.2f} m"]]
    s.table(x, y_top, rows, [30, 22], h=1.7, row_h=3.6)


def main():
    ship, hull, fb = d8_ship.ship_of_record()
    s = Sheet("A3")
    sheer_plan(s, hull)
    half_breadth_plan(s, hull)
    body_plan(s, hull)
    hydro_table(s, 238.0, 150.0)
    particulars(s, 348.0, 150.0)
    s.text(238.0, 90.0, "Lines in metres. Stations 0 (AP) to 20 (FP), half stations at the ends.", 1.5, "BL")
    s.text(238.0, 86.6, "Buttocks B2 to B12 every 2 m. Waterlines every 1 m and the DWL.", 1.5, "BL")
    s.text(238.0, 83.2, "Hull form from the KCS parent (Lackenby shift to C_B and LCB, then scaled", 1.5, "BL")
    s.text(238.0, 79.8, "to L, B, T, D).", 1.5, "BL")
    s.title_block(250.0, 10.0, 160.0, [
        [("Ship", f"AZORES EXPRESS   {A['particulars']['TEU']:,} TEU dual-fuel LNG container feeder", 1.0)],
        [("Drawing", "LINES PLAN (hull form)", 0.62), ("Drawing no.", "STU-D8.3 / D8.1", 0.38)],
        [("Contents", "Sheer plan, half-breadth plan, body plan, hydrostatics check", 1.0)],
        [("Scale (A3)", "1:500 / 1:150", 0.3), ("Sheet", "1 of 1", 0.2), ("Date", "09 Dec 2026", 0.25),
         ("Rev.", "0", 0.25)],
        [("Ship and Ocean Systems Design 2026, IST", "Group 8", 1.0)]])
    s.save(os.path.join(HERE, "LINES_plan"))
    print("LINES_plan written (.dxf, .pdf, .png)")


if __name__ == "__main__":
    main()
