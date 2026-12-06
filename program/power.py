"""power.py : the power of the ship, Holtrop-Mennen on its own hull

    from power import form, service, speed_at
    f = form(hull)                        # the hull's form at its draught (or form(hull, T) at another draught)
    p = service(L, B, T, C_B, f, V)       # the propulsion chain at V knots: resistance, propeller, power
    V = speed_at(L, B, T, C_B, f, P_B)    # the calm-water speed at a brake power (the EEDI's V_ref)

The resistance of Holtrop & Mennen (1982) with Holtrop (1984), as the lecturer's holtrop_mennen_full.py (the
functions of the course animation; self-test against the paper's example below). Then the chain of Lecture 2.4:
    thrust Th = RT / (1 - t)          advance speed VA = V (1 - w)            w, t, eta_R: Holtrop-Mennen
    eta_D = eta_H eta_R eta_0         eta_H = (1 - t) / (1 - w)               eta_0 = ETA0 (STU-D3.3: 0.60)
    P_D = P_E / eta_D                 P_B = P_D / ETA_SG (shaft and gearbox)   calm water, clean hull, trial
    P = P_B (1 + SEA_POWER)           the service power at V, with the sea margin (Stage 3 uses it)
The blade area of the propeller is Keller's minimum against cavitation (AE/A0 enters eta_R, so two passes).
The form comes from the hull of make_hull at the draught asked: C_M, C_WP, LCB, the length on the waterline, the
bulb (A_BT, h_B) and the transom below the waterline A_T (the section area at the stern station).
"""
import math
import numpy as np
import inputs as I
from make_hull import hydrostatics

RHO, G, KN, NU = 1025.0, 9.81, 0.514444, 1.1883e-6      # sea water, 15 C


# ==== THE HULL FORM ==================================================================================================
def form(hull, T=None):
    """The form numbers Holtrop-Mennen takes from the hull, at the draught T (default: the hull's own)."""
    T = hull["T"] if T is None else T
    h = hull["h"] if T == hull["T"] else hydrostatics(hull["x"], hull["y"], hull["z"], hull["L"], hull["B"], T)
    AT = float(h["A"][int(np.argmin(hull["x"]))])           # the stern station: the immersed transom at rest
    return dict(CB=h["CB"], LWL_L=h["LWL"] / hull["L"], CM=h["CM"], CWP=h["CWP"], lcb=h["LCB"], ABT=h["ABT"],
                hB_T=h["hB"] / T if h["ABT"] > 0 else 0.0, AT=AT, T=T)


# ==== HOLTROP-MENNEN (the lecturer's holtrop_mennen_full.py, unchanged in substance) ================================
def _k1(L, B, T, CP, lcb, Cstern):
    LR = L * (1 - CP + 0.06 * CP * lcb / (4 * CP - 1))     # length of run
    TL = T / L
    c12 = TL ** 0.2228446 if TL > 0.05 else (48.20 * (TL - 0.02) ** 2.078 + 0.479948 if TL > 0.02 else 0.479948)
    c13 = 1 + 0.003 * Cstern
    k1 = c13 * (0.93 + c12 * (B / LR) ** 0.92497 * (0.95 - CP) ** -0.521448 * (1 - CP + 0.0225 * lcb) ** 0.6906)
    return k1, LR


def _wave(s, V, CP, LR):
    L, B, T, vol, lcb = s["L"], s["B"], s["T"], s["vol"], s["lcb"]
    ABT, hB, AT, CM, CWP = s["ABT"], s["hB"], s["AT"], s["CM"], s["CWP"]
    Fn = V / math.sqrt(G * L)
    BL = B / L
    c7 = 0.229577 * BL ** (1 / 3) if BL < 0.11 else (BL if BL < 0.25 else 0.5 - 0.0625 / BL)
    iE = 1 + 89 * math.exp(-(L / B) ** 0.80856 * (1 - CWP) ** 0.30484 * (1 - CP - 0.0225 * lcb) ** 0.6367
                           * (LR / B) ** 0.34574 * (100 * vol / L ** 3) ** 0.16302)
    c1 = 2223105 * c7 ** 3.78613 * (T / B) ** 1.07961 * (90 - iE) ** -1.37565
    c3 = 0.56 * ABT ** 1.5 / (B * T * (0.31 * math.sqrt(ABT) + T - hB)) if ABT > 0 else 0.0
    c2 = math.exp(-1.89 * math.sqrt(c3))
    c5 = 1 - 0.8 * AT / (B * T * CM)
    lam = 1.446 * CP - 0.03 * L / B if L / B < 12 else 1.446 * CP - 0.36
    c16 = (8.07981 * CP - 13.8673 * CP ** 2 + 6.984388 * CP ** 3) if CP < 0.8 else 1.73014 - 0.7067 * CP
    m1 = 0.0140407 * L / T - 1.75254 * vol ** (1 / 3) / L - 4.79323 * B / L - c16
    L3V = L ** 3 / vol
    c15 = -1.69385 if L3V < 512 else (-1.69385 + (L / vol ** (1 / 3) - 8) / 2.36 if L3V < 1727 else 0.0)
    m2 = c15 * CP ** 2 * math.exp(-0.1 / Fn ** 2)
    RW = c1 * c2 * c5 * vol * RHO * G * math.exp(m1 * Fn ** -0.9 + m2 * math.cos(lam / Fn ** 2))
    return RW, Fn, c2


def holtrop_mennen(s, V_kn):
    """Resistance (kN), effective power (kW), w, t, eta_R of the ship s (a dictionary as SHIP below) at V_kn."""
    V = V_kn * KN
    L, B, T, vol, CM, CWP, lcb = s["L"], s["B"], s["T"], s["vol"], s["CM"], s["CWP"], s["lcb"]
    CB = vol / (L * B * T)
    CP = CB / CM
    S = L * (2 * T + B) * math.sqrt(CM) * (0.453 + 0.4425 * CB - 0.2862 * CM - 0.003467 * B / T + 0.3696 * CWP) \
        + 2.38 * s["ABT"] / CB
    CF = 0.075 / (math.log10(V * L / NU) - 2) ** 2
    k1, LR = _k1(L, B, T, CP, lcb, s["Cstern"])
    q = 0.5 * RHO * V ** 2
    RF = q * S * CF
    RAPP = q * s["SAPP"] * s["k2"] * CF + RHO * V ** 2 * math.pi * s.get("dTH", 0.0) ** 2 * s.get("CBTO", 0.0)
    RW, Fn, c2 = _wave(s, V, CP, LR)
    ABT, hB = s["ABT"], s["hB"]
    if ABT > 0:
        PB = 0.56 * math.sqrt(ABT) / (T - 1.5 * hB)
        Fni = V / math.sqrt(G * (T - hB - 0.25 * math.sqrt(ABT)) + 0.15 * V ** 2)
        RB = 0.11 * math.exp(-3 * PB ** -2) * Fni ** 3 * ABT ** 1.5 * RHO * G / (1 + Fni ** 2)
    else:
        RB = 0.0
    AT = s["AT"]
    FnT = V / math.sqrt(2 * G * AT / (B + B * CWP)) if AT > 0 else 99.0
    RTR = q * AT * 0.2 * (1 - 0.2 * FnT) if FnT < 5 else 0.0
    c4 = min(T / L, 0.04)
    CA = 0.006 * (L + 100) ** -0.16 - 0.00205 + 0.003 * math.sqrt(L / 7.5) * CB ** 4 * c2 * (0.04 - c4)
    RA = q * S * CA
    RT = RF * k1 + RAPP + RW + RB + RTR + RA                 # N
    # wake, thrust deduction, relative rotative efficiency (single screw)
    Dp, Cs, SAPP, k2 = s["Dp"], s["Cstern"], s["SAPP"], s["k2"]
    CV = (k1 + (k2 - k1) * SAPP / (S + SAPP)) * CF + CA
    CP1 = 1.45 * CP - 0.315 - 0.0225 * lcb
    BTA = B / T
    c8 = B * S / (L * Dp * T) if BTA < 5 else S * (7 * BTA - 25) / (L * Dp * (BTA - 3))
    c9 = c8 if c8 < 28 else 32 - 16 / (c8 - 24)
    c11 = T / Dp if T / Dp < 2 else 0.0833333 * (T / Dp) ** 3 + 1.33333
    w = (c9 * CV * L / T * (0.0661875 + 1.21756 * c11 * CV / (1 - CP1)) + 0.24558 * math.sqrt(B / (L * (1 - CP1)))
         - 0.09726 / (0.95 - CP) + 0.11434 / (0.95 - CB) + 0.75 * Cs * CV + 0.002 * Cs)
    c10 = B / L if L / B > 5.2 else 0.25 - 0.003328402 / (B / L - 0.134615385)
    t = 0.001979 * L / (B - B * CP1) + 1.0585 * c10 - 0.00524 - 0.1418 * Dp ** 2 / (B * T) + 0.0015 * Cs
    etaR = 0.9922 - 0.05908 * s["AE"] + 0.07424 * (CP - 0.0225 * lcb)
    return dict(V=V_kn, Fn=Fn, CB=CB, CP=CP, S=S, RT=RT / 1e3, RW=RW / 1e3, RF_k1=RF * k1 / 1e3, RAPP=RAPP / 1e3,
                RA=RA / 1e3, RTR=RTR / 1e3, RB=RB / 1e3, PE=RT * V / 1e3, w=w, t=t, etaR=etaR, k1=k1)


# ==== THE SHIP AND ITS PROPELLER =====================================================================================
def ship(L, B, T, C_B, f, AE=0.55):
    """Holtrop-Mennen's description of our ship: the dimensions of this pass, the form of the hull, the appendages and
    the propeller of inputs.py (block P8)."""
    return dict(L=f["LWL_L"] * L, B=B, T=T, vol=C_B * L * B * T, lcb=f["lcb"], CM=f["CM"], CWP=f["CWP"],
                ABT=f["ABT"], hB=f["hB_T"] * T, AT=f["AT"], SAPP=2 * I.RUDDER_H * I.RUDDER_L, k2=I.K2_APP,
                Cstern=I.C_STERN, Dp=I.DP_T * T, AE=AE, dTH=I.D_THRUSTER * (I.N_BOW_THRUSTERS > 0), CBTO=I.C_BTO)


def keller(Th, Dp, T):
    """Keller's minimum blade area ratio against cavitation (Lecture 3.3): (1.3 + 0.3 Z) Th / ((p0 - pv) D^2) + K."""
    p0 = 101325 + RHO * G * (T - I.SHAFT_H * Dp)            # static pressure at the shaft, Pa
    return (1.3 + 0.3 * I.Z_BLADES) * Th * 1e3 / ((p0 - 1700) * Dp ** 2) + I.K_KELLER


def service(L, B, T, C_B, f, V):
    """The propulsion chain at V knots. Returns the resistance and its parts, w, t, the efficiencies, the propeller
    (D, AE/A0 by Keller), P_E, P_D, P_B (calm water, trial) and P (service, with the sea margin), kW."""
    AE = 0.55
    for _ in range(3):                                      # AE/A0 enters eta_R: Keller, then again
        s = ship(L, B, T, C_B, f, AE)
        r = holtrop_mennen(s, V)
        Th = r["RT"] / (1 - r["t"])
        AE = max(keller(Th, s["Dp"], T), I.AE_MIN)
    s = ship(L, B, T, C_B, f, AE)
    r = holtrop_mennen(s, V)
    etaH = (1 - r["t"]) / (1 - r["w"])
    etaD = etaH * r["etaR"] * I.ETA0
    PD = r["PE"] / etaD
    PB = PD / I.ETA_SG
    return dict(r, Dp=s["Dp"], AE=AE, Th=r["RT"] / (1 - r["t"]), etaH=etaH, etaD=etaD, PD=PD, PB=PB,
                P=PB * (1 + I.SEA_POWER))


def speed_at(L, B, T, C_B, f, PB, lo=5.0, hi=30.0):
    """The calm-water speed (knots) at which the brake power P_B (trial, no sea margin) is reached: bisection."""
    for _ in range(30):                                     # 25 kn / 2^30: far below the printed digits
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if service(L, B, T, C_B, f, mid)["PB"] < PB else (lo, mid)
    return (lo + hi) / 2


def speeds(ship, hull):
    """The trial speed (calm water at the service power, the engine at ENGINE_LOAD) and the top speed (calm water at
    the MCR), both at the ship's draught, kn; report() and report.py's datasheet use it."""
    f, MCR = form(hull), ship["P"] / I.ENGINE_LOAD
    L, B, T, C_B = ship["L"], ship["B"], ship["T"], ship["C_B"]
    return speed_at(L, B, T, C_B, f, ship["P"]), speed_at(L, B, T, C_B, f, MCR)


def curve(ship, hull):
    """STU-D3.3: the speed-power curve of a closed ship, calm water at its draught, over SPEED_CURVE.
    For each speed V, kn: Fn, P_E, P_B in calm water (trial) and P with the sea margin, kW. The blade area
    comes from Keller at each speed, as for the trial and top speeds of speeds(), so they lie on this curve."""
    f = form(hull)
    L, B, T, C_B = ship["L"], ship["B"], ship["T"], ship["C_B"]
    lo, hi, step = I.SPEED_CURVE
    out = []
    for k in range(int(round((hi - lo) / step)) + 1):
        p = service(L, B, T, C_B, f, lo + k * step)
        out.append(dict(V=lo + k * step, Fn=p["Fn"], PE=p["PE"], PB=p["PB"], P=p["P"]))
    return out


def report(ship, hull):
    """The power of a closed ship (STU-D3.3, D1.3): the resistance, the propeller, the chain, the Admiralty check;
    the trial and top speeds (speeds())."""
    p = ship["prop"]
    T = ship["T"]
    MCR = ship["P"] / I.ENGINE_LOAD
    trial, top = speeds(ship, hull)
    print(f"POWER        Holtrop-Mennen at {I.V:.2f} kn (Fn {p['Fn']:.3f}): RT {p['RT']:,.0f} kN "
          f"(friction x (1+k1) {p['RF_k1']:,.0f}, wave {p['RW']:,.0f}, appendages {p['RAPP']:.0f}, "
          f"correlation {p['RA']:.0f}), PE {p['PE']:,.0f} kW")
    print(f"             w {p['w']:.3f}, t {p['t']:.3f}, eta_H {p['etaH']:.3f}, eta_R {p['etaR']:.3f}, "
          f"eta_0 {I.ETA0:.2f} -> eta_D {p['etaD']:.3f}; propeller D {p['Dp']:.2f} m, {I.Z_BLADES} blades, "
          f"AE/A0 {p['AE']:.2f} (Keller); P_D {p['PD']:,.0f}, P_B {p['PB']:,.0f} kW calm")
    print(f"             service {ship['P']:,.0f} kW (+{I.SEA_POWER:.0%} sea margin; Admiralty {ship['P_adm']:,.0f}), "
          f"MCR {MCR:,.0f} kW; trial speed {trial:.2f} kn, top speed {top:.2f} kn (calm water, at T {T:.2f} m)")
    print(f"             in the weekly service at V_OP {I.V_OP:.2f} kn: {ship['P_op']:,.0f} kW with the sea margin, "
          f"{ship['P_op'] / MCR:.0%} of the MCR (the fuel, the costs, the carbon and the CII)")


def admiralty(Delta, V):
    """The Admiralty power of Stages 1-3 (eq. 21), printed beside Holtrop-Mennen as a check."""
    return Delta ** (2 / 3) * V ** 3 / I.C_N


# ==== SELF-TEST: the paper's example ship (holtrop_mennen_full.py) ================================================
SHIP = dict(L=205.0, B=32.0, T=10.0, vol=37500.0, lcb=-0.75, CM=0.98, CWP=0.75, ABT=20.0, hB=4.0, AT=16.0,
            SAPP=50.0, k2=1.5, Cstern=10.0, Dp=8.0, AE=0.7393)

if __name__ == "__main__":          # python power.py : the self-test, then the power of the Stage 1 ship
    r = holtrop_mennen(SHIP, 25.0)
    print(f"Paper ship at 25 kn: RT {r['RT']:,.0f} kN, PE {r['PE']:,.0f} kW  "
          f"(the course animation: 1,792 kN, 23,047 kW)")
    assert abs(r["RT"] - 1792) < 10 and abs(r["PE"] - 23047) < 120, "self-test failed"
    import stage1
    from make_hull import make_hull
    s1 = stage1.run(verbose=False)
    hull = make_hull(I.C_B_assumed, I.LCB, s1["L"], s1["B"], s1["T0"], s1["D"], warn=False)
    p = service(s1["L"], s1["B"], s1["T0"], I.C_B_assumed, form(hull), I.V)
    print(f"Stage 1 ship at C_B {I.C_B_assumed}, T {s1['T0']:.2f} m, {I.V:.2f} kn: RT {p['RT']:,.0f} kN, "
          f"PE {p['PE']:,.0f} kW, w {p['w']:.3f}, t {p['t']:.3f}, eta_R {p['etaR']:.3f}, eta_D {p['etaD']:.3f}; "
          f"D {p['Dp']:.2f} m, AE/A0 {p['AE']:.2f}; P_B {p['PB']:,.0f} kW calm, P {p['P']:,.0f} kW service")
