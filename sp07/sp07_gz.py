"""sp07_gz.py : SP07.6 large-angle stability, IS Code 2008 Part A 2.2 and the weather criterion 2.3 (Group 8)

G8 (7 Dec 2026). Run from this folder:  python sp07_gz.py
GZ curves of every loading condition of sp07_conditions.py by direct integration of the heeled hull (sp07_hull.gz_curve:
free trim, hull up to the deck D only; decision d, 7 Dec 2026), corrected for free surface: GZ - FSC sin(phi) (IS Code
2008 Part B 3.3). Down-flooding angle phi_f: the engine-room ventilator opening (ASSUMED position below) reaches the
heeled water plane. Writes sp07_gz.csv, sp07_gz.png.

IS CODE 2008 PART A 2.2 (general criteria)
    area 0-30 deg >= 0.055 m rad;  area 0-40 deg (or phi_f if less) >= 0.090 m rad;  area 30-40 (or phi_f) >= 0.030;
    GZ >= 0.20 m at an angle >= 30 deg;  maximum GZ at >= 25 deg;  GM0 (corrected) >= 0.15 m
IS CODE 2008 PART A 2.3 (severe wind and rolling, weather criterion)
    lw1 = P A Z / (1000 g Delta), P = 504 N/m2; lw2 = 1.5 lw1;  A lateral windage area above the waterline (hull, hatch
    coamings, the deck containers, deckhouse, forecastle, LNG tank, casing), Z from its centre to half the mean draught
    phi0 (steady heel under lw1) <= 16 deg and <= 0.8 of the deck-edge immersion angle
    phi1 = 109 k X1 X2 sqrt(r s) deg;  r = 0.73 + 0.6 OG / d (OG = KG - d);  s from the roll period T = 2 C B / sqrt(GM),
    C = 0.373 + 0.023 B/d - 0.043 L_WL / 100;  X1 (B/d), X2 (C_B), k (bilge keels), s (T) from tables 2.3.4-1 to -4
    area b (lw2 crossing .. phi2 = min(50 deg, phi_f, phi_c)) >= area a (phi0 - phi1 .. lw2 crossing)
    k = 1.0: no credit for bilge keels (ASSUMED, conservative)
DECISION (i) 8 Dec 2026 (replaces h): the first D6 ship failed 2.2 and 2.3 in every loaded condition; the ship is now the
D6 choice with this check as a constraint (sp07_d6_is.py). The loaded conditions carry the double-bottom ballast they
need (sp07_conditions: GM >= 0.30 m, then ballast_for_is if IS_BALLAST). The deck-cargo limit is still printed: the
most deck TEU at 10 t that pass 2.2 and 2.3 with no ballast and with the double bottom full, and the same with
weathertight hatch coamings and forecastle counted as buoyant (sensitivity).
Deck containers in the windage: the full stack profile (5 tiers, the bays and tiers of the course capacity model) in
every loaded condition (decision d: wind on 5 deck tiers); none in ballast.
"""
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "program"))
os.chdir(os.path.join(HERE, "..", "program"))

import numpy as np                                          # noqa: E402
import inputs as I                                          # noqa: E402
from stage1 import L_AP, L_ER                               # noqa: E402
from stage2 import rows_on_deck, tiers_visible              # noqa: E402
import sp07_tanks as TK                                     # noqa: E402
import sp07_conditions as C                                 # noqa: E402

ANGLES = list(range(0, 71))                 # deg
VENT = dict(x=12.0, dz=4.5, din=2.0)        # [ASSUMED] ER ventilator opening: x from the AP, height above the deck, in
                                            # from the side (decision d)
P_WIND = 504.0                              # N/m2, IS Code 2.3.2
K_BILGE = 1.0                               # [ASSUMED] no credit for bilge keels
CASING = (10.0, 8.0)                        # [ASSUMED] ER casing and funnel above the deck: length, height, m
X1_TAB = ([2.4, 2.5, 2.6, 2.7, 2.8, 2.9, 3.0, 3.1, 3.2, 3.4, 3.5], [1.0, 0.98, 0.96, 0.95, 0.93, 0.91, 0.90, 0.88, 0.86,
                                                                     0.82, 0.80])
X2_TAB = ([0.45, 0.50, 0.55, 0.60, 0.65, 0.70], [0.75, 0.82, 0.89, 0.95, 0.97, 1.0])
S_TAB = ([6, 7, 8, 12, 14, 16, 18, 20], [0.100, 0.098, 0.093, 0.065, 0.053, 0.044, 0.038, 0.035])
_trapz = getattr(np, "trapezoid", None) or np.trapz


# ==== GZ CURVE AND THE ANGLES ==========================================================================================
def curve(H, ship, c):
    """GZ (free-surface corrected) at ANGLES, the down-flooding and deck-edge angles. Returns dict."""
    g = H.gz_curve(c["W"], c["LCG"], c["KG"], ANGLES, start=c["eq"])
    phi = np.array([p["phi"] for p in g])
    gz = np.array([p["GZ"] for p in g]) - c["FSC"] * np.sin(np.radians(phi))
    L, B, D = ship["L"], ship["B"], ship["D"]

    def immersion(x, y, z):
        """First angle at which the point (x, y starboard, z) reaches the heeled water plane (linear between angles)."""
        m = []
        for p in g:
            ph = math.radians(p["phi"])
            d = p["d_A"] + (p["d_F"] - p["d_A"]) * x / L
            m.append(d - (z * math.cos(ph) - y * math.sin(ph)))        # > 0: under water
        m = np.array(m)
        k = np.argmax(m > 0) if (m > 0).any() else None
        if k is None:
            return float("inf")
        if k == 0:
            return 0.0
        return float(phi[k - 1] + (phi[k] - phi[k - 1]) * (-m[k - 1]) / (m[k] - m[k - 1]))

    jD = -1
    y_vent = float(np.interp(VENT["x"], H.x, H.b[:, jD])) - VENT["din"]
    phi_f = immersion(VENT["x"], y_vent, D + VENT["dz"])
    phi_deck = immersion(L / 2, B / 2, D)
    return dict(phi=phi, gz=gz, phi_f=phi_f, phi_deck=phi_deck, raw=g)


def area(phi, gz, a, b):
    """Area under GZ from a to b degrees, m rad."""
    if b <= a:
        return 0.0
    xs = np.linspace(a, b, 200)
    return float(_trapz(np.interp(xs, phi, gz), np.radians(xs)))


def criteria_22(cv, c):
    phi, gz, pf = cv["phi"], cv["gz"], cv["phi_f"]
    a30 = area(phi, gz, 0, 30)
    a40 = area(phi, gz, 0, min(40, pf))
    a3040 = area(phi, gz, 30, min(40, pf))
    gz30 = float(np.interp(30, phi, gz))
    gz_ge30 = float(gz[phi >= 30].max())
    k = int(np.argmax(gz))
    return [("area 0-30 deg >= 0.055 m rad", a30, 0.055, a30 >= 0.055),
            (f"area 0-{min(40, pf):.0f} deg >= 0.090 m rad", a40, 0.090, a40 >= 0.090),
            (f"area 30-{min(40, pf):.0f} deg >= 0.030 m rad", a3040, 0.030, a3040 >= 0.030 and pf > 30),
            ("GZ >= 0.20 m at >= 30 deg", gz_ge30, 0.20, gz_ge30 >= 0.20),
            ("max GZ at >= 25 deg", float(phi[k]), 25.0, phi[k] >= 25),
            ("GM0 >= 0.15 m", c["GM"], 0.15, c["GM"] >= 0.15)], dict(gz30=gz30, gz_max=float(gz[k]), phi_max=float(phi[k]))


# ==== WEATHER CRITERION ===============================================================================================
def windage(ship, hull, H, c, deck_cargo, deck_share=1.0):
    """Lateral windage area above the waterline and its centre height. Returns (A m2, z_A m above the keel, parts)."""
    L, D = ship["L"], ship["D"]
    zw = H.waterline(c["T_A"], c["T_F"])
    has = H.b[:, -1] > 0.05
    fb = np.where(has, np.clip(D - zw, 0, None), 0.0)
    A_h = _trapz(fb, H.x)
    z_h = _trapz(fb * (D + zw) / 2, H.x) / A_h
    parts = [("hull above the waterline", A_h, z_h)]
    x0 = L_AP(L) + L_ER(L)
    l_cargo = I.bay * ship["n_B"]
    parts.append(("hatch coamings and covers", l_cargo * (I.h_CO + I.t_cover), D + (I.h_CO + I.t_cover) / 2))
    if deck_cargo:
        z_hatch = D + I.h_CO + I.t_cover
        for k in range(ship["tank_bays"], ship["n_B"] + I.n_l):
            xb = x0 + I.bay * (k - I.n_l)
            if min(rows_on_deck(hull, xb + 0.3), rows_on_deck(hull, xb + I.bay - 0.3)) <= 0:
                continue
            top = ship["n_TD"] if k < I.n_l else min(ship["n_TD"], tiers_visible(hull, xb + I.bay))
            h = top * (I.h_c + I.gap) * deck_share       # fewer tiers on deck: the stacks scaled down
            if h > 0:
                parts.append((f"deck containers bay {k}", I.bay * h, z_hatch + h / 2))
    bridge = 0.22 * L + 0.28 * D ** 1.56 - 0.02 * L ** 0.806 * D ** 1.1       # as stage4.light_ship_kg
    h_dh = bridge - D
    parts.append(("deckhouse", I.dh_l * h_dh, D + h_dh / 2))
    parts.append(("forecastle", I.FB_E * L * I.FB_FC_H, D + I.FB_FC_H / 2))
    dT = ship["tank_D"]
    parts.append(("LNG tank (end view) and saddles", math.pi * dT ** 2 / 4 + I.TANK_SADDLE * dT, ship["tank_z"]))
    parts.append(("ER casing and funnel", CASING[0] * CASING[1], D + CASING[1] / 2))
    A = sum(p[1] for p in parts)
    zA = sum(p[1] * p[2] for p in parts) / A
    return A, zA, parts


def weather(ship, hull, H, c, cv, deck_cargo, deck_share=1.0):
    L, B = ship["L"], ship["B"]
    d = c["T_mid"]
    A, zA, parts = windage(ship, hull, H, c, deck_cargo, deck_share)
    Z = zA - d / 2
    lw1 = P_WIND * A * Z / (1000 * 9.81 * c["W"])
    lw2 = 1.5 * lw1
    phi, gz = cv["phi"], cv["gz"]
    fine = np.linspace(0, 70, 1401)
    g = np.interp(fine, phi, gz)
    phi0 = float(fine[np.argmax(g >= lw1)]) if (g >= lw1).any() else float("nan")
    # roll
    u = H.upright(c["T_A"], c["T_F"])
    CB = u["V"] / (L * B * d)
    X1 = float(np.interp(B / d, *X1_TAB))
    X2 = float(np.interp(CB, *X2_TAB))
    OG = c["KG"] - d
    r = min(0.73 + 0.6 * OG / d, 1e9)
    wet = H.x[H.b[:, np.argmin(abs(H.z - d))] > 0.05]
    Cr = 0.373 + 0.023 * B / d - 0.043 * (wet.max() - wet.min()) / 100
    T_roll = 2 * Cr * B / math.sqrt(c["GM"]) if c["GM"] > 0 else float("inf")
    s = float(np.interp(T_roll, *S_TAB))
    phi1 = 109 * K_BILGE * X1 * X2 * math.sqrt(max(r * s, 0))
    # crossings of lw2
    above = g >= lw2
    i1 = int(np.argmax(above)) if above.any() else None
    phi_c = None
    if i1 is not None:
        after = np.where(~above[i1:])[0]
        phi_c = float(fine[i1 + after[0]]) if len(after) else 70.0
    phi2 = min(50.0, cv["phi_f"], phi_c if phi_c is not None else 0.0)
    start = phi0 - phi1
    if i1 is None:
        a_ = b_ = float("nan"); ok = False
    else:
        pc1 = float(fine[i1])
        xs = np.linspace(start, pc1, 400)
        a_ = float(_trapz(np.clip(lw2 - np.interp(xs, fine, g, left=None), 0, None), np.radians(xs)))
        # GZ for negative angles: antisymmetric
        gneg = lambda xx: np.where(xx >= 0, np.interp(xx, fine, g), -np.interp(-xx, fine, g))   # noqa: E731
        a_ = float(_trapz(np.clip(lw2 - gneg(xs), 0, None), np.radians(xs)))
        xs2 = np.linspace(pc1, phi2, 400) if phi2 > pc1 else np.array([pc1, pc1])
        b_ = float(_trapz(np.clip(np.interp(xs2, fine, g) - lw2, 0, None), np.radians(xs2)))
        ok = b_ >= a_
    lim0 = min(16.0, 0.8 * cv["phi_deck"])
    return dict(A=A, zA=zA, Z=Z, lw1=lw1, lw2=lw2, phi0=phi0, phi0_lim=lim0, X1=X1, X2=X2, CB=CB, r=r, OG=OG,
                T_roll=T_roll, s=s, phi1=phi1, phi_c=phi_c, phi2=phi2, area_a=a_, area_b=b_,
                ok=bool(ok and phi0 <= lim0), parts=parts)


# ==== ALL CONDITIONS, AND THE BALLAST THE LOADED ONES NEED ============================================================
def assess(ship, hull, H, c, deck_cargo, deck_share=1.0):
    cv = curve(H, ship, c)
    cr, extra = criteria_22(cv, c)
    w = weather(ship, hull, H, c, cv, deck_cargo, deck_share)
    ok = all(x[3] for x in cr) and w["ok"]
    return dict(cv=cv, crit=cr, extra=extra, w=w, ok=ok)


def ballast_for_is(ship, hull, H, tk, rows, cargo, start_names, T_max):
    """More ballast for a loaded condition until IS Code 2.2 and 2.3 pass at departure and arrival: double-bottom pairs
    from midship outwards, then LOW wing pairs from midship outwards, always full; stops if T_mid > T_max.
    Returns (names, [dep, arr] conditions, [their assessments], log)."""
    L = ship["L"]
    pairs = C.pair_names(tk)
    mid = lambda p: abs(next(t["x"] for t in tk if t["name"] == pairs[p][0]) - L / 2)   # noqa: E731
    order = sorted([p for p in pairs if p.startswith("DB")], key=mid) + \
        sorted([p for p in pairs if p.startswith("LOW")], key=mid)
    names = list(start_names)
    log = []
    for p in [None] + order:
        if p:
            if pairs[p][0] in names:
                continue
            names = names + pairs[p]
        cs = [C.solve(tag, C.lightship(ship, hull) + cargo + C.consumable_items(ship, hull, tk, rows, s)
                      + C.ballast_items(tk, names), H, L) for tag, s in (("D", 1.0), ("A", I.ARRIVAL))]
        asx = [assess(ship, hull, H, cc, True) for cc in cs]
        W = sum(t["mass"] for t in tk if t["name"] in names)
        log.append((p, W, cs, asx))
        if max(cc["T_mid"] for cc in cs) > T_max:
            return None, cs, asx, log
        if all(a_["ok"] for a_ in asx):
            return names, cs, asx, log
    return None, cs, asx, log


def extended_hull(ship, hull):
    """SENSITIVITY only (decision d keeps the hull to the deck): the hull plus weathertight hatch coamings and covers
    (half-breadth B/2 - w_DH over the cargo hatches, up to D + h_CO + t_cover) and the forecastle (FB_E L at the bow,
    up to D + FB_FC_H) counted as buoyant."""
    from sp07_hull import Hull
    L, B, D = ship["L"], ship["B"], ship["D"]
    x, y0, z0 = hull["x"], hull["y"], hull["z"]
    keep = z0 < D - 1e-9
    zt = D + max(I.h_CO + I.t_cover, I.FB_FC_H)
    zz = np.concatenate([z0[keep], [D], np.linspace(D + 0.02, zt, 60)])
    yy = np.zeros((len(x), len(zz)))
    for i in range(len(x)):
        yy[i, :keep.sum()] = y0[i, keep]
        yy[i, keep.sum()] = np.interp(D, z0, y0[i])
    yD = yy[:, keep.sum()]
    x0 = L_AP(L) + L_ER(L); x1 = x0 + I.bay * ship["n_B"]
    up = zz > D
    hc = np.where((x >= x0) & (x <= x1), np.minimum(B / 2 - I.w_DH, yD), 0.0)
    yy[:, up] = np.maximum(yy[:, up], hc[:, None] * (zz[up] <= D + I.h_CO + I.t_cover)[None, :])
    fc = np.where(x >= L - I.FB_E * L, yD, 0.0)
    yy[:, up] = np.maximum(yy[:, up], fc[:, None] * (zz[up] <= D + I.FB_FC_H)[None, :])
    return Hull(dict(hull, z=zz, y=yy, D=zt), D=zt)


def deck_limit(ship, hull, Hx, tk, rows, ballast=()):
    """The most deck TEU at t_per_TEU (hold full first, all its slots at t_per_TEU) for which departure AND arrival
    pass IS Code Part A 2.2 and 2.3 on the hull Hx, with the given full ballast tanks. Bisection on the deck TEU.
    Returns (n_deck, total TEU, departure, arrival, their assessments)."""
    import stage4
    L = ship["L"]
    hold_t, deck_t = stage4.tiers(hull, ship["n_B"], ship["n_R"], ship["n_T"], ship["n_TD"], ship["tank_bays"])
    nH = sum(t[0] for t in hold_t); cap_D = sum(t[0] for t in deck_t)
    pH, zH, xH = stage4.fill(hold_t, nH)

    def run(nD):
        pD, zD, xD = stage4.fill(deck_t, nD)
        cargo = [dict(name="containers in the hold", W=pH * I.t_per_TEU, x=xH, y=0.0, z=zH, FSM=0.0, kind="cargo")]
        if pD:
            cargo.append(dict(name="containers on deck", W=pD * I.t_per_TEU, x=xD, y=0.0, z=zD, FSM=0.0, kind="cargo"))
        cs = [C.solve(tag, C.lightship(ship, hull) + cargo + C.consumable_items(ship, hull, tk, rows, sh)
                      + C.ballast_items(tk, list(ballast)), Hx, L) for tag, sh in (("D", 1.0), ("A", I.ARRIVAL))]
        share = sum(1 for t in deck_t if t[0]) and min(1.0, nD / max(cap_D, 1))
        tiers_used = 0
        left = nD
        for t in deck_t:
            if left <= 0:
                break
            tiers_used += min(1.0, left / t[0]) if t[0] else 0
            left -= t[0]
        share = tiers_used / ship["n_TD"]
        return cs, [assess(ship, hull, Hx, c, True, share) for c in cs]

    lo, hi = 0, cap_D
    cs, asx = run(0)
    if not all(a["ok"] for a in asx):
        return 0, nH, cs, asx, False
    best = (0, cs, asx)
    while hi - lo > 5:
        m = (lo + hi) // 2
        cs, asx = run(m)
        if all(a["ok"] for a in asx):
            lo, best = m, (m, cs, asx)
        else:
            hi = m
    return best[0], nH + best[0], best[1], best[2], True


def plot(res, path, title):
    """Two panels: the loaded and limit conditions (left), the ballast conditions (right, larger GZ)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(14, 5.6), constrained_layout=True,
                                 gridspec_kw=dict(width_ratios=[1.45, 1]))
    sty = {"HOM-D": ("#1f77b4", "-"), "HOM-A": ("#1f77b4", "--"), "LT-D": ("#d62728", "-"), "LT-A": ("#d62728", "--"),
           "BAL-D": ("#2ca02c", "-"), "BAL-A": ("#2ca02c", "--"), "LIM-D": ("#000000", "-."), "LIM-A": ("#7f7f7f", ":")}
    for c, a in res:
        tag = c["name"].split()[0]
        col, ls = sty.get(tag, ("k", ":"))
        short = {"HOM": "homogeneous 1,300 TEU x 10 t",
                 "LT": "light containers " + c["name"].split(": ")[-1].split(",")[0],      # slots x t/TEU of this ship
                 "BAL": "ballast", "LIM": "deck limit " + c["name"].split("limit ")[-1].split(",")[0]}[tag[:-2]]
        lab = f"{tag} {short}: {'PASS' if a['ok'] else 'FAIL'}"
        axx = bx if tag.startswith("BAL") else ax
        axx.plot(a["cv"]["phi"], a["cv"]["gz"], color=col, ls=ls, lw=1.5, label=lab)
        pf = a["cv"]["phi_f"]
        if pf < 70:
            axx.plot(pf, np.interp(pf, a["cv"]["phi"], a["cv"]["gz"]), "v", color=col, ms=6)
    for axx, ylim in ((ax, (-0.6, 1.1)), (bx, (0, 3.6))):
        axx.axhline(0, color="k", lw=0.6)
        axx.plot([30, 70], [0.20, 0.20], "k:", lw=1)
        axx.axvline(25, color="k", ls=":", lw=0.8)
        axx.set_xlim(0, 70); axx.set_ylim(*ylim); axx.grid(alpha=0.3)
        axx.set_xlabel("heel angle, deg")
        axx.legend(fontsize=7.5, loc="upper right")
    ax.text(69, 0.23, "GZ >= 0.20 m at >= 30 deg", ha="right", fontsize=7.5)
    ax.text(25.4, -0.55, "max GZ at >= 25 deg", fontsize=7.5, rotation=90, va="bottom")
    ax.set_ylabel("GZ corrected for free surface, m")
    ax.set_title("loaded conditions and the deck-cargo limit", fontsize=9)
    bx.set_title("seagoing ballast", fontsize=9)
    fig.suptitle(title, fontsize=10)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    from freeboard import freeboard
    ship, hull, H = TK.setup()
    rows, _ = TK.consumables(ship)
    need = {"MGO": rows[1]["volume_needed"], "HFO": rows[2]["volume_needed"], "LO": rows[3]["volume_needed"],
            "FW": rows[4]["volume_needed"], "sludge": TK.SLUDGE_TANK, "sewage": rows[8]["volume_needed"],
            "bilge": TK.BILGE_TANK}
    tk = TK.tanks(ship, hull, H, need)
    conds, plan = C.build(ship, hull, H, tk, rows)
    T_max = freeboard(ship["L"], ship["B"], ship["D"], ship["T"], ship["C_B"], hull["h"]["CWP"])["T_max"]
    print("STU-SP07.6 INTACT STABILITY, IS Code 2008 Part A 2.2 and 2.3 (hull to the deck only; GZ - FSC sin phi)")
    res = []
    for c in conds[1:]:
        a = assess(ship, hull, H, c, deck_cargo=not c["name"].startswith("BAL"))
        res.append((c, a))
        print_one(c, a)
    # the deck-cargo limit (kept from decision h as information; decision i)
    L = ship["L"]
    pairs = C.pair_names(tk)
    db = [n for p in pairs if p.startswith("DB") for n in pairs[p]]
    print(f"\n  DECK-CARGO LIMIT for IS Code Part A 2.2 + 2.3 (hold full first, {I.t_per_TEU:.0f} t/TEU, dep. and arr.):")
    lim = []
    for lab, Hx in (("hull to deck (decision d)", H), ("sensitivity: + weathertight coamings, forecastle", None)):
        Hx = Hx or extended_hull(ship, hull)
        for blab, bal in (("no ballast", ()), ("all DB pairs full", db)):
            nD, tot, cs, asx, ok = deck_limit(ship, hull, Hx, tk, rows, bal)
            Wb = sum(t["mass"] for t in tk if t["name"] in bal)
            print(f"   {lab:<50} {blab:<18} ({Wb:4.0f} t): "
                  + (f"{nD:4d} TEU on deck -> {tot:5d} TEU = {tot * I.t_per_TEU:,.0f} t cargo "
                     f"({100 * tot / I.N_TEU:.0f} % of the {I.N_TEU} TEU x {I.t_per_TEU:.0f} t design); T_mid "
                     f"{cs[0]['T_mid']:.2f} m, GM {cs[0]['GM']:.2f} m" if ok else "fails even with an empty deck"))
            lim.append(dict(hull=lab, ballast=blab, ballast_t=Wb, deck_TEU=nD, total_TEU=tot, ok=ok))
            if lab.startswith("hull to deck") and blab == "no ballast" and ok:
                for tag, c, a in (("LIM-D", cs[0], asx[0]), ("LIM-A", cs[1], asx[1])):
                    c["name"] = f"{tag} limit {tot} TEU x {I.t_per_TEU:.0f} t ({nD} on deck), " + \
                                ("dep. 100 %" if tag.endswith("D") else "arr. 10 %")
                    res.append((c, a))
                    print_one(c, a)
    with open(os.path.join(HERE, "sp07_gz.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["condition", "Delta", "KG", "GM", "phi_deck", "phi_f", "GZ_max", "phi_GZmax", "GZ30", "A30", "A40",
                    "A30_40", "weather_b", "weather_a", "pass"])
        for c, a in res:
            cr = a["crit"]
            w.writerow([c["name"], round(c["W"]), round(c["KG"], 3), round(c["GM"], 3), round(a["cv"]["phi_deck"], 1),
                        round(a["cv"]["phi_f"], 1), round(a["extra"]["gz_max"], 3), a["extra"]["phi_max"],
                        round(a["extra"]["gz30"], 3), round(cr[0][1], 4), round(cr[1][1], 4), round(cr[2][1], 4),
                        round(a["w"]["area_b"], 4), round(a["w"]["area_a"], 4), a["ok"]])
        w.writerow([])
        w.writerow(["deck-cargo limit: hull", "ballast", "ballast t", "deck TEU", "total TEU", "found"])
        for r in lim:
            w.writerow([r["hull"], r["ballast"], round(r["ballast_t"]), r["deck_TEU"], r["total_TEU"], r["ok"]])
    plot(res, os.path.join(HERE, "sp07_gz.png"),
         "Group 8 Azores Express: GZ curves (STU-SP07.6), hull to the deck, free-surface corrected; "
         "triangles = down-flooding angle")
    print("\nwrote sp07_gz.csv, sp07_gz.png")
    return ship, hull, H, tk, rows, conds, res, T_max


def print_one(c, a):
    cv, w = a["cv"], a["w"]
    print(f"\n  {c['name']}:  Delta {c['W']:.0f} t, T_mid {c['T_mid']:.2f} m, KG {c['KG']:.2f} m, GM {c['GM']:.2f} m;  "
          f"deck edge {cv['phi_deck']:.1f} deg, down-flooding {cv['phi_f']:.1f} deg;  GZ max {a['extra']['gz_max']:.3f} m "
          f"at {a['extra']['phi_max']:.0f} deg, GZ(30) {a['extra']['gz30']:.3f} m   -> {'PASS' if a['ok'] else 'FAIL'}")
    for name, v, lim, ok in a["crit"]:
        print(f"     2.2 {name:<32} {v:8.3f}  {'OK' if ok else 'FAILS'}")
    print(f"     2.3 weather: A {w['A']:.0f} m2, Z {w['Z']:.2f} m, lw1 {w['lw1']:.3f} m, lw2 {w['lw2']:.3f} m; phi0 "
          f"{w['phi0']:.1f} deg (limit {w['phi0_lim']:.1f}); roll T {w['T_roll']:.1f} s, X1 {w['X1']:.2f}, X2 {w['X2']:.2f}, "
          f"r {w['r']:.2f}, s {w['s']:.3f}, phi1 {w['phi1']:.1f} deg; phi2 {w['phi2']:.1f} deg; area b {w['area_b']:.4f} "
          f"vs a {w['area_a']:.4f} m rad  {'OK' if w['ok'] else 'FAILS'}")


if __name__ == "__main__":
    main()
