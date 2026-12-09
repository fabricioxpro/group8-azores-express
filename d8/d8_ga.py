"""d8_ga.py : general arrangement of the Azores Express, two A3 sheets (DXF to edit, PDF and PNG to print).

    python d8_ship.py        first, if the program or the arrangement changed (writes d8_layout.json)
    python d8_ga.py          writes GA_sheet1.dxf/.pdf/.png and GA_sheet2.dxf/.pdf/.png in this folder

Sheet 1: profile and main deck 1:500, midship section 1:300, cargo configuration, main particulars.
Sheet 2: detail A, LNG storage aft (tank, tank connection space, bunkering stations, vent mast) 1:250;
         detail B, forward superstructure with the bridge sight line 1:250; the rule checks.
Everything is drawn from d8_layout.json, in ship metres; d8_sheet.View puts it on the paper at the view's scale.
"""
import json
import os
from collections import defaultdict
from math import cos, radians, sin, sqrt

from d8_sheet import Sheet, View

HERE = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(os.path.join(HERE, "d8_layout.json")))

L, B, D, T = A["L"], A["B"], A["D"], A["T"]
P = A["particulars"]
SLOTS = A["slots"]

# a few colours for the light fills (RGB)
WATER = (222, 235, 247)
LNG_FILL = (253, 224, 196)
HOUSE = (235, 235, 235)


def fmt(v, d=2):
    return f"{v:,.{d}f}"


# ==== pieces drawn in more than one view ==============================================================================
def hull_profile(v):
    v.line(A["lines"]["profile"], "HULL", closed=True)


def bulkhead_bottom(x):
    """Height of the hull bottom at x (for bulkheads drawn from the shell up)."""
    best = min(A["lines"]["bottom"], key=lambda p: abs(p[0] - x))
    return best[1]


def stem_x(z):
    """Foremost x of the hull outline at the height z."""
    near = [x for x, zz in A["lines"]["profile"] if abs(zz - z) < 0.06]
    return max(near)


def hatch_half_width(k):
    """Half-width of the hatch of 40 ft hold k (from aft): the outermost row in it plus the cell-guide gap."""
    xa, xf = A["x0"] + 2 * A["bay"] * k, A["x0"] + 2 * A["bay"] * (k + 1)
    ys = [abs(c["y"]) for c in SLOTS if c["where"] == "hold" and xa < c["x"] < xf]
    return max(ys) + A["b_c"] / 2 + 0.15


def forecastle_and_bulwark(v):
    fc = A["fc"]
    xs_d, xs_f, xs_b = A["x_stem_deck"], A["x_stem_fc"], A["x_stem_bulwark"]
    v.line([(fc["xa"], D), (fc["xa"], fc["top"]), (xs_f, fc["top"])], "DECK")
    v.line([(xs_d, D), (xs_b, fc["top"] + fc["bulwark"])], "HULL")
    v.line([(A["deckhouse"]["xf"], fc["top"] + fc["bulwark"]), (xs_b, fc["top"] + fc["bulwark"])], "DECK")


def deckhouse_side(v, labels=True):
    dh = A["deckhouse"]
    v.fill([(dh["xa"], dh["z0"]), (dh["xf"], dh["z0"]), (dh["xf"], dh["top"]), (dh["xa"], dh["top"])], HOUSE)
    v.rect(dh["xa"], dh["z0"], dh["xf"], dh["top"], "DECKHOUSE")
    names = ["A deck", "B deck", "C deck", "D deck", "Wheelhouse"]
    for i in range(1, dh["n"]):
        z = dh["z0"] + i * dh["layer"]
        v.line([(dh["xa"], z), (dh["xf"], z)], "DECKHOUSE")
    if labels:
        for i in range(dh["n"]):
            z = dh["z0"] + (i + 0.5) * dh["layer"]
            v.text((dh["xa"] + dh["xf"]) / 2 - 1.0, z, names[i], 1.4)
    # wheelhouse windows and the mast
    zw = dh["wheelhouse_floor"]
    v.rect(dh["xf"] - 0.15, zw + 1.0, dh["xf"], zw + 2.2, "DECKHOUSE")
    xm = dh["xf"] - 4.0
    v.line([(xm, dh["top"]), (xm, A["mast_top"])], "DECKHOUSE")
    v.line([(xm - 1.2, A["mast_top"] - 1.5), (xm + 1.2, A["mast_top"] - 1.5)], "DECKHOUSE")


def lng_side(v, labels=True):
    """LNG tank (a circle in profile: the cylinder lies athwartships), saddles, TCS, vent mast, bunkering station."""
    t, tcs, vm = A["tank"], A["tcs"], A["vent"]
    r = t["diameter"] / 2
    v.circle(t["x"], t["z"], r, "LNG")
    for dx in (-1.6, 1.6):                      # the saddle seen end-on, under the tank
        zc = t["z"] - sqrt(r * r - dx * dx)
        v.line([(t["x"] + dx - 0.25, D), (t["x"] + dx - 0.25, zc + 0.05), (t["x"] + dx + 0.25, zc - 0.05),
                (t["x"] + dx + 0.25, D)], "LNG")
    v.fill([(tcs["x"] - tcs["along"] / 2, tcs["z0"]), (tcs["x"] + tcs["along"] / 2, tcs["z0"]),
            (tcs["x"] + tcs["along"] / 2, tcs["z1"]), (tcs["x"] - tcs["along"] / 2, tcs["z1"])], LNG_FILL)
    v.rect(tcs["x"] - tcs["along"] / 2, tcs["z0"], tcs["x"] + tcs["along"] / 2, tcs["z1"], "LNG")
    v.line([(vm["x"], vm["z0"]), (vm["x"], vm["z1"])], "LNG")
    v.line([(vm["x"] - 0.35, vm["z1"]), (vm["x"] + 0.35, vm["z1"])], "LNG")
    v.line([(vm["x"] - 0.25, vm["z1"] + 0.4), (vm["x"] + 0.25, vm["z1"] + 0.4)], "LNG")      # rain cap
    bs = A["bunker"][1]
    v.rect(bs["xa"], D, bs["xf"], D + 1.2, "LNG")                    # manifold frame and drip tray
    if labels:
        v.label(t["x"] - 6.5, t["z"] + 4.5, "LNG tank", to=(t["x"] - r * 0.7, t["z"] + r * 0.7), align="MR")


def casing_side(v):
    c = A["casing"]
    pts = [(c["xa"], D), (c["xf"], D), (c["xf"], c["z1"] - 2.0), (c["xf"] - 0.8, c["z1"]),
           (c["xa"] + 1.0, c["z1"]), (c["xa"], c["z1"] - 2.0)]
    v.line(pts, "DECKHOUSE", closed=True)
    for z in (D + 1.0, D + 1.6, D + 2.2):                             # air intake louvres, aft face
        v.line([(c["xa"] - 0.4, z), (c["xa"], z + 0.3)], "DECKHOUSE")


def propeller_and_rudder(v):
    pr = A["prop"]
    R = pr["D"] / 2
    v.line([(pr["x"], pr["z"] - R), (pr["x"] + 0.35, pr["z"] - R * 0.4), (pr["x"] + 0.35, pr["z"] + R * 0.4),
            (pr["x"], pr["z"] + R), (pr["x"] - 0.35, pr["z"] + R * 0.4), (pr["x"] - 0.35, pr["z"] - R * 0.4)],
           "STRUCTURE", closed=True)
    v.rect(pr["x"] - 0.6, pr["z"] - 0.45, pr["x"] + 0.6, pr["z"] + 0.45, "STRUCTURE")
    z_top = bulkhead_bottom(0.0)
    v.line([(1.2, 0.5), (1.2, z_top), (-2.3, z_top), (-2.3, 0.5)], "STRUCTURE", closed=True)
    v.line([(0.0, 0.2), (0.0, z_top + 1.5)], "CENTRELINE")
    v.line([(pr["x"], pr["z"]), (10.0, pr["z"])], "CENTRELINE")        # shaft line to the main engine


# ==== SHEET 1 =========================================================================================================
def profile(s):
    v = View(s, origin=(21.0, 211.0), scale=500)
    v.title(-4.0, 33.0, "PROFILE")
    hull_profile(v)
    forecastle_and_bulwark(v)
    # double bottom, peaks, flats
    v.line([(4.0, A["h_DB"]), (A["x_cargo_end"], A["h_DB"])], "STRUCTURE")
    v.line([(A["x_cargo_end"], A["z_fp_top"]), (stem_x(A["z_fp_top"]), A["z_fp_top"])], "STRUCTURE")
    v.line([(A["x_min"], A["z_steer"]), (4.0, A["z_steer"])], "STRUCTURE")
    for b in A["bulkheads"]:
        if b["kind"] == "WT":
            v.line([(b["x"], bulkhead_bottom(b["x"])), (b["x"], D)], "BHD_WT")
        else:
            v.line([(b["x"], A["h_DB"]), (b["x"], D)], "BHD_SUPPORT")
    # containers on the centreline row (or the row next to it where the bay has an even number of rows)
    seen = set()
    for c in SLOTS:
        key = (c["where"], c["bay"], c["tier"])
        if key in seen:
            continue
        seen.add(key)
        layer = "CONT_HOLD" if c["where"] == "hold" else "CONT_DECK"
        v.rect(c["x"] - A["l_c"] / 2, c["z"], c["x"] + A["l_c"] / 2, c["z"] + A["h_c"], layer)
    # hatch coamings and covers over each 40 ft hold; the container platform over the engine room
    for k in range(A["n_B"] // 2):
        xa = A["x0"] + 2 * A["bay"] * k + A["t_BH"] / 2
        xf = A["x0"] + 2 * A["bay"] * (k + 1) - A["t_BH"] / 2
        v.rect(xa, D, xf, D + A["h_CO"], "HATCH")
        v.rect(xa - 0.2, D + A["h_CO"], xf + 0.2, A["z_hatch"], "HATCH")
    xp = A["x0"] - A["bay"]
    v.rect(xp, D, A["x0"] - 0.1, A["z_hatch"], "HATCH")
    # aft end: LNG, casing, propeller; engine room; forward: deckhouse, thruster
    lng_side(v, labels=False)
    casing_side(v)
    propeller_and_rudder(v)
    v.rect(9.0, A["h_DB"] + 0.6, 17.0, 11.5, "MACHINERY")
    v.text(13.0, 7.5, "M/E", 1.6)
    deckhouse_side(v, labels=False)
    th = A["thruster"]
    v.circle(th["x"], th["z"], th["D"] / 2, "STRUCTURE")
    # waterline, AP, FP, midship
    v.line([(A["x_min"] - 1.0, T), (A["x_max"] + 2.0, T)], "WATERLINE")
    v.text(A["x_max"] + 0.6, T + 0.8, "DWL", 1.4, "ML")
    for x, name in ((0.0, "AP"), (L, "FP"), (L / 2, "L/2")):
        v.line([(x, -1.0), (x, 0.0)], "SHEET_THIN")
        v.text(x, -1.6, name, 1.4)
    # sight line ahead (design draught)
    sl = A["checks"]["sight"][0]
    e = A["eye"]
    x_end = 193.0                                  # the sheet ends here; the line meets the sea far ahead
    v.line([(e["x"], e["z"]), (x_end, e["z"] + sl["slope"] * (x_end - e["x"]))], "SIGHT_LINE")
    v.circle(e["x"], e["z"], 0.35, "SIGHT_LINE")
    # compartment names over the deck stack, and the spaces under the deck
    z_lab = A["z_hatch"] + A["n_TD"] * (A["h_c"] + A["gap"]) + 1.6
    for h in A["holds"]:
        v.text((h["xa"] + h["xf"]) / 2, z_lab, f"HOLD {h['no']}", 1.7)
    v.text(-1.5, 7.7, "APT", 1.3)
    v.text(17.5, 13.3, "ENGINE ROOM", 1.4)
    v.text((A["x_cargo_end"] + A["x_collision"]) / 2, 4.0, "DT", 1.3)
    v.text(179.0, 5.4, "FPT", 1.3)
    v.label(3.5, 31.5, "Funnel", to=(4.0, A["casing"]["z1"]), align="ML", h=1.5)
    v.label(13.5, 31.5, "Vent mast", to=(A["vent"]["x"], A["vent"]["z1"] - 1.0), align="ML", h=1.5)
    v.label(150.0, 31.5, "Deckhouse on forecastle", to=(A["deckhouse"]["xa"], A["deckhouse"]["top"] - 2.0),
            align="MR", h=1.5)
    v.label(172.0, 35.0, f"Sight line: sea hidden {sl['blind']:.0f} m ahead of the bow",
            to=(186.0, e["z"] + sl["slope"] * 9.2), align="MR", h=1.5)
    # dimensions: compartments, L_BP, L_OA (below the keel); heights at the stern and the bow
    wt = sorted(b["x"] for b in A["bulkheads"] if b["kind"] == "WT")
    chain = [0.0] + wt + [L]
    for a, b_ in zip(chain[:-1], chain[1:]):
        v.hdim(a, b_, at=-4.4, ref=0.0, b1=bulkhead_bottom(a) if a > 0 else 0.0,
               b2=bulkhead_bottom(b_) if b_ < L else 0.0)
    v.hdim(0.0, L, at=-8.2, ref=-1.0, text=f"L_BP = {L:.2f}")
    v.hdim(A["x_min"], A["x_max"], at=-12.0, ref=-1.0, text=f"L_OA = {P['L_OA']:.2f}",
           b1=D - 0.5, b2=3.0)
    dh = A["deckhouse"]
    v.vdim(D, dh["z0"], at=190.5, ref=A["x_stem_deck"])
    v.vdim(dh["z0"], dh["wheelhouse_floor"], at=190.5, ref=dh["xf"])
    v.vdim(dh["wheelhouse_floor"], e["z"], at=190.5, ref=e["x"], text=f"eye {e['z'] - dh['wheelhouse_floor']:.2f}")
    return v



def main_deck(s):
    v = View(s, origin=(21.0, 149.0), scale=500, flip_y=True)
    v.title(-4.0, -15.2, "MAIN DECK  (port side up)")
    de = A["lines"]["deck_edge"]
    x_fc = A["fc"]["xa"]
    stb = [(x, y) for x, y in de if x <= x_fc]                    # forward of this the forecastle covers the deck
    v.line([(x, -y) for x, y in reversed(stb)] + stb, "HULL")
    v.line([stb[0], (stb[0][0], -stb[0][1])], "HULL")             # transom
    v.line([(A["x_min"] - 1.0, 0.0), (A["x_max"] + 1.0, 0.0)], "CENTRELINE")
    # hatch coamings (under the deck containers), bulkheads at deck level
    for k in range(A["n_B"] // 2):
        xa = A["x0"] + 2 * A["bay"] * k + A["t_BH"] / 2
        xf = A["x0"] + 2 * A["bay"] * (k + 1) - A["t_BH"] / 2
        yh = hatch_half_width(k)
        v.rect(xa, -yh, xf, yh, "HATCH")
    for b in A["bulkheads"]:
        half = max(y for x, y in de if abs(x - b["x"]) < 0.2)
        v.line([(b["x"], -half), (b["x"], half)], "BHD_WT" if b["kind"] == "WT" else "BHD_SUPPORT")
    # deck containers, as seen from above (each bay and row once)
    seen = set()
    bays = {}
    for c in SLOTS:
        if c["where"] != "deck":
            continue
        bays[c["bay"]] = c["x"]
        if (c["bay"], c["row"]) in seen:
            continue
        seen.add((c["bay"], c["row"]))
        v.rect(c["x"] - A["l_c"] / 2, c["y"] - A["b_c"] / 2, c["x"] + A["l_c"] / 2, c["y"] + A["b_c"] / 2,
               "CONT_DECK")
    for bay, x in bays.items():                          # 20 ft bay numbers along the starboard side
        v.text(x, B / 2 + 1.8, bay, 1.5)
    t = A["tank"]
    v.text(t["x"], B / 2 + 1.8, "(LNG)", 1.3)
    v.text(A["x0"] - 18.0, B / 2 + 1.8, "Bay", 1.5)
    # LNG area (detail A on sheet 2), casing, deckhouse
    lng_plan(v, labels=False)
    c = A["casing"]
    v.rect(c["xa"], -c["half_b"], c["xf"], c["half_b"], "DECKHOUSE")
    deckhouse_plan(v)
    v.text((A["deckhouse"]["xa"] + A["deckhouse"]["xf"]) / 2, -B / 2 - 1.6, "bridge wings", 1.3)
    v.text(c["xa"] + 3.2, 0.0, "casing", 1.2)
    # breadth
    v.vdim(-B / 2, B / 2, at=189.6, ref=L / 2, text=f"B = {B:.2f}")
    return v


def deckhouse_plan(v, label=True):
    """Forecastle deck edge, the deckhouse footprint (it follows the forecastle side) and the bridge wings."""
    fe = A["fc"]["edge"]
    v.line([(x, -y) for x, y in fe] + [(x, y) for x, y in reversed(fe)], "DECK", closed=True)
    dh = A["deckhouse"]
    fp = dh["footprint"]
    poly = [(x, -h) for x, h in fp] + [(x, h) for x, h in reversed(fp)]
    v.fill(poly, HOUSE)
    v.line(poly, "DECKHOUSE", closed=True)
    e = A["eye"]
    hw = min(h for x, h in fp if abs(x - e["x"]) < 0.3)
    for sgn in (-1, 1):
        v.line([(e["x"] - 1.5, sgn * hw), (e["x"] - 1.5, sgn * B / 2), (e["x"] + 1.5, sgn * B / 2),
                (e["x"] + 1.5, sgn * hw)], "HIDDEN")
    if label:
        v.text(dh["xa"] + 4.0, 0.0, "DECKHOUSE", 1.4)


def lng_plan(v, labels=True, dims=False):
    t, tcs, vm = A["tank"], A["tcs"], A["vent"]
    r, half = t["diameter"] / 2, t["length"] / 2
    head = 0.6                                           # depth of the dished heads, drawn only
    # outline: the cylinder side, an elliptic head, the other side, the other head
    ends = {sgn: [(t["x"] + r * cos(radians(a)), sgn * (half - head + head * sin(radians(a))))
                  for a in range(0, 181, 10)] for sgn in (-1, 1)}
    outline = ends[1] + ends[-1][::-1]
    v.fill(outline, LNG_FILL)
    v.line(outline, "LNG", closed=True)
    v.rect(tcs["x"] - tcs["along"] / 2, -tcs["across"] / 2, tcs["x"] + tcs["along"] / 2, tcs["across"] / 2, "LNG")
    v.circle(vm["x"], vm["y"], 0.35, "LNG")
    for bs in A["bunker"]:
        v.rect(bs["xa"], min(bs["y_in"], bs["y_out"]), bs["xf"], max(bs["y_in"], bs["y_out"]), "LNG")
    side = A["B"] / 5
    for sgn in (-1, 1):
        v.line([(t["bay_xa"], sgn * (B / 2 - side)), (t["bay_xf"], sgn * (B / 2 - side))], "CENTRELINE")
    if labels:
        v.text(t["x"], half - 2.2, "LNG Type C", 1.8)
        v.text(t["x"], half - 3.6, f"{t['volume']:.0f} m³", 1.8)
        v.text(tcs["x"], 0.0, "TCS", 1.8)
        for bs in A["bunker"]:
            ym = (bs["y_in"] + bs["y_out"]) / 2
            v.text((bs["xa"] + bs["xf"]) / 2, ym - 0.5, "Bunkering", 1.5)
            v.text((bs["xa"] + bs["xf"]) / 2, ym + 0.6, f"{bs['xf'] - bs['xa']:.1f} x {abs(bs['y_out'] - bs['y_in']):.1f}",
                   1.4)
    if dims:
        v.vdim(-half, half, at=t["x"] + r + 2.0, ref=t["x"] + r)
        v.hdim(t["x"] - r, t["x"] + r, at=-B / 2 - 2.5, ref=-half)
        v.vdim(half, B / 2, at=t["x"] + r + 2.0, ref=t["x"])
        v.vdim(-B / 2, -half, at=t["x"] + r + 2.0, ref=t["x"])


def midship_section(s):
    v = View(s, origin=(97.0, 20.0), scale=300, axes="yz")
    v.title(-B / 2 - 9.5, A["z_hatch"] + 3 * (A["h_c"] + A["gap"]) + 2.0, "MIDSHIP SECTION, looking forward")
    sec = A["lines"]["section"]
    stb = [(y, z) for y, z in sec]
    port = [(-y, z) for y, z in reversed(sec)]
    v.line(port + stb, "HULL")
    v.line([(-B / 2, D), (B / 2, D)], "DECK")
    yi = B / 2 - A["w_DH"]
    zm = (A["h_DB"] + D) / 2
    v.line([(-yi, D), (-yi, A["h_DB"]), (yi, A["h_DB"]), (yi, D)], "STRUCTURE")
    for sgn in (-1, 1):
        v.line([(sgn * yi, zm), (sgn * B / 2, zm)], "STRUCTURE")
        v.rect(sgn * yi, D, sgn * (yi - 0.25), D + A["h_CO"], "STRUCTURE")
    v.rect(-yi - 0.2, D + A["h_CO"], yi + 0.2, A["z_hatch"], "HATCH")
    v.line([(0.0, -0.8), (0.0, A["z_hatch"] + 3 * (A["h_c"] + A["gap"]) + 1.0)], "CENTRELINE")
    v.line([(-B / 2 - 1.5, T), (B / 2 + 1.5, T)], "WATERLINE")
    v.text(B / 2 + 1.7, T, "DWL", 1.5, "ML")
    # the bay at the midship section (the 20 ft bay that contains L/2)
    x_sec = A["lines"]["x_section"]
    bay = min({c["bay"] for c in SLOTS if c["where"] == "deck"},
              key=lambda b: min(abs(c["x"] - x_sec) for c in SLOTS if c["bay"] == b))
    hold_rows, deck_rows, tiers = {}, {}, {}
    for c in SLOTS:
        if c["bay"] != bay:
            continue
        layer = "CONT_HOLD" if c["where"] == "hold" else "CONT_DECK"
        v.rect(c["y"] - A["b_c"] / 2, c["z"], c["y"] + A["b_c"] / 2, c["z"] + A["h_c"], layer)
        (hold_rows if c["where"] == "hold" else deck_rows)[c["row"]] = c["y"]
        tiers[c["tier"]] = c["z"] + A["h_c"] / 2
    for row, y in hold_rows.items():
        v.text(y, A["h_DB"] / 2, row, 1.4)
    z_top = max(z for t_, z in tiers.items()) + A["h_c"] / 2
    for row, y in deck_rows.items():
        v.text(y, z_top + 0.9, row, 1.4)
    for t_, z in tiers.items():
        v.text(-B / 2 - 0.9 if int(t_) > 80 else -yi + 0.95 - A["w_DH"], z, t_, 1.4, "MR" if int(t_) > 80 else "MC")
    v.text(-B / 2 - 0.9, z_top + 0.9, "Tier", 1.4, "MR")
    v.text(B / 2 + 0.2, z_top + 0.9, "Row", 1.4, "ML")
    v.text(0.0, -2.6 - 0.0, f"Bay {bay} (L/2 = {x_sec:.2f} m from AP)", 1.5)
    # ballast tank names, starboard side
    v.text(yi + A["w_DH"] / 2, (A["h_DB"] + zm) / 2, "LOW", 1.2)
    v.text(yi + A["w_DH"] / 2, (zm + D) / 2 - 1.5, "HIGH", 1.2)
    # dimensions
    v.hdim(-B / 2, B / 2, at=-1.6, ref=0.0, text=f"B = {B:.2f}")
    v.vdim(0.0, D, at=-B / 2 - 6.0, ref=-B / 2)
    v.vdim(0.0, T, at=-B / 2 - 3.6, ref=-B / 2)
    v.vdim(0.0, A["h_DB"], at=B / 2 + 3.0, ref=yi, text=f"{A['h_DB']:.2f} = B/20")
    v.vdim(D, A["z_hatch"], at=B / 2 + 3.0, ref=yi)
    v.vdim(A["z_hatch"], z_top, at=B / 2 + 3.0, ref=B / 2)
    v.vdim(A["h_DB"], A["h_DB"] + A["n_T"] * (A["h_c"] + A["gap"]), at=B / 2 + 6.0, ref=yi)
    v.vdim(0.0, z_top, at=B / 2 + 9.0, ref=B / 2)
    v.hdim(yi, B / 2, at=D - 1.6, ref=D - 1.6, text=f"{A['w_DH']:.2f}")
    return v


def cargo_table(s, x, y_top):
    """Per watertight hold: the rows in each hold tier (bottom up), TEU in the hold and on deck."""
    rows = [["Hold", "x from AP", "rows per tier", "hold", "deck"]]
    hold_t = defaultdict(int)
    deck_t = defaultdict(int)
    tier_rows = defaultdict(lambda: defaultdict(set))
    where = {}
    for h in A["holds"]:
        where[h["no"]] = (h["xa"], h["xf"])
    for c in SLOTS:
        no = next((n for n, (a, f) in where.items() if a < c["x"] < f), None)
        if no is None:
            no = "ER"
        if c["where"] == "hold":
            hold_t[no] += 1
            tier_rows[no][c["tier"]].add(c["row"])
        else:
            deck_t[no] += 1
    for h in A["holds"]:
        no = h["no"]
        rpt = "-".join(str(len(tier_rows[no][t])) for t in sorted(tier_rows[no]))
        rows.append([f"{no}", f"{h['xa']:.1f} - {h['xf']:.1f}", rpt, str(hold_t[no]), str(deck_t[no])])
    rows.append(["over E/R", f"{A['tank']['bay_xa']:.1f} - {A['x0']:.1f}", "-", "0", str(deck_t["ER"])])
    th, td = sum(hold_t.values()), sum(deck_t.values())
    rows.append(["Total TEU", "", f"{th + td:,}", str(th), str(td)])
    s.text(x, y_top + 2.6, "CARGO CONFIGURATION (20 ft slots)", 2.2, "BL")
    y = s.table(x, y_top, rows, [15, 25, 26, 11, 11], h=1.7, row_h=3.5, right=(3, 4))
    notes = [f"Bays: {A['n_B']} in the holds + {A['n_l']} over the E/R ({A['tank_bays']} under the LNG tank)",
             f"Hold: {A['n_R']} rows x {A['n_T']} tiers max., cell guides, 2 x 20 ft per 40 ft cell",
             f"Deck: up to 11 rows x {A['n_TD']} tiers on hatch covers",
             "Numbers: bay 01 forward (odd = 20 ft); row 00 on CL,",
             "starboard odd, port even; tiers 02-10 hold, 82-86 deck"]
    for i, n in enumerate(notes):
        s.text(x, y - 2.6 - 3.0 * i, n, 1.6, "BL")


def particulars_table(s, x, y_top):
    p = P
    rows = [["MAIN PARTICULARS", "", "", ""],
            ["Length overall", f"{p['L_OA']:.2f} m", "Displacement", f"{p['Delta']:,.0f} t"],
            ["Length b.p.", f"{p['L_BP']:.2f} m", "Light ship", f"{p['LWT']:,.0f} t"],
            ["Breadth, moulded", f"{p['B']:.2f} m", "Deadweight", f"{p['DWT']:,.0f} t"],
            ["Depth to main deck", f"{p['D']:.2f} m", "Capacity", f"{p['TEU']:,} TEU"],
            ["Draught, design", f"{p['T']:.2f} m", "   in holds / on deck", f"{p['TEU_hold']} / {p['TEU_deck']}"],
            ["Draught, freeboard max.", f"{p['T_max']:.2f} m", "Main engine MCR", f"{p['MCR']:,.0f} kW"],
            ["Block coefficient", f"{p['C_B']:.3f}", "Contract speed", f"{p['V']:.1f} kn"],
            ["Double bottom", f"{A['h_DB']:.2f} m", "LNG fuel (Type C)", f"{p['tank_m3']:.0f} m³"],
            ["Double side", f"{A['w_DH']:.2f} m", "Crew", f"{p['crew']}"]]
    return s.table(x, y_top, rows, [37, 21, 33, 22], h=1.8, row_h=3.6)


def sheet1():
    s = Sheet("A3")
    profile(s)
    main_deck(s)
    midship_section(s)
    cargo_table(s, 174.0, 108.0)
    particulars_table(s, 285.0, 108.0)
    s.text(285.0, 67.0, "Dimensions in metres. x from the AP, + forward.", 1.6, "BL")
    s.text(285.0, 63.6, "Red: watertight bulkheads. Grey dashed: support bulkheads.", 1.6, "BL")
    s.text(285.0, 60.2, "Details of the LNG storage and the bridge: sheet 2.", 1.6, "BL")
    title(s, "GENERAL ARRANGEMENT", "Profile, main deck, midship section", "1:500 / 1:300", "1 of 2")
    s.save(os.path.join(HERE, "GA_sheet1"))


def title(s, what, sub, scale, sheet_no):
    s.title_block(250.0, 10.0, 160.0, [
        [("Ship", f"AZORES EXPRESS   {P['TEU']:,} TEU dual-fuel LNG container feeder", 1.0)],
        [("Drawing", what, 0.62), ("Drawing no.", "DWG-D8.1", 0.38)],
        [("Contents", sub, 1.0)],
        [("Scale (A3)", scale, 0.3), ("Sheet", sheet_no, 0.2), ("Date", "09 Dec 2026", 0.25), ("Rev.", "0", 0.25)],
        [("Ship and Ocean Systems Design 2026, IST", "Group 8", 1.0)]])


# ==== SHEET 2 =========================================================================================================
def detail_lng(s):
    """Detail A: plan and elevation 1:250 of the aft end, from the transom to the engine-room bulkhead."""
    x_hi = A["x0"] + 1.5
    pv = View(s, origin=(52.0, 174.0), scale=250, flip_y=True)
    pv.title(-6.0, -B / 2 - 11.0, "DETAIL A  LNG storage aft: plan at the main deck, port side up")
    de = [(x, y) for x, y in A["lines"]["deck_edge"] if x <= x_hi]
    pv.line([(x_hi, de[-1][1])] + [(x, y) for x, y in reversed(de)] + [(x, -y) for x, y in de] + [(x_hi, -de[-1][1])],
            "HULL")
    pv.line([(x_hi, -B / 2 - 0.5), (x_hi, B / 2 + 0.5)], "CENTRELINE")
    pv.line([(A["x_min"] - 1.0, 0.0), (x_hi, 0.0)], "CENTRELINE")
    lng_plan(pv, labels=True, dims=False)
    c = A["casing"]
    pv.rect(c["xa"], -c["half_b"], c["xf"], c["half_b"], "DECKHOUSE")
    pv.text((c["xa"] + c["xf"]) / 2, -0.9, "Engine casing", 1.6)
    pv.text((c["xa"] + c["xf"]) / 2, 0.9, "and funnel", 1.6)
    for y in (-2.0, -1.0, 0.0, 1.0, 2.0):
        pv.line([(c["xa"] - 0.5, y), (c["xa"], y)], "DECKHOUSE")
    pv.label(-3.5, -B / 2 - 3.0, "E/R air intakes (aft face)", to=(c["xa"] - 0.5, -2.0), align="ML", h=1.6)
    for cc in SLOTS:                                     # the deck bay over the engine room, forward of the tank
        if cc["where"] == "deck" and cc["x"] < A["x0"]:
            pv.rect(cc["x"] - A["l_c"] / 2, cc["y"] - A["b_c"] / 2, cc["x"] + A["l_c"] / 2, cc["y"] + A["b_c"] / 2,
                    "CONT_DECK")
    for b in A["bulkheads"]:
        if b["x"] < x_hi:
            pv.line([(b["x"], -B / 2 + 0.2), (b["x"], B / 2 - 0.2)], "HIDDEN")
    pv.text(4.0, -B / 2 - 1.2, "AP bhd", 1.4)
    pv.text(A["x0"], -B / 2 - 1.2, "E/R fwd bhd", 1.4)
    t, vm = A["tank"], A["vent"]
    half = t["length"] / 2
    pv.label(vm["x"] - 3.0, B / 2 + 2.2, "Vent mast", to=(vm["x"], vm["y"]), align="MR", h=1.6)
    pv.text(A["x0"] - A["bay"] / 2, -B / 2 - 3.0, "deck bay 45, 3 tiers", 1.4)
    # dimensions: tank across and from the sides, tank diameter, bunkering station, vent mast to the intakes
    xd = x_hi + 1.6
    pv.vdim(-half, half, at=xd, ref=t["x"] + t["diameter"] / 2, text=f"{t['length']:.2f}")
    pv.vdim(half, B / 2, at=xd, ref=t["x"] + t["diameter"] / 2, text=f"{t['side']:.2f} = B/5")
    pv.vdim(-B / 2, -half, at=xd, ref=t["x"] + t["diameter"] / 2, text=f"{t['side']:.2f} = B/5")
    pv.hdim(t["x"] - t["diameter"] / 2, t["x"] + t["diameter"] / 2, at=-B / 2 - 5.5, ref=-half + 0.6,
            text=f"\u00d8 {t['diameter']:.2f}")
    pv.hdim(A["x0"] - A["n_l"] * A["bay"], A["x0"] - (A["n_l"] - 1) * A["bay"], at=-B / 2 - 8.5, ref=-B / 2,
            text=f"bay {A['bay']:.2f}")
    bs = A["bunker"][1]
    pv.hdim(bs["xa"], bs["xf"], at=B / 2 + 4.6, ref=B / 2)
    d = A["checks"]["vent"]["d_intake"]
    pv.line([(c["xa"], c["half_b"]), (vm["x"], vm["y"])], "DIM")
    pv.text((c["xa"] + vm["x"]) / 2 - 0.6, (c["half_b"] + vm["y"]) / 2 + 0.9, f"{d:.2f} \u2265 10", 1.6, "MR")

    z_cut = 13.0
    ev = View(s, origin=(52.0, 16.0 - z_cut * 4.0), scale=250)     # only z >= 13 m is drawn; same scale
    ev.title(-6.0, A["vent"]["z1"] + 2.6, "DETAIL A  elevation from starboard")
    ev.line([(A["x_min"], z_cut), (A["x_min"], D), (x_hi, D)], "HULL")
    ev.line([(A["x_min"] - 0.8, z_cut), (x_hi, z_cut)], "CENTRELINE")
    ev.text(x_hi + 0.4, z_cut, "cut at 13 m", 1.4, "ML")
    lng_side(ev, labels=False)
    casing_side(ev)
    for cc in SLOTS:
        if cc["where"] == "deck" and cc["x"] < A["x0"] and cc["row"] == "00":
            ev.rect(cc["x"] - A["l_c"] / 2, cc["z"], cc["x"] + A["l_c"] / 2, cc["z"] + A["h_c"], "CONT_DECK")
    ev.rect(A["x0"] - A["bay"], D, A["x0"] - 0.1, A["z_hatch"], "HATCH")
    for b in A["bulkheads"]:
        if b["x"] < x_hi:
            ev.line([(b["x"], z_cut), (b["x"], D)], "BHD_WT")
    tcs = A["tcs"]
    r = t["diameter"] / 2
    xl = x_hi + 4.0
    ev.label(xl, t["z"] + 1.0, "LNG tank, IMO type C", to=(t["x"] + r * 0.7, t["z"] + r * 0.7), h=1.6)
    ev.label(xl, tcs["z1"] + 1.2, "Tank connection space", to=(tcs["x"] + tcs["along"] / 2, tcs["z1"] - 0.5),
             h=1.6)
    ev.label(vm["x"] - 3.5, vm["z1"] + 0.3, "Vent outlet", to=(vm["x"] - 0.35, vm["z1"]), align="MR", h=1.6)
    ev.label(xl, D + 2.0, "Bunkering station, P and S", to=(bs["xf"] - 0.4, D + 1.2), h=1.6)
    ev.label(c["xa"] - 1.0, D + 4.5, "E/R intakes", to=(c["xa"] - 0.3, D + 1.6), align="MR", h=1.4)
    ev.vdim(D, vm["z1"], at=A["x_min"] - 3.4, ref=vm["x"], text=f"{vm['z1'] - D:.2f} \u2265 B/3 = {B / 3:.2f}")
    ev.vdim(tcs["z1"], vm["z1"], at=t["x"] + 1.0, ref=tcs["x"], text=f"{vm['z1'] - tcs['z1']:.2f} \u2265 6")
    ev.vdim(D, t["z"] - r, at=x_hi + 1.6, ref=t["x"], text=f"{t['z'] - r - D:.2f}")
    ev.vdim(t["z"] - r, t["z"] + r, at=x_hi + 1.6, ref=t["x"])
    ev.vdim(D, c["z1"], at=A["x_min"] - 1.2, ref=c["xa"])
    ev.text(A["x_min"] + 0.3, D - 0.5, "Main deck", 1.4, "TL")
    return pv, ev


def detail_bridge(s):
    """Detail B: the forward end, elevation 1:250, with the sight line ahead in two conditions."""
    v = View(s, origin=(232.0 - 160.0 * 4.0, 127.0), scale=250)
    x_lo = 160.0
    v.title(x_lo, A["mast_top"] + 2.0, "DETAIL B  forward superstructure and bridge sight line")
    prof = [(x, z) for x, z in A["lines"]["profile"] if x >= x_lo]
    # the profile from the deck at x_lo round the bow and back along the keel
    v.line(prof, "HULL")
    v.line([(x_lo, D), (A["x_stem_deck"], D)], "DECK")
    v.line([(x_lo, 0.0), (x_lo, D)], "CENTRELINE")
    forecastle_and_bulwark(v)
    deckhouse_side(v, labels=True)
    v.line([(A["x_cargo_end"], A["h_DB"]), (A["x_cargo_end"], D)], "BHD_WT")
    v.line([(A["x_collision"], bulkhead_bottom(A["x_collision"])), (A["x_collision"], D)], "BHD_WT")
    v.line([(x_lo, A["h_DB"]), (A["x_cargo_end"], A["h_DB"])], "STRUCTURE")
    v.line([(A["x_cargo_end"], A["z_fp_top"]), (stem_x(A["z_fp_top"]), A["z_fp_top"])], "STRUCTURE")
    k_last = A["n_B"] // 2 - 1
    xa = A["x0"] + 2 * A["bay"] * k_last + A["t_BH"] / 2
    xf = A["x0"] + 2 * A["bay"] * (k_last + 1) - A["t_BH"] / 2
    v.rect(max(xa, x_lo), D, xf, D + A["h_CO"], "HATCH")
    v.text(x_lo + 2.2, D - 1.4, "Hold 1", 1.4, "ML")
    th = A["thruster"]
    v.circle(th["x"], th["z"], th["D"] / 2, "STRUCTURE")
    v.text(th["x"], th["z"] - th["D"] / 2 - 0.9, "bow thruster", 1.4)
    v.text((A["x_cargo_end"] + A["x_collision"]) / 2, 3.5, "Deep", 1.4)
    v.text((A["x_cargo_end"] + A["x_collision"]) / 2, 2.3, "tank", 1.4)
    v.text((A["x_cargo_end"] + A["x_collision"]) / 2, 10.5, "FW", 1.4)
    v.text(180.5, 2.6, "FP tank", 1.4)
    v.text(176.0, 10.8, "Bosun store,", 1.4)
    v.text(176.0, 9.6, "chain locker", 1.4)
    e = A["eye"]
    v.circle(e["x"], e["z"], 0.25, "SIGHT_LINE")
    v.label(e["x"] - 6.0, e["z"] + 2.4, "Eye of the officer at the conning position", to=(e["x"], e["z"]),
            align="MR", h=1.6)
    x_end = 198.0                                  # the view ends here; the lines meet the sea far ahead
    for sl in A["checks"]["sight"]:
        sea = lambda x: sl["T_A"] + (sl["T_F"] - sl["T_A"]) * x / L        # noqa: E731
        v.line([(e["x"], e["z"]), (x_end, e["z"] + sl["slope"] * (x_end - e["x"]))], "SIGHT_LINE")
        v.line([(x_lo + 3.0, sea(x_lo + 3.0)), (x_end, sea(x_end))], "WATERLINE")
    s1, s2 = A["checks"]["sight"]
    xo, zo = s1["x_over"], s1["z_over"]
    v.label(xo + 3.5, zo + 3.0, f"over the {s1['over']}", to=(xo, zo), h=1.5)
    # the old line over the bulwark is the second limit: draw it thin to show it is not the one that decides
    xb, zb = A["x_stem_bulwark"], A["fc"]["top"] + A["fc"]["bulwark"]
    v.line([(e["x"], e["z"]), (xb + (T - zb) * (xb - e["x"]) / (zb - e["z"]), T)], "HIDDEN")
    sea2 = lambda x: s2["T_A"] + (s2["T_F"] - s2["T_A"]) * x / L               # noqa: E731
    v.text(A["x_max"] + 0.6, T + 0.35, f"DWL {T:.2f}", 1.4, "BL")
    v.text(A["x_max"] + 0.6, sea2(A["x_max"]) - 0.35, f"ballast, T_F {s2['T_F']:.2f}", 1.4, "TL")
    v.text(182.5, -3.2, "Sea hidden ahead of the bow:", 1.5, "ML")
    v.text(182.5, -4.6, f"{s1['blind']:.1f} m (DWL), {s2['blind']:.1f} m (ballast dep.)", 1.5, "ML")
    v.text(182.5, -6.0, f"limit 2L or 500 m = {s1['limit']:.0f} m", 1.5, "ML")
    dh = A["deckhouse"]
    v.vdim(D, A["fc"]["top"], at=dh["xa"] - 2.0, ref=dh["xa"], text=f"{A['fc']['top'] - D:.2f}")
    v.vdim(A["fc"]["top"], dh["top"], at=dh["xa"] - 2.0, ref=dh["xa"],
           text=f"{dh['top'] - A['fc']['top']:.2f} = {dh['n']} x {dh['layer']:.2f}")
    v.vdim(0.0, e["z"], at=A["x_max"] + 5.0, ref=e["x"], text=f"eye {e['z']:.2f}")
    v.vdim(0.0, D, at=x_lo + 1.5, ref=x_lo)
    v.hdim(dh["xa"], dh["xf"], at=A["mast_top"] + 0.3, ref=dh["top"])
    v.hdim(e["x"], L, at=e["z"] + 0.0 + 3.2, ref=e["z"], b2=dh["top"])
    v.hdim(A["x_cargo_end"], A["x_collision"], at=-2.2, ref=0.0, b1=A["h_DB"], b2=bulkhead_bottom(A["x_collision"]))
    v.hdim(A["x_collision"], L, at=-2.2, ref=0.0, b1=bulkhead_bottom(A["x_collision"]))
    v.line([(L, -0.8), (L, 0.0)], "SHEET_THIN")
    v.text(L, -0.9, "FP", 1.4, "TC")
    v.text(A["x_collision"], -3.6, "collision bhd", 1.4)
    return v


def checks_table(s, x, y_top):
    c = A["checks"]
    col, vent = c["collision"], c["vent"]
    s1, s2 = c["sight"]
    t = A["tank"]
    ok = lambda b: "met" if b else "NOT MET"                         # noqa: E731
    rows = [["Rule", "Required", "Drawing", ""],
            ["Double bottom, SOLAS II-1/9", f"B/20 = {B / 20:.2f} m", f"{A['h_DB']:.2f} m", "met"],
            ["Collision bhd, SOLAS II-1/12", f"{col['window'][0]:.2f} - {col['window'][1]:.2f}",
             f"x = {col['x']:.2f} m", ok(col["ok"])],
            ["LNG tank from side, IGF 5.3.3", f"B/5 = {B / 5:.2f} m", f"{t['side']:.2f} m", "met"],
            ["Vent outlet over deck, IGF 6.7.2.7", f"B/3 = {vent['need_deck']:.2f} m", f"{vent['above_deck']:.2f} m",
             ok(vent["above_deck"] >= vent["need_deck"])],
            ["Vent outlet over TCS (work area)", "6.00 m", f"{vent['above_work']:.2f} m", ok(vent["above_work"] >= 6)],
            ["Vent to E/R air intakes", "10.00 m", f"{vent['d_intake']:.2f} m", ok(vent["d_intake"] >= 10)],
            ["Sea hidden ahead, SOLAS V/22.1.1", f"≤ {s1['limit']:.0f} m",
             f"{max(s1['blind'], s2['blind']):.1f} m", ok(s1["ok"] and s2["ok"])],
            ["Slots drawn = program count", f"{c['count']['prog_hold'] + c['count']['prog_deck']:,} TEU",
             f"{c['count']['hold'] + c['count']['deck']:,} TEU",
             ok(c["count"]["hold"] == c["count"]["prog_hold"] and c["count"]["deck"] == c["count"]["prog_deck"])]]
    s.text(x, y_top + 2.6, "RULE CHECKS ON THIS ARRANGEMENT", 2.2, "BL")
    y = s.table(x, y_top, rows, [55, 32, 24, 14], h=1.7, row_h=3.6)
    s.text(x, y - 3.0, f"Collision bhd measured from P, {col['x_P'] - L:.2f} m forward of the FP (bulb, Lf = "
                       f"{col['Lf']:.2f} m).", 1.5, "BL")
    s.text(x, y - 6.0, f"Sight line from the eye over the {s1['over']} (sill {1.0:.1f} m above the wheelhouse floor), "
                       "design and ballast draughts.", 1.5, "BL")


def sheet2():
    s = Sheet("A3")
    detail_lng(s)
    detail_bridge(s)
    checks_table(s, 255.0, 92.0)
    title(s, "GENERAL ARRANGEMENT", "Details: LNG storage aft, forward superstructure", "1:250", "2 of 2")
    s.save(os.path.join(HERE, "GA_sheet2"))


def one_pdf():
    """The two sheets in one PDF, for printing and handing in."""
    import pymupdf
    out = pymupdf.open()
    for name in ("GA_sheet1.pdf", "GA_sheet2.pdf"):
        out.insert_pdf(pymupdf.open(os.path.join(HERE, name)))
    out.save(os.path.join(HERE, "DWG-D8.1_General_Arrangement.pdf"))


if __name__ == "__main__":
    sheet1()
    sheet2()
    one_pdf()
    print("GA_sheet1 and GA_sheet2 written (.dxf, .pdf, .png), both in DWG-D8.1_General_Arrangement.pdf")
