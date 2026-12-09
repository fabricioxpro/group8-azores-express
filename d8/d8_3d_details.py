"""d8_3d_details.py : the details that make the 3D model look like a ship, each sized from the program or the
arrangement (d8_layout.json); used by d8_3d.py.

    inner hull        tank top at h_DB and the inner side w_DH inside the shell (Stage 1, as rows_in_hold counts)
    cell guides       at the row boundaries of every hold, both ends, tank top to coaming top
    hatches           coamings h_CO high and lift-away pontoons t_cover thick, the width of the rows in each hold
    lashing bridges   in the 0.8 m gap between the 40 ft hatches (t_BH / 2 + g_LB each side), one tier high
    deckhouse         the 5 tiers of 2.8 m with deck edges and windows, wheelhouse windows from the 1.0 m sill
                      (the sill of the sight-line check), bridge wings out to B/2, radar mast
    funnel            on the engine casing, top at the funnel height of the GA (28 m)
    forecastle        bulwark 1.0 m round the stem (the obstruction of the sight-line check), anchor pockets
    propeller         Z_BLADES blades, D and A_E/A_0 from the power prediction (ship["prop"]), P/D 1.12 (inputs.py)
    rudder            NACA 0018 spade on the stock at the AP, about L T / 60 of area (ASSUMED, drawn only)
    bow thruster      tunnel openings at the GA position and diameter
    LNG piping        TCS to the vent mast and to the bunkering stations
"""
from math import atan, cos, pi, sin, sqrt

import numpy as np
import trimesh
from shapely.geometry import Polygon, box as sbox

from make_hull import hull_y

GREY_STRUCT = (175, 180, 185, 255)
DARK = (25, 30, 35, 255)
GLASS = (40, 60, 80, 255)


def _box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=(x1 - x0, y1 - y0, z1 - z0))
    b.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    return b


def _rod(p0, p1, r, sections=10):
    return trimesh.creation.cylinder(radius=r, segment=[p0, p1], sections=sections)


def _surface(P):
    """A double-sided surface from a grid of points P (n, m, 3)."""
    n, m, _ = P.shape
    v = P.reshape(-1, 3)
    f = []
    for i in range(n - 1):
        for j in range(m - 1):
            a, b, c, d = i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1
            f += [(a, b, c), (a, c, d), (a, c, b), (a, d, c)]
    return trimesh.Trimesh(v, np.array(f), process=False)


# ---- cargo space ----------------------------------------------------------------------------------------------------
def inner_hull(A, hull):
    """Tank top and inner sides over the cargo space: the shell moved in by w_DH (Stage 2 counts the rows this way)."""
    xs = np.linspace(A["x0"], A["x_cargo_end"], 150)
    zs = np.linspace(A["h_DB"], A["D"], 30)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    Yi = np.clip(hull_y(hull, X, Z) - A["w_DH"], 0.0, None)
    sides = [_surface(np.stack([X, s * Yi, Z], axis=-1)) for s in (-1, 1)]
    w = np.clip(hull_y(hull, xs, np.full_like(xs, A["h_DB"])) - A["w_DH"], 0.0, None)
    top = np.stack([np.stack([xs, -w, np.full_like(xs, A["h_DB"])], -1),
                    np.stack([xs, w, np.full_like(xs, A["h_DB"])], -1)], axis=1)
    return sides + [_surface(top)]


def hold_rows(A, k):
    """y of the rows of 40 ft hold k (from aft), from the slots."""
    xa, xf = A["x0"] + 2 * A["bay"] * k, A["x0"] + 2 * A["bay"] * (k + 1)
    return sorted({round(s["y"], 3) for s in A["slots"] if s["where"] == "hold" and xa < s["x"] < xf})


def cell_guides(A, hull):
    """Cell guides at the row boundaries, both ends of every hold. A guide starts where the inner hull is wide
    enough for it (the outer rows lose their lower tiers in the narrow holds, as Stage 2 counts them)."""
    out = []
    z1 = A["D"] + A["h_CO"]
    zs = np.linspace(A["h_DB"], A["D"], 60)
    half = A["b_c"] / 2 + 0.04
    for k in range(A["n_B"] // 2):
        ys = hold_rows(A, k)
        if not ys:
            continue
        cuts = [ys[0] - half] + [(a + b) / 2 for a, b in zip(ys[:-1], ys[1:])] + [ys[-1] + half]
        xa = A["x0"] + 2 * A["bay"] * k + A["t_BH"] / 2 + 0.05
        xf = A["x0"] + 2 * A["bay"] * (k + 1) - A["t_BH"] / 2 - 0.05
        for x in (xa, xf):
            room = hull_y(hull, np.full_like(zs, x), zs) - A["w_DH"]
            for y in cuts:
                ok = np.nonzero(room >= abs(y) + 0.08)[0]
                if len(ok):
                    out.append(_box(x - 0.08, x + 0.08, y - 0.08, y + 0.08, zs[ok[0]], z1))
    return out


def hatches(A):
    """Coamings and hatch cover pontoons of every 40 ft hold; the platform over the engine room."""
    coam, covers = [], []
    D, hc, t = A["D"], A["h_CO"], 0.25
    for k in range(A["n_B"] // 2):
        ys = hold_rows(A, k)
        if not ys:
            continue
        yh = max(abs(y) for y in ys) + A["b_c"] / 2 + 0.15
        xa = A["x0"] + 2 * A["bay"] * k + A["t_BH"] / 2
        xf = A["x0"] + 2 * A["bay"] * (k + 1) - A["t_BH"] / 2
        for s in (-1, 1):
            coam.append(_box(xa, xf, s * yh - t / 2, s * yh + t / 2, D, D + hc))
        for x in (xa, xf):
            coam.append(_box(x - t / 2, x + t / 2, -yh, yh, D, D + hc))
        n = 2 if 2 * yh < 18.0 else 3                          # lift-away pontoons across the hatch
        edges = np.linspace(-yh - 0.2, yh + 0.2, n + 1)
        for a, b in zip(edges[:-1], edges[1:]):
            covers.append(_box(xa - 0.2, xf + 0.2, a + 0.03, b - 0.03, D + hc, A["z_hatch"]))
    covers.append(_box(A["x0"] - A["bay"], A["x0"] - 0.1, -A["B"] / 2 + 0.6, A["B"] / 2 - 0.6, D, A["z_hatch"]))
    return coam, covers


def lashing_bridges(A):
    """One-tier lashing bridges in the gap between the 40 ft hatches (and at the engine-room bulkhead)."""
    out = []
    gap = 2 * (A["t_BH"] / 2 + A["g_LB"])                     # 0.80 m between the boxes of two holds
    w = min(0.6, gap - 0.1)
    z0, z1 = A["D"] + A["h_CO"], A["z_hatch"] + A["h_c"] * 0.9
    ys_deck = sorted({round(s["y"], 3) for s in A["slots"] if s["where"] == "deck"})
    yo = max(abs(y) for y in ys_deck) + A["b_c"] / 2 - 0.3
    for k in range(0, A["n_B"] // 2 + 1):
        x = A["x0"] + 2 * A["bay"] * k
        if not any(abs(s["x"] - x) < 7.0 for s in A["slots"] if s["where"] == "deck"):
            continue
        half = min(yo, max(abs(s["y"]) for s in A["slots"] if s["where"] == "deck" and abs(s["x"] - x) < 7.0)
                   + A["b_c"] / 2 - 0.3)
        for y in np.arange(-half, half + 0.01, 2 * A["deck_pitch"]):
            out.append(_box(x - 0.12, x + 0.12, y - 0.12, y + 0.12, z0, z1))
        out.append(_box(x - w / 2, x + w / 2, -half, half, z1 - 0.12, z1))                 # walkway
        out.append(_box(x - 0.04, x + 0.04, -half, half, z1 + 0.95, z1 + 1.0))             # handrail
    return out


# ---- superstructure -------------------------------------------------------------------------------------------------
def _edge_boxes(poly_xy, z_mid, height, width, pitch, depth=0.06):
    """Window panes along the outside of a closed outline, pitch apart, centred on each edge."""
    out = []
    pts = list(poly_xy)
    cx, cy = Polygon(pts).centroid.coords[0]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        L = sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2)
        if L < width + 0.6:
            continue
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = uy, -ux
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if (mx - cx) * nx + (my - cy) * ny < 0:
            nx, ny = -nx, -ny
        n = max(1, int((L - 0.6) // pitch))
        for i in range(n):
            s = (i - (n - 1) / 2) * pitch
            b = trimesh.creation.box(extents=(width, depth, height))
            b.apply_transform(trimesh.transformations.rotation_matrix(np.arctan2(uy, ux), (0, 0, 1)))
            b.apply_translation((mx + ux * s + nx * depth / 2, my + uy * s + ny * depth / 2, z_mid))
            out.append(b)
    return out


def deckhouse(A):
    dh, e, B = A["deckhouse"], A["eye"], A["B"]
    fp = dh["footprint"]
    outline = [(x, -h) for x, h in fp] + [(x, h) for x, h in reversed(fp)]
    poly = Polygon(outline).buffer(0)
    walls, decks, glass = [], [], []
    for i in range(dh["n"]):
        z0 = dh["z0"] + i * dh["layer"]
        walls.append(trimesh.creation.extrude_polygon(poly, dh["layer"]).apply_translation((0, 0, z0)))
        rim = poly.buffer(0.35, join_style=2)
        decks.append(trimesh.creation.extrude_polygon(rim, 0.22).apply_translation((0, 0, z0 + dh["layer"] - 0.22)))
        simple = list(poly.simplify(0.2).exterior.coords)[:-1]
        if i < dh["n"] - 1:
            glass += _edge_boxes(simple, z0 + 1.55, 0.9, 1.0, 2.4)
        else:                                          # wheelhouse: windows from the sill (1.0 m) to 2.4 m
            glass += _edge_boxes(simple, z0 + 1.7, 1.4, 1.6, 1.8)
    hw = min(h for x, h in fp if abs(x - e["x"]) < 0.3)
    zf = dh["wheelhouse_floor"]
    wings = []
    for s in (-1, 1):
        y_in, y_out = s * hw, s * B / 2
        lo, hi = min(y_in, y_out), max(y_in, y_out)
        wings.append(_box(e["x"] - 1.6, e["x"] + 1.6, lo, hi, zf - 0.25, zf))                   # wing deck
        wings.append(_box(e["x"] - 1.6, e["x"] + 1.6, y_out - s * 0.1 - 0.05, y_out - s * 0.1 + 0.05, zf, zf + 1.1))
        wings.append(_box(e["x"] + 1.5, e["x"] + 1.6, lo, hi, zf, zf + 1.1))                    # screen ahead
        for x in (e["x"] - 1.3, e["x"] + 1.3):                                                  # brackets
            wings.append(_rod((x, y_out - s * 0.4, zf - 0.25), (x, s * (hw + 0.2), zf - 2.2), 0.08))
    # radar mast on the wheelhouse top
    xm, top = dh["xf"] - 4.0, dh["top"]
    mast = [_rod((xm, 0, top), (xm, 0, A["mast_top"]), 0.18),
            _box(xm - 0.15, xm + 0.15, -2.2, 2.2, top + 2.6, top + 2.8),
            _box(xm + 0.2, xm + 0.4, -2.0, 2.0, top + 3.4, top + 3.55),           # X-band scanner
            _box(xm - 0.6, xm - 0.4, -1.3, 1.3, top + 1.6, top + 1.75),           # S-band scanner
            _rod((xm, 0, A["mast_top"]), (xm, 0, A["mast_top"] + 1.2), 0.05)]
    return walls, decks, glass, wings, mast


def funnel(A):
    """Engine casing (4 m) and a raked funnel to the top height of the GA, with a black top and two uptakes."""
    c, D = A["casing"], A["D"]
    xa, xf, hb, z1 = c["xa"], c["xf"], c["half_b"], c["z1"]
    casing = [_box(xa, xf, -hb, hb, D, D + 4.0)]
    louvres = [_box(xa - 0.05, xa, y - 0.5, y + 0.5, D + 0.8, D + 2.6) for y in (-1.6, 0.0, 1.6)]

    def ring(xc, a, b, z, n=28):
        return [(xc + a * cos(2 * pi * i / n), b * sin(2 * pi * i / n), z) for i in range(n)]

    xm = (xa + xf) / 2
    body = trimesh.convex.convex_hull(np.array(ring(xm + 0.3, (xf - xa) / 2 - 0.2, hb - 0.4, D + 4.0)
                                               + ring(xm - 0.7, (xf - xa) / 2 - 0.9, hb - 1.0, z1 - 1.2)))
    band = trimesh.convex.convex_hull(np.array(ring(xm - 0.7, (xf - xa) / 2 - 0.88, hb - 0.98, z1 - 1.2)
                                               + ring(xm - 0.8, (xf - xa) / 2 - 0.95, hb - 1.05, z1)))
    pipes = [_rod((xm - 1.2, y, z1 - 1.0), (xm - 1.3, y, z1 + 1.0), 0.32, 16) for y in (-0.6, 0.6)]
    return casing, louvres, [body], [band] + pipes


def bulwark_and_anchors(A, hull):
    """Bulwark 1.0 m high round the forecastle forward of the deckhouse; anchor pockets on both bows."""
    fe = A["fc"]["edge"]
    outline = Polygon([(x, -y) for x, y in fe] + [(x, y) for x, y in reversed(fe)]).buffer(0)
    ring = outline.difference(outline.buffer(-0.25)).intersection(sbox(A["deckhouse"]["xf"], -30, 300, 30))
    parts = []
    geoms = getattr(ring, "geoms", [ring])
    for g in geoms:
        if g.area > 0.01:
            parts.append(trimesh.creation.extrude_polygon(g, A["fc"]["bulwark"]).apply_translation((0, 0, A["fc"]["top"])))
    pockets = []
    xa = A["L"] - 0.5
    z = A["D"] - 1.2
    for s in (-1, 1):
        y = float(hull_y(hull, xa, z)) + 0.02
        pockets.append(_box(xa - 1.0, xa + 1.0, s * y - 0.15, s * y + 0.15, z - 0.8, z + 0.8))
    return parts, pockets


# ---- propulsion and manoeuvring -------------------------------------------------------------------------------------
def propeller(A, Z, AE, PD):
    """Z blades on a hub; blade outline from the expanded area ratio A_E/A_0, pitch P/D, a little skew."""
    pr = A["prop"]
    R = pr["D"] / 2
    rh = 0.18 * R
    a_blade = AE * pi * R ** 2 / Z
    rs = np.linspace(rh, R * 0.995, 16)
    shape = np.where(rs < 0.6 * R, 0.62 + 0.38 * (rs - rh) / (0.6 * R - rh),
                     np.sqrt(np.clip(1 - ((rs - 0.6 * R) / (0.4 * R)) ** 2, 0.02, 1)))
    cmax = a_blade / np.trapezoid(shape, rs)
    chord = cmax * shape
    pitch = PD * pr["D"]
    blades = []
    for j in range(Z):
        th0 = 2 * pi * j / Z
        grid = []
        for r, c in zip(rs, chord):
            phi = atan(pitch / (2 * pi * r))
            skew = 0.15 * ((r - rh) / (R - rh)) ** 2               # rad, a little skew towards the tip
            row = []
            for s in np.linspace(-0.5, 0.5, 9) * c:
                ax = s * sin(phi)                                  # along the shaft
                tg = s * cos(phi)                                  # round the circle
                th = th0 + skew + tg / r
                row.append((pr["x"] - ax, r * cos(th), pr["z"] + r * sin(th)))
            grid.append(row)
        blades.append(_surface(np.array(grid)))
    hub = trimesh.creation.cylinder(radius=rh * 1.05, height=1.3, sections=24)
    hub.apply_transform(trimesh.transformations.rotation_matrix(pi / 2, (0, 1, 0)))
    hub.apply_translation((pr["x"], 0, pr["z"]))
    cone = trimesh.creation.cone(radius=rh * 1.05, height=0.8, sections=24)
    cone.apply_transform(trimesh.transformations.rotation_matrix(-pi / 2, (0, 1, 0)))
    cone.apply_translation((pr["x"] - 0.65, 0, pr["z"]))
    return blades + [hub, cone]


def rudder(A, z_top):
    """Spade rudder, NACA 0018, leading edge 1.2 m forward of the AP, chord 3.5 m, from 0.5 m to the hull."""
    c, x_le = 3.5, 1.2
    xs = np.linspace(0, 1, 30)
    yt = 5 * 0.18 * c * (0.2969 * np.sqrt(xs) - 0.1260 * xs - 0.3516 * xs ** 2 + 0.2843 * xs ** 3 - 0.1036 * xs ** 4)
    pts = [(x_le - x * c, y) for x, y in zip(xs, yt)] + [(x_le - x * c, -y) for x, y in zip(xs[::-1], yt[::-1])]
    blade = trimesh.creation.extrude_polygon(Polygon(pts).buffer(0), z_top - 0.5).apply_translation((0, 0, 0.5))
    stock = _rod((0.0, 0.0, z_top - 0.2), (0.0, 0.0, z_top + 1.5), 0.25, 16)
    return [blade, stock]


def thruster_openings(A, hull):
    th = A["thruster"]
    out = []
    for s in (-1, 1):
        y = float(hull_y(hull, th["x"], th["z"])) + 0.01
        d = trimesh.creation.cylinder(radius=th["D"] / 2, height=0.05, sections=32)
        d.apply_transform(trimesh.transformations.rotation_matrix(pi / 2, (1, 0, 0)))
        d.apply_translation((th["x"], s * y, th["z"]))
        out.append(d)
    return out


def lng_piping(A):
    q, vm, D = A["tcs"], A["vent"], A["D"]
    z = q["z1"] - 0.6
    out = [_rod((q["x"], q["across"] / 2, z), (vm["x"], vm["y"] - 0.3, z), 0.12),
           _rod((vm["x"], vm["y"] - 0.3, z), (vm["x"], vm["y"], z), 0.12)]
    for b in A["bunker"]:                                  # bunkering lines, TCS to each station, down to the manifold
        s = 1 if b["y_out"] > 0 else -1
        xm = (b["xa"] + b["xf"]) / 2
        out.append(_rod((xm, s * q["across"] / 2, q["z0"] + 0.4), (xm, s * (abs(b["y_in"]) + 0.5), q["z0"] + 0.4), 0.1))
        out.append(_rod((xm, s * (abs(b["y_in"]) + 0.5), q["z0"] + 0.4), (xm, s * (abs(b["y_in"]) + 0.5), D + 1.2),
                        0.1))
    out.append(_rod((q["x"] - q["along"] / 2, 0, q["z0"] + 0.3), (q["x"] - q["along"] / 2 - 1.2, 0, q["z0"] + 0.3),
                    0.12))                                 # fuel gas line aft, towards the casing
    out.append(_rod((q["x"] - q["along"] / 2 - 1.2, 0, q["z0"] + 0.3), (q["x"] - q["along"] / 2 - 1.2, 0, D), 0.12))
    ring = trimesh.creation.annulus(r_min=0.2, r_max=0.8, height=0.08, sections=24)
    ring.apply_translation((vm["x"], vm["y"], vm["z0"] + (vm["z1"] - vm["z0"]) * 0.6))
    out.append(ring)                                       # service platform on the vent mast
    return out
