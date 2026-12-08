"""d5_validation.py : STU-D5 Validation Note, Group 8 (Azores Express), PNSO 2026.

    cd d5 && python d5_validation.py      (a few seconds; Colab: run from the repo root with %cd d5)

Writes d5_output.txt (the note's numbers), d5_validation.csv (STU-D5.1 table), d5_kU.csv (STU-D5.3),
d5_price_sensitivity.csv (STU-D5.2) and
d5_validation.png (the ship on the D2 scatter).

WHAT IT DOES
  STU-D5.1  Our ship (program/group8_ship.json, the design of record) against the D2 reference ships ONLY
            (d2/d2_reference_ships.csv, 12 ships, 1,000-1,809 TEU). Basis: TEU capacity, because container ships
            are volume carriers (Papanikolaou Table 1.9). For each quantity with >= 4 ships: a power fit
            y = a TEU^b (log-log least squares, as d2/d2_regressions.py), the fit at our 1,611 TEU, the error
            e = ours / fit - 1 and the scatter of the fit s (standard error in %). |e| <= s means "inside the
            scatter". Quantities with fewer ships are compared ship by ship and tagged To be checked.
            Nearest ship: R01 Containerships Nord (LNG dual-fuel, 1,380 TEU, 19 kn).
            Context only: the Appendix A.3 fits at our DWT (program/results/D5_validation.csv), one line each.
  STU-D5.2  Corrections: printed as text after the table (explained differences or a correction to apply).
  STU-D5.3  Hold utilisation k_U. (a) our real k_U in the program's own definition, hold / (n_B n_R n_T);
            (b) k_U* = hold TEU x slot volume / hold box volume, a continuous grid, for our ship and the four D2
            ships with a published hold TEU; (c) what a calibrated k_U would change in Stage 1 / D6.

Assumptions (all tagged in the output): power normalised to 18 kn with P ~ V^3; prices in USD at their contract
year, not escalated; our price converted at the program's FX; the D2 ships' cargo length = our share of L_BP.
"""
import os, sys, json, math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "program"))
import inputs as I                                   # cell geometry, FX (read only)

OUT = []
def say(s=""):
    print(s); OUT.append(s)

# ---------------------------------------------------------------------------------------------------- inputs
ref = pd.read_csv(os.path.join(ROOT, "d2", "d2_reference_ships.csv"))
rec = json.load(open(os.path.join(ROOT, "program", "group8_ship.json")))["content"]
s, eco = rec["ship"], rec["economics"]
ds = {r[0]: r[1] for r in rec["datasheet"]}
TEU = s["hold"] + s["deck"]
MCR = ds["MCR"]
V_CONTRACT = ds["contract speed"]
N_DG, DG_KW = I.N_DG, I.DG_KW
REEFERS = 300                                        # Key decision 6 (Given/Assumed in D3)
PRICE_EUR = eco["bc"]["price"]
PRICE_USD = PRICE_EUR * I.FX
ours = dict(Lpp=s["L"], B=s["B"], D=s["D"], T=s["T"], Td=s["T"], DWT=s["DWT"], Delta=s["Delta"], LS=s["LWT"],
            P18=MCR * (18.0 / V_CONTRACT) ** 3)

say("STU-D5 VALIDATION NOTE, Group 8 Azores Express (d5/d5_validation.py)")
say(f"Our ship (group8_ship.json, {rec['date']}): {TEU} TEU, L_BP {s['L']:.1f} x B {s['B']:.2f} x D {s['D']:.2f} m, "
    f"T {s['T']:.2f} m, Delta {s['Delta']:,.0f} t, LS {s['LWT']:,.0f} t, DWT {s['DWT']:,.0f} t, MCR {MCR:,.0f} kW "
    f"at {V_CONTRACT:.1f} kn, price {PRICE_EUR/1e6:.2f} MEUR = {PRICE_USD/1e6:.1f} MUSD (FX {I.FX})")
say(f"Reference ships: D2, n = {len(ref)} ({ref.TEU.min()}-{ref.TEU.max()} TEU, built {ref.year.min()}-{ref.year.max()})")
say()


# ---------------------------------------------------------------------------------------------- STU-D5.1 fits
def powerfit(x, y):
    """y = a x^b on log-log; returns a, b, R2 (log), s = standard error of estimate as a fraction."""
    lx, ly = np.log(x), np.log(y)
    b, lna = np.polyfit(lx, ly, 1)
    res = ly - (lna + b * lx)
    n = len(x)
    s_ = math.sqrt((res ** 2).sum() / (n - 2)) if n > 2 else float("nan")
    r2 = 1 - (res ** 2).sum() / ((ly - ly.mean()) ** 2).sum()
    return math.exp(lna), b, r2, math.exp(s_) - 1

ref = ref.copy()
ref["P18"] = ref.P_kW * (18.0 / ref.V_kn) ** 3      # MCR normalised to 18 kn, P ~ V^3 (ASSUMED)

QTY = [  # key, label, unit, D2 column note, our value
    ("Lpp", "length L_BP", "m", "L_BP (published for 5 ships)"),
    ("B", "beam B", "m", ""),
    ("D", "depth D", "m", ""),
    ("T", "draught T (summer/scantling)", "m", "refs: summer; ours: summer = design"),
    ("Td", "draught T (design)", "m", "refs: design draught"),
    ("DWT", "deadweight DWT (summer)", "t", ""),
    ("P18", "MCR at 18 kn", "kW", "refs' MCR x (18/V)^3"),
]
rows = []
say("STU-D5.1  ERROR PER QUANTITY vs THE D2 SHIPS (fit y = a TEU^b at our TEU)")
say(f"{'quantity':30s} {'n':>2s} {'fit':>9s} {'ours':>9s} {'error':>7s} {'scatter':>8s} {'D2 range':>17s}  verdict")
for key, label, unit, note in QTY:
    d = ref[[key, "TEU"]].dropna()
    a, b, r2, se = powerfit(d.TEU.values.astype(float), d[key].values.astype(float))
    fit = a * TEU ** b
    e = ours[key] / fit - 1
    lo, hi = d[key].min(), d[key].max()
    inside_range = lo <= ours[key] <= hi
    verdict = ("inside the scatter" if abs(e) <= se else "OUTSIDE the scatter") + \
              ("" if inside_range else ", outside the D2 range")
    rows.append(dict(quantity=label, unit=unit, n=len(d), a=a, b=b, R2=r2, fit=fit, ours=ours[key], error=e,
                     scatter=se, d2_min=lo, d2_max=hi, verdict=verdict, note=note))
    say(f"{label:30s} {len(d):2d} {fit:9,.1f} {ours[key]:9,.1f} {e:+7.1%} {se:8.1%} {lo:8,.1f}-{hi:8,.1f}  {verdict}")

# Admiralty constant on DWT, as d2_regressions.py: C = DWT^(2/3) V^3 / P (a speed-power check without the V^3 step)
pv = ref.dropna(subset=["P_kW", "V_kn"])
C_ref = pv.DWT ** (2 / 3) * pv.V_kn ** 3 / pv.P_kW
C_our = s["DWT"] ** (2 / 3) * V_CONTRACT ** 3 / MCR
e_C = C_our / C_ref.mean() - 1
rows.append(dict(quantity="Admiralty constant DWT^(2/3) V^3 / MCR", unit="-", n=len(pv), fit=C_ref.mean(),
                 ours=C_our, error=e_C, scatter=C_ref.std() / C_ref.mean(), d2_min=C_ref.min(), d2_max=C_ref.max(),
                 verdict="inside the scatter" if abs(e_C) <= C_ref.std() / C_ref.mean() else "OUTSIDE the scatter",
                 note="mean of the D2 ships, not a fit"))
say(f"{'Admiralty C (DWT based)':30s} {len(pv):2d} {C_ref.mean():9,.0f} {C_our:9,.0f} {e_C:+7.1%} "
    f"{C_ref.std()/C_ref.mean():8.1%} {C_ref.min():8,.0f}-{C_ref.max():8,.0f}  "
    f"{'higher C = less power for the same DWT and speed' if e_C > 0 else 'lower C = more power'}")
say()

# ---- quantities with fewer than 4 ships: ship by ship (To be checked)
say("Ship by ship (fewer than 4 D2 ships have the data: tagged To be checked)")
r02 = ref.set_index("id").loc["R02"]
r02_delta = r02.LS + r02.DWTd                         # R02 at its DESIGN draught 8.25 m: LS 7,220 + DWT 13,038 t
                                                      # (RINA Significant Ships 2018 p.78; 27,546 t at scantling)
cub_our = s["L"] * s["B"] * s["D"]
cub_02 = r02.Lpp * r02.B * r02.D
for label, o, r, unit in [
        ("light ship per TEU", s["LWT"] / TEU, r02.LS / r02.TEU, "t/TEU"),
        ("light ship / (L B D)", s["LWT"] / cub_our, r02.LS / cub_02, "t/m3"),
        ("light ship / displacement (design)", s["LWT"] / s["Delta"], r02.LS / r02_delta, "-"),
        ("displacement per TEU (design)", s["Delta"] / TEU, r02_delta / r02.TEU, "t/TEU")]:
    rows.append(dict(quantity=label + " (vs R02 only)", unit=unit, n=1, fit=r, ours=o, error=o / r - 1,
                     verdict="1 ship: To be checked", note="R02 Tropic Hope, RINA Significant Ships 2018"))
    say(f"  {label:34s} ours {o:8.4f}  R02 {r:8.4f} {unit:6s} {o / r - 1:+7.1%}")

el = ref.dropna(subset=["genset_kWe"])
our_kwe = N_DG * DG_KW
say(f"  installed gensets: ours {N_DG} x {DG_KW:.0f} = {our_kwe:,.0f} kWe + PTO 2,000 kW, {REEFERS} reefer plugs "
    f"-> {our_kwe / REEFERS:.1f} kWe/plug")
for _, r in el.iterrows():
    pto = f" + PTO {r.PTO_kW:,.0f} kW" if not pd.isna(r.PTO_kW) else ""
    say(f"     {r.id} {r.ship[:20]:20s} {r.genset_kWe:,.0f} kWe{pto}, {r.reefer:.0f} plugs -> "
        f"{r.genset_kWe / r.reefer:.1f} kWe/plug")
kwe_plug_ref = (el.genset_kWe / el.reefer).mean()
rows.append(dict(quantity="installed genset power per reefer plug", unit="kWe/plug", n=len(el), fit=kwe_plug_ref,
                 ours=our_kwe / REEFERS, error=(our_kwe / REEFERS) / kwe_plug_ref - 1,
                 d2_min=(el.genset_kWe / el.reefer).min(), d2_max=(el.genset_kWe / el.reefer).max(),
                 verdict="2 ships: To be checked", note="R02, R12"))
say(f"     mean {kwe_plug_ref:.1f} kWe/plug -> ours {(our_kwe / REEFERS) / kwe_plug_ref - 1:+.1%}")

pr = ref.dropna(subset=["price_MUSD"])
say(f"  newbuilding price: ours {PRICE_USD/1e6:.1f} MUSD (contract {I.CONTRACT_YEAR}, LNG dual-fuel, "
    f"{PRICE_USD / TEU / 1e3:.1f} kUSD/TEU)")
for _, r in pr.iterrows():
    say(f"     {r.id} {r.ship[:20]:20s} {r.TEU:5.0f} TEU {r.fuel[:16]:16s} {r.price_MUSD:5.1f} MUSD "
        f"({int(r.price_year)}, {r.price_basis})")
p_mean, p_lo, p_hi = pr.price_MUSD.mean(), pr.price_MUSD.min(), pr.price_MUSD.max()
rows.append(dict(quantity="newbuilding price", unit="MUSD", n=len(pr), fit=p_mean, ours=PRICE_USD / 1e6,
                 error=PRICE_USD / 1e6 / p_mean - 1, d2_min=p_lo, d2_max=p_hi,
                 verdict="OUTSIDE the D2 range" if PRICE_USD / 1e6 > p_hi else "inside the D2 range",
                 note="mean of 4 prices (2 proxies, 2 estimates), not escalated"))
say(f"     D2 mean {p_mean:.1f} MUSD (range {p_lo:.0f}-{p_hi:.0f}) -> ours {PRICE_USD/1e6/p_mean - 1:+.0%}, "
    f"{PRICE_USD/1e6/p_hi - 1:+.0%} above the highest (2026, methanol-ready)")
bc = eco["bc"]
say(f"     our price = cost {bc['cost']/1e6:.2f} MEUR x {bc['price']/bc['cost']:.3f} (overheads, margin); "
    f"dual-fuel/LNG/cell-guide/shore extras GX {bc['GX']/1e6:.2f} MEUR = {bc['GX']/bc['price']:.0%} of the price; "
    f"labour share {bc['labour_share']:.0%} at {I.LABOUR_COST:.0f} EUR/h, {I.MH_PER_T:.0f} h/t steel")
# STU-D5.2 price sensitivity (decision 8 Dec: report, no re-run). The yearly costs do not depend on the price in
# economics.py, so the capital-recovery form there (RFR_crf = RFR) gives the change exactly:
# dRFR = CRF x d(price) / TEU per year; the same shift applies to RFR_ship.
fin, teu_year = eco["fin"], eco["voy"]["teu_year"]
say(f"     STU-D5.2 price sensitivity (CRF {fin['crf']:.4f}, {teu_year:,.0f} TEU/year; RFR {fin['RFR']:.1f}, "
    f"RFR_ship {fin['RFR_ship']:.1f} EUR/TEU):")
sens = []
for name, p_usd in [("D2 mean", p_mean), ("D2 top", p_hi)]:
    p_eur = p_usd * 1e6 / I.FX
    d_rfr = fin["crf"] * (p_eur - PRICE_EUR) / teu_year
    sens.append(dict(case=name, price_MUSD=p_usd, price_MEUR=p_eur / 1e6, RFR=fin["RFR"] + d_rfr,
                     RFR_ship=fin["RFR_ship"] + d_rfr, dRFR=d_rfr))
    say(f"       price at the {name} {p_usd:.1f} MUSD = {p_eur/1e6:.1f} MEUR -> RFR {fin['RFR'] + d_rfr:.1f} "
        f"({d_rfr / fin['RFR']:+.1%}), RFR_ship {fin['RFR_ship'] + d_rfr:.1f} ({d_rfr / fin['RFR_ship']:+.1%}) EUR/TEU")
pd.DataFrame(sens).to_csv(os.path.join(HERE, "d5_price_sensitivity.csv"), index=False, float_format="%.3f")
say()

# ---- nearest ship R01
r01 = ref.set_index("id").loc["R01"]
say("Nearest D2 ship: R01 Containerships Nord (LNG dual-fuel, WinGD 7RT-flex50DF, 2018)")
say(f"  {'':22s} {'R01':>10s} {'ours':>10s} {'diff':>7s}")
for label, r, o in [("TEU", r01.TEU, TEU), ("LOA / L_BP [m]", r01.LOA, s["L"]), ("B [m]", r01.B, s["B"]),
                    ("T summer [m]", r01["T"], s["T"]), ("DWT [t]", r01.DWT, s["DWT"]), ("GT", r01.GT, ds["GT"]),
                    ("MCR [kW]", r01.P_kW, MCR), ("speed [kn]", r01.V_kn, V_CONTRACT),
                    ("reefer plugs", r01.reefer, REEFERS)]:
    say(f"  {label:22s} {r:10,.1f} {o:10,.1f} {o / r - 1:+7.1%}")
say("  (R01: LOA, no L_BP published; our L_BP. R01 MCR is at 19.0 kn, ours at 18.0 kn.)")
say()

# ---- context: Appendix A.3 at our DWT (course program), one line
a3 = pd.read_csv(os.path.join(ROOT, "program", "results", "D5_validation.csv"))
pick = {"length L_BP [m]": "L", "beam B [m]": "B", "draught T [m]": "T", "displacement [t]": "Delta",
        "light ship [t]": "LS"}
ctx = ", ".join(f"{pick[q]} {d:+.0f} %" for q, d in zip(a3.quantity, a3["difference %"]) if q in pick)
say(f"Context (not a validation basis): Papanikolaou App. A.3 fits at our DWT {s['DWT']:,.0f} t give {ctx} "
    "(program/results/D5_validation.csv): the same direction as the D2 comparison, larger because a DWT basis "
    "penalises a ship that carries many TEU per tonne of DWT.")
say()


# ---------------------------------------------------------------------------------------------- STU-D5.3 k_U
say("STU-D5.3  HOLD UTILISATION k_U")
n_B, n_R, n_T = s["n_B"], s["n_R"], s["n_T"]
kU_real = s["hold"] / (n_B * n_R * n_T)
kU_eq8 = 0.5 * I.C_B_assumed + 0.4
kU_eq8_cb = 0.5 * s["C_B"] + 0.4
say(f"(a) program definition hold / (n_B n_R n_T): ours {s['hold']} / ({n_B} x {n_R} x {n_T}) = {kU_real:.3f}; "
    f"eq. (8) 0.5 C_B + 0.4 = {kU_eq8:.3f} at the assumed C_B {I.C_B_assumed}, {kU_eq8_cb:.3f} at our C_B "
    f"{s['C_B']:.3f}")

slot = I.bay * 2.54 * (I.h_c + I.gap)                # m3 of hold box per TEU slot (bay x row pitch x tier pitch)
# the D2 ships' cargo length = L_BP less the program's end allowances in metres (aft peak, engine room, fore peak;
# inputs.py USE_RATIOS = False), the same basis as our ship (ASSUMED for the D2 ships). Corrected 8 Dec 2026: the
# first version used the unused ratios r_AP + r_ER + r_FP (0.675 L) for the D2 ships against our real 0.797 L.
ENDS = stage1_ends = I.L_AP_m + I.L_ER_m + I.L_FP_m
def kU_star(L, B, D, hold, L_cargo=None):
    L_cargo = L - ENDS if L_cargo is None else L_cargo
    box = L_cargo * (B - 2 * I.w_DH) * (D - I.h_DB)
    return hold * slot / box, box
k_our, box_our = kU_star(s["L"], s["B"], s["D"], s["hold"], L_cargo=n_B * I.bay)
krows = [dict(id="G8", ship="Azores Express (ours)", TEU=TEU, hold_TEU=s["hold"], L_BP=s["L"], B=s["B"], D=s["D"],
              hold_share=s["hold"] / TEU, box_m3=box_our, kU_star=k_our)]
for _, r in ref.dropna(subset=["hold_TEU", "Lpp", "D"]).iterrows():
    k, box = kU_star(r.Lpp, r.B, r.D, r.hold_TEU)
    krows.append(dict(id=r.id, ship=r.ship, TEU=r.TEU, hold_TEU=r.hold_TEU, L_BP=r.Lpp, B=r.B, D=r.D,
                      hold_share=r.hold_TEU / r.TEU, box_m3=box, kU_star=k))
kdf = pd.DataFrame(krows)
say(f"(b) k_U* = hold TEU x {slot:.1f} m3 per slot / hold box (L_cargo x (B - 2 w_DH) x (D - h_DB)); "
    f"D2 ships' L_cargo = L_BP - {ENDS:.1f} m (the program's ends, Assumed); ours {n_B} bays x {I.bay:.2f} m")
for _, r in kdf.iterrows():
    say(f"   {r.id:3s} {r.ship[:24]:24s} {r.TEU:5.0f} TEU, hold {r.hold_TEU:4.0f} ({r.hold_share:.0%}), "
        f"D {r.D:5.2f} m, box {r.box_m3:8,.0f} m3 -> k_U* {r.kU_star:.3f}")
kref = kdf[kdf.id != "G8"].kU_star
say(f"   D2 mean k_U* {kref.mean():.3f} (range {kref.min():.3f}-{kref.max():.3f}); ours {k_our:.3f} "
    f"({k_our / kref.mean() - 1:+.0%})")

# (c) what the calibration changes: Stage 1's bay count with eq. (8) and with the calibrated value
import stage1
I.s_H, I.add_row, I.add_tier = rec["x"]["s_H"], rec["x"]["add_row"], rec["x"]["add_tier"]
s1 = stage1.run(verbose=False)
def bays(k):
    nb = math.ceil(s1["N_H"] / (s1["n_R"] * s1["n_T"] * k) - 1e-9)
    return nb + (nb % 2)
kU_cal = kU_real                                    # calibrated on our own hull
say(f"(c) Stage 1 (N_H {s1['N_H']}, {s1['n_R']} rows, {s1['n_T']} tiers): eq. (8) k_U {s1['k_U']:.3f} -> "
    f"{bays(s1['k_U'])} bays; calibrated k_U {kU_cal:.3f} -> {bays(kU_cal)} bays; the closed ship has {n_B}.")
say("    Stage 2 adds two bays while the hold is short and never removes any, so a k_U that is too HIGH only costs "
    "extra rounds, while one that is too LOW would fix a ship longer than needed.")
say()

# ---------------------------------------------------------------------------------------------- outputs
pd.DataFrame(rows).to_csv(os.path.join(HERE, "d5_validation.csv"), index=False, float_format="%.4f")
kdf.to_csv(os.path.join(HERE, "d5_kU.csv"), index=False, float_format="%.4f")

# figure: six panels, D2 ships (series 1), fit (secondary ink, dashed), our ship (series 2)
C_REF, C_OUR, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2})
panels = [("Lpp", "L_BP [m]"), ("B", "B [m]"), ("T", "T summer [m]"), ("DWT", "DWT [t]"),
          ("P18", "MCR at 18 kn [kW]"), ("price_MUSD", "price [MUSD]")]
fig, axs = plt.subplots(2, 3, figsize=(10, 6), constrained_layout=True)
tt = np.linspace(950, 1850, 50)
for ax, (key, lab) in zip(axs.flat, panels):
    d = ref[[key, "TEU", "id"]].dropna()
    ax.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.scatter(d.TEU, d[key], s=36, color=C_REF, edgecolor="white", lw=1.5, zorder=3, label="D2 ships")
    o = PRICE_USD / 1e6 if key == "price_MUSD" else ours[key]
    if key != "price_MUSD":
        a, b, _, se = powerfit(d.TEU.values.astype(float), d[key].values.astype(float))
        ax.plot(tt, a * tt ** b, color=INK2, lw=1.5, ls="--", zorder=2, label="fit a TEU^b")
        ax.fill_between(tt, a * tt ** b / (1 + se), a * tt ** b * (1 + se), color=INK2, alpha=0.08, lw=0)
    ax.scatter([TEU], [o], s=70, marker="D", color=C_OUR, edgecolor="white", lw=1.5, zorder=4, label="Group 8")
    ax.set_xlabel("TEU"); ax.set_ylabel(lab)
    ax.set_title(f"{lab.split(' [')[0]} (n = {len(d)})", fontsize=9, color=INK, loc="left")
axs.flat[0].legend(frameon=False, fontsize=8, loc="upper left")
fig.suptitle("STU-D5.1  Group 8 ship against the D2 reference ships (band = fit scatter)", fontsize=10,
             color=INK, x=0.01, ha="left")
fig.savefig(os.path.join(HERE, "d5_validation.png"), dpi=200)

open(os.path.join(HERE, "d5_output.txt"), "w").write("\n".join(OUT) + "\n")
print("\nwrote d5_output.txt, d5_validation.csv, d5_kU.csv, d5_price_sensitivity.csv, d5_validation.png")
