"""
STU-D2.2 / D2.3  Reference ship regressions for Group 8 "Azores Express"
Colab-friendly: upload d2_reference_ships.csv next to this file and run.

Method (Papanikolaou App. A.3, "multiplicative regression"):
    y = a * x^b   ->   ln y = ln a + b ln x   (ordinary least squares)
95% prediction bounds (for ONE new ship, not for the mean):
    ln y0 +/- t(0.975, n-2) * s * sqrt(1 + 1/n + (ln x0 - mean ln x)^2 / Sxx)
"""
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib.pyplot as plt

df = pd.read_csv("d2_reference_ships.csv")

# ---------------- design inputs (see Key decisions tab) ----------------
CARGO_T = 1300 * 10.0              # Given: 1,300 TEU x 10 t
PAYLOAD_RATIO = 0.75               # Kristensen (App. A, Fig. A.49): payload = 0.75 DWT
DWT0 = CARGO_T / PAYLOAD_RATIO     # first DWT estimate, Assumed
TEU0 = 1300

def powerfit(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    lx, ly = np.log(x[m]), np.log(y[m])
    n = m.sum()
    b, lna = np.polyfit(lx, ly, 1)
    res = ly - (lna + b * lx)
    s = np.sqrt(np.sum(res**2) / (n - 2))
    r2 = 1 - np.sum(res**2) / np.sum((ly - ly.mean())**2)
    sxx = np.sum((lx - lx.mean())**2)
    t = stats.t.ppf(0.975, n - 2)
    def predict(x0):
        lx0 = np.log(x0)
        half = t * s * np.sqrt(1 + 1/n + (lx0 - lx.mean())**2 / sxx)
        mid = lna + b * lx0
        return np.exp(mid), np.exp(mid - half), np.exp(mid + half)
    return dict(a=np.exp(lna), b=b, r2=r2, n=n, xmin=x[m].min(), xmax=x[m].max(), predict=predict)

# Kalokairinos et al. (2000-2005), Papanikolaou App. A.3, functions of DWT [t]
L = np.log
kalok = {
    "Lpp":  lambda d: 3.54132 * d**0.388442,            # Fig. A.31
    "B":    lambda d: 1.55219 * d**0.284381,            # Fig. A.32
    "D":    lambda d: 0.299394 * d**0.38902,            # Fig. A.33
    "T":    lambda d: -17.1581 + 2.72338 * L(d),        # Fig. A.34
    "Disp": lambda d: 1.77955 * d**0.975578,            # Fig. A.30
    "LS":   lambda d: 0.973087 * d**0.91242,            # Fig. A.36
    "CB":   lambda d: 0.908683 * d**-0.0320423,         # Fig. A.38
    "L/V^(1/3)": lambda d: 0.00002 * d + 5.0089,        # Fig. A.39
    "GT":   lambda d: 0.9553 * d**0.9858,               # Fig. A.44 (GRT)
    "V":    lambda d: 3.7087 * d**0.1566,               # Fig. A.46
}

# ---------------- regressions on our database ----------------
cases = [  # (y, x, x0, label, unit)
    ("LOA", "DWT", DWT0, "LOA vs DWT", "m"),
    ("Lpp", "DWT", DWT0, "Lpp vs DWT", "m"),
    ("B",   "DWT", DWT0, "B vs DWT", "m"),
    ("D",   "DWT", DWT0, "D vs DWT", "m"),
    ("T",   "DWT", DWT0, "T (summer) vs DWT", "m"),
    ("GT",  "DWT", DWT0, "GT vs DWT", "-"),
    ("P_kW","DWT", DWT0, "P_MCR vs DWT", "kW"),
    ("DWT", "TEU", TEU0, "DWT vs TEU", "t"),
    ("LOA", "TEU", TEU0, "LOA vs TEU", "m"),
    ("B",   "TEU", TEU0, "B vs TEU", "m"),
]
rows, fits = [], {}
for y, x, x0, lab, unit in cases:
    f = powerfit(df[x].values.astype(float), df[y].values.astype(float))
    est, lo, hi = f["predict"](x0)
    inside = f["xmin"] <= x0 <= f["xmax"]
    rows.append([lab, f["n"], f"{f['a']:.4g}", f"{f['b']:.4f}", f"{f['r2']:.2f}",
                 f"{f['xmin']:.0f}-{f['xmax']:.0f}", "yes" if inside else "NO (extrapolation)",
                 f"{est:.4g}", f"{lo:.4g}-{hi:.4g}", unit])
    fits[(y, x)] = f
res = pd.DataFrame(rows, columns=["Regression", "n", "a", "b", "R2", "x range", "x0 inside?",
                                  "Estimate", "95% PI", "unit"])
pd.set_option("display.width", 200)
print(f"DWT0 = {CARGO_T:.0f} / {PAYLOAD_RATIO} = {DWT0:.0f} t ; TEU0 = {TEU0}\n")
print(res.to_string(index=False))

# ---------------- ratios from the database ----------------
r = df.dropna(subset=["Lpp"])
print(f"\nLpp/LOA: mean {np.mean(r.Lpp/r.LOA):.3f} (n={len(r)}, range {np.min(r.Lpp/r.LOA):.3f}-{np.max(r.Lpp/r.LOA):.3f})")
print(f"DWT/TEU (summer): mean {np.mean(df.DWT/df.TEU):.1f} t/TEU, range {np.min(df.DWT/df.TEU):.1f}-{np.max(df.DWT/df.TEU):.1f}")
print(f"Reefer plugs / TEU: median {np.nanmedian(df.reefer/df.TEU):.2f} -> {np.nanmedian(df.reefer/df.TEU)*TEU0:.0f} plugs for {TEU0} TEU")
BT = df["B"] / df["T"]   # note: df.T would be the pandas transpose, so use df["T"]
print(f"B/T: {np.nanmin(BT):.2f}-{np.nanmax(BT):.2f};  L/B (LOA): {np.min(df.LOA/df.B):.2f}-{np.max(df.LOA/df.B):.2f}")
tl = df.dropna(subset=["LS"])
print(f"Tropic Hope: LS/DWT = {float(tl.LS.iloc[0]/tl.DWT.iloc[0]):.3f}; Kalokairinos LS = {kalok['LS'](float(tl.DWT.iloc[0])):.0f} t vs actual {float(tl.LS.iloc[0]):.0f} t")

# Admiralty-type check  P = DWT^(2/3) V^3 / C, with P and V taken as a PAIR from the same source
# (summer DWT used as a proxy for displacement; rough first check only, D3 replaces it with Holtrop & Mennen)
pv = df.dropna(subset=["P_atV_kW", "V_atP_kn"])
C = pv.DWT**(2/3) * pv.V_atP_kn**3 / pv.P_atV_kW
print(f"\nC = DWT^(2/3) V^3 / P (paired): mean {C.mean():.0f}, range {C.min():.0f}-{C.max():.0f} (n={len(pv)})")
for V in (18.0, 18.5, 19.0):
    P = DWT0**(2/3) * V**3 / C.mean()
    print(f"  V = {V} kn -> P ~ {P:.0f} kW (range {DWT0**(2/3)*V**3/C.max():.0f}-{DWT0**(2/3)*V**3/C.min():.0f}); "
          f"MCR at CSR = 90% -> {P/0.9:.0f} kW")

# ---------------- Kalokairinos at DWT0 ----------------
print("\nKalokairinos (App. A.3) at DWT0:")
for k, fn in kalok.items():
    print(f"  {k:10s} = {fn(DWT0):.4g}")
Lk, Bk, Tk, Dk = kalok["Lpp"](DWT0), kalok["B"](DWT0), kalok["T"](DWT0), kalok["Disp"](DWT0)
print(f"  check: Lpp*B*T*CB*1.025 = {Lk*Bk*Tk*kalok['CB'](DWT0)*1.025:.0f} t vs Disp {Dk:.0f} t")

# ---------------- plots ----------------
fig, axs = plt.subplots(2, 4, figsize=(18, 8))
panels = [("LOA", "DWT", "Lpp"), ("B", "DWT", "B"), ("T", "DWT", "T"), ("D", "DWT", "D"),
          ("GT", "DWT", "GT"), ("P_kW", "DWT", None), ("DWT", "TEU", None), ("LOA", "TEU", None)]
for ax, (y, x, kk) in zip(axs.flat, panels):
    f = fits[(y, x)]
    xs = np.linspace(0.8 * df[x].min(), 1.1 * df[x].max(), 100)
    est, lo, hi = zip(*[f["predict"](v) for v in xs])
    ax.fill_between(xs, lo, hi, alpha=0.15, label="95% prediction band")
    ax.plot(xs, est, lw=2, label=f"{y} = {f['a']:.3g}·{x}^{f['b']:.3f}  (R²={f['r2']:.2f})")
    ax.scatter(df[x], df[y], zorder=3, label="reference ships")
    if kk and x == "DWT":
        ax.plot(xs, [kalok[kk](v) for v in xs], "k--", label=f"Kalokairinos {kk}" + (" (Lpp)" if y == "LOA" else ""))
    x0 = DWT0 if x == "DWT" else TEU0
    e0 = f["predict"](x0)
    ax.errorbar([x0], [e0[0]], yerr=[[e0[0]-e0[1]], [e0[2]-e0[0]]], fmt="r*", ms=14, capsize=4, label="Azores Express (estimate)")
    ax.set_xlabel(x); ax.set_ylabel(y); ax.grid(alpha=0.3); ax.legend(fontsize=7)
plt.suptitle(f"STU-D2.2 Reference ship regressions (n = {len(df)}), target DWT0 = {DWT0:.0f} t, TEU0 = {TEU0}")
plt.tight_layout()
plt.savefig("d2_regressions.png", dpi=130)
print("\nSaved d2_regressions.png")
