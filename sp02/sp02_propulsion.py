"""sp02_propulsion.py : SP02 Propulsion Matching (Group 8, Azores Express, STU-SP02.1 to SP02.7)

G8 (7 Dec 2026). Builds on the course program (../program): the ship is the D6 choice, closed by main.design; the
resistance, wake w, thrust deduction t and relative rotative efficiency eta_R are the course's Holtrop-Mennen on its
hull (power.service). On top: the Wageningen B-series propeller (KT, KQ polynomials of Oosterveld and van Oossanen
1975, the coefficient tables of Chady's D3.3 script, d3/d3_3_power_chady), the WinGD 5X62DF-S2.0 layout field, the
light-running margin, gas and diesel mode, and the PTO/PTI. Run from this folder:  python sp02_propulsion.py
It prints the tables of the SP02 report and writes sp02_*.png and sp02_results.csv next to itself.

Conditions (Key decisions, D1.3): service = design draught, sea margin SEA_POWER on the resistance, engine at
ENGINE_LOAD of the MCR; top = design draught, calm water, clean hull, 100 % MCR; trial = ballast draught (Stage 4
ballast departure), calm water, clean hull, 100 % MCR.
"""
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "program"))
os.chdir(os.path.join(HERE, "..", "program"))                 # the course program reads its files from there

import numpy as np                                           # noqa: E402
import inputs as I                                           # noqa: E402
import power                                                 # noqa: E402
from main import design                                      # noqa: E402

X_D6 = dict(s_H=0.344, add_row=1, add_tier=0, n_bunker=2, LCB=-4.0)   # G8 8 Dec: h_DB = B/20 run, outputs/program/report_15_hdb_b20.txt (was 0.322)
RHO = 1025.0
KN = 0.514444

# ---- WinGD 5X62DF-S2.0 (wingd.com, X62DF-S2.0 page and data sheet; checked 7 Dec 2026) -----------------------------
ENGINE = dict(name="5X62DF-S2.0", cyl=5,
              R1=(108.0, 10550.0), R2=(108.0, 8775.0), R3=(82.0, 8000.0), R4=(82.0, 6675.0),
              BSEC_gas_R1=6982.0,       # kJ/kWh, gas mode, ISO, R1 (BSGC 138.8 g/kWh + pilot 1.0 g/kWh)
              BSPC_R1=1.0,              # g/kWh pilot fuel
              BSFC_diesel_R1=178.3,     # g/kWh, diesel mode, Tier II, ISO, R1
              gas_min_load=0.10)        # gas mode down to 10 % power; start and stop in diesel mode (WinGD LNG FAQ)
LRM = 0.05                              # light-running margin on rpm (MAN ES: 4-7 %)
PD_MAX = 1.4                            # B-series range: P/D 0.5-1.4, AE/A0 0.30-1.05, Z 2-7 (Oosterveld, van Oossanen 1975)
D_SWEEP = (0.70, 0.75, 0.80, 0.85)      # D/T of the sensitivity table (0.70 is the course's DP_T)
ETA_PTO = I.ETA_PTO                     # shaft generator and converter (course input)

# ---- Wageningen B-series KT, KQ (Oosterveld and van Oossanen 1975): (coefficient, J, P/D, AE/A0, Z) ------------------
KT_COEF = [(+0.00880496, 0, 0, 0, 0), (-0.20455400, 1, 0, 0, 0), (+0.16635100, 0, 1, 0, 0), (+0.15811400, 0, 2, 0, 0),
           (-0.14758100, 2, 0, 1, 0), (-0.48149700, 1, 1, 1, 0), (+0.41543700, 0, 2, 1, 0), (+0.01440430, 0, 0, 0, 1),
           (-0.05300540, 2, 0, 0, 1), (+0.01434810, 0, 1, 0, 1), (+0.06068260, 1, 1, 0, 1), (-0.01258940, 0, 0, 1, 1),
           (+0.01096890, 1, 0, 1, 1), (-0.13369800, 0, 3, 0, 0), (+0.00638407, 0, 6, 0, 0), (-0.00132718, 2, 6, 0, 0),
           (+0.16849600, 3, 0, 1, 0), (-0.05072140, 0, 0, 2, 0), (+0.08545590, 2, 0, 2, 0), (-0.05044750, 3, 0, 2, 0),
           (+0.01046500, 1, 6, 2, 0), (-0.00648272, 2, 6, 2, 0), (-0.00841728, 0, 3, 0, 1), (+0.01684240, 1, 3, 0, 1),
           (-0.00102296, 3, 3, 0, 1), (-0.03177910, 0, 3, 1, 1), (+0.01860400, 1, 0, 2, 1), (-0.00410798, 0, 2, 2, 1),
           (-0.00060685, 0, 0, 0, 2), (-0.00498190, 1, 0, 0, 2), (+0.00259830, 2, 0, 0, 2), (-0.00056053, 3, 0, 0, 2),
           (-0.00163652, 1, 2, 0, 2), (-0.00032879, 1, 6, 0, 2), (+0.00011650, 2, 6, 0, 2), (+0.00069090, 0, 0, 1, 2),
           (+0.00421749, 0, 3, 1, 2), (+0.00005652, 3, 6, 1, 2), (-0.00146564, 0, 3, 2, 2)]
KQ_COEF = [(+0.00379368, 0, 0, 0, 0), (+0.00886523, 2, 0, 0, 0), (-0.03224100, 1, 1, 0, 0), (+0.00344778, 0, 2, 0, 0),
           (-0.04088110, 0, 1, 1, 0), (-0.10800900, 1, 1, 1, 0), (-0.08853810, 2, 1, 1, 0), (+0.18856100, 0, 2, 1, 0),
           (-0.00370871, 1, 0, 0, 1), (+0.00513696, 0, 1, 0, 1), (+0.02094490, 1, 1, 0, 1), (+0.00474319, 2, 1, 0, 1),
           (-0.00723408, 2, 0, 1, 1), (+0.00438388, 1, 1, 1, 1), (-0.02694030, 0, 2, 1, 1), (+0.05580820, 3, 0, 1, 0),
           (+0.01618860, 0, 3, 1, 0), (+0.00318086, 1, 3, 1, 0), (+0.01589600, 0, 0, 2, 0), (+0.04717290, 1, 0, 2, 0),
           (+0.01962830, 3, 0, 2, 0), (-0.05027820, 0, 1, 2, 0), (-0.03005500, 3, 1, 2, 0), (+0.04171220, 2, 2, 2, 0),
           (-0.03977220, 0, 3, 2, 0), (-0.00350024, 0, 6, 2, 0), (-0.01068540, 3, 0, 0, 1), (+0.00110903, 3, 3, 0, 1),
           (-0.00031391, 0, 6, 0, 1), (+0.00359850, 3, 0, 1, 1), (-0.00142121, 0, 6, 1, 1), (-0.00383637, 1, 0, 2, 1),
           (+0.01268030, 0, 2, 2, 1), (-0.00318278, 2, 3, 2, 1), (+0.00334268, 0, 6, 2, 1), (-0.00183491, 1, 1, 0, 2),
           (+0.00011245, 3, 2, 0, 2), (-0.00002972, 3, 6, 0, 2), (+0.00026955, 1, 0, 1, 2), (+0.00083265, 2, 0, 1, 2),
           (+0.00155334, 0, 2, 1, 2), (+0.00030268, 0, 6, 1, 2), (-0.00018430, 0, 0, 2, 2), (-0.00042540, 0, 3, 2, 2),
           (+0.00008692, 3, 3, 2, 2), (-0.00046590, 0, 6, 2, 2), (+0.00005542, 1, 6, 2, 2)]


def kt_kq(J, PD, AE, Z):
    KT = sum(c * J ** s * PD ** t * AE ** u * Z ** v for c, s, t, u, v in KT_COEF)
    KQ = sum(c * J ** s * PD ** t * AE ** u * Z ** v for c, s, t, u, v in KQ_COEF)
    return KT, KQ


def solve_J(Th, VA, D, PD, AE, Z):
    """The J at which the propeller gives the thrust Th (kN) at VA (m/s): KT/J^2 = Th / (rho VA^2 D^2)."""
    c = Th * 1e3 / (RHO * VA ** 2 * D ** 2)
    lo, hi = 0.05, 1.6
    f = lambda J: kt_kq(J, PD, AE, Z)[0] - c * J ** 2
    if f(lo) * f(hi) > 0:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(lo) * f(mid) > 0 else (lo, mid)
    return (lo + hi) / 2


def point(Th, VA, D, PD, AE, Z, etaR, etaS):
    """The operating point of a B-series propeller giving Th at VA: J, n (rpm), eta0, P_B (kW)."""
    J = solve_J(Th, VA, D, PD, AE, Z)
    if J is None:
        return None
    KT, KQ = kt_kq(J, PD, AE, Z)
    n = VA / (J * D)
    Q = KQ * RHO * n ** 2 * D ** 5
    PDel = 2 * math.pi * n * Q / etaR / 1e3
    return dict(J=J, n=n * 60, eta0=J * KT / (2 * math.pi * KQ), KT=KT, KQ=KQ, PB=PDel / etaS, PD=PD)


def optimum(Th, VA, D, AE, Z, etaR, etaS, pd_range=(0.5, 1.6)):
    """The P/D of the highest eta0 for Th at VA with D fixed (the rpm follows)."""
    best = None
    for PD in np.arange(pd_range[0], pd_range[1] + 1e-9, 0.01):
        p = point(Th, VA, D, PD, AE, Z, etaR, etaS)
        if p and (best is None or p["eta0"] > best["eta0"]):
            best = p
    return best


def pd_for_rpm(Th, VA, D, AE, Z, etaR, etaS, rpm):
    """The P/D that gives Th at VA at the given rpm (bisection on P/D; more pitch, fewer rpm)."""
    lo, hi = 0.4, 2.0
    for _ in range(60):
        mid = (lo + hi) / 2
        p = point(Th, VA, D, mid, AE, Z, etaR, etaS)
        if p is None or p["n"] > rpm:
            lo = mid
        else:
            hi = mid
    return point(Th, VA, D, (lo + hi) / 2, AE, Z, etaR, etaS)


# ---- the ship ------------------------------------------------------------------------------------------------------
def hull_state(r, T=None):
    s, hull = r["ship"], r["hull"]
    T = T or s["T"]
    f = power.form(hull, T)
    return s["L"], s["B"], T, f["CB"], f


PROP = {}                               # the propeller fitted: D and AE/A0, set in run() from the course's design point


def chain(r, V, T=None, sea=0.0):
    """The course's Holtrop-Mennen (power.holtrop_mennen) at V and draught T with the propeller fitted (its D and AE/A0
    enter w and eta_R); the sea margin as added resistance, RT x (1 + sea): the 'heavy' propeller."""
    L, B, T, CB, f = hull_state(r, T)
    sh = power.ship(L, B, T, CB, f, PROP.get("AE", 0.55))
    if PROP:
        sh["Dp"] = PROP["D"]
    c = power.holtrop_mennen(sh, V)
    Th = c["RT"] * (1 + sea) / (1 - c["t"])
    return dict(c, Th=Th, VA=V * KN * (1 - c["w"]), T=T)


def power_at(r, V, D, PD, AE, T=None, sea=0.0):
    c = chain(r, V, T, sea)
    p = point(c["Th"], c["VA"], D, PD, AE, I.Z_BLADES, c["etaR"], I.ETA_SG)
    return p, c


def speed_at_power(r, PB, D, PD, AE, T=None, sea=0.0, lo=4.0, hi=24.0):
    for _ in range(40):
        mid = (lo + hi) / 2
        p, _ = power_at(r, mid, D, PD, AE, T, sea)
        lo, hi = (mid, hi) if p and p["PB"] < PB else (lo, mid)
    V = (lo + hi) / 2
    return V, power_at(r, V, D, PD, AE, T, sea)[0]


def field(n, cyl=None):
    """Pmax and Pmin (kW) of the X62DF-S2.0 layout field at n rpm for cyl cylinders (straight lines R3-R1, R4-R2)."""
    cyl = cyl or ENGINE["cyl"]
    (n1, p1), (_, p2), (n3, p3), (_, p4) = ENGINE["R1"], ENGINE["R2"], ENGINE["R3"], ENGINE["R4"]
    k = (n - n3) / (n1 - n3)
    f = cyl / 5
    return f * (p3 + k * (p1 - p3)), f * (p4 + k * (p2 - p4))


# ---- the run -------------------------------------------------------------------------------------------------------
def run():
    r = design(X_D6)
    s = r["ship"]
    MCR = s["P"] / I.ENGINE_LOAD                                  # the course's MCR (eta0 = inputs.ETA0, 0.589 since change 16)
    T_d, T_b = s["T"], r["s4"]["bal_dep"]["T"]
    D, AE, Z = s["prop"]["Dp"], s["prop"]["AE"], I.Z_BLADES
    PROP.update(D=D, AE=AE)
    out = dict(ship=s, MCR=MCR, T_d=T_d, T_b=T_b, D=D, AE=AE)

    # SP02.1 resistance 10-21 kn, and the course Baseline A (baseline_A.json, frozen) beside it
    import json
    with open(os.path.join(HERE, "..", "program", "baseline_A.json")) as fjs:
        A = json.load(fjs)["content"]
    a_curve = {round(c["V"], 1): c for c in A["speed_power"]}
    rows = []
    for V in range(10, 22):
        c = chain(r, V)
        a = a_curve.get(float(V))
        L, B, T, CB, f = hull_state(r)
        pb = power.service(L, B, T, CB, f, V)["PB"]
        rows.append(dict(V=V, Fn=c["Fn"], RT=c["RT"], RF_k1=c["RF_k1"], RW=c["RW"], PE=c["PE"], w=c["w"], t=c["t"],
                         etaR=c["etaR"], PB_course=pb, PE_A=a["PE"] if a else None, PB_A=a["PB"] if a else None))
    out["curve"] = rows

    # SP02.3 the optimum B-series propeller (D fixed by the draught) in the three conditions
    V_top_course = power.speed_at(*hull_state(r)[:4], hull_state(r)[4], MCR)
    V_trial_course = power.speed_at(*hull_state(r, T_b)[:4], hull_state(r, T_b)[4], MCR)
    conds = {"trial (ballast T, calm, 100 % MCR)": chain(r, V_trial_course, T_b),
             "service (design T, sea margin, 18.0 kn)": chain(r, I.V, None, I.SEA_POWER),
             "top (design T, calm, 100 % MCR)": chain(r, V_top_course)}
    out["optimum"] = {k: (c, optimum(c["Th"], c["VA"], D, AE, Z, c["etaR"], I.ETA_SG)) for k, c in conds.items()}

    # SP02.4-6 the design (design statement). The propeller is designed LIGHT: in calm water, with a clean hull at the
    # design draught it absorbs the SMCR at n_M (1 + LRM), LRM 5 % (MAN ES, Basic principles of ship propulsion: 4-7 %),
    # so hull fouling and weather move it towards the engine layout curve P ~ n^3 through the SMCR, not past it. The SMCR
    # is set by the contract point: 18.0 kn at the design draught with the sea margin (added resistance SEA_POWER) at
    # CSR = ENGINE_LOAD x SMCR (fixed point, 3 passes). n_M: the best service eta0 with the service rpm inside the field
    # (<= 108 rpm) and P/D inside the B-series range; the engine is the fewest cylinders whose field holds the SMCR.
    best = None
    for n_M in np.arange(82.0, 108.01, 0.5):
        smcr = MCR
        for _ in range(3):
            lo, hi = 0.5, 2.0
            for _ in range(40):
                PDx = (lo + hi) / 2
                _, pl = speed_at_power(r, smcr, D, PDx, AE)
                lo, hi = (PDx, hi) if pl["n"] > n_M * (1 + LRM) else (lo, PDx)
            PDx = (lo + hi) / 2
            p_srv, _ = power_at(r, I.V, D, PDx, AE, None, I.SEA_POWER)
            smcr = p_srv["PB"] / I.ENGINE_LOAD
        cyl = next((k for k in (5, 6, 7, 8) if field(n_M, k)[1] <= smcr <= field(n_M, k)[0]), None)
        if cyl is None:
            continue
        valid = PDx <= PD_MAX and p_srv["n"] <= ENGINE["R1"][0]
        V_top, p_top = speed_at_power(r, smcr, D, PDx, AE)
        cand = dict(n_M=n_M, PD=PDx, cyl=cyl, SMCR=smcr, V_top=V_top, top=p_top, srv=p_srv, valid=valid,
                    LRM=p_top["n"] / n_M - 1)
        # in range first, then eta0, then fewer cylinders; out of range: the least P/D (the highest rpm)
        key = (valid, round(p_srv["eta0"], 3) if valid else -PDx, -cyl, n_M)
        if best is None or key > best["key"]:
            best = dict(cand, key=key)
    ENGINE["cyl"] = best["cyl"]
    ENGINE["name"] = f"{best['cyl']}X62DF-S2.0"
    out["design"] = best
    PD, MCR = best["PD"], best["SMCR"]
    out["SMCR"] = MCR
    # sensitivity: the propeller diameter (D/T), at the design n_M, with the B-series optimum for comparison
    sweep = []
    for dt in D_SWEEP:
        PROP["D"] = dt * T_d
        c2 = chain(r, I.V, None, I.SEA_POWER)
        p2 = pd_for_rpm(c2["Th"], c2["VA"], PROP["D"], AE, Z, c2["etaR"], I.ETA_SG,
                        best["n_M"] * I.ENGINE_LOAD ** (1 / 3))
        po = optimum(c2["Th"], c2["VA"], PROP["D"], AE, Z, c2["etaR"], I.ETA_SG, (0.5, PD_MAX))
        tip = T_b - (I.SHAFT_H * PROP["D"] + PROP["D"] / 2)        # tip immersion below the ballast waterline
        sweep.append(dict(DT=dt, D=PROP["D"], PD=p2["PD"], eta0=p2["eta0"], SMCR=p2["PB"] / I.ENGINE_LOAD,
                          n_opt=po["n"], eta_opt=po["eta0"], tip_bal=tip))
    out["sweep"] = sweep
    PROP["D"] = D
    V_trial, p_trial = speed_at_power(r, MCR, D, PD, AE, T_b)
    out["trial"] = (V_trial, p_trial)
    # the MCR this propeller needs for 18.0 kn with the sea margin at ENGINE_LOAD (against the program's eta0 = inputs.ETA0)
    # operating speed V_OP: propulsion + PTO
    p_op, c_op = power_at(r, I.V_OP, D, PD, AE, None, I.SEA_POWER)
    out["op"] = p_op

    # SP02.7 PTO and PTI (electric loads from the course's electric.py, through the ship's deadweight closing)
    from electric import electric
    el = electric(MCR, s["L"], T_d)
    sea_kw, pto_kw = el["load"]["sea"], el["pto"]
    out["pto"] = dict(sea_kw=sea_kw, pto_kw=pto_kw, ME_kW=p_op["PB"] + pto_kw / ETA_PTO, n=p_op["n"])
    gens = I.N_DG * I.DG_KW * I.DG_MAX_LOAD
    gens_one_out = (I.N_DG - 1) * I.DG_KW * I.DG_MAX_LOAD
    pti = {}
    for label, avail, load in [("4 gensets, all sea loads on", gens, sea_kw),
                               ("3 gensets (one standby), all sea loads on", gens_one_out, sea_kw),
                               ("3 gensets, reefers off", gens_one_out, sea_kw - I.N_REEFERS * I.KW_REEFER)]:
        shaft = max(0.0, min(I.SHAFT_G_KW, (avail - load) * ETA_PTO))
        V, p = speed_at_power(r, shaft, D, PD, AE, None, I.SEA_POWER) if shaft > 50 else (0.0, None)
        pti[label] = dict(shaft=shaft, V=V, n=p["n"] if p else 0)
    out["pti"] = pti
    return out


def report(o):
    s = o["ship"]
    print(f"SP02 PROPULSION MATCHING, D6 ship {s['L']:.1f} x {s['B']:.2f} x {s['D']:.2f} m, T {o['T_d']:.2f} m (ballast "
          f"{o['T_b']:.2f} m); course MCR {o['MCR']:,.0f} kW (eta0 {I.ETA0} assumed); propeller D {o['D']:.2f} m "
          f"(DP_T {I.DP_T} x T), Z {I.Z_BLADES}, AE/A0 {o['AE']:.3f} (Keller, course)")
    print("\nSP02.1 RESISTANCE (course Holtrop-Mennen on our hull) and the course Baseline A (baseline_A.json)")
    print(f"  V kn   Fn     RT kN  RF(1+k1)   RW    PE kW    w      t     etaR   PB kW (eta0 {I.ETA0}) | Baseline A PE   PB")
    for q in o["curve"]:
        a = (f"{q['PE_A']:9,.0f} {q['PB_A']:7,.0f}" if q["PE_A"] else "        -       -")
        print(f"  {q['V']:4d}  {q['Fn']:.3f}  {q['RT']:6.1f}  {q['RF_k1']:7.1f}  {q['RW']:6.1f}  {q['PE']:7,.0f}  "
              f"{q['w']:.3f}  {q['t']:.3f}  {q['etaR']:.3f}  {q['PB_course']:7,.0f}        | {a}")
    print("\nSP02.3 OPTIMUM B-SERIES PROPELLER per condition (D fixed, rpm free)")
    for k, (c, p) in o["optimum"].items():
        print(f"  {k:42s} V {c['V']:.2f} kn, T {c['T']:.2f} m, Th {c['Th']:.0f} kN, VA {c['VA']:.2f} m/s -> P/D "
              f"{p['PD']:.2f}, J {p['J']:.3f}, eta0 {p['eta0']:.3f}, {p['n']:.0f} rpm, P_B {p['PB']:,.0f} kW")
    d = o["design"]
    print(f"\nSP02.4-6 DESIGN: {ENGINE['name']}, SMCR {d['SMCR']:,.0f} kW at {d['n_M']:.1f} rpm (field at that rpm: "
          f"{field(d['n_M'])[1]:,.0f}-{field(d['n_M'])[0]:,.0f} kW); course MCR (eta0 {I.ETA0}) {o['MCR']:,.0f} kW")
    print(f"  propeller: B4-{o['AE'] * 100:.0f}, D {o['D']:.2f} m, P/D {d['PD']:.3f}")
    print(f"  service 18.0 kn with sea margin: {d['srv']['PB']:,.0f} kW = {I.ENGINE_LOAD:.0%} SMCR at {d['srv']['n']:.1f} rpm,"
          f" J {d['srv']['J']:.3f}, eta0 {d['srv']['eta0']:.3f}")
    print(f"  top (calm, clean, design T) at SMCR: {d['V_top']:.2f} kn, {d['top']['n']:.1f} rpm, eta0 {d['top']['eta0']:.3f}; "
          f"light-running margin {d['LRM']:.1%} (MAN ES advice 4-7 %)")
    print(f"  service on the layout curve? {d['srv']['PB']:,.0f} kW vs {d['SMCR'] * (d['srv']['n'] / d['n_M']) ** 3:,.0f} kW "
          f"on the curve at {d['srv']['n']:.1f} rpm: the margin left for fouling and ageing")
    Vt, pt = o["trial"]
    print(f"  trial (ballast T {o['T_b']:.2f} m, calm) at SMCR: {Vt:.2f} kn, {pt['n']:.1f} rpm "
          f"({pt['n'] / d['n_M'] - 1:+.1%} on n_M)")
    if not d["valid"]:
        print(f"  ** P/D {d['PD']:.2f} is OUTSIDE the B-series range (<= {PD_MAX}): KT, KQ and eta0 are extrapolated **")
    print(f"  sensitivity to the propeller diameter (service 18.0 kn, sea margin, at {d['n_M']:.0f} rpm SMCR):")
    print("    D/T    D m    P/D    eta0   SMCR kW  | B-series optimum: rpm  eta0 | tip immersion, ballast T")
    for q in o["sweep"]:
        print(f"    {q['DT']:.2f}  {q['D']:5.2f}  {q['PD']:5.3f}{'*' if q['PD'] > PD_MAX else ' '} {q['eta0']:.3f}  "
              f"{q['SMCR']:7,.0f}  |              {q['n_opt']:4.0f}  {q['eta_opt']:.3f} | {q['tip_bal']:5.2f} m")
    print(f"    * outside the B-series range; course eta0 {I.ETA0} assumed (STU-D3.3), MCR {o['MCR']:,.0f} kW")
    lim = field(d["srv"]["n"])
    print(f"  layout field at the service rpm: {lim[1]:,.0f}-{lim[0]:,.0f} kW; service point "
          f"{'inside' if d['srv']['PB'] <= lim[0] else 'ABOVE the max line'}")
    print(f"  gas and diesel mode: same rating field (WinGD: max. values of gas/diesel mode); gas mode from "
          f"{ENGINE['gas_min_load']:.0%} power = {ENGINE['gas_min_load'] * o['SMCR']:,.0f} kW; start/stop in diesel "
          f"mode. SFOC at R1: gas {ENGINE['BSEC_gas_R1'] / 49.1:.1f} g LNG/kWh (BSEC {ENGINE['BSEC_gas_R1']:.0f} kJ/kWh) "
          f"+ {ENGINE['BSPC_R1']} g/kWh pilot; diesel {ENGINE['BSFC_diesel_R1']} g/kWh; course SFOC_LNG {I.SFOC_LNG}")
    po = o["pto"]
    print(f"\nSP02.7 PTO at V_OP {I.V_OP:.2f} kn: propulsion {o['op']['PB']:,.0f} kW at {o['op']['n']:.1f} rpm + PTO "
          f"{po['pto_kw']:,.0f} kW electric (sea load {po['sea_kw']:,.0f} kW) / {ETA_PTO} = ME {po['ME_kW']:,.0f} kW "
          f"({po['ME_kW'] / o['SMCR']:.0%} SMCR); field max at that rpm {field(o['op']['n'])[0]:,.0f} kW")
    print(f"     PTI get-home (target 7-8 kn, ASSUMED), sea margin on, from the gensets ({I.N_DG} x {I.DG_KW:.0f} kW "
          f"at {I.DG_MAX_LOAD:.0%}), motor {I.SHAFT_G_KW:,.0f} kW:")
    for k, v in o["pti"].items():
        print(f"       {k:42s} shaft {v['shaft']:6,.0f} kW -> {v['V']:.1f} kn" + (f" at {v['n']:.0f} rpm" if v["n"] else ""))


def figures(o):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d, M = o["design"], o["SMCR"]
    n = np.linspace(60, 115, 200)
    fig, ax = plt.subplots(figsize=(7, 5))
    R = ENGINE
    f = R["cyl"] / 5
    ax.plot([R["R3"][0], R["R1"][0], R["R2"][0], R["R4"][0], R["R3"][0]],
            [f * R["R3"][1], f * R["R1"][1], f * R["R2"][1], f * R["R4"][1], f * R["R3"][1]], "k-", lw=1.5, label=f"{R['name']} layout field")
    nM = d["n_M"]
    ax.plot(n, M * (n / nM) ** 3, "C3-", label="engine layout curve (heavy, through SMCR)")
    ax.plot(n, M * (n / (nM * (1 + d["LRM"]))) ** 3, "C0--", label=f"light propeller curve (LRM {d['LRM']:.1%})")
    ax.plot(nM, M, "ks", label=f"SMCR {M:,.0f} kW at {nM:.1f} rpm")
    ax.plot(d["srv"]["n"], d["srv"]["PB"], "C3o", label="service, 18.0 kn, sea margin")
    ax.plot(d["top"]["n"], d["top"]["PB"], "C0o", label=f"top speed {d['V_top']:.1f} kn, calm")
    ax.plot(o["trial"][1]["n"], o["trial"][1]["PB"], "C2^", label=f"trial (ballast) {o['trial'][0]:.1f} kn")
    ax.plot(o["op"]["n"], o["op"]["PB"], "C1o", label=f"V_OP {I.V_OP:.1f} kn propulsion")
    ax.plot(o["op"]["n"], o["pto"]["ME_kW"], "C1*", ms=10, label="V_OP + PTO")
    ax.axhline(R["gas_min_load"] * M, color="grey", ls=":", label="gas mode lower limit (10 % power)")
    ax.set_xlabel("engine speed [rpm]")
    ax.set_ylabel("engine power [kW]")
    ax.set_xlim(60, 115)
    ax.set_ylim(0, 1.15 * f * R["R1"][1])
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, loc="upper left")
    ax.set_title("SP02.6 engine matching: layout diagram (gas and diesel mode)")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "sp02_layout_diagram.png"), dpi=150)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    V = [q["V"] for q in o["curve"]]
    ax.plot(V, [q["PE"] for q in o["curve"]], "C0-o", label="P_E, Group 8 ship")
    ax.plot(V, [q["PB_course"] for q in o["curve"]], "C3-o", label=f"P_B calm (eta0 {I.ETA0}), Group 8 ship")
    VA = [q["V"] for q in o["curve"] if q["PE_A"]]
    ax.plot(VA, [q["PE_A"] for q in o["curve"] if q["PE_A"]], "C0--x", label="P_E, course Baseline A")
    ax.plot(VA, [q["PB_A"] for q in o["curve"] if q["PB_A"]], "C3--x", label="P_B, course Baseline A")
    ax.set_xlabel("speed [kn]")
    ax.set_ylabel("power [kW]")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    ax.set_title("SP02.1 speed-power, calm water at the design draught")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "sp02_speed_power.png"), dpi=150)


def write_csv(o):
    with open(os.path.join(HERE, "sp02_results.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["V kn", "Fn", "RT kN", "PE kW", "w", "t", "etaR", f"PB calm kW (eta0 {I.ETA0})", "Baseline A PE kW",
                    "Baseline A PB kW"])
        for q in o["curve"]:
            w.writerow([q["V"], round(q["Fn"], 4), round(q["RT"], 1), round(q["PE"]), round(q["w"], 3),
                        round(q["t"], 3), round(q["etaR"], 3), round(q["PB_course"]),
                        round(q["PE_A"]) if q["PE_A"] else "", round(q["PB_A"]) if q["PB_A"] else ""])


if __name__ == "__main__":
    o = run()
    report(o)
    figures(o)
    write_csv(o)
