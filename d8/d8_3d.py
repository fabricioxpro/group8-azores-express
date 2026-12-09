"""d8_3d.py : the 3D model of the Azores Express (STU-D8.3): hull form, containers in the holds and on deck, the
main cargo-hold bulkheads, the collision bulkhead, the deckhouse outside, the forecastle and the LNG tank aft.

    python d8_ship.py          first (writes d8_layout.json)
    python d8_3d.py            writes, in the folder 3d/:
        azores_express.glb     the model with its parts named and coloured (Blender, Rhino, Windows 3D Viewer, web)
        azores_express.obj     the same as OBJ + MTL (most CAD and 3D programs)
        azores_express.stl     one closed surface per part, no colours (meshing, 3D printing)
        hull.stl               the hull alone, base line to main deck
        azores_express_3d.html interactive viewer (opens in a browser; parts can be switched on and off)
        d8_mesh_hydrostatics.json   volume, LCB, KB and waterplane of the hull mesh at the design draught

Axes as in d8_ship.py: x from the AP forward, y to starboard, z up from the base line, metres.
The hull is the program's (make_hull at the closed C_B, T and LCB); it is sampled on stations and waterlines and
closed with the deck, the bottom and the transom, so the mesh is a closed solid and its volume can be checked.
The details (inner hull, cell guides, hatches, lashing bridges, deckhouse windows, funnel, propeller, rudder,
LNG piping) are in d8_3d_details.py, each sized from the program or the GA. The viewer embeds three.js from
vendor/three (MIT licence), so it opens with no internet.
"""
import base64
import json
import os
import sys

import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "3d")
sys.path.insert(0, HERE)

import d8_ship                                   # noqa: E402  (puts the program's folder on the path)
from make_hull import hull_y                     # noqa: E402

A = json.load(open(os.path.join(HERE, "d8_layout.json")))
L, B, D, T = A["L"], A["B"], A["D"], A["T"]

COLOURS = {                                       # RGBA, 0-255
    "hull_bottom": (150, 40, 35, 255),            # antifouling red, below the design waterline
    "hull_topside": (40, 55, 80, 255),
    "deck": (120, 125, 130, 255),
    "forecastle": (40, 55, 80, 255),
    "deckhouse": (235, 235, 230, 255),
    "wheelhouse_wings": (235, 235, 230, 255),
    "casing": (235, 235, 230, 255),
    "hatch_covers": (70, 95, 90, 255),
    "hatch_coamings": (120, 125, 130, 255),
    "lashing_bridges": (200, 175, 60, 255),
    "cell_guides": (110, 115, 120, 255),
    "bulkheads_cargo": (230, 160, 40, 255),
    "bulkhead_collision": (220, 30, 30, 255),
    "bulkheads_other": (200, 200, 60, 255),
    "lng_tank": (245, 245, 245, 255),
    "lng_tcs": (240, 140, 30, 255),
    "lng_bunkering": (240, 140, 30, 255),
    "vent_mast": (240, 140, 30, 255),
    "propeller": (190, 150, 60, 255),
    "rudder": (150, 40, 35, 255),
}
RNG = np.random.default_rng(8)                      # fixed seed: the same colours every run
BOX_COLOURS = [(30, 90, 160), (200, 60, 40), (40, 130, 70), (220, 170, 40), (110, 110, 120), (150, 60, 120),
               (230, 120, 30), (60, 150, 160)]       # a few container liveries, picked by row and tier


# ==== the hull ========================================================================================================
def hull_grid(hull, z_top, nx=360, nz=70):
    """Stations and waterlines from the transom to the bulb tip, up to z_top; half-breadths on that grid."""
    xs = np.linspace(A["x_min"] - 0.02, A["x_max"] + 0.02, nx)
    zs = np.linspace(0.0, z_top, nz)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    Y = np.clip(hull_y(hull, X, Z), 0.0, None)
    return xs, zs, Y


def closed_hull(xs, zs, Y):
    """A closed mesh from half-breadths Y (stations x waterlines): both sides, the flat of bottom at z = zs[0],
    the lid at z = zs[-1] and the two ends. Where the hull has no breadth the two sides meet on the centre plane
    (faces of zero area, harmless for the volume). Faces point outwards."""
    nx, nz = Y.shape
    idx = lambda side, i, j: side * nx * nz + i * nz + j                 # noqa: E731
    v = np.zeros((2 * nx * nz, 3))
    for side, sgn in ((0, 1.0), (1, -1.0)):
        for i in range(nx):
            v[side * nx * nz + i * nz: side * nx * nz + (i + 1) * nz] = np.column_stack(
                [np.full(nz, xs[i]), sgn * Y[i], zs])
    f = []
    for i in range(nx - 1):
        for j in range(nz - 1):
            a, b, c, d = idx(0, i, j), idx(0, i + 1, j), idx(0, i + 1, j + 1), idx(0, i, j + 1)
            f += [(a, b, c), (a, c, d)]                                  # starboard, normal to +y
            a, b, c, d = idx(1, i, j), idx(1, i + 1, j), idx(1, i + 1, j + 1), idx(1, i, j + 1)
            f += [(a, c, b), (a, d, c)]                                  # port, normal to -y
        for j, up in ((0, False), (nz - 1, True)):                       # bottom and lid
            a, b, c, d = idx(0, i, j), idx(0, i + 1, j), idx(1, i + 1, j), idx(1, i, j)
            f += [(a, c, b), (a, d, c)] if up else [(a, b, c), (a, c, d)]
    for i, fwd in ((0, False), (nx - 1, True)):                          # transom and bow end
        for j in range(nz - 1):
            a, b, c, d = idx(0, i, j), idx(0, i, j + 1), idx(1, i, j + 1), idx(1, i, j)
            f += [(a, b, c), (a, c, d)] if fwd else [(a, c, b), (a, d, c)]
    m = trimesh.Trimesh(v, np.array(f), process=False)
    m.merge_vertices()                     # the two sides share their points on the centre plane
    trimesh.repair.fix_normals(m)          # consistent winding, normals out
    if m.volume < 0:
        m.invert()
    return m


def bottom_strip(xs, y0):
    n = len(xs)
    v = np.vstack([np.column_stack([xs, -y0, np.zeros(n)]), np.column_stack([xs, y0, np.zeros(n)])])
    f = [(i, n + i + 1, i + 1) for i in range(n - 1)] + [(i, n + i, n + i + 1) for i in range(n - 1)]   # down
    return trimesh.Trimesh(v, np.array(f), process=False)


def deck_strip(xs, yd, z):
    n = len(xs)
    v = np.vstack([np.column_stack([xs, -yd, np.full(n, z)]), np.column_stack([xs, yd, np.full(n, z)])])
    f = [(i, i + 1, n + i + 1) for i in range(n - 1)] + [(i, n + i + 1, n + i) for i in range(n - 1)]   # up
    return trimesh.Trimesh(v, np.array(f), process=False)


def transom(xs, zs, Y):
    """The flat transom at the aft end of the grid."""
    m = len(zs)
    v = np.vstack([np.column_stack([np.full(m, xs[0]), -Y[0], zs]), np.column_stack([np.full(m, xs[0]), Y[0], zs])])
    f = [(j, m + j + 1, m + j) for j in range(m - 1)] + [(j, j + 1, m + j + 1) for j in range(m - 1)]   # aft
    return trimesh.Trimesh(v, np.array(f), process=False)


def hull_parts(hull):
    """The hull in two colours (below and above the design waterline), the deck, and the whole hull as one solid."""
    nz_low, nz_up = 40, 40
    xs = np.linspace(A["x_min"] - 0.02, A["x_max"] + 0.02, 560)
    z_low = np.linspace(0.0, T, nz_low)
    z_up = np.linspace(T, D, nz_up)
    Yl = np.clip(hull_y(hull, *np.meshgrid(xs, z_low, indexing="ij")), 0.0, None)
    Yu = np.clip(hull_y(hull, *np.meshgrid(xs, z_up, indexing="ij")), 0.0, None)
    below = closed_hull(xs, z_low, Yl)
    zs = np.concatenate([z_low, z_up[1:]])
    whole = closed_hull(xs, zs, np.hstack([Yl, Yu[:, 1:]]))

    # for the picture: each side its own surface (the two sides must not share points on the centre plane, or the
    # shading at the stem and the stern averages to nothing), and the deck as a strip at z = D
    def side(zg, Yg, sgn):
        n, m = Yg.shape
        X, Z = np.meshgrid(xs, zg, indexing="ij")
        v = np.stack([X, sgn * Yg, Z], -1).reshape(-1, 3)
        f = []
        for i in range(n - 1):
            for j in range(m - 1):
                a, b, c, d = i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1
                f += [(a, c, b), (a, d, c)] if sgn > 0 else [(a, b, c), (a, c, d)]    # normals outwards
        return trimesh.Trimesh(v, np.array(f), process=False)

    shell_b = trimesh.util.concatenate([side(z_low, Yl, s_) for s_ in (1, -1)] + [bottom_strip(xs, Yl[:, 0])])
    shell_a = trimesh.util.concatenate([side(z_up, Yu, s_) for s_ in (1, -1)] + [transom(xs, z_up, Yu)])
    deck = deck_strip(xs, Yu[:, -1], D)
    return dict(hull_bottom=shell_b, hull_topside=shell_a, deck=deck), whole, below


# ==== simple solids ===================================================================================================
def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=(x1 - x0, y1 - y0, z1 - z0))
    b.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    return b


def prism(outline_xy, z0, z1):
    """A vertical prism on a closed outline (list of (x, y), counter-clockwise or not)."""
    from shapely.geometry import Polygon
    poly = Polygon(outline_xy).buffer(0)
    return trimesh.creation.extrude_polygon(poly, z1 - z0).apply_translation((0, 0, z0))


def section_plate(hull, x, z_bottom=0.0, z_top=None, n=60):
    """A transverse bulkhead: the hull section at x from z_bottom to the deck, as a thin plate (0.1 m)."""
    z_top = D if z_top is None else z_top
    zs = np.linspace(z_bottom, z_top, n)
    ys = np.clip(hull_y(hull, np.full_like(zs, x), zs) - 0.15, 0.0, None)     # 15 cm inside the shell
    pts = [(y, z) for y, z in zip(ys, zs) if y > 0.02]
    if len(pts) < 3:
        return None
    outline = [(y, z) for y, z in pts] + [(-y, z) for y, z in reversed(pts)]
    from shapely.geometry import Polygon
    plate = trimesh.creation.extrude_polygon(Polygon(outline).buffer(0), 0.1)     # in (y, z), along +x
    # extrude_polygon builds in x-y and extrudes along z: turn it so that (y, z) -> (y, z) and the thickness is x
    m = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
    plate.apply_transform(m)
    plate.apply_translation((x - 0.05, 0, 0))
    return plate


def merged(meshes, colour=None, colours=None, flat=True):
    """One mesh from many, coloured. flat: every face keeps its own vertices, so boxes shade with sharp edges."""
    meshes = [m for m in meshes if m is not None]
    if flat:
        meshes = [m.copy() for m in meshes]
        for m in meshes:
            m.unmerge_vertices()
    out = trimesh.util.concatenate(meshes)
    if colours is not None:                                  # one colour per input mesh
        vc = np.vstack([np.tile(c, (len(m.vertices), 1)) for m, c in zip(meshes, colours)])
        out.visual = trimesh.visual.ColorVisuals(out, vertex_colors=vc)
    elif colour is not None:
        out.visual = trimesh.visual.ColorVisuals(out, vertex_colors=np.tile(colour, (len(out.vertices), 1)))
    return out


# ==== the parts =======================================================================================================
def containers(where):
    boxes, cols = [], []
    for c in A["slots"]:
        if c["where"] != where:
            continue
        lx, wy, hz = A["l_c"] - 0.06, A["b_c"] - 0.06, A["h_c"] - 0.04     # a small gap so the boxes read apart
        boxes.append(box(c["x"] - lx / 2, c["x"] + lx / 2, c["y"] - wy / 2, c["y"] + wy / 2, c["z"], c["z"] + hz))
        k = (int(c["row"]) * 3 + int(c["tier"]) // 2 + int(c["bay"]) * 5) % len(BOX_COLOURS)
        shade = 0.85 + 0.3 * RNG.random()                       # boxes of one line are never quite the same colour
        cols.append(tuple(int(min(255, ch * shade)) for ch in BOX_COLOURS[k]) + (255,))
    return merged(boxes, colours=cols)


def build(hull, ship):
    import inputs as I
    import d8_3d_details as X

    parts, whole, below = hull_parts(hull)
    P = {k: merged([m], COLOURS[k], flat=False) for k, m in parts.items()}

    fe = A["fc"]["edge"]
    fc_outline = [(x, -y) for x, y in fe] + [(x, y) for x, y in reversed(fe)]
    bulwark, pockets = X.bulwark_and_anchors(A, hull)
    P["forecastle"] = merged([prism(fc_outline, D - 0.05, A["fc"]["top"])] + bulwark, COLOURS["forecastle"])
    P["anchor_pockets"] = merged(pockets + X.thruster_openings(A, hull), X.DARK)

    walls, decks, glass, wings, mast = X.deckhouse(A)
    P["deckhouse"] = merged(walls + decks, COLOURS["deckhouse"])
    P["windows"] = merged(glass, X.GLASS)
    P["wheelhouse_wings"] = merged(wings + mast, COLOURS["wheelhouse_wings"])

    casing, louvres, body, top = X.funnel(A)
    P["casing"] = merged(casing + body, COLOURS["casing"])
    P["funnel_top"] = merged(top + louvres, X.DARK)

    coamings, covers = X.hatches(A)
    P["hatch_coamings"] = merged(coamings, COLOURS["hatch_coamings"])
    P["hatch_covers"] = merged(covers, COLOURS["hatch_covers"])
    P["lashing_bridges"] = merged(X.lashing_bridges(A), COLOURS["lashing_bridges"])
    P["cell_guides"] = merged(X.cell_guides(A, hull), COLOURS["cell_guides"])
    P["inner_hull"] = merged(X.inner_hull(A, hull), X.GREY_STRUCT, flat=False)

    cargo, other = [], []
    for b in A["bulkheads"]:
        plate = section_plate(hull, b["x"])
        if b["name"] == "collision bhd":
            P["bulkhead_collision"] = merged([plate], COLOURS["bulkhead_collision"])
        elif b["kind"] == "WT" and b["name"] in ("hold bhd", "fwd hold bhd", "engine room fwd bhd"):
            cargo.append(plate)
        elif b["kind"] == "WT":
            other.append(plate)
    P["bulkheads_cargo"] = merged(cargo, COLOURS["bulkheads_cargo"])
    P["bulkheads_other"] = merged(other, COLOURS["bulkheads_other"])

    t = A["tank"]
    cyl = trimesh.creation.cylinder(radius=t["diameter"] / 2, height=t["length"] - 1.2, sections=48)
    cyl.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, (1, 0, 0)))   # axis along y
    cyl.apply_translation((t["x"], 0, t["z"]))
    heads = []
    for s in (-1, 1):                                                    # dished heads, 0.6 m deep (as the GA)
        sph = trimesh.creation.icosphere(subdivisions=3, radius=1.0)
        sph.apply_scale((t["diameter"] / 2, 0.6, t["diameter"] / 2))
        sph.apply_translation((t["x"], s * (t["length"] / 2 - 0.6), t["z"]))
        heads.append(sph)
    saddles = [box(t["x"] - t["diameter"] * 0.42, t["x"] + t["diameter"] * 0.42, s * t["length"] * 0.3 - 0.3,
                   s * t["length"] * 0.3 + 0.3, D, t["z"] - t["diameter"] * 0.25) for s in (-1, 1)]
    P["lng_tank"] = merged([cyl] + heads + saddles, COLOURS["lng_tank"])
    q = A["tcs"]
    P["lng_tcs"] = merged([box(q["x"] - q["along"] / 2, q["x"] + q["along"] / 2, -q["across"] / 2, q["across"] / 2,
                               q["z0"], q["z1"])], COLOURS["lng_tcs"])
    P["lng_bunkering"] = merged([box(b["xa"], b["xf"], min(b["y_in"], b["y_out"]), max(b["y_in"], b["y_out"]), D,
                                     D + 1.2) for b in A["bunker"]], COLOURS["lng_bunkering"])
    vm = A["vent"]
    mast = trimesh.creation.cylinder(radius=0.18, height=vm["z1"] - vm["z0"], sections=16)
    mast.apply_translation((vm["x"], vm["y"], (vm["z0"] + vm["z1"]) / 2))
    P["vent_mast"] = merged([mast] + X.lng_piping(A), COLOURS["vent_mast"])

    pr = ship["prop"]
    P["propeller"] = merged(X.propeller(A, I.Z_BLADES, float(pr["AE"]), PITCH_RATIO), COLOURS["propeller"],
                            flat=False)
    z_r = float(np.interp(0.0, [p[0] for p in A["lines"]["bottom"]], [p[1] for p in A["lines"]["bottom"]]))
    P["rudder"] = merged(X.rudder(A, z_r + 0.2), COLOURS["rudder"])

    P["containers_hold"] = containers("hold")
    P["containers_deck"] = containers("deck")
    return P, whole, below


PITCH_RATIO = 1.12      # P/D of the propeller at D = 0.80 T (inputs.py, comment on ETA0, STU-SP02.3)


# ==== check: hydrostatics of the mesh (STU-D8.1) ======================================================================
def mesh_hydrostatics(below):
    """Volume, centre and waterplane of the hull mesh closed at the design waterline. The waterplane is the lid at
    z = T: its area and centroid from the triangles that lie in that plane."""
    V = below.volume
    cx, cy, cz = below.center_mass
    tri = below.vertices[below.faces]
    lid = np.all(np.isclose(tri[:, :, 2], T), axis=1)
    areas = trimesh.triangles.area(tri[lid])
    cents = tri[lid].mean(axis=1)
    Awp = float(areas.sum())
    xF = float((areas * cents[:, 0]).sum() / Awp)
    # transverse inertia of the waterplane, from the triangles (second moment about the centreline)
    I_T = 0.0
    for t_, a in zip(tri[lid], areas):
        ys = t_[:, 1]
        I_T += a / 6.0 * (ys[0] ** 2 + ys[1] ** 2 + ys[2] ** 2 + ys[0] * ys[1] + ys[1] * ys[2] + ys[0] * ys[2])
    return dict(V=V, Delta=RHO * V, LCB_m=float(cx), LCB_pct=(float(cx) - L / 2) / L * 100, KB=float(cz),
                Awp=Awp, LCF_pct=(xF - L / 2) / L * 100, BM=I_T / V, KM=float(cz) + I_T / V, TPC=RHO * Awp / 100,
                C_B=V / (L * B * T), C_WP=Awp / (L * B))


RHO = 1.030     # t/m3 on the moulded volume, as Stage 3 of the program counts the displacement (1.025 x shell)


# ==== output ==========================================================================================================
def write(P, whole, below):
    os.makedirs(OUT, exist_ok=True)
    scene = trimesh.Scene()
    for name, m in P.items():
        scene.add_geometry(m, node_name=name, geom_name=name)
    # glTF reads vertex colours as linear light; the colours above are the usual (sRGB) ones, so convert them for the
    # GLB only (OBJ and STL keep them as they are)
    glb_scene = trimesh.Scene()
    for name, m in P.items():
        g = m.copy()
        vc = np.array(g.visual.vertex_colors, dtype=float)
        vc[:, :3] = 255.0 * (vc[:, :3] / 255.0) ** 2.2
        g.visual = trimesh.visual.ColorVisuals(g, vertex_colors=vc.round().astype(np.uint8))
        glb_scene.add_geometry(g, node_name=name, geom_name=name)
    # glTF has y up: turn the ship so that z (up) becomes y, x stays forward
    up = trimesh.transformations.rotation_matrix(-np.pi / 2, (1, 0, 0))
    scene_y_up = glb_scene
    scene_y_up.apply_transform(up)
    glb = scene_y_up.export(file_type="glb", include_normals=True)
    with open(os.path.join(OUT, "azores_express.glb"), "wb") as f:
        f.write(glb)
    scene.export(os.path.join(OUT, "azores_express.obj"), file_type="obj")
    trimesh.util.concatenate(list(P.values())).export(os.path.join(OUT, "azores_express.stl"))
    whole.export(os.path.join(OUT, "hull.stl"))
    html = open(os.path.join(HERE, "d8_viewer_template.html")).read()
    html = html.replace("__IMPORTMAP__", import_map())
    html = html.replace("__GLB_BASE64__", base64.b64encode(glb).decode())
    html = html.replace("__TITLE__", f"Azores Express, {A['particulars']['TEU']:,} TEU: 3D model")
    html = html.replace("window.DRAUGHT || 6.93", f"{T:.3f}")
    with open(os.path.join(OUT, "azores_express_3d.html"), "w") as f:
        f.write(html)


def import_map():
    """three.js for the viewer. With the files in vendor/three (MIT licence) they go inside the HTML as data URLs,
    so the viewer opens with no internet; without them it loads three.js from the jsDelivr CDN."""
    files = {"three": "three.module.min.js",
             "three/addons/controls/OrbitControls.js": "OrbitControls.js",
             "three/addons/loaders/GLTFLoader.js": "GLTFLoader.js",
             "three/addons/utils/BufferGeometryUtils.js": "BufferGeometryUtils.js",
             "three/addons/environments/RoomEnvironment.js": "RoomEnvironment.js"}
    folder = os.path.join(HERE, "vendor", "three")
    if not all(os.path.exists(os.path.join(folder, f)) for f in files.values()):
        cdn = "https://cdn.jsdelivr.net/npm/three@0.160.0/"
        return json.dumps({"imports": {"three": cdn + "build/three.module.js", "three/addons/": cdn + "examples/jsm/"}})
    imports = {}
    for key, f in files.items():
        src = open(os.path.join(folder, f), encoding="utf-8").read()
        src = src.replace("'../utils/BufferGeometryUtils.js'", "'three/addons/utils/BufferGeometryUtils.js'")
        imports[key] = "data:text/javascript;base64," + base64.b64encode(src.encode()).decode()
    return json.dumps({"imports": imports})


def main():
    ship, hull, fb = d8_ship.ship_of_record()
    P, whole, below = build(hull, ship)
    write(P, whole, below)
    h = mesh_hydrostatics(below)
    prog = {}
    import csv
    with open(os.path.join(HERE, "..", "program", "results", "D8_hydrostatics.csv")) as f:
        for r in csv.DictReader(f):
            prog[r["quantity"]] = r
    h["program"] = {k: float(v["hull"]) for k, v in prog.items() if v["hull"]}
    with open(os.path.join(OUT, "d8_mesh_hydrostatics.json"), "w") as f:
        json.dump(h, f, indent=1)
    print(f"3D model written to {OUT}")
    print(f"  parts: {', '.join(P)}")
    open_edges = len(trimesh.grouping.group_rows(whole.edges_sorted, require_count=1))
    print(f"  containers: {len(A['slots'])} boxes; hull solid: {open_edges} open edges (closed), "
          f"volume to the deck {abs(whole.volume):,.0f} m3")
    print("HYDROSTATICS OF THE MESH at T = {:.3f} m (program, D8_hydrostatics.csv, in brackets)".format(T))
    pr = h["program"]
    print(f"  displacement {h['Delta']:,.0f} t ({pr['displacement [t]']:,.0f});  C_B {h['C_B']:.4f} "
          f"({pr['C_B']:.4f});  LCB {h['LCB_pct']:+.2f} % L ({pr['LCB [% L, + fwd]']:+.2f})")
    print(f"  KB {h['KB']:.3f} m ({pr['KB [m]']:.3f});  BM {h['BM']:.3f} m ({pr['BM [m]']:.3f});  "
          f"C_WP {h['C_WP']:.4f} ({pr['C_WP']:.4f});  TPC {h['TPC']:.2f} t/cm ({pr['TPC']:.2f});  "
          f"LCF {h['LCF_pct']:+.2f} % L ({pr['LCF']:+.2f})")


if __name__ == "__main__":
    main()
