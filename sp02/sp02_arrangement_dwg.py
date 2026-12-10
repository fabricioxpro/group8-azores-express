"""sp02_arrangement_dwg.py : DWG-SP02.1 propulsion arrangement of the Azores Express, one A3 sheet (DXF, PDF, PNG).

G8 (10 Dec 2026). Run from this folder, after d8/d8_ship.py and the course SP02 package:   python sp02_arrangement_dwg.py
Writes DWG-SP02.1_Propulsion_Arrangement.dxf/.pdf/.png next to itself.

Geometry from d8/d8_layout.json (the GA: hull, propeller position and diameter, rudder, bulkheads, engine room); the
propeller, engine, shafts and rudder area from the course SP02 package results (program/specializations/results:
SP02_5_design.csv, SP02_8_shaft_rudder.csv, SP02_2_margins.csv), which ran our my_design.py. Positions of the
bearings, seals, shaft generator and steering gear along the shaft are Assumed (preliminary arrangement).
Drawing tools: d8/d8_sheet.py (Chady, D8).
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
D8 = os.path.join(HERE, "..", "d8")
RES = os.path.join(HERE, "..", "program", "specializations", "results")
sys.path.insert(0, D8)
from d8_sheet import Sheet, View                            # noqa: E402

A = json.load(open(os.path.join(D8, "d8_layout.json")))
L, B, D, T = A["L"], A["B"], A["D"], A["T"]
PR = A["prop"]


def kv(name, col="value"):
    with open(os.path.join(RES, name), newline="", encoding="utf-8") as f:
        return {r["quantity"]: r[col] for r in csv.DictReader(f)}


DES = kv("SP02_5_design.csv")
SR = kv("SP02_8_shaft_rudder.csv")
MG = kv("SP02_2_margins.csv")

Dp = float(DES["propeller diameter"])
R = Dp / 2
xp, zp = PR["x"], PR["z"]
d_prop = float(SR["propeller shaft, least diameter"]) / 1000.0
d_int = float(SR["intermediate shaft, least diameter"]) / 1000.0
A_rud_req = float(SR["rudder area, DNV guide"])
P_PTO = float(DES["PTO shaft power at sea (Baseline A (electric.py))"])
P_PTI = float(DES["PTI shaft power from the gensets"])

# ---- the arrangement (ship metres, x from the AP, z above the keel) ---------------------------------------------------
X_APB = 4.0                       # aft peak bulkhead (GA)
X_ERF = A["x0"]                   # engine room forward bulkhead (21.6 m)
ME = dict(xa=9.0, xf=17.0, za=A["h_DB"] + 0.6, zb=11.5)          # main engine outline as on the GA (Assumed size)
HUB_L, HUB_D = 1.2, 0.18 * Dp     # boss length and diameter (Assumed: hub/D 0.18, a usual FPP value)
X_COUPLING = 7.0                  # propeller shaft / intermediate shaft flange (Assumed)
X_INT_BRG = 7.8                   # intermediate bearing (Assumed)
SG = dict(xa=5.2, xf=6.6)         # shaft generator / motor on the propeller shaft in the ER (Assumed position)
RUD = dict(xa=-2.3, xf=1.2, zb=0.5)                               # rudder blade, as on the GA
z_counter = min(p[1] for p in A["lines"]["bottom"] if -0.05 <= p[0] <= 1.25)
RUD["zt"] = z_counter - 0.2
A_rud = (RUD["xf"] - RUD["xa"]) * (RUD["zt"] - RUD["zb"])
Z_STEER = A["z_steer"]
z_hull_tip = min(p[1] for p in A["lines"]["bottom"] if xp - 0.4 <= p[0] <= xp + 0.4)
tip_clear = z_hull_tip - (zp + R)
lead_clear = (xp - 0.35) - RUD["xf"]
BOT = sorted(A["lines"]["bottom"])


def z_at(x):
    return min(BOT, key=lambda p: abs(p[0] - x))[1]


X_SKEG = min(p[0] for p in BOT if p[0] > 0 and p[1] < 3.0)       # aft end of the skeg (the hull below the shaft)
X_ST_FWD = 6.2                    # forward stern-tube seal, in the engine room (Assumed)
X_TT = min(p[0] for p in BOT if p[1] <= 0.25)                   # tank top drawn where the bottom is flat
T_A_BAL = 7.35                    # ballast departure T_A (SP07, BAL-D)


def blade(v):
    v.line([(xp, zp - R), (xp + 0.35, zp - R * 0.4), (xp + 0.35, zp + R * 0.4), (xp, zp + R), (xp - 0.35, zp + R * 0.4),
            (xp - 0.35, zp - R * 0.4)], "STRUCTURE", closed=True)
    v.rect(xp - HUB_L / 2, zp - HUB_D / 2, xp + HUB_L / 2, zp + HUB_D / 2, "STRUCTURE")
    v.line([(xp - HUB_L / 2, zp - HUB_D / 2), (xp - HUB_L / 2 - 0.5, zp), (xp - HUB_L / 2, zp + HUB_D / 2)],
           "STRUCTURE")                                              # cone


def profile(s):
    v = View(s, origin=(80.0, 115.0), scale=125, axes="xz")
    v.title(-6.0, 17.3, "STERN PROFILE ON THE CENTRELINE")
    stern = [p for p in A["lines"]["profile"] if p[0] <= X_ERF + 1.5 and p[1] <= D + 0.01]
    # outline of the stern: deck from the transom to the ER forward bulkhead, then down and back along the bottom
    bottom = sorted([p for p in A["lines"]["bottom"] if p[0] <= X_ERF + 1.5])
    transom = sorted([p for p in stern if p[0] < -4.0], key=lambda p: -p[1])
    v.line([(X_ERF + 1.5, D), (transom[0][0], D)] + transom + [bottom[0]], "HULL")
    v.line(bottom, "HULL")
    v.line([(X_ERF + 1.5, 0.0), (X_ERF + 1.5, D)], "CENTRELINE")
    v.text(X_ERF + 1.8, D / 2, "cut", 1.4, "ML")
    # structure
    v.line([(X_APB, z_at(X_APB)), (X_APB, D)], "BHD_WT")
    v.line([(X_ERF, 0.0), (X_ERF, D)], "BHD_WT")
    v.line([(X_TT, A["h_DB"]), (X_ERF, A["h_DB"])], "STRUCTURE")
    v.text(16.0, A["h_DB"] - 0.6, "tank top", 1.2)
    v.line([(-4.7, Z_STEER), (X_APB, Z_STEER)], "STRUCTURE")
    v.text(-0.5, Z_STEER + 2.6, "steering flat", 1.4)
    v.text(X_APB + 0.2, D - 0.8, "aft peak bhd", 1.3, "ML")
    v.text(X_ERF - 0.2, D - 0.8, "ER fwd bhd", 1.3, "MR")
    v.text(18.5, D - 2.0, "ENGINE ROOM", 1.8)
    # waterlines
    for z, lab in ((T, f"DWL {T:.2f}"), (T_A_BAL, f"ballast T_A {T_A_BAL:.2f}")):
        v.line([(-6.0, z), (X_ERF + 1.5, z)], "WATERLINE")
        v.text(-6.2, z, lab, 1.3, "MR")
    # propeller, shaft line, engine
    blade(v)
    v.line([(xp - 1.0, zp), (ME["xf"] + 1.0, zp)], "CENTRELINE")
    v.rect(xp + HUB_L / 2, zp - d_prop / 2, X_COUPLING, zp + d_prop / 2, "LINES")          # propeller shaft
    v.rect(X_COUPLING, zp - d_int / 2, ME["xa"], zp + d_int / 2, "LINES")              # intermediate shaft
    v.rect(X_SKEG, zp - 0.55, X_ST_FWD, zp + 0.55, "STRUCTURE")                     # stern tube in the skeg
    v.rect(X_COUPLING - 0.06, zp - 0.45, X_COUPLING + 0.06, zp + 0.45, "LINES")        # flange
    v.rect(X_INT_BRG - 0.35, zp - 0.5, X_INT_BRG + 0.35, zp - d_int / 2, "MACHINERY")  # intermediate bearing
    v.rect(SG["xa"], zp - 1.2, SG["xf"], zp + 1.2, "MACHINERY")                       # shaft generator / motor
    v.rect(ME["xa"], ME["za"], ME["xf"], ME["zb"], "MACHINERY")
    v.rect(ME["xa"], ME["za"], ME["xa"] + 0.9, zp + 1.0, "MACHINERY")                 # thrust bearing (integral)
    # rudder and steering gear
    v.rect(RUD["xa"], RUD["zb"], RUD["xf"], RUD["zt"], "STRUCTURE")
    v.line([(0.0, RUD["zb"] - 0.2), (0.0, Z_STEER + 0.4)], "CENTRELINE")
    v.rect(-0.18, RUD["zt"], 0.18, Z_STEER, "STRUCTURE")                              # rudder stock
    v.rect(-1.0, Z_STEER, 1.0, Z_STEER + 1.6, "MACHINERY")                             # steering gear
    # balloon numbers
    tags = [(1, (xp, zp + R - 0.6), (xp + 0.4, 9.5)),
            (2, (xp + HUB_L / 2 + 0.3, zp + d_prop / 2), (4.6, 9.8)),
            (3, ((X_SKEG + X_ST_FWD) / 2, zp + 0.55), (4.9, 8.2)),
            (4, ((X_COUPLING + ME["xa"]) / 2, zp + d_int / 2), (8.0, 7.6)),
            (5, (X_INT_BRG, zp - 0.5), (8.6, -1.6)),
            (6, ((SG["xa"] + SG["xf"]) / 2, zp + 1.2), (5.9, 6.4)),
            (7, (13.0, ME["zb"]), (13.0, 13.0)),
            (8, (RUD["xa"] + 0.5, 2.0), (-4.3, 0.6)),
            (9, (0.6, Z_STEER + 1.6), (1.6, 11.6))]
    for n, to, at in tags:
        v.label(at[0], at[1], "", to=to)
        v.circle(at[0], at[1], 0.45, "DIM")
        v.text(at[0], at[1], str(n), 1.5)
    v.text(13.0, 9.6, "WinGD 5X62DF-S2.0", 1.6)
    v.text(13.0, 8.6, f"{float(DES['engine rating, diesel mode (MCR)']):,.0f} kW at 108 rpm", 1.4)
    # dimensions
    v.vdim(zp - R, zp + R, at=xp + 3.2, ref=xp, text=f"D = {Dp:.2f}")
    v.vdim(zp + R, z_hull_tip, at=xp + 1.6, ref=xp, text=f"{tip_clear:.2f}")
    v.vdim(0.0, zp, at=-5.6, ref=xp - 1.0, text=f"{zp:.2f}")
    v.hdim(RUD["xf"], xp - 0.35, at=-0.9, ref=RUD["zb"], text=f"{lead_clear:.2f}")
    v.hdim(RUD["xa"], RUD["xf"], at=-2.2, ref=RUD["zb"], text=f"{RUD['xf'] - RUD['xa']:.2f}")
    v.vdim(RUD["zb"], RUD["zt"], at=RUD["xa"] - 0.7, ref=RUD["xa"], text=f"{RUD['zt'] - RUD['zb']:.2f}")
    v.hdim(0.0, xp, at=-3.4, ref=0.0, text=f"{xp:.2f}")
    v.hdim(xp, X_APB, at=-3.4, ref=0.0, text=f"{X_APB - xp:.2f}")
    v.hdim(X_APB, ME["xa"], at=-3.4, ref=0.0, text=f"{ME['xa'] - X_APB:.2f}")
    v.hdim(ME["xa"], X_ERF, at=-3.4, ref=0.0, text=f"{X_ERF - ME['xa']:.2f}")
    v.text(0.0, -4.6, "AP", 1.4)
    return v


def disc(s):
    """Propeller disc and rudder seen from aft, 1:100."""
    v = View(s, origin=(340.0, 150.0), scale=125, axes="yz")
    v.title(-7.0, 12.6, "FROM AFT")
    sec = [(y, z) for y, z in A["lines"]["section"]]
    v.circle(0.0, zp, R, "STRUCTURE")
    v.circle(0.0, zp, HUB_D / 2, "STRUCTURE")
    v.line([(-4.0, z_hull_tip), (4.0, z_hull_tip)], "HULL")
    v.text(4.2, z_hull_tip - 0.6, "hull above the propeller", 1.3, "ML")
    v.line([(-6.0, 0.0), (6.0, 0.0)], "HULL")
    v.text(5.0, -0.8, "base line", 1.3)
    v.line([(-6.0, T), (6.0, T)], "WATERLINE")
    v.text(6.2, T, "DWL", 1.3, "ML")
    v.line([(0.0, -0.5), (0.0, 11.0)], "CENTRELINE")
    v.rect(-0.35, RUD["zb"], 0.35, RUD["zt"], "HIDDEN")
    v.hdim(-R, R, at=-1.5, ref=zp, text=f"{Dp:.2f}")
    return v


def tables(s):
    eq = [["No.", "Item", "Type and size", "Basis"],
          ["1", "Propeller, FPP", f"Wageningen B, Z 4, D {Dp:.2f} m, P/D {float(DES['pitch ratio P/D (design)']):.2f}, "
           f"AE/A0 {float(DES['blade area AE/A0']):.2f}; NiAl bronze", "SP02 package; material Assumed"],
          ["2", "Propeller shaft", f"least d {d_prop * 1000:.0f} mm, sigma_B 600 N/mm²", "IACS UR M68.4, k 1.22"],
          ["3", "Stern tube", f"in the skeg, x {X_SKEG:.1f}-{X_ST_FWD:.1f} m; oil lubricated, white-metal bearing, aft and fwd lip seals", "Assumed"],
          ["4", "Intermediate shaft", f"least d {d_int * 1000:.0f} mm", "IACS UR M68.4, k 1.0"],
          ["5", "Intermediate bearing", "plain, oil bath, one", "Assumed"],
          ["6", "Shaft generator/motor", f"PTO {P_PTO:,.0f} kW at sea, PTI {P_PTI:,.0f} kW, converter",
           "Key decision 5; SP02.7"],
          ["7", "Main engine", "WinGD 5X62DF-S2.0, 5 cyl, SMCR 10,450 kW at 108 rpm, direct drive, integral thrust bearing",
           "my_design.py; wingd.com"],
          ["8", "Rudder", f"semi-balanced, {A_rud:.1f} m² drawn (DNV guide {A_rud_req:.1f} m²), balance "
           f"{RUD['xf'] / (RUD['xf'] - RUD['xa']):.0%}", "SP02 package; GA"],
          ["9", "Steering gear", "rotary vane, on the steering flat", "Assumed"]]
    s.text(20.0, 74.5, "EQUIPMENT", 2.0, "BL")
    s.table(20.0, 72.0, eq, [8.0, 30.0, 118.0, 38.0], h=1.6, row_h=3.6, right=())
    cl = [["Clearance", "Value", "Note"],
          ["Tip to hull above", f"{tip_clear:.2f} m = {tip_clear / Dp:.2f} D", "low; class guidance about 0.2 D"],
          ["Tip to base line", f"{zp - R:.2f} m", ""],
          ["Propeller to rudder leading edge", f"{lead_clear:.2f} m = {lead_clear / Dp:.2f} D", ""],
          ["Tip immersion, ballast T_A 7.35 m", f"{T_A_BAL - (zp + R):.2f} m = {(T_A_BAL - zp - R) / Dp:.2f} D",
           "SP07 BAL-D"],
          ["Tip immersion, design draught", f"{T - (zp + R):.2f} m", ""]]
    s.text(276.0, 124.5, "CLEARANCES", 2.0, "BL")
    s.table(276.0, 122.0, cl, [48.0, 32.0, 54.0], h=1.6, row_h=3.6, right=())
    notes = ["Dimensions in metres. x from the AP, z above the keel.",
             "Shaft diameters: least values of IACS UR M68.4 at MCR; bearings,",
             "flange and shaft-generator positions Assumed (preliminary sizing).",
             "Main engine outline as on the GA (DWG-D8.1), To be checked with WinGD."]
    for i, n in enumerate(notes):
        s.text(276.0, 93.0 - i * 3.2, n, 1.5, "BL")


def main():
    s = Sheet("A3")
    profile(s)
    disc(s)
    tables(s)
    s.title_block(250.0, 10.0, 160.0, [
        [("Ship", "AZORES EXPRESS   1,401 TEU dual-fuel LNG container feeder", 1.0)],
        [("Drawing", "PROPULSION ARRANGEMENT", 0.62), ("Drawing no.", "DWG-SP02.1", 0.38)],
        [("Contents", "Propeller, shaft line (preliminary sizing), rudder, equipment", 1.0)],
        [("Scale (A3)", "1:125", 0.3), ("Sheet", "1 of 1", 0.2), ("Date", "10 Dec 2026", 0.25), ("Rev.", "0", 0.25)],
        [("Ship and Ocean Systems Design 2026, IST", "Group 8", 1.0)]])
    out = os.path.join(HERE, "DWG-SP02.1_Propulsion_Arrangement")
    s.save(out)
    print(f"rudder {A_rud:.1f} m2 (need {A_rud_req:.1f}); tip clearance {tip_clear:.2f} m; lead {lead_clear:.2f} m")
    print("wrote " + out + ".dxf/.pdf/.png")


if __name__ == "__main__":
    main()
