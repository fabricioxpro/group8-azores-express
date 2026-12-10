"""sp07_tank_plan_dwg.py : DWG-SP07.1 tank and capacity plan of the Azores Express, one A3 sheet (DXF, PDF, PNG).

G8 (10 Dec 2026). Run from this folder, after d8/d8_ship.py:   python sp07_tank_plan_dwg.py
Writes DWG-SP07.1_Tank_Plan.dxf/.pdf/.png next to itself.

The tanks are sp07_tanks.py's (the same list as sp07_tanks.csv and every SP07 condition), drawn where they are on the
program's hull (make_hull). The hull outline, bulkheads and collision bulkhead come from d8/d8_layout.json (the GA).
One difference from sp07_tanks.py, on the drawing only: the GA puts the collision bulkhead at x 171.0 m (SOLAS II-1/12)
with a deep tank between it and Hold 1 (x 165.7 m). SP07 integrates one fore-peak tank "FP" from x 165.7 m. Here it is
split at the collision bulkhead into "DT" (deep tank) and "FPT" (fore peak tank), each integrated the same way; the two
add up to SP07's FP. FP is empty in every SP07 condition, so no SP07 result changes.
Drawing tools: d8/d8_sheet.py (Chady, D8).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
D8 = os.path.join(HERE, "..", "d8")
sys.path.insert(0, HERE)
sys.path.insert(0, D8)

import numpy as np                                          # noqa: E402
import sp07_tanks as TK                                     # noqa: E402  (changes the folder to program/)
from d8_sheet import Sheet, View                            # noqa: E402

A = json.load(open(os.path.join(D8, "d8_layout.json")))
L, B, D, T = A["L"], A["B"], A["D"], A["T"]
X_COLL = A["x_collision"]

COL = dict(ballast=(143, 188, 219), HFO=(140, 80, 40), MGO=(230, 126, 34), LO=(241, 196, 15), FW=(39, 174, 96),
           sludge=(110, 120, 130), bilge=(170, 183, 184), sewage=(142, 68, 173), LNG=(231, 76, 60))
GROUP_NAME = dict(ballast="Water ballast", HFO="HFO back-up (ULSFO)", MGO="MGO (pilot, gensets)", LO="Lubricating oil",
                  FW="Fresh water", sludge="Sludge", bilge="Bilge water", sewage="Sewage", LNG="LNG (Type C, on deck)")


# ==== the tanks =======================================================================================================
def build():
    ship, hull, H = TK.setup()
    rows, extra = TK.consumables(ship)
    need = {"MGO": rows[1]["volume_needed"], "HFO": rows[2]["volume_needed"], "LO": rows[3]["volume_needed"],
            "FW": rows[4]["volume_needed"], "sludge": TK.SLUDGE_TANK, "sewage": rows[8]["volume_needed"],
            "bilge": TK.BILGE_TANK}
    tk = TK.tanks(ship, hull, H, need)
    fp = next(t for t in tk if t["name"] == "FP")
    split = []
    for name, xa, xf in (("DT", fp["xa"], X_COLL), ("FPT", X_COLL, fp["xf"])):
        r = TK.region(H, xa, xf, fp["za"], fp["zb"], "peak")
        V = r["V"] * TK.NET_PEAK
        split.append(dict(fp, name=name, V=V, mass=V * fp["rho"], x=r["x"], y=0.0, z=r["z"], i_T=r["i_T"],
                          FSM=fp["rho"] * r["i_T"], xa=xa, xf=xf))
    i = tk.index(fp)
    tk = tk[:i] + split + tk[i + 1:]
    return ship, H, tk, need, fp


def outline_xz(H, t):
    """Profile outline of a tank: for each station its lowest and highest z inside the tank (one closed polygon)."""
    xs, zs, m = TK._extent(H, t, nz=60)
    top, bot = [], []
    for i, x in enumerate(xs):
        k = np.nonzero(m[i])[0]
        if len(k):
            bot.append((x, zs[k[0]]))
            top.append((x, zs[k[-1]]))
    return bot + top[::-1]


def outline_xy(H, t, z, half):
    """Plan outline of a tank at the height z, in the half `half` ('P' y < 0, 'S' y > 0)."""
    ys = np.linspace(-B / 2 - 0.2, B / 2 + 0.2, 401)
    xs, ys, m = TK._extent(H, t, ys=ys, z=z)
    m = m & ((ys[None, :] <= 0) if half == "P" else (ys[None, :] >= 0))
    lo, hi = [], []
    for i, x in enumerate(xs):
        k = np.nonzero(m[i])[0]
        if len(k):
            lo.append((x, ys[k[0]]))
            hi.append((x, ys[k[-1]]))
    return lo + hi[::-1]


def draw_tank(v, pts, group, edge="TANKS"):
    if len(pts) < 3:
        return
    v.fill(pts, COL[group])
    v.line(pts, edge, closed=True)


# ==== views ===========================================================================================================
def bulkheads(v, z_top, plan=False):
    for b in A["bulkheads"]:
        if b["kind"] != "WT":
            continue
        layer = "BHD_WT"
        if plan:
            v.line([(b["x"], -B / 2), (b["x"], B / 2)], layer)
        else:
            v.line([(b["x"], 0.0), (b["x"], z_top)], layer)
    if plan:
        v.line([(X_COLL, -B / 2), (X_COLL, B / 2)], "BHD_WT")
    else:
        v.line([(X_COLL, 0.0), (X_COLL, z_top)], "BHD_WT")


def profile(s, H, tk, ship):
    v = View(s, origin=(31.0, 232.0), scale=500, axes="xz")
    v.title(-4.7, 24.0, "PROFILE, starboard and centre tanks")
    for t in tk:
        if t["side"] == "P":
            continue
        if t["mode"] == "LNG":
            pts = [(t["xa"], t["za"]), (t["xf"], t["za"]), (t["xf"], t["zb"]), (t["xa"], t["zb"])]
            draw_tank(v, pts, "LNG", "LNG")
        else:
            draw_tank(v, outline_xz(H, t), t["group"])
    v.line(A["lines"]["profile"], "HULL", closed=True)
    bulkheads(v, D)
    v.line([(-6.0, T), (188.0, T)], "WATERLINE")
    v.text(188.5, T, f"DWL {T:.2f}", 1.4, "ML")
    # labels: the cargo-space tanks once per hold (odd hold numbers would crowd; all are in the tables)
    zm = (A["h_DB"] + D) / 2
    for t in tk:
        if t["side"] != "S" or t["group"] != "ballast":
            continue
        kind, no = t["name"].split()[:2]
        zc = {"DB": A["h_DB"] / 2, "LOW": (A["h_DB"] + zm) / 2, "HIGH": (zm + D) / 2}[kind]
        v.text((t["xa"] + t["xf"]) / 2, zc, f"{kind} {no}", 1.15 if kind == "DB" else 1.4)
    small = dict(AP=(0.0, 6.0), DT=(168.35, 3.5), FPT=(178.0, 3.5))
    for t in tk:
        if t["name"] in small:
            v.text(*small[t["name"]], t["name"], 1.4)
    v.text(11.8, 22.8, "LNG 377 m³", 1.4)
    v.label(30.0, 20.5, "MGO, HFO back-up (wings, P/S)", to=(17.0, 7.0), h=1.4)
    v.label(30.0, 18.2, "LO, sludge (double bottom); bilge, sewage (ER floor)", to=(13.0, 2.0), h=1.4)
    v.label(150.0, 20.5, "FW P/S (above the deep tank)", to=(166.0, 10.0), h=1.4, align="MR")
    v.text(X_COLL, -2.4, "collision bhd 171.00", 1.3)
    v.text(165.7, D + 1.0, "165.70", 1.3)
    v.hdim(0.0, L, at=-5.0, ref=0.0, text=f"L_BP = {L:.2f}")
    v.text(0.0, -2.4, "AP", 1.4)
    v.text(L, -2.4, "FP", 1.4)
    return v


def plan(s, H, tk):
    v = View(s, origin=(31.0, 174.0), scale=500, axes="xy", flip_y=True)
    v.title(-4.7, -20.5, "PLAN, port half at z 7.5 m (wing tanks), starboard half at z 0.4 m (double bottom)")
    zs = {"P": 7.5, "S": 0.4}
    for t in tk:
        if t["mode"] == "LNG":
            continue
        for half, z in zs.items():
            if not (t["za"] <= z <= t["zb"]) or t["side"] not in ("C", half):
                continue
            draw_tank(v, outline_xy(H, t, z, half), t["group"])
    # LNG tank on deck, dashed footprint
    lng = next(t for t in tk if t["mode"] == "LNG")
    tl = A["tank"]["length"]
    v.line([(lng["xa"], -tl / 2), (lng["xf"], -tl / 2), (lng["xf"], tl / 2), (lng["xa"], tl / 2)], "LNG", closed=True)
    for half, z in zs.items():
        j = int(np.searchsorted(H.z, z))
        sg = -1 if half == "P" else 1
        v.line([(x, sg * b) for x, b in zip(H.x, H.b[:, j]) if b > 0.01], "HULL")
    v.line([(x, b) for x, b in zip(H.x, H.b[:, -1])], "HIDDEN")
    v.line([(x, -b) for x, b in zip(H.x, H.b[:, -1])], "HIDDEN")
    v.line([(-6.0, 0.0), (188.0, 0.0)], "CENTRELINE")
    bulkheads(v, D, plan=True)
    v.text(188.5, -4.0, "PORT", 1.5, "ML")
    v.text(188.5, 4.0, "STBD", 1.5, "ML")
    for t in tk:
        if t["side"] == "P" and t["group"] == "ballast" and t["name"].startswith("LOW"):
            xc = (t["xa"] + t["xf"]) / 2
            j = int(np.searchsorted(H.z, 7.5))
            bc = float(np.interp(xc, H.x, H.b[:, j]))
            v.text(xc, -bc + 0.8 if bc > 12.0 else -bc - 1.2, t["name"].replace(" P", ""), 1.15)
        if t["side"] == "S" and t["name"].startswith("DB"):
            v.text((t["xa"] + t["xf"]) / 2, 2.0, t["name"].replace(" S", ""), 1.15)
    v.text(11.8, -5.0, "LNG above", 1.2)
    return v


def midship(s):
    v = View(s, origin=(72.0, 72.0), scale=300, axes="yz")
    v.title(-B / 2 - 2.0, D + 4.5, "SECTION AT HOLD 6, looking forward")
    sec = A["lines"]["section"]
    hull = [(-y, z) for y, z in reversed(sec)] + [(y, z) for y, z in sec]
    yi = B / 2 - A["w_DH"]
    zm = (A["h_DB"] + D) / 2
    hb = A["h_DB"]
    for sg in (-1, 1):
        db = [(0.0, 0.0)] + [(sg * y, z) for y, z in sec if z <= hb] + [(sg * B / 2, hb), (0.0, hb)]
        v.fill(db, COL["ballast"])
        v.fill([(sg * yi, hb), (sg * B / 2, hb), (sg * B / 2, zm), (sg * yi, zm)], COL["ballast"])
        v.fill([(sg * yi, zm), (sg * B / 2, zm), (sg * B / 2, D), (sg * yi, D)], COL["ballast"])
        v.line([(sg * yi, D), (sg * yi, hb)], "STRUCTURE")
        v.line([(sg * yi, zm), (sg * B / 2, zm)], "STRUCTURE")
        side = "S" if sg > 0 else "P"
        v.text(sg * (yi + A["w_DH"] / 2), (hb + zm) / 2, f"LOW 6 {side}", 1.15, rot=90)
        v.text(sg * (yi + A["w_DH"] / 2), (zm + D) / 2, f"HIGH 6 {side}", 1.15, rot=90)
        v.text(sg * B / 4, hb / 2, f"DB 6 {side}", 1.2)
    v.line([(-yi, hb), (yi, hb)], "STRUCTURE")
    v.line([(0.0, 0.0), (0.0, hb)], "STRUCTURE")
    v.line(hull, "HULL")
    v.line([(-B / 2, D), (B / 2, D)], "DECK")
    v.line([(-B / 2 - 1.5, T), (B / 2 + 1.5, T)], "WATERLINE")
    v.text(B / 2 + 1.7, T, "DWL", 1.3, "ML")
    v.text(0.0, (hb + D) / 2, "HOLD 6 (cargo)", 1.5)
    v.hdim(-B / 2, B / 2, at=-2.0, ref=0.0, text=f"B = {B:.2f}")
    v.vdim(0.0, D, at=-B / 2 - 3.0, ref=-B / 2)
    v.vdim(0.0, hb, at=B / 2 + 2.5, ref=B / 2, text=f"{hb:.2f} = B/20")
    v.vdim(hb, zm, at=B / 2 + 2.5, ref=B / 2)
    v.vdim(zm, D, at=B / 2 + 2.5, ref=B / 2)
    v.hdim(yi, B / 2, at=D + 1.2, ref=D, text=f"{A['w_DH']:.2f}")
    return v


# ==== tables ==========================================================================================================
def cargo_space_table(s, tk, x, y_top):
    """Cargo-space ballast, m3 per side (P = S): DB, LOW, HIGH under and beside each hold; tank 1 is the foremost."""
    nos = sorted({int(t["name"].split()[1]) for t in tk if t["name"].split()[0] in ("DB", "LOW", "HIGH")})
    head = ["m³ per side"] + [str(n) for n in nos] + ["Total P+S"]
    rows = [head]
    tot = 0.0
    for kind in ("DB", "LOW", "HIGH"):
        vs = {int(t["name"].split()[1]): t["V"] for t in tk if t["name"].startswith(kind + " ") and t["side"] == "S"}
        sub = 2 * sum(vs.values())
        tot += sub
        rows.append([kind] + [f"{vs[n]:.0f}" for n in nos] + [f"{sub:,.0f}"])
    rows.append(["", *[""] * len(nos), f"{tot:,.0f}"])
    s.text(x, y_top + 2.2, "CARGO-SPACE WATER BALLAST (pairs P/S, net capacity)", 2.0, "BL")
    w = [17.0] + [8.4] * len(nos) + [15.0]
    return s.table(x, y_top, rows, w, h=1.6, row_h=3.4, right=tuple(range(1, len(nos) + 2)))


def other_table(s, tk, x, y_top):
    head = ["Tank", "Content", "V m³", "Mass t", "LCG m", "VCG m", "FSM t m"]
    rows = [head]
    keep = ["AP", "DT", "FPT", "FW", "MGO", "HFO back-up", "LO storage", "Sludge", "Bilge water", "Sewage holding",
            "LNG Type C"]
    for k in keep:
        ts = [t for t in tk if t["name"] == k or t["name"].startswith(k + " ")]
        if not ts:
            continue
        n = len(ts)
        name = k + (" P/S" if n == 2 else "")
        V = sum(t["V"] for t in ts)
        m = sum(t["mass"] for t in ts)
        rows.append([name, GROUP_NAME[ts[0]["group"]].split(" (")[0], f"{V:,.1f}", f"{m:,.1f}", f"{ts[0]['x']:.2f}",
                     f"{ts[0]['z']:.2f}", f"{max(t['FSM'] for t in ts):,.0f}"])
    s.text(x, y_top + 2.2, "PEAKS, ENGINE-ROOM AND OTHER TANKS (P/S: both sides together)", 2.0, "BL")
    return s.table(x, y_top, rows, [24.0, 25.0, 15.0, 15.0, 14.0, 13.0, 15.0], h=1.6, row_h=3.4,
                   right=(2, 3, 4, 5, 6))


def totals_table(s, tk, need, x, y_top):
    head = ["Content", "Capacity m³", "Mass t", "Needed m³"]
    rows = [head]
    nk = {"MGO": "MGO", "HFO": "HFO", "LO": "LO", "FW": "FW", "sludge": "sludge", "sewage": "sewage", "bilge": "bilge"}
    for g in ("ballast", "FW", "MGO", "HFO", "LO", "sludge", "bilge", "sewage", "LNG"):
        ts = [t for t in tk if t["group"] == g]
        V = sum(t["V"] for t in ts)
        m = sum(t["mass"] for t in ts)
        nd = f"{need[nk[g]]:,.1f}" if g in nk else ("353" if g == "LNG" else "-")
        rows.append([GROUP_NAME[g], f"{V:,.1f}", f"{m:,.1f}", nd])
    s.text(x, y_top + 2.2, "CAPACITIES BY CONTENT", 2.0, "BL")
    return s.table(x, y_top, rows, [40.0, 20.0, 18.0, 20.0], h=1.6, row_h=3.4, right=(1, 2, 3))


def legend(s, x, y):
    for i, (g, c) in enumerate(COL.items()):
        xx = x + (i % 3) * 36.0
        yy = y - (i // 3) * 4.2
        s.fill([(xx, yy), (xx + 5, yy), (xx + 5, yy + 2.6), (xx, yy + 2.6)], c)
        s.rect(xx, yy, xx + 5, yy + 2.6, "SHEET_THIN")
        s.text(xx + 6.5, yy + 1.3, GROUP_NAME[g].split(" (")[0], 1.6, "ML")


def main():
    ship, H, tk, need, fp = build()
    s = Sheet("A3")
    profile(s, H, tk, ship)
    plan(s, H, tk)
    midship(s)
    legend(s, 20.0, 30.0)
    y = cargo_space_table(s, tk, 132.0, 140.0)
    s.text(132.0, y - 3.0, "Tank 1 is the foremost (under Hold 1), 11 the aftmost. Net factor of the course (TANK_NET).",
           1.5, "BL")
    other_table(s, tk, 132.0, 110.0)
    totals_table(s, tk, need, 296.0, 140.0)
    dt = next(t for t in tk if t["name"] == "DT")
    fpt = next(t for t in tk if t["name"] == "FPT")
    notes = [
        "Dimensions in metres. x from the AP, + forward; z above the keel. Mass at full capacity.",
        "Tanks, capacities and centres: sp07_tanks.py, the same tanks as every SP07 condition.",
        f"DT {dt['V']:.0f} + FPT {fpt['V']:.0f} m³ = SP07's fore peak FP ({fp['V']:.0f} m³, within 1 %), split at the GA's",
        "collision bulkhead (x 171.00 m, SOLAS II-1/12). FP is empty in every SP07 condition.",
        "FSM: largest free-surface moment of one tank (IS Code 2008 Part B 3).",
    ]
    for i, n in enumerate(notes):
        s.text(296.0, 98.0 - i * 3.3, n, 1.5, "BL")
    s.title_block(250.0, 10.0, 160.0, [
        [("Ship", "AZORES EXPRESS   1,401 TEU dual-fuel LNG container feeder", 1.0)],
        [("Drawing", "TANK AND CAPACITY PLAN", 0.62), ("Drawing no.", "DWG-SP07.1", 0.38)],
        [("Contents", "Profile, plan, section at hold 6, tank capacities (STU-SP07.2)", 1.0)],
        [("Scale (A3)", "1:500 / 1:300", 0.3), ("Sheet", "1 of 1", 0.2), ("Date", "10 Dec 2026", 0.25),
         ("Rev.", "0", 0.25)],
        [("Ship and Ocean Systems Design 2026, IST", "Group 8", 1.0)]])
    out = os.path.join(HERE, "DWG-SP07.1_Tank_Plan")
    s.save(out)
    print(f"DT {dt['V']:.1f} m3 + FPT {fpt['V']:.1f} m3 = {dt['V'] + fpt['V']:.1f} m3 (SP07 FP {fp['V']:.1f} m3)")
    print("wrote " + out + ".dxf/.pdf/.png")


if __name__ == "__main__":
    main()
