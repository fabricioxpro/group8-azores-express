"""d8_ship.py : the arrangement of the Azores Express, for the drawings (general arrangement, lines, 3D).

The main dimensions, the hull, the container slots and the LNG tank all come from the program (folder ../program),
for the ship of record x = D6_IS_X of inputs.py. Nothing is typed in twice: if the program changes, run this file again
and then the drawing scripts.

What this file adds is the arrangement the program does not decide: where the watertight bulkheads go, the deckhouse
on the forecastle, the engine casing, the tank connection space, the bunkering stations and the vent mast. These are the
constants in the block ARRANGEMENT below, each with where it comes from. The checks at the end print whether they meet
the rules (collision bulkhead, vent mast, sight line ahead) and whether the slots drawn add up to the program's count.

Axes, in metres:  x from the aft perpendicular (AP), + forward;  y from the centreline, + starboard;  z from the base line.

    python d8_ship.py          writes d8_layout.json (read by d8_ga.py, d8_lines.py, d8_3d.py) and d8_checks.txt
"""
import json
import os
import sys
from math import ceil, sqrt

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "program"))

import inputs as I                      # noqa: E402  (the program's folder has to be on the path first)
import main                             # noqa: E402
import stage2                           # noqa: E402
from stage1 import L_AP, L_ER, L_FP     # noqa: E402
from stage4 import positions            # noqa: E402
from make_hull import hull_y            # noqa: E402
from freeboard import P as FB           # noqa: E402

# ==== ARRANGEMENT (choices made for the drawings) =====================================================================
# Collision bulkhead. SOLAS II-1/12.1-12.2: between min(0.05 Lf, 10 m) and max(0.08 Lf, 0.05 Lf + 3 m) aft of the
# reference point P; with a bulb, P is forward of the FP by the least of half the bulb extension, 0.015 Lf and 3 m.
# The program's fore peak length L_FP_m = 15.1 m puts it at x = 165.7 m, which is too far aft (checked below), so the
# collision bulkhead goes to 171.0 m. The space between 165.7 and 171.0 m becomes a deep ballast tank with the fresh
# water tanks above it; the fore peak tank and the deep tank together are the program's "FP" tank (same water).
X_COLLISION = 171.0
# Watertight bulkheads in the cargo space: one every two 40 ft holds (26.2 m), the foremost hold is a single 40 ft
# hold. The other hold ends are non-watertight support bulkheads (cell-guide frames). Holds numbered from forward.
HOLDS_PER_COMPARTMENT = 2
# Forecastle, as the freeboard calculation assumes it (freeboard.py: FB_E = 0.07 L long, FB_FC_H = 2.6 m high)
FC_HEIGHT = FB["FB_FC_H"]
BULWARK = 1.0                           # m, bulwark on the forecastle (ASSUMED)
FC_FLARE = 1.5                          # m, the forecastle side flares out this much over its 2.6 m height, about 30 deg
                                        # (ASSUMED: the offsets of make_hull stop at the main deck)
# Deckhouse: dh_l x 18 m, dh_layers tiers of ERECTION_LAYER (inputs.py), standing on the forecastle deck;
# the top tier is the wheelhouse. Bridge wings out to the ship's side (SOLAS V/22.1.6: the side visible from the wing)
DH_BREADTH = 18.0                       # inputs.py, TONNAGE_ERECTIONS: the widest the deckhouse can be. Forward of
                                        # x = 165 m the forecastle is narrower than that, so the deckhouse follows its
                                        # side (footprint below); the tonnage block of the program keeps 12 x 18 m
WINDOW_SILL = 1.0                       # m, lower edge of the wheelhouse front windows above its floor (ASSUMED)
MAST_HEIGHT = 5.0                       # m, radar and signal mast on the wheelhouse top (ASSUMED)
# Engine casing and funnel, at the stern over the steering gear (the deck bays over the engine room carry the LNG tank
# and containers). Air intakes of the engine room on the aft face of the casing.
CASING_X = (0.5, 7.0)                   # m from the AP (ASSUMED)
CASING_HALF_WIDTH = 3.0                 # m (ASSUMED)
FUNNEL_TOP = 28.0                       # m above base, about 2.3 m over the top of the deck stack (ASSUMED)
# LNG: tank connection space (TCS) on top of the tank (dome-mounted), bunkering stations P and S beside the tank ends
# (open deck, naturally ventilated, IGF 8.3.1.1), vent mast on the starboard side aft of the bunkering station.
TCS_SIZE = (3.0, 4.0, 2.5)              # m: along, across, high (ASSUMED)
BUNKER_STATION = (4.5, 3.0)             # m: along, across, at the ship's side (ASSUMED)
VENT_MAST_XY = (9.0, 11.0)              # m from the AP and from the centreline (ASSUMED, checked below)
VENT_OUTLET_Z = 30.0                    # m above base (checked below against IGF 6.7.2.7)
# Propeller and rudder (drawn only): propeller diameter from the power prediction (ship["prop"]["Dp"])
PROP_X = 3.0                            # m, propeller plane forward of the AP (ASSUMED, as the KCS: about 0.017 L)
PROP_TIP_CLEARANCE = 0.2                # m, blade tip above the base line (ASSUMED; the hull above the disc limits it)
THRUSTER_X, THRUSTER_Z, THRUSTER_D = 176.5, 3.2, 1.9    # bow thruster tunnel, centre and diameter (ASSUMED)


def ship_of_record():
    """Closes the ship of inputs.D6_IS_X with the program. Returns (ship, hull, fb)."""
    r = main.design(I.D6_IS_X)
    if r is None or r["status"] == "REJECTED":
        raise SystemExit("the program could not close the ship of record")
    return r["ship"], r["hull"], r["fb"]


# ---- the hull outline ----------------------------------------------------------------------------------------------
def hull_extent(hull, z, x_lo=-10.0, x_hi=195.0, n=4101):
    """Aftmost and foremost x of the hull at the height z (the stern and stem contour)."""
    xs = np.linspace(x_lo, x_hi, n)
    ys = np.array([hull_y(hull, x, z) for x in xs])
    inside = xs[ys > 0.01]
    return float(inside.min()), float(inside.max())


def stem_and_stern(hull, D):
    """Profile contour: (x_aft, x_fwd) at a set of heights, plus the length overall and the bulb."""
    zs = np.round(np.concatenate([np.linspace(0, 2, 9), np.linspace(2.25, D, 50)]), 4)
    ends = [(float(z), *hull_extent(hull, z)) for z in zs]
    x_min = min(e[1] for e in ends)
    x_max = max(e[2] for e in ends)
    return ends, x_min, x_max


def outlines(hull, D, x_mid):
    """The hull lines the GA needs: the profile (keel, stern, stem), the deck edge
    (half-breadth at D), the bottom height along the ship and the section at x_mid. Lists of (a, b) in metres."""
    xs = np.arange(-6.0, 190.0, 0.1)
    zs = np.arange(0.0, D + 1e-9, 0.02)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    Y = hull_y(hull, X, Z)
    # the stern and the stem: the aftmost and foremost x with breadth at every height. The offsets are a grid
    # (stations 0.16 m, waterlines 0.1 m), so these come in small steps; a running mean over 1.6 m of height takes
    # them out without touching the shape (the bulb is 6 m high)
    x_aft, x_fwd = [], []
    for j in range(len(zs)):
        w = np.nonzero(Y[:, j] > 0.005)[0]
        x_aft.append(xs[w[0]])
        x_fwd.append(xs[w[-1]])
    n = 40
    smooth = lambda a: np.convolve(np.pad(a, n, mode="edge"), np.ones(2 * n + 1) / (2 * n + 1), "valid")   # noqa: E731
    x_aft, x_fwd = smooth(np.array(x_aft)), smooth(np.array(x_fwd))
    profile = ([(float(x), float(z)) for x, z in zip(x_aft[::-1], zs[::-1])]
               + [(float(x), float(z)) for x, z in zip(x_fwd, zs)])
    wet = Y > 0.005
    bottom = [(float(x), float(zs[np.argmax(w)])) for x, w in zip(xs, wet) if w.any()]
    xd = np.arange(-6.0, 190.0, 0.25)
    yd = hull_y(hull, xd, np.full_like(xd, D))
    deck = [(float(x), float(y)) for x, y in zip(xd, yd) if y > 0.005]
    zm = np.linspace(0.0, D, 120)
    ym = hull_y(hull, np.full_like(zm, x_mid), zm)
    section = [(float(y), float(z)) for y, z in zip(ym, zm)]
    return dict(profile=profile, bottom=bottom, deck_edge=deck, section=section, x_section=x_mid)


# ---- the container slots -------------------------------------------------------------------------------------------
def row_offsets(n, pitch):
    """y of n rows side by side, centred on the centreline."""
    return [(i - (n - 1) / 2) * pitch for i in range(n)]


def row_number(y, n, pitch):
    """ISO 9711 style: 00 on the centreline (odd number of rows), starboard odd, port even, from the centre out."""
    if n % 2 == 1:
        m = round(y / pitch)
        return "00" if m == 0 else (f"{2 * m - 1:02d}" if m > 0 else f"{-2 * m:02d}")
    m = round(abs(y) / pitch + 0.5)
    return f"{2 * m - 1:02d}" if y > 0 else f"{2 * m:02d}"


def box_x(x_bay, aft_half):
    """Aft end of a 20 ft box in a bay. A 40 ft hold is bulkhead space / 2 + clearance + box + gap + box + clearance +
    bulkhead space / 2 (inputs.py: hold_len = 2 l_c + 2 g_LB + g_LF + t_BH)."""
    if aft_half:
        return x_bay + I.t_BH / 2 + I.g_LB
    return x_bay + I.bay - I.t_BH / 2 - I.g_LB - I.l_c


def slots(ship, hull):
    """Every TEU slot: dict(where, bay, row, tier, x, y, z) with x, y the centre and z the bottom of the box.
    The rows and tiers are counted exactly as stage2.count does (same functions), so the totals must match."""
    L, D = ship["L"], ship["D"]
    x0 = L_AP(L) + L_ER(L)
    n_deck_bays = ship["n_B"] + I.n_l
    out = []

    def bay_number(k_deck):                 # 20 ft bays numbered from forward: 01, 03, 05 ...
        return f"{2 * (n_deck_bays - 1 - k_deck) + 1:02d}"

    pitch_h = I.b_c + I.g_BF
    for k in range(0, ship["n_B"], 2):                       # holds of two bays, from aft
        x_aft = x0 + I.bay * k + 0.3
        x_fwd = x0 + I.bay * (k + 2) - 0.3
        xs = [x_aft + (x_fwd - x_aft) * q / 4 for q in range(5)]
        for t in range(ship["n_T"]):
            z0 = I.h_DB + t * (I.h_c + I.gap)
            z1 = min(z0 + I.h_c, D)
            r = min(stage2.rows_in_hold(hull, xs, z0, z1), ship["n_R"])
            r = max(0, ship["n_R"] - 2 * ceil((ship["n_R"] - r) / 2))
            ys = row_offsets(ship["n_R"], pitch_h)
            keep = ys[(ship["n_R"] - r) // 2: (ship["n_R"] - r) // 2 + r]
            for j in (k, k + 1):
                xb = x0 + I.bay * j
                xc = box_x(xb, aft_half=(j % 2 == 0)) + I.l_c / 2
                for y in keep:
                    out.append(dict(where="hold", bay=bay_number(j + I.n_l), row=row_number(y, ship["n_R"], pitch_h),
                                    tier=f"{2 * t + 2:02d}", x=xc, y=y, z=z0))

    z_hatch = D + I.h_CO + I.t_cover
    for k in range(ship["tank_bays"], n_deck_bays):          # the bays under the LNG tank carry nothing
        xb = x0 + I.bay * (k - I.n_l)
        r = min(stage2.rows_on_deck(hull, xb + 0.3), stage2.rows_on_deck(hull, xb + I.bay - 0.3))
        tiers = ship["n_TD"] if k < I.n_l else min(ship["n_TD"], stage2.tiers_visible(hull, xb + I.bay))
        xc = box_x(xb, aft_half=((k - I.n_l) % 2 == 0)) + I.l_c / 2
        for t in range(tiers):
            for y in row_offsets(r, I.deck_pitch):
                out.append(dict(where="deck", bay=bay_number(k), row=row_number(y, r, I.deck_pitch),
                                tier=f"{82 + 2 * t}", x=xc, y=y, z=z_hatch + t * (I.h_c + I.gap)))
    return out


# ---- the arrangement -----------------------------------------------------------------------------------------------
def bulkheads(ship):
    """Transverse bulkheads, aft to forward: dict(x, kind 'WT' or 'support', name)."""
    L = ship["L"]
    x0 = L_AP(L) + L_ER(L)
    n_holds = ship["n_B"] // 2                               # 40 ft holds
    ends = [x0 + 2 * I.bay * k for k in range(n_holds + 1)]  # hold ends, aft to forward
    # watertight every HOLDS_PER_COMPARTMENT holds counted from the forward end; the foremost may be a single hold
    wt = {n_holds, n_holds - 1, 0} | set(range(n_holds - 1, -1, -HOLDS_PER_COMPARTMENT))
    out = [dict(x=L_AP(L), kind="WT", name="aft peak bhd")]
    for i, x in enumerate(ends):
        name = "engine room fwd bhd" if i == 0 else ("fwd hold bhd" if i == n_holds else "hold bhd")
        out.append(dict(x=x, kind="WT" if i in wt else "support", name=name))
    out.append(dict(x=X_COLLISION, kind="WT", name="collision bhd"))
    return out


def cargo_holds(bhds):
    """The watertight cargo compartments between the WT bulkheads of the cargo space, numbered from forward."""
    xs = sorted(b["x"] for b in bhds if b["kind"] == "WT" and b["name"] not in ("aft peak bhd", "collision bhd"))
    pairs = list(zip(xs[:-1], xs[1:]))[::-1]
    return [dict(no=i + 1, xa=a, xf=f) for i, (a, f) in enumerate(pairs)]


def arrangement(ship, hull, fb):
    L, B, D, T = ship["L"], ship["B"], ship["D"], ship["T"]
    ends, x_min, x_max = stem_and_stern(hull, D)
    x_stem_deck = hull_extent(hull, D)[1]
    # the stem above the deck: carry on the rake of the last 2 m below the deck (the offsets stop at D)
    x_stem_2 = hull_extent(hull, D - 2.0)[1]
    rake = (x_stem_deck - x_stem_2) / 2.0                    # m forward per m up
    fc_top = D + FC_HEIGHT
    x_stem_fc = x_stem_deck + rake * FC_HEIGHT
    x_stem_bulwark = x_stem_deck + rake * (FC_HEIGHT + BULWARK)

    xs_pos = positions(ship, hull)                           # the program's positions (LNG tank x)
    x0 = L_AP(L) + L_ER(L)
    layer = I.ERECTION_LAYER
    dh = dict(xa=L - I.dh_l, xf=L, half_b=DH_BREADTH / 2, z0=fc_top, layer=layer, n=I.dh_layers,
              wings_half_b=B / 2)
    # forecastle deck edge: the main-deck edge pushed out by FC_FLARE all round (a dilation of the deck outline),
    # so the side flares out and the stem rakes forward by about the same amount
    xg = np.arange(L - FB["FB_E"] * L - 2.0, x_stem_deck + 0.01, 0.1)
    yg = hull_y(hull, xg, np.full_like(xg, D))

    def fc_half(x):
        near = np.abs(xg - x) <= FC_FLARE
        if not near.any():
            return 0.0
        return float(np.max(yg[near] + np.sqrt(FC_FLARE ** 2 - (xg[near] - x) ** 2)))

    x_fc = np.arange(L - FB["FB_E"] * L, x_stem_deck + FC_FLARE + 1e-6, 0.25)
    fc_edge = [(float(x), fc_half(x)) for x in x_fc]
    xs_fp = np.arange(dh["xa"], dh["xf"] + 1e-6, 0.5)
    dh["footprint"] = [(float(x), min(DH_BREADTH / 2, fc_half(x))) for x in xs_fp]
    dh["area"] = float(np.trapezoid([2 * h for _, h in dh["footprint"]], xs_fp))
    dh["wheelhouse_floor"] = fc_top + (I.dh_layers - 1) * layer
    dh["top"] = fc_top + I.dh_layers * layer
    eye = dict(x=L - I.x_eye_fwd, z=dh["wheelhouse_floor"] + I.h_eye)

    tank = dict(x=xs_pos["tank"], z=ship["tank_z"], diameter=ship["tank_D"], length=ship["tank_len"],
                volume=float(ship["tank_m3"]), side=(B - ship["tank_len"]) / 2,
                saddle=I.TANK_SADDLE, bay_xa=x0 - I.n_l * I.bay, bay_xf=x0 - I.n_l * I.bay + ship["tank_bays"] * I.bay)
    tank_top = tank["z"] + tank["diameter"] / 2
    tcs = dict(x=tank["x"], y=0.0, along=TCS_SIZE[0], across=TCS_SIZE[1], z0=tank_top - 0.3, z1=tank_top - 0.3 + TCS_SIZE[2])
    bunker = [dict(side=s, xa=tank["x"] - BUNKER_STATION[0] / 2, xf=tank["x"] + BUNKER_STATION[0] / 2,
                   y_in=s * (B / 2 - BUNKER_STATION[1]), y_out=s * B / 2, z=D) for s in (-1, 1)]
    vent = dict(x=VENT_MAST_XY[0], y=VENT_MAST_XY[1], z0=D, z1=VENT_OUTLET_Z)
    casing = dict(xa=CASING_X[0], xf=CASING_X[1], half_b=CASING_HALF_WIDTH, z0=D, z1=FUNNEL_TOP,
                  intake_x=CASING_X[0])
    Dp = float(ship["prop"]["Dp"])
    prop = dict(x=PROP_X, z=PROP_TIP_CLEARANCE + Dp / 2, D=Dp)
    bhds = bulkheads(ship)
    holds = cargo_holds(bhds)
    lines = outlines(hull, D, L / 2)
    return dict(lines=lines, L=L, B=B, D=D, T=float(T), x_min=x_min, x_max=x_max, x_stem_deck=x_stem_deck, x_stem_fc=x_stem_fc,
                x_stem_bulwark=x_stem_bulwark, profile_ends=ends, h_DB=I.h_DB, w_DH=I.w_DH, h_CO=I.h_CO,
                t_cover=I.t_cover, c_HC=I.c_HC, x0=x0, x_cargo_end=x0 + I.bay * ship["n_B"], bay=I.bay,
                hold_len=I.hold_len, l_c=I.l_c, b_c=I.b_c, h_c=I.h_c, gap=I.gap, t_BH=I.t_BH, g_LB=I.g_LB,
                deck_pitch=I.deck_pitch, z_hatch=D + I.h_CO + I.t_cover, fc=dict(xa=L - FB["FB_E"] * L, top=fc_top,
                bulwark=BULWARK, edge=fc_edge), deckhouse=dh, eye=eye, mast_top=dh["top"] + MAST_HEIGHT, tank=tank, tcs=tcs,
                bunker=bunker, vent=vent, casing=casing, prop=prop,
                thruster=dict(x=THRUSTER_X, z=THRUSTER_Z, D=THRUSTER_D), bulkheads=bhds, holds=holds,
                x_collision=X_COLLISION, z_fp_top=7.0, z_steer=8.7, n_B=ship["n_B"], n_R=ship["n_R"],
                n_T=ship["n_T"], n_TD=ship["n_TD"], n_l=I.n_l, tank_bays=ship["tank_bays"])


# ==== CHECKS ==========================================================================================================
def check_collision(hull, A):
    """SOLAS II-1/12: the collision bulkhead window, measured from the reference point P."""
    z85 = 0.85 * A["D"]
    xa, xf = hull_extent(hull, z85)
    Lf = max(0.96 * (xf - xa), xf - 0.0)            # rudder stock on the AP (x = 0)
    x_fp = xf if Lf == xf else xa + Lf              # forward end of Lf
    x_bulb = max(e[2] for e in A["profile_ends"] if e[0] <= A["T"])
    ext = max(0.0, x_bulb - x_fp)
    x_P = x_fp + min(ext / 2, 0.015 * Lf, 3.0)
    d_min, d_max = min(0.05 * Lf, 10.0), max(0.08 * Lf, 0.05 * Lf + 3.0)
    window = (x_P - d_max, x_P - d_min)
    old = A["x_cargo_end"]                          # where the program's L_FP puts it
    return dict(Lf=Lf, x_fp_LL=x_fp, bulb=ext, x_P=x_P, window=window,
                x=A["x_collision"], ok=window[0] <= A["x_collision"] <= window[1],
                x_program=old, ok_program=window[0] <= old <= window[1])


def check_vent(A):
    """IGF Code 6.7.2.7 (as IGC 8.2.10): outlet at least B/3 or 6 m above the weather deck, 6 m above the working
    area (the TCS top here) and at least 10 m from air intakes and openings to accommodation, service and control
    spaces (engine-room intakes on the aft face of the casing; the deckhouse is forward)."""
    v, c = A["vent"], A["casing"]
    need_deck = max(A["B"] / 3, 6.0)
    above_deck = v["z1"] - A["D"]
    above_work = v["z1"] - A["tcs"]["z1"]
    y_near = min(max(v["y"], -c["half_b"]), c["half_b"])     # nearest point of the intake face
    d_intake = sqrt((v["x"] - c["intake_x"]) ** 2 + (v["y"] - y_near) ** 2)
    d_dh = A["deckhouse"]["xa"] - v["x"]
    return dict(need_deck=need_deck, above_deck=above_deck, above_work=above_work, d_intake=d_intake, d_deckhouse=d_dh,
                ok=above_deck >= need_deck and above_work >= 6.0 and d_intake >= 10.0 and d_dh >= 10.0)


def check_sight(A, T_A, T_F, name):
    """SOLAS V/22.1.1: the sea ahead hidden by no more than 2 L or 500 m from the bow. The line from the eye goes over
    every obstruction ahead of it: the lower edge of the wheelhouse front windows and the forecastle bulwark at the
    stem. The one that cuts the view most (the flattest line) decides where the line meets the sea (the waterline of
    the condition, trimmed)."""
    e = A["eye"]
    dh = A["deckhouse"]
    things = {"window sill": (dh["xf"], dh["wheelhouse_floor"] + WINDOW_SILL),
              "bulwark at the stem": (A["x_stem_bulwark"], A["fc"]["top"] + A["fc"]["bulwark"])}
    which = max(things, key=lambda k: (things[k][1] - e["z"]) / (things[k][0] - e["x"]))
    xo, zo = things[which]
    L = A["L"]
    sea = lambda x: T_A + (T_F - T_A) * x / L                       # noqa: E731  waterline in ship axes
    slope = (zo - e["z"]) / (xo - e["x"])                           # negative: the line goes down ahead
    x = xo
    for _ in range(60):                                             # fixed point: line height = sea height
        x = xo + (sea(x) - zo) / slope
    blind = x - A["x_stem_bulwark"]
    limit = min(2 * L, 500.0)
    return dict(name=name, T_A=T_A, T_F=T_F, x_sea=x, z_sea=sea(x), slope=slope, over=which, x_over=xo, z_over=zo,
                blind=blind, limit=limit, ok=blind <= limit)


def main_run():
    ship, hull, fb = ship_of_record()
    A = arrangement(ship, hull, fb)
    S = slots(ship, hull)
    n_hold = sum(s["where"] == "hold" for s in S)
    n_deck = sum(s["where"] == "deck" for s in S)

    col = check_collision(hull, A)
    vent = check_vent(A)
    sights = [check_sight(A, A["T"], A["T"], "design draught, even keel"),
              check_sight(A, 7.35, 5.09, "ballast departure (BAL-D), trimmed")]   # sp07_conditions.csv

    lines = []
    say = lines.append
    say(f"SHIP OF RECORD  x = {I.D6_IS_X}")
    say(f"  L_BP {A['L']:.2f}  B {A['B']:.3f}  D {A['D']:.3f}  T {A['T']:.3f} m;  hull from x {A['x_min']:.2f} to "
        f"{A['x_max']:.2f} m (L_OA {A['x_max'] - A['x_min']:.2f} m)")
    say(f"  bays {ship['n_B']} (+{I.n_l} over the engine room), rows {ship['n_R']}, hold tiers {ship['n_T']}, deck "
        f"tiers {ship['n_TD']}, double bottom {I.h_DB:.3f} m")
    say("")
    say("CONTAINER COUNT, slots drawn (STU-D8.2)")
    say(f"  hold {n_hold} (program {ship['hold']}), deck {n_deck} (program {ship['deck']}), total {n_hold + n_deck} "
        f"TEU:  {'SAME' if (n_hold, n_deck) == (ship['hold'], ship['deck']) else 'DIFFERENT'}")
    say("")
    say("COLLISION BULKHEAD  SOLAS II-1/12")
    say(f"  Lf {col['Lf']:.2f} m (stem to rudder stock at 0.85 D), FP of Lf at x {col['x_fp_LL']:.2f} m, bulb "
        f"{col['bulb']:.2f} m forward of it, reference point P at x {col['x_P']:.2f} m")
    say(f"  allowed: x {col['window'][0]:.2f} to {col['window'][1]:.2f} m from the AP")
    say(f"  program (L_FP {L_FP(A['L']):.1f} m): x {col['x_program']:.2f} m  {'OK' if col['ok_program'] else 'NOT OK'}")
    say(f"  drawing: x {col['x']:.2f} m, {col['x_P'] - col['x']:.2f} m aft of P  {'OK' if col['ok'] else 'NOT OK'}")
    say("")
    say("LNG VENT MAST  IGF Code 6.7.2.7")
    say(f"  outlet {vent['above_deck']:.2f} m above the deck (need B/3 or 6 m = {vent['need_deck']:.2f}), "
        f"{vent['above_work']:.2f} m above the TCS top (need 6), {vent['d_intake']:.2f} m from the engine-room intakes "
        f"(need 10), {vent['d_deckhouse']:.1f} m from the deckhouse (need 10):  {'OK' if vent['ok'] else 'NOT OK'}")
    t = A["tank"]
    say(f"  tank {t['volume']:.0f} m3, {t['length']:.2f} m x {t['diameter']:.2f} m, ends {t['side']:.2f} m from the "
        f"side (IGF 5.3.3.1: B/5 = {A['B'] / 5:.2f} m)  {'OK' if t['side'] >= min(A['B'] / 5, 11.5) - 1e-6 else 'NOT OK'}")
    say("")
    say("SIGHT LINE AHEAD  SOLAS V/22.1.1 (forward bridge)")
    say(f"  eye at x {A['eye']['x']:.2f} m, {A['eye']['z']:.2f} m above base; the line goes over the "
        f"{sights[0]['over']} ({sights[0]['x_over']:.2f}, {sights[0]['z_over']:.2f})")
    for s in sights:
        say(f"  {s['name']}: T_A {s['T_A']:.2f}, T_F {s['T_F']:.2f} m: sea hidden {s['blind']:.1f} m ahead of the bow "
            f"(limit {s['limit']:.0f} m)  {'OK' if s['ok'] else 'NOT OK'}")
    say("  no cargo forward of the eye: the deck stack does not limit the view ahead (stage2.tiers_visible)")
    say("")
    dh = A["deckhouse"]
    say("DECKHOUSE ON THE FORECASTLE")
    say(f"  x {dh['xa']:.1f} to {dh['xf']:.1f} m, {dh['n']} tiers of {dh['layer']:.1f} m on the forecastle deck "
        f"({A['fc']['top']:.2f} m); it follows the forecastle side: {2 * dh['footprint'][0][1]:.1f} m wide aft, "
        f"{2 * dh['footprint'][-1][1]:.1f} m at the front, {dh['area']:.0f} m2 a tier "
        f"(the program's tonnage block takes 12 x 18 = 216 m2)")
    text = "\n".join(lines)
    print(text)

    A["checks"] = dict(collision=col, vent=vent, sight=sights, count=dict(hold=n_hold, deck=n_deck,
                                                                            prog_hold=ship["hold"],
                                                                            prog_deck=ship["deck"]))
    A["particulars"] = particulars(ship, A, fb)
    A["slots"] = S
    with open(os.path.join(HERE, "d8_layout.json"), "w") as f:
        json.dump(A, f, indent=1, default=float)
    with open(os.path.join(HERE, "d8_checks.txt"), "w") as f:
        f.write(text + "\n")
    return A


def particulars(ship, A, fb):
    """Main particulars for the title block, from the program (results/D10_datasheet.csv has the same values)."""
    return dict(L_OA=A["x_max"] - A["x_min"], L_BP=A["L"], B=A["B"], D=A["D"], T=A["T"], T_max=float(fb["T_max"]),
                C_B=float(ship["C_B"]), Delta=float(ship["Delta"]), LWT=float(ship["LWT"]), DWT=float(ship["DWT"]),
                TEU=ship["hold"] + ship["deck"], TEU_hold=ship["hold"], TEU_deck=ship["deck"],
                MCR=float(ship["P"]) / I.ENGINE_LOAD, V=I.V,
                tank_m3=float(ship["tank_m3"]), crew=I.CREW, Dp=float(ship["prop"]["Dp"]))


if __name__ == "__main__":
    main_run()
