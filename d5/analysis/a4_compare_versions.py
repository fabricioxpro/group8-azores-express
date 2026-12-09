"""a4: the first D6 ship, the course rule with h_DB = B/20 and the corrected ship side by side:
datasheet of each (report.datasheet) and the error against the D2 TEU fits. Writes out/compare_versions.csv."""
import csv, math, os
import numpy as np, pandas as pd
import _setup as S
import report

ships = [("first D6 ship (h_DB 0.8 m)", S.OLD_X, False), ("course rule, h_DB B/20", S.RULE_X, True), ("B/20 + IS Code check", S.NEW_X, True)]
sheets, vals = [], []
for name, x, solas in ships:
    S.set_double_bottom(solas)
    r = S.quiet(S.design, x); ev = S.quiet(S.evaluate, r)
    sheets.append(S.quiet(report.datasheet, r, ev, dict(x=x)))
    s = r["ship"]
    vals.append(dict(TEU=s["hold"] + s["deck"], Lpp=s["L"], B=s["B"], D=s["D"], Td=float(s["T"]), DWT=float(s["DWT"]),
                     P18=float(ev["econ"]["bc"]["MCR"]), GT=float(ev["econ"]["ton"]["GT"])))
with open(os.path.join(S.OUT, "compare_versions.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["quantity"] + [n for n, _, _ in ships] + ["unit"])
    for rows in zip(*sheets):
        w.writerow([rows[0][0]] + [q[1] for q in rows] + [rows[0][2]])
        print(f"{rows[0][0]:<40}" + "".join(f"{(f'{q[1]:.3f}' if isinstance(q[1], float) else str(q[1])):>24}" for q in rows) + "  " + str(rows[0][2]))
ref = pd.read_csv(os.path.join(S.ROOT, "d2", "d2_reference_ships.csv"))
ref["P18"] = ref["P_atV_kW"] * (18.0 / ref["V_atP_kn"]) ** 3
print("\nError against the D2 fit y = a TEU^b at our TEU")
for col, lab in [("Lpp", "L_BP"), ("B", "B"), ("D", "D"), ("Td", "T design"), ("DWT", "DWT summer (ours: design)"), ("P18", "MCR at 18 kn"), ("GT", "GT")]:
    d = ref[["TEU", col]].dropna()
    b, a = np.polyfit(np.log(d["TEU"].astype(float)), np.log(d[col].astype(float)), 1)
    print(f"  {lab:<28} n {len(d):2d}  " + "  ".join(f"{100 * (v[col] / math.exp(a + b * math.log(v['TEU'])) - 1):+6.1f}%" for v in vals))
