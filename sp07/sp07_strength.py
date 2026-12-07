"""sp07_strength.py : SP07.5 still-water bending moment and shear force (Group 8, Azores Express)

G8 (7 Dec 2026). Run from this folder:  python sp07_strength.py
Prints, per loading condition of sp07_conditions.py, the largest still-water shear force and bending moment and where
they are, against the allowable values; writes sp07_strength.csv and sp07_strength.png (SF and BM curves).

WEIGHT CURVE  every item spread over its own length as a trapezoid whose centroid is its LCG (the "trapezoid with this LCG"
              of stage4.positions):  w(x) = W / l (1 + 12 e (x - m) / l^2), m = middle, e = LCG - m, |e| <= l / 6
                  steel, outfit, reserve   over the hull, x_min .. x_max of make_hull (the course puts the outfit and the
                                           reserve at the steel's / light ship's LCG)
                  machinery                over the engine room;  deckhouse over its length dh_l at the bow;  LNG tank,
                                           tanks and their liquids over each tank;  stores over the deckhouse
                  containers               bay by bay: the Stage 4 slots (stage4.tiers rules) counted per hold / deck bay,
                                           filled bottom-up as stage4.fill, each bay's boxes over that bay
BUOYANCY      the section areas at the condition's trimmed waterline (sp07_hull.Hull.upright) x 1.030 t/m3
LOADS         q = w - b (t/m);  SF(x) = int q dx;  BM(x) = int SF dx;  BM > 0 hogging. SF and BM close to 0 at the ends:
              the closure error is printed as a check of the equilibrium.

ALLOWABLE (Key decisions 7 Dec 2026, decision c): wave loads of IACS UR S11A (container ships, L >= 90 m; text of PRS
Publication 114/P, 2017, which reproduces UR S11A, section 2.3), the minimum section modulus of IACS UR S11 (3.1.1:
W_min = C L^2 B (C_B + 0.7) k, cm3, C = 10.75 - ((300 - L)/100)^1.5) and the permissible stress 175/k N/mm2 (k = 1):
    M_sw,allow(hog)  =  175 W_min - M_W-Hog          M_sw,allow(sag)  =  175 W_min - |M_W-Sag|
    (if the second is negative, W_min cannot carry the sagging wave: the still-water moment must then stay hogging by at
    least that much; the check is M_sag(x) <= BM(x) <= M_hog(x) at every x)
    S11A: M_W-Hog = +1.5 f_R L^3 C C_W (B/L)^0.8 f_NL-Hog,  M_W-Sag = -1.5 f_R L^3 C C_W (B/L)^0.8 f_NL-Sag   [kN m]
          f_R = 0.85;  C_W = A_W / (L B) at the scantling draught;  C = 1 - 1.50 (1 - sqrt(L / L_ref))^2.2, L <= L_ref,
          L_ref = 315 C_W^-1.3 (moments), 330 C_W^-1.3 (shear forces);  f_NL-Hog = 0.3 (C_B / C_W) sqrt(T) <= 1.1;
          f_NL-Sag = 4.5 (1 + 0.2 f_Bow) / (C_W sqrt(C_B) L^0.3) >= 1.0;  f_Bow = (A_DK - A_WL) / (0.2 L z_f), the deck
          and waterplane areas forward of 0.8 L and the height of the deck above T at the fore end
          F_W,Hog: aft +5.2 f_R L^2 C C_W (B/L)^0.8 (0.3 + 0.7 f_NL-Hog), fore -5.7 (...) f_NL-Hog;
          F_W,Sag: aft -5.2 (...) (0.3 + 0.7 f_NL-Sag), fore +5.7 (...) (0.25 + 0.75 f_NL-Sag);  mid +0.4 (...)   [kN]
    DISTRIBUTION along the length: the S11A figures (6, 7) were not readable in the copies found. ASSUMED here: the
    moments at full value from 0.35 L to 0.6 L, linear to zero at the ends; the shear forces at their aft value from
    0.15 L to 0.4 L, the mid value at 0.5 L, the fore value from 0.6 L to 0.85 L, linear to zero at the ends.
    Shear: F_sw,allow = tau_allow A_sh / 1.3 - |F_W|, tau_allow = 110/k N/mm2 (UR S11 4.2); A_sh = 2 D (t_side + t_inner)
    with t_side = 15 mm and t_inner = 12 mm (ASSUMED, a preliminary midship section), 1.3 = peak / mean shear stress in
    the webs (ASSUMED). The section modulus: full over 0.35-0.6 L, 30 % at the ends, linear (ASSUMED). The scantling draught is the deepest draught allowed by the freeboard (freeboard.py T_max).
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
import stage4                                               # noqa: E402
from stage1 import L_AP, L_ER                               # noqa: E402
from stage2 import rows_in_hold, rows_on_deck, tiers_visible   # noqa: E402
from freeboard import freeboard                             # noqa: E402
import sp07_tanks as TK                                     # noqa: E402
import sp07_conditions as C                                 # noqa: E402
from sp07_hull import RHO_DISP                              # noqa: E402

G = 9.81                     # m/s2: t -> kN
T_SIDE, T_INNER = 0.015, 0.012   # m, [ASSUMED] side shell and inner skin (longitudinal bulkhead) plating
SHEAR_PEAK = 1.3             # [ASSUMED] peak / mean shear stress over the webs
_trapz = getattr(np, "trapezoid", None) or np.trapz


# ==== WEIGHT CURVE ====================================================================================================
def trapezoid(x, W, xa, xf, lcg):
    """Density (t/m) on the grid x of an item of W t over xa..xf with its centroid at lcg (narrowed towards lcg if
    |e| > l/6, so that it stays positive). Scaled so that it integrates to W on the grid."""
    xa, xf = min(xa, xf), max(xa, xf)
    lcg = min(max(lcg, xa), xf)
    for _ in range(60):
        l, m = xf - xa, (xa + xf) / 2
        e = lcg - m
        if abs(e) <= l / 6 + 1e-9:
            break
        if e > 0:
            xa = xa + 0.2 * (lcg - xa)
        else:
            xf = xf - 0.2 * (xf - lcg)
    l, m = xf - xa, (xa + xf) / 2
    inside = (x >= xa) & (x <= xf)
    w = np.where(inside, W / l * (1 + 12 * (lcg - m) * (x - m) / l ** 2), 0.0)
    if inside.sum() < 3:                                     # shorter than the grid: a narrow block at lcg
        i = np.argmin(abs(x - lcg)); w = np.zeros_like(x); w[max(i - 1, 0):i + 2] = 1.0
    s = _trapz(w, x)
    return w * W / s if s > 0 else w


def container_bays(ship, hull, mode):
    """Container weight per bay segment: list of (W, xa, xf). Slots counted per hold (2 bays) and per deck bay with the
    rules of stage4.tiers; filled bottom-up as stage4.fill (a part-filled tier spread over its bays by their slots)."""
    L, D = hull["L"], hull["D"]
    x0 = L_AP(L) + L_ER(L)
    n_B, n_R = ship["n_B"], ship["n_R"]
    hold = []                                                 # per tier: list of (slots, xa, xf)
    for t in range(ship["n_T"]):
        z_base = I.h_DB + t * (I.h_c + I.gap)
        row = []
        for k in range(0, n_B, 2):
            xa, xf = x0 + I.bay * k + 0.3, x0 + I.bay * (k + 2) - 0.3
            xs = [xa + (xf - xa) * q / 4 for q in range(5)]
            r = min(rows_in_hold(hull, xs, z_base, min(z_base + I.h_c, D)), n_R)
            r = max(0, n_R - 2 * math.ceil((n_R - r) / 2))
            row.append((2 * r, x0 + I.bay * k, x0 + I.bay * (k + 2)))
        hold.append(row)
    deck = []
    for j in range(ship["n_TD"]):
        row = []
        for k in range(ship["tank_bays"], n_B + I.n_l):
            xb = x0 + I.bay * (k - I.n_l)
            r = min(rows_on_deck(hull, xb + 0.3), rows_on_deck(hull, xb + I.bay - 0.3))
            top = ship["n_TD"] if k < I.n_l else min(ship["n_TD"], tiers_visible(hull, xb + I.bay))
            row.append((r if j < top else 0, xb, xb + I.bay))
        deck.append(row)
    if mode == "hom":
        n_D, n_H = ship["N_D"], ship["N_H"]
        extra = max(0, n_D - sum(s for row in deck for s, _, _ in row))
        n_H, tpt = n_H + extra, I.t_per_TEU
    else:
        n_H = sum(s for row in hold for s, _, _ in row)
        n_D = sum(s for row in deck for s, _, _ in row)
        tpt = I.N_TEU * I.t_per_TEU / (n_H + n_D)
    segs = []
    for tiers_, n in ((hold, n_H), (deck, n_D)):
        left = n
        for row in tiers_:
            slots = sum(s for s, _, _ in row)
            k = min(slots, left)
            left -= k
            if k <= 0:
                continue
            for s, xa, xf in row:
                if s:
                    segs.append((k * s / slots * tpt, xa, xf))
    return segs


def weight_curve(x, ship, hull, cond, tk):
    """Weight density (t/m) on x for one condition of sp07_conditions (its items), and the list of parts."""
    L = ship["L"]
    xmin, xmax = float(hull["x"].min()), float(hull["x"].max())
    x_er = (L_AP(L), L_AP(L) + L_ER(L))
    dh = (L - I.dh_l, L)
    by_name = {t["name"]: t for t in tk}
    w = np.zeros_like(x)
    cargo_done = False
    for it in cond["items"]:
        if it["W"] <= 0:
            continue
        n = it["name"]
        if it["kind"] == "lightship":
            span = {"machinery": x_er, "deckhouse": dh}.get(n)
            if n == "LNG tank":
                t = by_name["LNG Type C"]; span = (t["xa"], t["xf"])
            w += trapezoid(x, it["W"], *(span or (xmin, xmax)), it["x"])
        elif it["kind"] == "cargo":
            if not cargo_done:
                mode = "light" if "light" in cond["name"] else "hom"
                for W, xa, xf in container_bays(ship, hull, mode):
                    w += trapezoid(x, W, xa, xf, (xa + xf) / 2)
                cargo_done = True
        elif n.startswith("ballast "):
            t = by_name[n.split(" ", 1)[1].split(" (")[0]]
            w += trapezoid(x, it["W"], t["xa"], t["xf"], t["x"])
        elif " in " in n:                                     # a consumable in its tank
            t = by_name[n.split(" in ", 1)[1]]
            w += trapezoid(x, it["W"], t["xa"], t["xf"], t["x"])
        elif n.startswith("LNG"):
            t = by_name["LNG Type C"]
            w += trapezoid(x, it["W"], t["xa"], t["xf"], t["x"])
        else:                                                 # provisions, crew: over the deckhouse
            w += trapezoid(x, it["W"], *dh, it["x"])
    return w


# ==== ALLOWABLE VALUES ================================================================================================
def allowables(ship, hull, H):
    """UR S11A wave loads, UR S11 W_min, permissible values; their distributions along x (ASSUMED shapes)."""
    L, B, D = ship["L"], ship["B"], ship["D"]
    fb = freeboard(L, B, D, ship["T"], ship["C_B"], hull["h"]["CWP"])
    Ts = fb["T_max"]                                          # scantling draught = the deepest allowed
    u = H.upright(Ts, Ts)
    CW = u["AWP"] / (L * B)
    CB = u["V"] / (L * B * Ts)

    def Cpar(Lref):
        return 1 - 1.50 * (1 - math.sqrt(L / Lref)) ** 2.2 if L <= Lref else 1 - 0.45 * (math.sqrt(L / Lref) - 1) ** 1.7

    C_M, C_F = Cpar(315 * CW ** -1.3), Cpar(330 * CW ** -1.3)
    # f_Bow: deck and waterplane areas forward of 0.8 L, z_f = deck (forecastle) above T at the fore end
    i8 = H.x >= 0.8 * L
    A_DK = 2 * _trapz(H.b[i8, -1], H.x[i8])
    jT = np.argmin(abs(H.z - Ts))
    A_WL = 2 * _trapz(H.b[i8, jT], H.x[i8])
    z_f = D + I.FB_FC_H - Ts                                  # forecastle deck above the scantling waterline
    f_bow = (A_DK - A_WL) / (0.2 * L * z_f)
    fh = min(0.3 * CB / CW * math.sqrt(Ts), 1.1)
    fs = max(4.5 * (1 + 0.2 * f_bow) / (CW * math.sqrt(CB) * L ** 0.3), 1.0)
    base_M = 1.5 * 0.85 * L ** 3 * C_M * CW * (B / L) ** 0.8
    base_F = 0.85 * L ** 2 * C_F * CW * (B / L) ** 0.8
    Mh, Ms = base_M * fh, -base_M * fs                        # kN m
    F = dict(hog_aft=5.2 * base_F * (0.3 + 0.7 * fh), hog_fore=-5.7 * base_F * fh,
             sag_aft=-5.2 * base_F * (0.3 + 0.7 * fs), sag_fore=5.7 * base_F * (0.25 + 0.75 * fs), mid=0.4 * base_F)
    C11 = 10.75 - ((300 - L) / 100) ** 1.5
    Wmin = C11 * L ** 2 * B * (max(CB, 0.6) + 0.7) * 1e-6     # m3 (k = 1)
    sigma, tau = 175e3, 110e3                                 # kN/m2
    Mcap = sigma * Wmin                                       # kN m
    A_sh = 2 * D * (T_SIDE + T_INNER)
    Fcap = tau * A_sh / SHEAR_PEAK                            # kN
    return dict(T_s=Ts, C_W=CW, C_B=CB, C_M=C_M, C_F=C_F, f_bow=f_bow, A_DK=A_DK, A_WL=A_WL, z_f=z_f, f_NL_hog=fh,
                f_NL_sag=fs, M_W_hog=Mh, M_W_sag=Ms, F_W=F, C11=C11, W_min=Wmin, M_cap=Mcap, A_sh=A_sh, F_cap=Fcap,
                M_sw_hog=Mcap - Mh, M_sw_sag=Mcap - abs(Ms))


def envelope(x, L, a):
    """Allowable still-water BM (hog > 0, sag < 0) and SF (+/-) along x, kN m and kN, with the ASSUMED distributions."""
    xi = x / L
    fM = np.interp(xi, [0, 0.35, 0.6, 1.0], [0, 1, 1, 0], left=0, right=0)
    fF = lambda v_aft, v_mid, v_fore: np.interp(xi, [0, 0.15, 0.4, 0.5, 0.6, 0.85, 1.0],
                                                [0, v_aft, v_aft, v_mid, v_fore, v_fore, 0], left=0, right=0)
    Fw = a["F_W"]
    Fw_pos = np.maximum(fF(Fw["hog_aft"], Fw["mid"], Fw["sag_fore"]), 0)
    Fw_neg = np.minimum(fF(Fw["sag_aft"], -Fw["mid"], Fw["hog_fore"]), 0)
    M_hog_w, M_sag_w = a["M_W_hog"] * fM, a["M_W_sag"] * fM
    Mcap = a["M_cap"] * np.interp(xi, [0, 0.35, 0.6, 1.0], [0.3, 1, 1, 0.3], left=0.3, right=0.3)  # W tapers at ends
    # (ASSUMED, as the wave moment: the section modulus kept over 0.35-0.6 L, 30 % of it at the ends)
    Fcap = a["F_cap"]
    return dict(M_hog=Mcap - M_hog_w, M_sag=-(Mcap - abs(M_sag_w)),
                F_pos=Fcap - Fw_pos, F_neg=-(Fcap + Fw_neg))


# ==== THE CURVES ======================================================================================================
def curves(ship, hull, H, cond, tk):
    x = H.x
    w = weight_curve(x, ship, hull, cond, tk)
    b = RHO_DISP * H.upright(cond["T_A"], cond["T_F"])["A"]
    q = w - b
    sf = np.concatenate([[0], np.cumsum((q[1:] + q[:-1]) / 2 * np.diff(x))])
    bm = np.concatenate([[0], np.cumsum((sf[1:] + sf[:-1]) / 2 * np.diff(x))])
    return dict(x=x, w=w, b=b, SF=sf * G, BM=bm * G, W=_trapz(w, x), Bu=_trapz(b, x))   # kN, kN m


def main():
    ship, hull, H = TK.setup()
    rows, _ = TK.consumables(ship)
    need = {"MGO": rows[1]["volume_needed"], "HFO": rows[2]["volume_needed"], "LO": rows[3]["volume_needed"],
            "FW": rows[4]["volume_needed"], "sludge": TK.SLUDGE_TANK, "sewage": rows[8]["volume_needed"],
            "bilge": TK.BILGE_TANK}
    tk = TK.tanks(ship, hull, H, need)
    conds, plan = C.build(ship, hull, H, tk, rows)
    a = allowables(ship, hull, H)
    L = ship["L"]
    env = envelope(H.x, L, a)
    print("STU-SP07.5 HULL GIRDER: still-water shear force and bending moment (kN, kN m; BM > 0 hogging)")
    print(f"  scantling draught {a['T_s']:.2f} m (freeboard T_max): C_W {a['C_W']:.3f}, C_B {a['C_B']:.3f}")
    print(f"  UR S11A: C {a['C_M']:.3f} (moments) / {a['C_F']:.3f} (shear); f_Bow {a['f_bow']:.3f} (A_DK {a['A_DK']:.0f}, "
          f"A_WL {a['A_WL']:.0f} m2, z_f {a['z_f']:.2f} m); f_NL-Hog {a['f_NL_hog']:.3f}, f_NL-Sag {a['f_NL_sag']:.3f}")
    print(f"           M_W-Hog {a['M_W_hog']:+,.0f}  M_W-Sag {a['M_W_sag']:+,.0f} kN m;  F_W hog aft "
          f"{a['F_W']['hog_aft']:+,.0f} fore {a['F_W']['hog_fore']:+,.0f}, sag aft {a['F_W']['sag_aft']:+,.0f} fore "
          f"{a['F_W']['sag_fore']:+,.0f}, mid {a['F_W']['mid']:+,.0f} kN")
    print(f"  UR S11: C {a['C11']:.3f}, W_min {a['W_min']:.3f} m3;  175 N/mm2 x W_min = {a['M_cap']:,.0f} kN m;  "
          f"shear area {a['A_sh']:.3f} m2 -> {a['F_cap']:,.0f} kN")
    print(f"  ALLOWABLE still water, midship region (0.35-0.6 L): hogging up to {a['M_sw_hog']:+,.0f} kN m "
          f"({a['M_sw_hog'] / G:,.0f} t m)")
    if a["M_sw_sag"] < 0:
        print(f"  SAGGING: 175 W_min = {a['M_cap']:,.0f} < |M_W-Sag| = {abs(a['M_W_sag']):,.0f} kN m: W_min cannot carry the "
              f"S11A sagging wave alone. With W = W_min the still-water moment must stay HOGGING by at least "
              f"{-a['M_sw_sag']:,.0f} kN m ({-a['M_sw_sag'] / G:,.0f} t m) midships; or W >= |M_W-Sag| / 175 = "
              f"{abs(a['M_W_sag']) / 175e3:.2f} m3 ({100 * (abs(a['M_W_sag']) / 175e3 / a['W_min'] - 1):+.0f} % on W_min) "
              f"for a zero sagging allowance (D8 midship section)")
    else:
        print(f"  sagging up to {-a['M_sw_sag']:,.0f} kN m")
    print(f"\n  {'condition':<56} {'BM max':>12} {'at x/L':>6} {'allow.':>11} {'use':>5}  {'|SF| max':>9} {'at x/L':>6} "
          f"{'allow.':>8} {'use':>5}  closure SF / BM")
    out, cv = [], []
    for c in conds:
        cu = curves(ship, hull, H, c, tk)
        cv.append((c, cu))
        i = int(np.argmax(abs(cu["BM"])))
        M = cu["BM"][i]
        Ma = env["M_hog"][i] if M > 0 else env["M_sag"][i]
        uM = M / Ma if Ma != 0 else float("inf")
        # shear: the largest ratio to its allowable along the ship
        ratio = np.where(cu["SF"] >= 0, cu["SF"] / np.maximum(env["F_pos"], 1), cu["SF"] / np.minimum(env["F_neg"], -1))
        k = int(np.argmax(ratio))
        Fa = env["F_pos"][k] if cu["SF"][k] >= 0 else env["F_neg"][k]
        clos = (cu["SF"][-1] / max(abs(cu["SF"]).max(), 1), cu["BM"][-1] / max(abs(cu["BM"]).max(), 1))
        # the bending moment must lie between the two envelopes everywhere: M_sag(x) <= BM(x) <= M_hog(x)
        rM = cu["BM"] / np.maximum(env["M_hog"], 1)                           # use of the hogging allowable
        low = float((cu["BM"] - env["M_sag"]).min())                          # margin to the lower (sagging) bound
        okM = bool((cu["BM"] <= env["M_hog"]).all() and (cu["BM"] >= env["M_sag"]).all())
        print(f"  {c['name']:<56} {M:+12,.0f} {H.x[i] / L:6.2f} {Ma:+11,.0f} {100 * uM:4.0f}%  {cu['SF'][k]:+9,.0f} "
              f"{H.x[k] / L:6.2f} {Fa:+8,.0f} {100 * ratio[k]:4.0f}%  {100 * clos[0]:+.1f}% / {100 * clos[1]:+.1f}%"
              + f"  sag margin {low / 1e3:+,.0f} MN m" + ("" if okM and ratio.max() <= 1 else "   EXCEEDS"))
        out.append(dict(condition=c["name"], BM_max_kNm=M, BM_x_L=H.x[i] / L, BM_allow=Ma, BM_use=uM,
                        BM_use_max_anywhere=float(rM.max()), sag_margin_kNm=low, BM_ok=okM, SF_kN=cu["SF"][k], SF_x_L=H.x[k] / L, SF_allow=Fa,
                        SF_use=float(ratio[k]), W_curve=cu["W"], B_curve=cu["Bu"]))
    print(f"  (weight curve vs condition weight: largest difference "
          f"{max(abs(cu['W'] - c['W']) for c, cu in cv):.1f} t; buoyancy {max(abs(cu['Bu'] - c['W']) for c, cu in cv):.1f} t)")
    with open(os.path.join(HERE, "sp07_strength.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    plot(ship, H, cv, env, os.path.join(HERE, "sp07_strength.png"))
    print("\nwrote sp07_strength.csv, sp07_strength.png")
    return a, cv, env


def plot(ship, H, cv, env, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    L = ship["L"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 8.5), sharex=True, constrained_layout=True)
    sty = {"HOM-D": ("#1f77b4", "-"), "HOM-A": ("#1f77b4", "--"), "LT-D": ("#d62728", "-"), "LT-A": ("#d62728", "--"),
           "BAL-D": ("#2ca02c", "-"), "BAL-A": ("#2ca02c", "--"), "LS": ("#7f7f7f", ":")}
    xs = H.x / L
    for c, cu in cv:
        k = c["name"].split()[0]
        col, ls = sty.get(k, ("k", "-"))
        a1.plot(xs, cu["SF"] / 1e3, color=col, ls=ls, lw=1.3, label=c["name"][:44])
        a2.plot(xs, cu["BM"] / 1e3, color=col, ls=ls, lw=1.3)
    a1.plot(xs, env["F_pos"] / 1e3, "k-", lw=0.9); a1.plot(xs, env["F_neg"] / 1e3, "k-", lw=0.9, label="allowable")
    a2.plot(xs, env["M_hog"] / 1e3, "k-", lw=0.9); a2.plot(xs, env["M_sag"] / 1e3, "k-", lw=0.9)
    for a, lab in ((a1, "still-water shear force, MN"), (a2, "still-water bending moment, MN m (+ hogging)")):
        a.axhline(0, color="k", lw=0.5); a.set_ylabel(lab); a.grid(alpha=0.3)
    a1.legend(fontsize=7, ncol=2, loc="lower left")
    a2.set_xlabel("x / L from the AP")
    a1.set_title("Group 8 Azores Express: still-water SF and BM per loading condition (STU-SP07.5); allowable from "
                 "UR S11A wave loads and UR S11 W_min (distribution ASSUMED)", fontsize=9)
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
