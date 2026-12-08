"""review.py : the D-items that review the closed Baseline A, without changing it

T. Santos, L. Batista · Ship and Ocean Systems Design 2026 · project skeleton, Baseline A defaults

    python review.py        closes Baseline A (baseline_A.json, else X_A below) and prints the six reviews

    1. hull()        STU-D3.1, D8.1   the hull's hydrostatics against the values the design used; C_VP; LCF, BM_L,
                                      the moment to trim 1 cm and the tonnes per cm
                                      (Papanikolaou 2026, 2.18, Table 2.38)
    2. references    STU-D2.2, D5.1   Baseline A against the container-ship fits of Appendix A.3 (references.py)
    3. gz()          STU-D7.2         GZ to 10 deg at departure and arrival, wall-sided (stage4.gz_wall)
    4. tanks()       STU-D3.4         the tank volumes of the liquids at departure (deadweight.volumes)
    5. weights()     STU-D3.2         each weight item with its KG and LCG; LCG - LCB and the trim of each loading
                                      condition, reported only (stage4.positions, stage4.trim).
    6. electric      STU-D3.3         the load table, the supply and the gensets' fuel (electric.py).
Nothing here changes the ship or any number of main.py and optimize.py. Each function returns its values; report.py
writes them to results/ .
"""
import inputs as I
import main
import references
import stage4
from deadweight import volumes
import electric

X_A = dict(s_H=0.5, add_row=0, add_tier=1, n_bunker=1, LCB=-2.0)     # the D6 choice (decision i); used only when
                                                                        # baseline_A.json is missing
RHO = 1.030                                                # t/m3 of hull volume, as Stage 3 counts the displacement


# ==== 1. THE HULL AGAINST THE DESIGN (STU-D3.1, D8.1) ================================================================
def hull(r):
    """Returns (rows, more): rows of (quantity, the value the design used, where it comes from, the hull's value);
    more: the hull's own values; MCT 1 cm = RHO V GM_L / (100 L), GM_L = KB + BM_L - KG at departure."""
    s, hl, s4 = r["ship"], r["hull"], r["s4"]
    h, dep = hl["h"], s4["dep"]
    rows = [("displacement [t]", s["Delta"], "Stage 3: 1.030 C_B L B T", RHO * h["V"]),
            ("C_B", s["C_B"], "Stage 3 (Katsoulis)", h["CB"]),
            ("LCB [% L, + fwd]", s["LCB"], "the hull's LCB (x or input)", h["LCB"]),
            ("KB [m]", s4["KB_f"], "Schneekluth (Stage 4 check)", h["KB"]),
            ("BM [m]", s4["BM_f"], "Normand (Stage 4 check)", h["BM"]),
            ("KM [m], departure", dep["KG"] + dep["FS"] + I.GM_MIN, "needed: KG + FS + GM_MIN", dep["KM"])]
    more = dict(C_M=h["CM"], C_WP=h["CWP"], C_P=h["CP"], C_VP=h["CVP"], LCF=h["LCF"], BML=h["BML"],
                MCT=RHO * h["V"] * (h["KB"] + h["BML"] - dep["KG"]) / (100 * s["L"]), TPC=RHO * h["AWP"] / 100)
    return rows, more


def report_hull(rows, more, T):
    print(f"HULL (STU-D3.1, D8.1)  the hull of make_hull at T {T:.3f} m against the values the design used")
    print(f"         {'quantity':<20} {'design':>10}  {'from':<28} {'hull':>10} {'difference':>11}")
    for name, d, src, v in rows:
        fmt = ",.0f" if abs(d) >= 100 else ".3f"
        diff = f"{100 * (v / d - 1):+10.2f}%" if abs(d) > 1e-9 and "LCB" not in name else f"{v - d:+10.3f} "
        print(f"         {name:<20} {d:>10{fmt}}  {src:<28} {v:>10{fmt}} {diff}")
    print(f"         form: C_M {more['C_M']:.4f}, C_WP {more['C_WP']:.4f}, C_P {more['C_P']:.4f}, "
          f"C_VP {more['C_VP']:.4f};  LCF {more['LCF']:+.2f} % L, BM_L {more['BML']:.1f} m, "
          f"MCT 1 cm {more['MCT']:.0f} t m (departure), TPC {more['TPC']:.1f} t/cm")


# ==== 3. GZ TO 10 DEGREES (STU-D7.2) =================================================================================
def gz(r):
    """GZ at 0 to 10 deg in the two loading conditions that decide (Stage 4, with the ballast found)."""
    s, hl, s4 = r["ship"], r["hull"], r["s4"]
    return {name: stage4.gz_wall(s, hl, s4[k]) for name, k in (("departure", "dep"), ("arrival", "arr"))}


def report_gz(g, r):
    print("GZ (STU-D7.2)  wall-sided, GZ = sin(phi) (GM + BM tan(phi)^2 / 2), m; the full curve and the IS Code "
          "criteria (to 30-40 deg) are SP07")
    angles = [a for a, _ in g["departure"]["gz"]][::2]
    print(f"         {'condition':<10} {'GM':>6} " + " ".join(f"{a:>5}deg" for a in angles) + "   deck edge in at")
    for name, c in g.items():
        gm = r["s4"]["dep" if name == "departure" else "arr"]["GM"]
        vals = dict(c["gz"])
        print(f"         {name:<10} {gm:6.2f} " + " ".join(f"{vals[a]:8.3f}" for a in angles)
              + f"   {c['phi_deck']:.1f} deg" + ("" if c["ok"] else "  (the formula does not hold to 10 deg)"))


# ==== 4. TANK VOLUMES (STU-D3.4) =====================================================================================
def tanks(r):
    """The volumes of the liquids at departure (deadweight.volumes) and the LNG tank of lng_tank.py, m3."""
    s = r["ship"]
    v = volumes(s["gas_oil"], s["stores_items"], s.get("hfo", 0.0))   # G8: + the HFO back-up
    v["LNG (tank, lng_tank.py)"] = s["tank_m3"]
    return v


def report_tanks(v):
    print(f"TANKS (STU-D3.4)  volumes at departure, liquid / density x {1 + I.TANK_ALLOW:.2f} (98 % filling, ~2 % "
          f"structure, ASSUMED): " + ", ".join(f"{k} {m:,.0f} m3" for k, m in v.items()))


# ==== 5. WEIGHTS WITH THEIR CENTRES, AND THE TRIM (STU-D3.2) ========================================
CONDITIONS = (("departure", "dep"), ("arrival", "arr"),
              ("ballast departure", "bal_dep"), ("ballast arrival", "bal_arr"))


def weights(r):
    """The rows of the departure condition (name, W, KG, LCG) and the trim of the four conditions of Stage 4 (the two
    ballast conditions for information, as in Stage 4)."""
    s, hl, s4 = r["ship"], r["hull"], r["s4"]
    return dict(rows=s4["dep"]["rows"], trim={name: dict(stage4.trim(s, hl, s4[k]), c=s4[k]) for name, k in CONDITIONS})


def report_weights(w, L):
    print(f"WEIGHTS (STU-D3.2)  departure: each item, its KG and its LCG, m from the AP (L {L:.1f} m, midship "
          f"{L / 2:.1f} m)")
    for n, m, z, x in w["rows"]:
        if m:
            print(f"         {n:<28} {m:8,.0f} t   KG {z:6.2f}   LCG {x:6.1f}")
    print(f"         {'condition':<18} {'Delta':>7} {'T mean':>7} {'LCG':>7} {'LCB':>7} {'LCF':>7} {'MCT':>6} "
          f"{'trim':>7} {'T aft':>7} {'T fwd':>7}   (trim + by the stern; reported only)")
    for name, t in w["trim"].items():
        c = t["c"]
        print(f"         {name:<18} {c['Delta']:7.0f} {c['T']:7.3f} {c['LCG']:7.2f} {t['LCB']:7.2f} {t['LCF']:7.2f} "
              f"{t['MCT']:6.0f} {t['trim']:+7.3f} {t['T_A']:7.3f} {t['T_F']:7.3f}")


# ==== ALL FIVE ========================================================================================================
def run(r, ev):
    """The reviews of the closed candidate r = main.design(x) with ev = main.evaluate(r). + weights"""
    return dict(hull=hull(r), references=references.compare(r, ev), gz=gz(r), tanks=tanks(r), weights=weights(r))


def report(r, rv):
    report_hull(*rv["hull"], r["ship"]["T"])
    references.report(*rv["references"])
    report_gz(rv["gz"], r)
    report_tanks(rv["tanks"])
    report_weights(rv["weights"], r["ship"]["L"])
    s = r["ship"]                                          # review 6, the electric load (D3.3)
    electric.report(s["el"], s["P"] / I.ENGINE_LOAD, s["P_op"])


if __name__ == "__main__":
    import os
    import baseline                                        # Baseline A from the frozen file
    x = dict(baseline.load()["x"]) if os.path.exists(baseline.JSON_FILE) else X_A
    r = main.design(x)
    ev = main.evaluate(r)
    print(f"BASELINE A  x = {x}: {r['status']}, L {r['ship']['L']:.1f} m, B {r['ship']['B']:.2f} m, "
          f"T {r['ship']['T']:.3f} m, D {r['ship']['D']:.2f} m")
    report(r, run(r, ev))
