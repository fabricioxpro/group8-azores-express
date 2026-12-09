"""d5_validation_matched.py : STU-D5.1 with every quantity compared on a matching basis (Group 8, Azores Express)

    cd d5 && python d5_validation_matched.py            (about 1 minute; writes d5_matched.csv and d5_matched_output.txt)

WHY THIS FILE (8 Dec 2026). The first validation tables gave large errors for reasons that are not errors of the model:
  1. The Appendix A.3 fits were read at our DWT. Our DWT is a design DWT at 10 t/TEU; the fleet behind the fits states
     the summer DWT at about 14 t/TEU, so the fit at our DWT is a ship of about 950 TEU (L +27 %, light ship +53 %).
  2. Our design draught was compared with the summer (scantling) draught of the reference ships.
  3. DWT is not a size measure of a container ship of 10 t/TEU against ships quoted at 14 t/TEU.
  4. The newbuilding price was compared with conventional HFO ships from Chinese yards; ours is an LNG dual-fuel ship.
  5. The course double bottom of 0.8 m (below SOLAS II-1/9.2) and a D6 choice without the IS Code made the hull
     11.3 m deep against 14-15 m on every reference ship.
This file compares like with like: size basis TEU (container ships are volume carriers), design draught with design
draught, light ship per cubic number L B D, power at 18 kn, genset power per reefer plug, and the price against the
LNG dual-fuel benchmark. It also runs the program's own methods at the main dimensions of the reference ships
(model error, separate from the difference made by our design choices).

Corrections of the model made from this check (inputs.py): H_DB_SOLAS (h_DB = B/20, the course correction of 8 Dec)
and LS_CALIB = 1.12 (light ship / model on 5 ships, below).
"""
import contextlib
import io
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "program"))
os.chdir(os.path.join(ROOT, "program"))
import inputs as I                                   # noqa: E402
import power                                         # noqa: E402
import stage3                                        # noqa: E402
from main import design, evaluate                    # noqa: E402

X = dict(s_H=0.5, add_row=0, add_tier=1, n_bunker=1, LCB=-2.0)    # the ship of record, see the D6 choice (decision i)
if len(sys.argv) > 1:
    X = dict(zip(("s_H", "add_row", "add_tier", "n_bunker", "LCB"), map(float, sys.argv[1].split(","))))
    X.update(add_row=int(X["add_row"]), add_tier=int(X["add_tier"]), n_bunker=int(X["n_bunker"]))
REEFERS = 300
OUT, ROWS = [], []


def say(s=""):
    print(s)
    OUT.append(s)


def fit(ref, col):
    """y = a TEU^b on the D2 ships with col known: (a, b, scatter s, n, min, max)."""
    d = ref[["TEU", col]].dropna()
    X_, Y = np.log(d["TEU"].astype(float)), np.log(d[col].astype(float))
    b, a = np.polyfit(X_, Y, 1)
    sig = math.sqrt(((Y - (a + b * X_)) ** 2).sum() / (len(d) - 2))
    return a, b, math.exp(sig) - 1, len(d), d[col].min(), d[col].max()


def line(qty, basis, n, ref_val, ours, scatter, lo=None, hi=None, note=""):
    e = ours / ref_val - 1
    inside = scatter is not None and abs(e) <= scatter
    rng = lo is not None and lo <= ours <= hi
    verdict = "inside the scatter" if inside else ("inside the reference range" if rng else "OUTSIDE")
    if scatter is None and lo is None:                                  # one reference value only
        verdict = "within 10 %" if abs(e) <= 0.10 else "OUTSIDE"
    ROWS.append(dict(quantity=qty, basis=basis, n=n, reference=ref_val, ours=ours, error_pct=100 * e,
                     scatter_pct=None if scatter is None else 100 * scatter, verdict=verdict, note=note))
    sc = "" if scatter is None else f"{100 * scatter:5.1f}%"
    say(f"  {qty:<28} {basis:<34} {n:>2} {ref_val:>10,.3f} {ours:>10,.3f} {100 * e:+7.1f}% {sc:>7}  {verdict}"
        + (f"  ({note})" if note else ""))


# ---- our ship --------------------------------------------------------------------------------------------------------
with contextlib.redirect_stdout(io.StringIO()):
    r = design(X)
    ev = evaluate(r)
s, bc = r["ship"], ev["econ"]["bc"]
TEU = s["hold"] + s["deck"]
MCR = bc["MCR"]
ours = dict(L=s["L"], B=s["B"], D=s["D"], T=float(s["T"]), Delta=float(s["Delta"]), LS=float(s["LWT"]), CB=float(s["C_B"]))
price_usd = bc["price"] * I.FX / 1e6
say("STU-D5.1 VALIDATION ON MATCHING BASES (d5/d5_validation_matched.py)")
say(f"Our ship x = {X}: {TEU} TEU ({s['hold']} hold + {s['deck']} deck), L_BP {s['L']:.1f} x B {s['B']:.2f} x D {s['D']:.2f} m, "
    f"T {ours['T']:.2f} m, C_B {ours['CB']:.3f}, Delta {ours['Delta']:,.0f} t, light ship {ours['LS']:,.0f} t, "
    f"MCR {MCR:,.0f} kW at {I.V} kn, price {bc['price'] / 1e6:.2f} MEUR = {price_usd:.1f} MUSD")
say(f"Model settings: h_DB {I.h_DB:.2f} m (SOLAS B/20: {getattr(I, 'H_DB_SOLAS', False)}), light ship calibration "
    f"LS_CALIB {getattr(I, 'LS_CALIB', 1.0)}")

ref = pd.read_csv(os.path.join(ROOT, "d2", "d2_reference_ships.csv"))
extra = pd.read_csv(os.path.join(HERE, "d5_extra_refs.csv"))
ref["P18"] = ref["P_atV_kW"] * (18.0 / ref["V_atP_kn"]) ** 3            # P ~ V^3 to 18 kn (Assumed)

# ---- A. our ship against the reference ships -------------------------------------------------------------------------
say("\nA. OUR SHIP AGAINST THE REFERENCE SHIPS (fit y = a TEU^b on the D2 ships at our TEU, unless stated)")
say(f"  {'quantity':<28} {'basis':<34} {'n':>2} {'reference':>10} {'ours':>10} {'error':>8} {'scatter':>7}")
for col, qty, basis, val in [("Lpp", "L_BP [m]", "TEU fit", ours["L"]), ("B", "B [m]", "TEU fit", ours["B"]),
                             ("D", "D [m]", "TEU fit", ours["D"]),
                             ("Td", "T design [m]", "TEU fit of design draughts", ours["T"])]:
    a, b, sc, n, lo, hi = fit(ref, col)
    line(qty, basis, n, math.exp(a + b * math.log(TEU)), val, sc, lo, hi)

# L and T together: the underwater box L B T (it carries the displacement), on the ships with a design draught
ref["LBT"] = ref["Lpp"] * ref["B"] * ref["Td"]
a, b, sc, n, lo, hi = fit(ref, "LBT")
line("L B T design [m3]", "TEU fit", n, math.exp(a + b * math.log(TEU)), ours["L"] * ours["B"] * ours["T"],
     sc, lo, hi, note="the long hull floats at a lower draught")

# light ship per cubic number: the D2 ships with a light ship and the extra ships (light ship only, single source)
ls_ref = [(q["ship"], q["LS"] / (q["Lpp"] * q["B"] * q["D"])) for _, q in ref.dropna(subset=["LS", "D", "Lpp"]).iterrows()]
ls_ref += [(q["ship"], q["LS"] / (q["Lpp"] * q["B"] * q["D"])) for _, q in extra.dropna(subset=["LS"]).iterrows()]
v = [x for _, x in ls_ref]
ours_ls = ours["LS"] / (ours["L"] * ours["B"] * ours["D"])
line("light ship / (L B D) [t/m3]", "mean of 2 D2 ships + 3 older ships", len(v), float(np.mean(v)), ours_ls,
     float(np.std(v, ddof=1) / np.mean(v)), min(v), max(v))

a, b, sc, n, lo, hi = fit(ref, "P18")
line("MCR at 18 kn [kW]", "TEU fit, P scaled with V^3", n, math.exp(a + b * math.log(TEU)), MCR * (18 / I.V) ** 3, sc, lo, hi)

g = ref.dropna(subset=["genset_kWe", "reefer"])
kwe = [q["genset_kWe"] / q["reefer"] for _, q in g.iterrows()]
line("gensets per reefer [kWe]", "mean of 4 D2 ships", len(kwe), float(np.mean(kwe)), I.N_DG * I.DG_KW / REEFERS,
     None, min(kwe), max(kwe))

lng = extra[extra["fuel"].str.startswith("LNG") & extra["price_MUSD"].notna()].iloc[0]
p_ref = lng["price_MUSD"] * (TEU / lng["TEU"]) ** 0.6                     # size scaling TEU^0.6 (Assumed)
line("price [MUSD]", "LNG dual-fuel 2,000 TEU (2021), scaled", 1, p_ref, price_usd, None, None, None,
     note="conventional 1,800 TEU: 32.5-34.0 MUSD; D2 HFO ships 25-34")
say("  Not compared: DWT (ours is a design DWT at 10 t/TEU, the reference ships quote the summer DWT at 14 t/TEU);")
say("  the summer draught (the scantling draught is not a design choice of D6).")

# ---- B. the program's methods at the reference ships' own dimensions -------------------------------------------------
say("\nB. MODEL ERROR: the program's methods run at each reference ship's L_BP, B, D, draught and speed")
f = power.form(r["hull"])
pw, lsr, MC = [], [], []
for _, q in ref.dropna(subset=["Lpp", "B"]).iterrows():
    V = q["V_atP_kn"]
    T = q["Td"] if not pd.isna(q["Td"]) else 0.9 * q["T"]                   # design = 0.9 summer if not given (Assumed)
    I.V = V if not pd.isna(V) else 18.0
    CB = 0.8217 * q["Lpp"] ** 0.42 * q["B"] ** -0.3072 * T ** 0.1721 * I.V ** -0.6135   # Katsoulis, eq. (19)
    if not pd.isna(V) and not pd.isna(q["P_atV_kW"]):
        P = power.service(q["Lpp"], q["B"], T, CB, f, V)["P"]
        pw.append(P / q["P_atV_kW"] - 1)
        MC.append(dict(ship=q["ship"], quantity="power at the service speed [kW]", real=q["P_atV_kW"], model=P,
                       error_pct=100 * pw[-1], note=f"{V:.2f} kn, {q['PV_basis']}"))
        say(f"  power  {q['id']} {q['ship'][:26]:<26} {V:5.2f} kn: ship {q['P_atV_kW']:7,.0f} kW, model {P:7,.0f} kW "
            f"{100 * pw[-1]:+6.1f}%  ({q['PV_basis']})")
for nm, L, B, D, Ts, V, LS, MCRr, lng_ in [
        ("R01 Containerships Nord (LNG)", 160.96, 26.9, 14.85, 9.6, 19.0, 9066, 10080, True),
        ("R02 Tropic Hope", 150.0, 24.5, 14.8, 10.5, 20.0, 7220, 14280, False)] + [
        (q["ship"], q["Lpp"], q["B"], q["D"], q["T_summer"], 18.0, q["LS"], None, False)
        for _, q in extra.dropna(subset=["LS"]).iterrows()]:
    I.V = V
    T = 0.9 * Ts
    CB = 0.8217 * L ** 0.42 * B ** -0.3072 * T ** 0.1721 * V ** -0.6135
    P = MCRr * I.ENGINE_LOAD if MCRr else power.service(L, B, T, CB, f, V)["P"]
    nB = int(round((L - 36.7) / 6.55 / 2) * 2)
    lw = stage3.light_ship(L, B, D, T, CB, P, nB, tank=s["tank"] if lng_ else 0.0)["LWT"]
    lsr.append(lw / LS - 1)
    MC.append(dict(ship=nm, quantity="light ship [t]", real=LS, model=lw, error_pct=100 * lsr[-1], note=""))
    say(f"  light ship {nm[:30]:<30} ship {LS:6,.0f} t, model {lw:6,.0f} t {100 * lsr[-1]:+6.1f}%")
I.V = 18.0
say(f"  power: n {len(pw)}, mean {100 * np.mean(pw):+.1f}%, mean |error| {100 * np.mean(np.abs(pw)):.1f}%")
say(f"  light ship (with LS_CALIB {getattr(I, 'LS_CALIB', 1.0)}): n {len(lsr)}, mean {100 * np.mean(lsr):+.1f}%, "
    f"mean |error| {100 * np.mean(np.abs(lsr)):.1f}%")

pd.DataFrame(ROWS).to_csv(os.path.join(HERE, "d5_matched.csv"), index=False)
pd.DataFrame(MC).to_csv(os.path.join(HERE, "d5_model_check.csv"), index=False)
with open(os.path.join(HERE, "d5_matched_output.txt"), "w") as fh:
    fh.write("\n".join(OUT) + "\n")
print("wrote d5_matched.csv, d5_model_check.csv, d5_matched_output.txt")
