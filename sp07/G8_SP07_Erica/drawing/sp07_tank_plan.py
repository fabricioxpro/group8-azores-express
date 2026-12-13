"""sp07_tank_plan.py : DWG-SP07.1, tank and capacity plan of the Group 8 ship (A3, DXF + PDF + PNG).

Geometry and tank data from my_ship.json (SP07 Ship Plug v1.1, id bcfa59169d) and SP07_2_tanks.csv; drawing tools
from ../d8/d8_sheet.py (same style as DWG-D8.1).   python sp07_tank_plan.py my_ship.json SP07_2_tanks.csv out_dir
"""
import csv
import json
import os
import sys

import numpy as np

from d8_sheet import Sheet, View

SHIP, CSV, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
d = json.load(open(SHIP))
L, B, D = d["ship"]["L"], d["ship"]["B"], d["ship"]["D"]
hDB, wDH = d["I"]["h_DB"], d["I"]["w_DH"]
X0, XE = d["x0"], d["x_end"]
X = np.array(d["hull"]["x"])
Z = np.array(d["hull"]["z"])
Y = np.array(d["hull"]["Y"])          # half-breadth, [x index][z index]
rows = {r["tank"]: r for r in csv.DictReader(open(CSV))}
TK = {t["name"]: t for t in d["tanks"]}
Z_STR = 8.075                         # stringer: top of the lower wing tanks (z_tab of the upper wing tanks, empty)
FPT_TOP, APT_BOT = 10.35, 3.0

COL = {"DB": (166, 206, 227), "LOW": (120, 170, 215), "HIGH": (200, 225, 240), "peak": (150, 215, 210),
       "LNG": (253, 180, 98), "GO": (204, 160, 110), "FW": (170, 220, 150), "oil": (230, 200, 120),
       "waste": (200, 200, 200)}


def zbot(x):
    i = np.abs(X - x).argmin()
    j = np.nonzero(Y[i] > 0.02)[0]
    return Z[j[0]] if len(j) else None


def x_end(z, fwd=True):
    j = np.abs(Z - z).argmin()
    i = np.nonzero(Y[:, j] > 0.02)[0]
    return X[i[-1]] if fwd else X[i[0]]


def half(x, z):
    return float(Y[np.abs(X - x).argmin(), np.abs(Z - z).argmin()])


def kind(name):
    if name.startswith("WB DB"):
        return "DB"
    if name.startswith("WB LOW"):
        return "LOW"
    if name.startswith("WB HIGH"):
        return "HIGH"
    if "peak" in name:
        return "peak"
    if name.startswith("LNG"):
        return "LNG"
    return {"GO d": "GO", "FW e": "FW", "LO s": "oil"}.get(name[:4], "waste")


def box_profile(x1, x2, z1, z2):
    """Profile polygon of a tank between x1, x2 and z1, z2, its bottom on the hull where the hull is higher."""
    xs = np.linspace(x1, x2, 25)
    bot = [max(z1, zbot(x) or z1) for x in xs]
    return [(x, z2) for x in xs] + [(x, b) for x, b in zip(xs[::-1], bot[::-1])]


s = Sheet("A3")
s.border()

# ==== PROFILE 1:500 ===================================================================================================
pv = View(s, origin=(28.0, 240.0), scale=500)
pv.title(32.0, D + 4.0, "PROFILE  tanks on the centreline, looking to starboard")
for name, t in TK.items():
    k = kind(name)
    if k in ("DB", "LOW", "HIGH"):
        z1, z2 = {"DB": (0.0, hDB), "LOW": (hDB, Z_STR), "HIGH": (Z_STR, D)}[k]
        pts = box_profile(t["x1"], t["x2"], z1, z2)
    elif name == "WB fore peak":
        zs = np.linspace(zbot(t["x1"] + 0.5) or 0.0, FPT_TOP, 30)
        pts = [(t["x1"], FPT_TOP)] + [(x_end(z), z) for z in zs[::-1]] + [(t["x1"], zs[0])]
    elif name == "WB aft peak":
        zs = np.linspace(APT_BOT, D, 30)
        pts = [(4.0, APT_BOT), (4.0, D)] + [(x_end(z, False), z) for z in zs[::-1]]
    elif k == "LNG":
        c, r = (0.5 * (t["x1"] + t["x2"]), t["z"]), 0.5 * (t["x2"] - t["x1"])
        pts = [(c[0] + r * np.cos(a), c[1] + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 40)]
    else:
        z2 = 2.85 + 1.5 if k == "FW" else hDB
        z1 = hDB if k == "FW" else 0.0
        pts = box_profile(t["x1"], t["x2"], z1, z2)
    pv.fill(pts, COL[k])
    pv.line(pts, "TANKS", closed=True)
# hull outline
zs = Z[Z <= D + 1e-6]
aft = [(x_end(z, False), z) for z in zs]
fwd = [(x_end(z), z) for z in zs]
keel = [(x, zbot(x)) for x in np.linspace(aft[0][0], fwd[0][0], 120)]
pv.line(aft[::-1] + keel + fwd, "HULL")
pv.line([(aft[-1][0], D), (fwd[-1][0], D)], "DECK")
for i in range(12):                                       # watertight bulkheads of the cargo length
    x = X0 + i * (XE - X0) / 11
    pv.line([(x, zbot(x) or 0.0), (x, D)], "BHD_WT")
pv.line([(4.0, zbot(4.0) or 0), (4.0, D)], "BHD_WT")     # aft peak bulkhead
pv.line([(-6, 7.22), (L + 2, 7.22)], "WATERLINE")
pv.text(171.0, 7.22 + 0.9, "WL 7.22 dep.", 1.3, "MC")
pv.line([(-6, 10.43), (L + 2, 10.43)], "WATERLINE")
pv.text(171.0, 10.43 + 0.9, "summer 10.43", 1.3, "MC")
for i in range(1, 12):                                    # tank numbers: 1 forward to 11 aft
    xc = XE - (i - 0.5) * (XE - X0) / 11
    pv.text(xc, (hDB + Z_STR) / 2, f"L{i}", 1.6)
    pv.text(xc, (Z_STR + D) / 2, f"H{i}", 1.6)
    pv.text(xc, -1.6, f"DB{i}", 1.4)
pv.label(176.0, 17.5, "FP tank", to=(174.0, 4.5), h=1.6)
pv.label(-2.0, 19.5, "AP tank", to=(0.0, 9.0), h=1.6, align="MR")
pv.label(2.0, 22.5, "LNG type C (deck)", to=(11.8, 18.5), h=1.6)
pv.label(-4.0, -6.5, "E/R tanks: GO, LO, sludge, sewage (DB); FW (sides)", to=(14.0, 0.7), h=1.6)
pv.hdim(X0, XE, at=-5.5, ref=0.0, text="cargo length 144.1")
pv.hdim(X0, X0 + 13.1, at=D + 2.0, ref=D, text="13.1")
pv.vdim(0.0, hDB, at=-7.0, ref=-4.0)
pv.vdim(hDB, Z_STR, at=-7.0, ref=-4.0)
pv.vdim(Z_STR, D, at=-7.0, ref=-4.0)

# ==== TANK TOP PLAN 1:500 =============================================================================================
tp = View(s, origin=(28.0, 180.0), scale=500)
tp.title(-4.0, B / 2 + 4.0, "PLAN AT THE DOUBLE BOTTOM  port up; wing tanks outboard (dotted)")
xs = np.linspace(x_end(hDB, False), x_end(hDB), 200)
yb = [half(x, hDB) for x in xs]
tp.line([(x, y) for x, y in zip(xs, yb)] + [(x, -y) for x, y in zip(xs[::-1], yb[::-1])], "HULL", closed=True)
for name, t in TK.items():
    k = kind(name)
    if k in ("LOW", "HIGH", "LNG") or name == "WB aft peak":
        continue
    xx = np.linspace(t["x1"], min(t["x2"], x_end(hDB) - 0.05), 20)
    if k == "DB":
        yo = [min(B / 2 - wDH, half(x, hDB) - 0.3) for x in xx]
    elif name == "WB fore peak":
        yo = [half(x, 5.0) for x in xx]
    elif k == "FW":
        yo = [half(x, 3.0) for x in xx]
    else:
        yo = [min(1.5, half(x, 0.7)) if k != "GO" else min(4.0, half(x, 0.7)) for x in xx]
    for sgn in (1, -1):
        y_in = 0.0 if k in ("DB", "peak", "GO", "oil", "waste") else sgn * (abs(yo[0]) - 1.2)
        if k == "FW":
            pts = [(x, sgn * y) for x, y in zip(xx, yo)] + [(x, sgn * (y - 1.5)) for x, y in zip(xx[::-1], yo[::-1])]
        else:
            pts = [(x, sgn * y) for x, y in zip(xx, yo)] + [(xx[-1], 0.0), (xx[0], 0.0)]
        tp.fill(pts, COL[k])
        tp.line(pts, "TANKS", closed=True)
for i in range(12):
    x = X0 + i * (XE - X0) / 11
    hb = half(x, D)
    tp.line([(x, -hb), (x, hb)], "BHD_WT")
xx = np.linspace(X0, XE, 60)
for sgn in (1, -1):
    tp.line([(x, sgn * min(B / 2 - wDH, half(x, hDB) - 0.3)) for x in xx], "HIDDEN")
tp.line([(-6, 0), (L + 8, 0)], "CENTRELINE")
for i in range(1, 12):
    xc = XE - (i - 0.5) * (XE - X0) / 11
    tp.text(xc, 5.0, f"DB {i} P", 1.5)
    tp.text(xc, -5.0, f"DB {i} S", 1.5)
tp.label(25.0, -B / 2 - 1.5, "Wing tanks L1-L11 / H1-H11 in the double hull, 2.1 m wide (dotted line)", to=(75.0, -B / 2 + 2.6),
         h=1.5, align="ML")
tp.label(36.0, B / 2 + 2.0, "FW P+S", to=(20.6, 9.0), h=1.5)
tp.label(-4.0, -B / 2 + 1.0, "GO, LO, sludge, sewage", to=(12.0, -2.0), h=1.5, align="ML")
tp.vdim(-B / 2, B / 2, at=L + 4.0, ref=95.0)

# ==== MIDSHIP SECTION 1:250 ===========================================================================================
xs_ = 93.65                                              # tank pair 6
sv = View(s, origin=(70.0, 30.0), scale=300, axes="yz")
sv.title(-B / 2 - 3.0, D + 8.0, "SECTION AT TANKS 6  x = 93.6 m, looking forward")
zz = Z[Z <= D + 1e-6]
yy = [half(xs_, z) for z in zz]
shell = [(-y, z) for y, z in zip(yy[::-1], zz[::-1])] + [(y, z) for y, z in zip(yy, zz)]
yi = B / 2 - wDH
for sgn in (1, -1):
    sh = [(sgn * y, z) for y, z in zip(yy, zz) if z >= hDB]
    low = [(sgn * yi, hDB), (sgn * yi, Z_STR)] + [(sgn * half(xs_, z), z) for z in zz if Z_STR >= z >= hDB][::-1]
    high = [(sgn * yi, Z_STR), (sgn * yi, D)] + [(sgn * half(xs_, z), z) for z in zz if D >= z >= Z_STR][::-1]
    db = [(0, 0), (0, hDB)] + [(sgn * half(xs_, z), z) for z in zz if z <= hDB][::-1]
    for pts, k in ((db, "DB"), (low, "LOW"), (high, "HIGH")):
        sv.fill(pts, COL[k])
        sv.line(pts, "TANKS", closed=True)
sv.line(shell, "HULL")
sv.line([(-yy[-1], D), (-yi, D)], "DECK")
sv.line([(yi, D), (yy[-1], D)], "DECK")
for sgn in (1, -1):                                       # hatch coaming
    sv.line([(sgn * yi, D), (sgn * yi, D + 1.6)], "STRUCTURE")
sv.line([(-B / 2 - 2, 7.22), (B / 2 + 2, 7.22)], "WATERLINE")
sv.line([(0, -1.0), (0, D + 3)], "CENTRELINE")
sv.text(-6.0, hDB / 2, "DB 6 P", 1.5)
sv.text(6.0, hDB / 2, "DB 6 S", 1.5)
for sgn, sd in ((1, "S"), (-1, "P")):
    sv.text(sgn * (yi + wDH / 2), (hDB + Z_STR) / 2, f"L6{sd}", 1.4)
    sv.text(sgn * (yi + wDH / 2), (Z_STR + D) / 2, f"H6{sd}", 1.4)
sv.text(0, 8.0, "HOLD 6", 2.0)
sv.hdim(-B / 2, B / 2, at=-3.0, ref=0.0)
sv.hdim(yi, B / 2, at=D + 4.5, ref=D)
sv.vdim(0.0, hDB, at=-B / 2 - 2.5, ref=-B / 2)
sv.vdim(0.0, D, at=B / 2 + 6.0, ref=B / 2)
sv.vdim(hDB, Z_STR, at=B / 2 + 2.5, ref=B / 2)

# ==== CAPACITY TABLES =================================================================================================
f = lambda v, n=1: f"{float(v):,.{n}f}"
s.text(145.0, 142.5, "CAPACITIES  ballast pairs P+S, 100 % full, sea water 1.025 t/m3", 2.2, "BL")
tA = [["No.", "x aft-fwd m", "LCG m", "DB m3", "FSM t m", "LOW m3", "HIGH m3"]]
for i in range(1, 12):
    t = rows[f"WB DB {i}"]
    tA.append([str(i), f"{TK[f'WB DB {i}']['x1']:.1f}-{TK[f'WB DB {i}']['x2']:.1f}", f(t["LCG m"], 1),
               f(t["capacity m3"], 1), f(t["FSM t m"], 0), f(rows[f"WB LOW {i}"]["capacity m3"], 1),
               f(rows[f"WB HIGH {i}"]["capacity m3"], 1)])
tot = lambda p: sum(float(rows[f"WB {p} {i}"]["capacity m3"]) for i in range(1, 12))
tA.append(["total", "", "", f(tot("DB"), 0), "", f(tot("LOW"), 0), f(tot("HIGH"), 0)])
tA.append(["VCG m", "", "", "0.68", "", "4.71", "11.43"])
yA = s.table(145.0, 140.0, tA, [11, 23, 13, 15, 16, 15, 15], h=1.6, row_h=3.15, right=(2, 3, 4, 5, 6))
s.text(262.0, 142.5, "OTHER TANKS", 2.2, "BL")
tB = [["tank", "m3", "t full", "LCG m", "VCG m", "FSM t m"]]
for name, short in (("WB fore peak", "WB fore peak"), ("WB aft peak", "WB aft peak"),
                    ("LNG type C tank (deck)", "LNG type C (deck)"), ("GO double bottom P+S", "Gas oil DB P+S"),
                    ("FW engine-room sides P+S", "Fresh water P+S"), ("LO sump and storage (centre)", "Lub. oil"),
                    ("sludge (centre)", "Sludge"), ("sewage holding (centre)", "Sewage")):
    r = rows[name]
    tB.append([short, f(r["capacity m3"], 1), f(r["full t"], 1), f(r["LCG m"], 2), f(r["VCG m"], 2),
               f(r["FSM t m"], 0)])
yB = s.table(262.0, 140.0, tB, [33, 16, 16, 15, 14, 16], h=1.6, row_h=3.15, right=(1, 2, 3, 4, 5))
allwb = sum(float(r["capacity m3"]) for k, r in rows.items() if k.startswith("WB"))
s.text(262.0, yB - 4.0, f"Ballast, all tanks: {allwb:,.0f} m3 ({allwb * 1.025:,.0f} t)", 1.8, "BL")

# legend and notes
ly = 88.0
for k, txt in (("DB", "double-bottom ballast"), ("LOW", "lower wing ballast"), ("HIGH", "upper wing ballast"),
               ("peak", "peak tanks (ballast)"), ("LNG", "LNG fuel"), ("GO", "gas oil"), ("FW", "fresh water"),
               ("oil", "lubricating oil"), ("waste", "sludge, sewage")):
    s.fill([(145, ly), (150, ly), (150, ly + 2.4), (145, ly + 2.4)], COL[k])
    s.rect(145, ly, 150, ly + 2.4, "SHEET_THIN")
    s.text(152, ly + 1.2, txt, 1.6, "ML")
    ly -= 3.4
notes = ["Group 8 ship of record: L 180.8, B 27.08, D 14.79 m, h_DB = B/20 = 1.354 m, x = (0.5, 0, 1, 1, -2 %).",
         "Tanks from the SP07 Ship Plug v1.1 (my_ship.json id bcfa59169d), SP07_2_tanks.csv.",
         "Numbering 1 (forward) to 11 (aft); x from the AP, dimensions in metres.",
         "FSM: transverse free-surface moment of the pair when slack (IS Code Part B 3.1).",
         "DB pairs are filled only full at sea (DB 6 at 50 %: -0.22 m of GM).",
         "Ballast with the SP02 propeller (D 5.55 m): LOW 11 and HIGH 10 added.",
         "Anti-heeling in port: HIGH 6 P/S, 300 m3/h. BWTS 1,500 m3/h UV in the E/R.",
         "Red: watertight bulkheads. Blue dash-dot: waterlines."]
ny = 89.5
for n in notes:
    s.text(195.0, ny, n, 1.5, "BL")
    ny -= 3.2

s.title_block(250.0, 10.0, 160.0, [
    [("Ship", "AZORES EXPRESS   1,401 TEU dual-fuel LNG container feeder", 1.0)],
    [("Drawing", "TANK AND CAPACITY PLAN", 0.62), ("Drawing no.", "DWG-SP07.1", 0.38)],
    [("Contents", "Profile, double-bottom plan, section at tanks 6, capacities", 1.0)],
    [("Scale (A3)", "1:500 / 1:300", 0.3), ("Sheet", "1 of 1", 0.2), ("Date", "12 Dec 2026", 0.25), ("Rev.", "0", 0.25)],
    [("Ship and Ocean Systems Design 2026, IST", "Group 8  ·  SP07 Preliminary stability", 1.0)]])

os.makedirs(OUT, exist_ok=True)
s.save(os.path.join(OUT, "DWG-SP07.1_Tank_Plan"))
print("written", OUT)
