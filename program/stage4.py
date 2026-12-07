"""stage4.py : STAGE 4, the stability check: GM at departure and arrival, and water ballast if GM is short.

T. Santos, L. Batista · Ship and Ocean Systems Design 2026 · project skeleton, Baseline A defaults

    import stage4
    s4 = stage4.check(ship, hull)    # ship: the closed ship of Stage 3 (main.py builds it);
                                     # hull: make_hull at its T, C_B

WHAT IT DOES (Papanikolaou 2026, sections 2.15.2 and 2.18; the stability presentation)
    1. KM    from the hull of make_hull.py (its own KB + BM); the approximate formulas only as a check
    2. KG    sum of W z / sum of W: light ship by groups (shares of D_S), containers tier by tier (bottom up, the
             centre at VCG_BOX of the container height), LNG, gas oil and stores at their tank heights
    3. GM  = KM - KG - free surface, in two loading conditions, which DECIDE:
             DEPARTURE  full load: all the containers, all the fuel and stores, tanks full (no free surface)
             ARRIVAL    full load: ARRIVAL share of the fuel and stores left, one slack gas-oil tank each side
       and, for completeness, two BALLAST conditions, INFORMATION ONLY (they never reject a ship):   #
             BALLAST DEPARTURE / ARRIVAL   no containers, all the ballast tank pairs full; checked GM >= GM0_IS
    4. CHECK GM >= GM_MIN in both. If short: fill the BALLAST TANK PAIRS one at a time, in their order (make_tanks:
             lowest first, from the middle of the ship outwards), always full, until GM >= GM_MIN in both
    5. WAYS OUT when ballast cannot do it: containers off the top (keep_draught), or a wider ship (rows_for)
The loop that puts the ballast in the deadweight and closes the ship again with Stage 3 is in main.py.

Every input is in inputs.py (block "STAGE 4"). The KG shares, tank heights and free surface are ASSUMED (preliminary
design): replace them by your own. The large-angle criteria of the IS Code need the hull above the waterline: later.
"""
from math import atan, ceil, degrees, radians, sin, sqrt, tan     # + atan ... tan for gz_wall
import inputs as I
from stage1 import L_AP, L_ER
from stage2 import rows_in_hold, rows_on_deck, tiers_visible
from make_hull import hull_y, hydrostatics          # hydrostatics: for the ballast conditions


# ==== 1. KM =========================================================================================================
def km_formula(B, T, C_B, C_M, C_WP):
    """The approximate formulas: Schneekluth KB and Normand BM (Papanikolaou 2.18.1, 2.18.2). Returns KB, BM."""
    KB = T * (0.9 - 0.3 * C_M - 0.1 * C_B)
    BM = (0.096 + 0.89 * C_WP ** 2) * B ** 2 / (12 * T * C_B)
    return KB, BM


def km_at(hull, T_new):
    """KM at a draught near the hull's: the hull's KM, scaled as the approximate formulas change from T to T_new."""
    h = hull["h"]
    kb0, bm0 = km_formula(hull["B"], hull["T"], h["CB"], h["CM"], h["CWP"])
    kb1, bm1 = km_formula(hull["B"], T_new, h["CB"], h["CM"], h["CWP"])
    return h["KM"] * (kb1 + bm1) / (kb0 + bm0)


def gz_wall(ship, hull, c, angles=range(0, 11)):
    """STU-D7.2: GZ at small angles of the loading condition c (condition() below), by the wall-sided
    formula GZ = sin(phi) (GM + BM tan(phi)^2 / 2) (Tupper 2013; Biran and Lopez-Pulido 2014). It holds while the
    waterline stays on the vertical sides: up to the angle at which the deck edge immerses, phi_deck = atan(freeboard /
    (B/2)) amidships. BM at the draught of c: the hull's BM, scaled as Normand's formula (as km_at scales KM).
    Returns dict(gz=[(phi, GZ)], BM, phi_deck, ok = every angle asked is below phi_deck)."""
    h = hull["h"]
    bm = (h["BM"] * km_formula(hull["B"], c["T"], h["CB"], h["CM"], h["CWP"])[1]
          / km_formula(hull["B"], hull["T"], h["CB"], h["CM"], h["CWP"])[1])
    phi_deck = degrees(atan((ship["D"] - c["T"]) / (ship["B"] / 2)))
    gz = [(a, sin(radians(a)) * (c["GM"] + bm * tan(radians(a)) ** 2 / 2)) for a in angles]
    return dict(gz=gz, BM=bm, phi_deck=phi_deck, ok=max(angles) < phi_deck)


def trim(ship, hull, c):
    """STU-D3.2: the trim of the loading condition c (condition() below), reported only (the
    port draughts stay even keel). The hull at the draught of c gives LCB, LCF, KB and BM_L (make_hull.hydrostatics);
    GM_L = KB + BM_L - KG; MCT 1 cm = 1.030 V GM_L / (100 L), t m per cm, as Stage 3 counts the displacement;
    trim = Delta (LCB - LCG) / (100 MCT), m, + by the stern (LCG aft of LCB); the ship turns about the LCF
    (Papanikolaou 2026, 2.18 and 3.1; notebook H4, part 2).
    Returns dict(LCB, LCF, MCT, trim, T_A, T_F), x from the AP."""
    L = ship["L"]
    h = hydrostatics(hull["x"], hull["y"], hull["z"], L, hull["B"], c["T"])
    x_B, x_F = L / 2 + h["LCB"] * L / 100, L / 2 + h["LCF"] * L / 100
    MCT = 1.030 * h["V"] * (h["KB"] + h["BML"] - c["KG"]) / (100 * L)
    t = c["Delta"] * (x_B - c["LCG"]) / (100 * MCT)
    return dict(LCB=x_B, LCF=x_F, MCT=MCT, trim=t, T_A=c["T"] + t * x_F / L, T_F=c["T"] - t * (L - x_F) / L)


# ==== 2. KG: the light ship and the containers =======================================================================
def positions(ship, hull):
    """STU-D3.2: where the weight items are along the ship, x in m from the AP:
        steel       the centroid of the hull's volume up to the deck D (make_hull) and of the hatch coamings, the two
                    volumes Stage 3 weighs the steel by; a trapezoid with this LCG gives a weight curve later
        outfit      at the steel's LCG (ASSUMED: the outfit follows the hull)
        machinery   the middle of the engine room, L_AP + L_ER / 2 (ASSUMED); the gas oil (double bottom under it) and
                    the lubricating oil there too (ASSUMED)
        deckhouse   its own middle: forward, from the FP aft over dh_l; aft, centred on the eye x_eye; the crew,
                    provisions and fresh water with it (ASSUMED: near the accommodation)
        LNG tank    the middle of the deck bays it stands on (stage2 counts them from the aftmost)
        reserve     the light ship's own LCG (Papanikolaou 2026, 2.15.1)
    The hull's volume to the deck is kept in the hull dictionary (hull["toD"]): it is the same for every condition."""
    L = ship["L"]
    if "toD" not in hull:
        hD = hydrostatics(hull["x"], hull["y"], hull["z"], L, hull["B"], hull["D"])
        hull["toD"] = (hD["V"], L / 2 + hD["LCB"] * L / 100)
    V_D, x_D = hull["toD"]
    x0 = L_AP(L) + L_ER(L)                                                  # aft end of the cargo space
    n_HO = ship["n_B"] // 2
    V_c = n_HO * (2 * I.g_LB + 2 * I.l_c + I.g_LF) * (ship["B"] - 2 * I.w_DH) * I.h_CO   # the coamings, as Stage 3
    x_steel = (V_D * x_D + V_c * (x0 + I.bay * ship["n_B"] / 2)) / (V_D + V_c)
    x_er = L_AP(L) + L_ER(L) / 2
    x_dh = L - I.dh_l / 2 if I.BRIDGE == "forward" else I.x_eye
    x_tank = x0 + I.bay * (ship["tank_bays"] / 2 - I.n_l)
    it = ship["stores_items"]
    x_stores = ((it["crew"] + it["provisions"] + it["fresh_water"]) * x_dh + it["lubricants"] * x_er) / sum(it.values())
    return dict(steel=x_steel, outfit=x_steel, machinery=x_er, deckhouse=x_dh, tank=x_tank, gas_oil=x_er,
                stores=x_stores, x0=x0)


def light_ship_kg(ship, xs):
    """Light-ship groups as (name, W, z, x): steel, outfit, machinery at shares of D_S (Table 2.19); the deckhouse
    at half its height above the deck; the reserve KG_RES times the KG of the groups. Returns the list and D_S.
    x, the position along the ship (positions()), and the reserve at the light ship's LCG."""
    L, B, D = ship["L"], ship["B"], ship["D"]
    bridge = 0.22 * L + 0.28 * D ** 1.56 - 0.02 * L ** 0.806 * D ** 1.1     # bridge deck height (Stage 1, eq. 15)
    h_dh = bridge - D                                                       # deckhouse height
    DS = D + I.dh_l * h_dh * B / (L * B)                                    # D_S = D + volume of deckhouse / (L B)
    items = [("steel", ship["steel"], I.KG_ST * DS, xs["steel"]),
             ("outfit", ship["outfit"], I.KG_OT * DS, xs["outfit"]),
             ("machinery", ship["machinery"], I.KG_M * DS, xs["machinery"]),
             ("deckhouse", ship["deckhouse"], D + h_dh / 2, xs["deckhouse"]),
             ("LNG tank", ship["tank"], ship["tank_z"], xs["tank"])]           # on deck
    kg = sum(w * z for _, w, z, _ in items) / sum(w for _, w, _, _ in items)
    lcg = sum(w * x for _, w, _, x in items) / sum(w for _, w, _, _ in items)
    items.append(("reserve", ship["reserve"], I.KG_RES * kg, lcg))
    return items, DS


def tiers(hull, n_B, n_R, n_T, n_TD, tank_bays=0):
    """The container slots, tier by tier, counted in the real hull as in Stage 2; the deck bays under the LNG tank
    (tank_bays, from the aftmost) carry none .
    Returns hold, deck: lists of (slots, z, x), z = height of the centre of the containers of that tier, x = their mean
    position from the AP ."""
    L, D = hull["L"], hull["D"]
    x0 = L_AP(L) + L_ER(L)                              # aft end of the cargo space
    hold = []
    for t in range(n_T):
        z_base = I.h_db(hull["B"]) + t * (I.h_c + I.gap)   # G8: h_db(B), was h_DB
        n, nx = 0, 0.0
        for k in range(0, n_B, 2):                      # one hold = 2 bays
            xa, xf = x0 + I.bay * k + 0.3, x0 + I.bay * (k + 2) - 0.3
            xs = [xa + (xf - xa) * q / 4 for q in range(5)]
            r = min(rows_in_hold(hull, xs, z_base, min(z_base + I.h_c, D)), n_R)
            r = max(0, n_R - 2 * ceil((n_R - r) / 2))   # rows are lost in pairs (symmetry)
            n += 2 * r                                   # 2 bays
            nx += 2 * r * (x0 + I.bay * (k + 1))         # the middle of the hold
        hold.append((n, z_base + I.VCG_BOX * I.h_c, nx / n if n else 0.0))
    z_hatch = D + I.h_CO + I.t_cover                    # the deck containers stand on the hatch covers
    deck = []
    for j in range(n_TD):
        n, nx = 0, 0.0
        for k in range(tank_bays, n_B + I.n_l):                   # not under the LNG tank
            xb = x0 + I.bay * (k - I.n_l)
            r = min(rows_on_deck(hull, xb + 0.3), rows_on_deck(hull, xb + I.bay - 0.3))
            top = n_TD if k < I.n_l else min(n_TD, tiers_visible(hull, xb + I.bay))   # the sight line limits the tiers
            if j < top:
                n += r
                nx += r * (xb + I.bay / 2)                # the middle of the deck bay
        deck.append((n, z_hatch + j * (I.h_c + I.gap) + I.VCG_BOX * I.h_c, nx / n if n else 0.0))
    return hold, deck


def fill(tier_list, n_boxes):
    """Put n_boxes containers in the tiers, from the bottom up. Returns (boxes placed, their mean z, their mean x);
    a tier partly filled has its boxes spread over its bays ."""
    left, placed, mz, mx = n_boxes, 0, 0.0, 0.0
    for slots, z, x in tier_list:
        n = min(slots, left)
        placed, mz, mx, left = placed + n, mz + n * z, mx + n * x, left - n
    return placed, (mz / placed if placed else 0.0), (mx / placed if placed else 0.0)


# ==== 3. ONE LOADING CONDITION ======================================================================================
def condition(ship, hull, hold_t, deck_t, ballast=(), share=1.0, boxes_off=0):
    """GM of one loading condition.
        ballast    full ballast tanks, as tank dictionaries (make_tanks)
        share      share of the fuel and stores on board (1.0 departure, ARRIVAL at arrival)
        boxes_off  containers left ashore, taken from the top of the deck first (keep_draught)
    Returns dict(rows, Delta, T, KM, KG, FS, GM, boxes, LCG); rows (name, W, z, x). + x, LCG."""
    D, B = ship["D"], ship["B"]
    xs = positions(ship, hull)
    rows, DS = light_ship_kg(ship, xs)
    n_D = max(0, ship["N_D"] - boxes_off)               # deck containers first ...
    n_H = max(0, ship["N_H"] - max(0, boxes_off - ship["N_D"]))   # ... then the hold
    extra = max(0, n_D - sum(t[0] for t in deck_t))     # deck containers with no slot on deck go to the hold
    pH, zH, xH = fill(hold_t, n_H + extra)
    pD, zD, xD = fill(deck_t, n_D)
    rows = rows + [("containers in the hold", pH * I.t_per_TEU, zH, xH),
                   ("containers on deck", pD * I.t_per_TEU, zD, xD),
                   ("LNG", ship["lng"] * share, ship["tank_z"], xs["tank"]),     # in the tank on deck
                   ("gas oil (double bottom)", ship["gas_oil"] * share, I.h_db(B) / 2, xs["gas_oil"]),   # G8: h_db
                   ("stores", ship["stores"] * share, I.KG_STORES * D, xs["stores"])]
    rows += [("ballast " + t["name"], t["mass"], t["z"], t["x"]) for t in ballast]   # full tanks: no free surface
    Delta = sum(w for _, w, _, _ in rows)
    KG = sum(w * z for _, w, z, _ in rows) / Delta
    LCG = sum(w * x for _, w, _, x in rows) / Delta     # m from the AP
    # draught of this condition: parallel sinkage from the closed draught (small differences only: fuel used, tanks
    # being tried). The new draught WITH the ballast comes from Stage 3: main.py closes the ship again.
    T = ship["T"] + (Delta - ship["Delta"]) / (1.030 * hull["h"]["CWP"] * ship["L"] * B)
    KM = km_at(hull, T)
    b = B / 2 - I.w_DH                                  # breadth of one slack gas-oil tank (double bottom, each side)
    FS = 2 * I.RHO_GO * I.FS_L * b ** 3 / 12 / Delta if share < 1.0 else 0.0  # sum of rho i_T / Delta, i_T = l b^3/12
    return dict(rows=rows, Delta=Delta, T=T, KM=KM, KG=KG, FS=FS, GM=KM - KG - FS, boxes=pH + pD, LCG=LCG)


def both(ship, hull, hold_t, deck_t, ballast=(), boxes_off=0):
    """Departure and arrival, with the same ballast."""
    return (condition(ship, hull, hold_t, deck_t, ballast, 1.0, boxes_off),
            condition(ship, hull, hold_t, deck_t, ballast, I.ARRIVAL, boxes_off))


# ==== 3b. THE BALLAST CONDITIONS (information only) ===================================================
def at_draught(hull, Delta):
    """Draught and KM of the hull for a displacement far from its own (the ship in ballast is much lighter):
    1.030 x volume (as in Stage 3), waterline by waterline of make_hull, between two waterlines by interpolation."""
    x, y, z, L, B = hull["x"], hull["y"], hull["z"], hull["L"], hull["B"]
    prev = None
    for T in z[z > 0.5]:
        h = hydrostatics(x, y, z, L, B, T)
        if 1.030 * h["V"] >= Delta:
            if prev is None:
                return T, h["KM"]
            f = (Delta - 1.030 * prev[1]["V"]) / (1.030 * (h["V"] - prev[1]["V"]))
            return prev[0] + f * (T - prev[0]), prev[1]["KM"] + f * (h["KM"] - prev[1]["KM"])
        prev = (T, h)
    return float("nan"), float("nan")


def in_ballast(ship, hull, hold_t, deck_t, tanks):
    """The two BALLAST conditions: no containers, all the tank pairs full, the fuel and stores at departure and arrival.
    The ship is far lighter than loaded, so its draught and KM come from the hull itself (at_draught)."""
    out = []
    for share in (1.0, I.ARRIVAL):
        c = condition(ship, hull, hold_t, deck_t, tanks, share, boxes_off=ship["N_H"] + ship["N_D"])
        T, KM = at_draught(hull, c["Delta"])
        out.append(dict(c, T=T, KM=KM, GM=KM - c["KG"] - c["FS"], ok=KM - c["KG"] - c["FS"] >= I.GM0_IS))
    return out


# ==== 4. THE BALLAST TANKS ==========================================================================================
def make_tanks(ship, hull):
    """The ballast tank pairs (port + starboard), made from the hull. Under and beside each hold (2 bays):
        DB    double bottom   breadth: the hull's half-breadth          height: 0 to h_DB
        LOW   double hull     breadth: w_DH (less where the hull is)    height: h_DB to half-way up to D
        HIGH  double hull     breadth: w_DH (less where the hull is)    height: half-way up to D
    breadth = the mean at 5 stations along the hold and 3 heights in the tank;
    mass = 2 sides x length x breadth x height x TANK_NET x RHO_BW;  z = mid-height of the tank.
    Returned in FILLING ORDER: all DB, then all LOW, then all HIGH; at each level from the middle hold outwards."""
    D = hull["D"]
    x0 = L_AP(hull["L"]) + L_ER(hull["L"])
    n_hold = ship["n_B"] // 2
    h_DB = I.h_db(hull["B"])                                # G8: the double bottom of this beam, was I.h_DB
    z_mid = (h_DB + D) / 2
    levels = {"DB": (0.0, h_DB), "LOW": (h_DB, z_mid), "HIGH": (z_mid, D)}
    x_mid = x0 + I.bay * ship["n_B"] / 2
    holds = sorted(range(n_hold), key=lambda k: abs(x0 + I.bay * (2 * k + 1) - x_mid))   # middle hold first
    tanks = []
    for kind, (z0, z1) in levels.items():
        for k in holds:
            xa, xf = x0 + I.bay * 2 * k, x0 + I.bay * 2 * (k + 1)
            pts = [(xa + (xf - xa) * i / 4, z0 + (z1 - z0) * j / 2) for i in range(5) for j in range(3)]
            if kind == "DB":
                b = sum(hull_y(hull, x, z) for x, z in pts) / 15
            else:
                b = sum(min(I.w_DH, hull_y(hull, x, z)) for x, z in pts) / 15
            tanks.append(dict(name=f"{kind} {n_hold - k}", mass=2 * (xf - xa) * b * (z1 - z0) * I.TANK_NET * I.RHO_BW,
                              z=(z0 + z1) / 2, b=b, x=(xa + xf) / 2))   # holds numbered from forward, as on a real
                                                                              # ship. x
    return tanks


# ==== 5. THE CHECK ==================================================================================================
def check(ship, hull, verbose=True):
    """Stage 4 for one closed ship. Fills the tank pairs one at a time until GM >= GM_MIN at departure and arrival.
    Returns dict(dep0, arr0 = no ballast; dep, arr = with the ballast found; tanks; n_tanks = pairs needed (None if
    all of them are not enough); ballast [t]; ok = no ballast needed; fits = the tanks can do it; dB_share; ...)."""
    hold_t, deck_t = tiers(hull, ship["n_B"], ship["n_R"], ship["n_T"], ship["n_TD"], ship["tank_bays"])
    tanks = make_tanks(ship, hull)
    dep0, arr0 = both(ship, hull, hold_t, deck_t)
    n_need, dep, arr = None, dep0, arr0
    for n in range(len(tanks) + 1):                    # THE TANK ALGORITHM
        d, a = both(ship, hull, hold_t, deck_t, tanks[:n])
        if min(d["GM"], a["GM"]) >= I.GM_MIN:
            n_need, dep, arr = n, d, a
            break
    h = hull["h"]
    KB_f, BM_f = km_formula(ship["B"], ship["T"], h["CB"], h["CM"], h["CWP"])
    worst = min(dep0, arr0, key=lambda c: c["GM"])
    s4 = dict(dep0=dep0, arr0=arr0, dep=dep, arr=arr, tanks=tanks, n_tanks=n_need, hold_t=hold_t, deck_t=deck_t,
              ballast=sum(t["mass"] for t in tanks[:n_need]) if n_need is not None else float("inf"),
              ballast_in=ship.get("ballast", 0.0), ok=n_need == 0, fits=n_need is not None,
              KM_hull=h["KM"], KB_f=KB_f, BM_f=BM_f, dB_share=beam_for(worst["GM"], worst["KG"], KB_f),
              unplaced=max(0, ship["N_H"] + ship["N_D"] - dep0["boxes"]))
    s4["bal_dep"], s4["bal_arr"] = in_ballast(ship, hull, hold_t, deck_t, tanks)        # information
    if verbose:
        report(ship, hull, s4)
    return s4


def roll_period(ship, T, GM):
    """IS Code 2008 approximation (Papanikolaou eq. 2.40): T_roll = 2 C B / sqrt(GM)."""
    if GM <= 0:
        return float("nan")
    C = 0.373 + 0.023 * ship["B"] / T - 0.043 * (1.02 * ship["L"]) / 100
    return 2 * C * ship["B"] / sqrt(GM)


# ==== 6. THE WAYS OUT =================================================================================================
def beam_for(GM, KG, KB):
    """Munro-Smith (Papanikolaou 2.18.6), T and D kept: 100 dB/B = 100 dGM/GM x 1 / (2 (1 + BG/GM)).
    Returns dB/B for GM to reach GM_MIN (a small positive GM is used when GM <= 0)."""
    gm = GM if GM > 0 else 0.05
    return (I.GM_MIN - GM) / gm / (2 * (1 + (KG - KB) / gm))


def rows_for(ship, dB_share):
    """Rows to add for dB/B: one row adds b_c + g_BF of beam (back to Stage 1)."""
    return 0 if dB_share <= 0 else max(1, ceil(dB_share * ship["B"] / (I.b_c + I.g_BF)))


def keep_draught(ship, hull, s4):
    """The ship keeps its draught: for each tank pair filled, the same weight of containers stays ashore (from the top
    of the deck). If all the pairs are full and GM is still short, more containers stay ashore.
    Returns dict(n_keep, ballast_keep, boxes_off, dep_keep, arr_keep); n_keep None: impossible."""
    tanks, hold_t, deck_t = s4["tanks"], s4["hold_t"], s4["deck_t"]
    total = ship["N_H"] + ship["N_D"]
    tries = [(n, ceil(sum(t["mass"] for t in tanks[:n]) / I.t_per_TEU)) for n in range(len(tanks) + 1)]
    tries += [(len(tanks), off) for off in range(tries[-1][1], total + 1, 5)]
    for n, off in tries:
        d, a = both(ship, hull, hold_t, deck_t, tanks[:n], off)
        if min(d["GM"], a["GM"]) >= I.GM_MIN:
            return dict(n_keep=n, ballast_keep=sum(t["mass"] for t in tanks[:n]), boxes_off=off, dep_keep=d, arr_keep=a)
    return dict(n_keep=None, ballast_keep=0.0, boxes_off=total, dep_keep=None, arr_keep=None)


# ==== 7. THE REPORT ===================================================================================================
def report(ship, hull, s4):
    dep, arr, tk = s4["dep0"], s4["arr0"], s4["tanks"]
    print(f"STAGE 4  T {ship['T']:.2f} m: KM {s4['KM_hull']:.2f} m from the hull "
          f"(approximate formulas: KB {s4['KB_f']:.2f} + BM {s4['BM_f']:.2f} = {s4['KB_f'] + s4['BM_f']:.2f} m)")
    print(f"         {'condition':<10} {'Delta':>8} {'T':>6} {'KM':>6} {'KG':>6} {'FS':>5} {'GM':>6}  roll period"
          + (f"   (ballast in the deadweight: {s4['ballast_in']:.0f} t)" if s4["ballast_in"] else "   (no ballast)"))
    for name, c in (("departure", dep), ("arrival", arr)):
        print(f"         {name:<10} {c['Delta']:8.0f} {c['T']:6.2f} {c['KM']:6.2f} {c['KG']:6.2f} {c['FS']:5.2f} "
              f"{c['GM']:6.2f}  "
              + (f"{roll_period(ship, c['T'], c['GM']):5.1f} s" if c["GM"] > 0 else "  -  (GM < 0)"))
    print("         weights at departure: "
          + ";  ".join(f"{n} {w:.0f} t at {z:.2f} m" for n, w, z, _ in dep["rows"] if w))
    print("         ballast tanks, in filling order: " + ";  ".join(f"{t['name']} {t['mass']:.0f} t" for t in tk))
    if s4["unplaced"]:
        print(f"         {s4['unplaced']} containers have no slot: left ashore in this check")
    for name, c in (("ballast departure", s4["bal_dep"]), ("ballast arrival", s4["bal_arr"])):
        print(f"         {name:<18} {c['Delta']:8.0f} t  T {c['T']:5.2f}  KM {c['KM']:5.2f}  KG {c['KG']:5.2f}  "
              f"FS {c['FS']:4.2f}  GM {c['GM']:5.2f} m  " + ("OK" if c["ok"] else f"below {I.GM0_IS:.2f} m")
              + "   (no containers, all tanks full: information only)")
    gm = min(dep["GM"], arr["GM"])
    if s4["ok"]:
        print(f"         GM >= {I.GM_MIN:.2f} m in both conditions: STABLE, no ballast")
        if gm > I.GM_HIGH:
            print(f"         note: GM above {I.GM_HIGH:.2f} m: a stiff ship (short roll period)")
    elif not s4["fits"]:
        print(f"         GM {gm:.2f} m: all {len(tk)} tank pairs full are not enough -> back to Stage 1: "
              f"B about {100 * s4['dB_share']:+.0f} % (Munro-Smith)")
    else:
        n = s4["n_tanks"]
        print(f"         GM {gm:.2f} m < {I.GM_MIN:.2f} m: "
              f"fill {n} tank pair(s) ({', '.join(t['name'] for t in tk[:n])}) = {s4['ballast']:.0f} t "
              f"-> GM {s4['dep']['GM']:.2f} / {s4['arr']['GM']:.2f} m (departure / arrival)")
        print(f"         or without ballast: B about {100 * s4['dB_share']:+.0f} % (Munro-Smith) -> back to Stage 1")


if __name__ == "__main__":          # python stage4.py : the share s_H of inputs.py, Stages 1 to 3, then Stage 4
    from main import design
    design({"s_H": I.s_H}, verbose=True)          # design() takes the candidate as a dict x
