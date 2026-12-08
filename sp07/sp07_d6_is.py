"""sp07_d6_is.py : the D6 choice again, with the IS Code check of SP07.6 as one more constraint (Group 8, Azores Express)

G8 (8 Dec 2026, decision i). Run from this folder:  python sp07_d6_is.py      (about 15 minutes)
Reads ../program/results/D6_candidates.csv (the D6 sweep, unchanged) and writes sp07_d6_is.csv and sp07_d6_is_output.txt.

WHY: SP07.6 found that the D6 ship (s_H 0.322, add_row 1, add_tier 0, n_bunker 2, LCB -4 %) fails IS Code 2008 Part A
2.2 and 2.3 in every loaded condition. Its depth is 11.33 m (4 hold tiers) with 5 tiers on deck: the deck edge goes under
at about 19 deg and GZ is negative at 30 deg. More ballast does not help: with every double-bottom and LOW wing pair full,
up to the freeboard draught, it still fails. The fix has to be in the hull, so D6 is chosen again with the IS check.

WITH h_DB = B/20 (course correction of 8 Dec 2026, program H_DB_SOLAS): the course rule alone moves to D 11.88 m,
1,412 TEU, which still fails (about 5,400 t of ballast); this check then picks x = (0.50, 0, 1, 1, -2 %), D 14.79 m.
The run takes about 45 minutes (each failing 11.9 m hull adds ballast pair by pair up to T_max); sp07_d6_is_screen.csv
holds the same screening done faster, four pairs at a time.

THE RULE: the same as optimize.choose (least MCR; MCRs within TIE_MCR tied, the most TEU then the least RFR; then for
that hull the bunkering interval with the least RFR), but only among the feasible candidates that also pass IS Code 2.2
and 2.3 in the four loaded conditions (HOM-D/A, LT-D/A of sp07_conditions), with the double-bottom and LOW wing ballast
that sp07_gz.ballast_for_is adds (full pairs from midship outwards, up to the freeboard draught T_max).
Candidates are checked in order of MCR; the search stops once the MCR is above the tie band of the first one that passes.
"""
import contextlib
import csv
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "program"))
os.chdir(os.path.join(HERE, "..", "program"))

import inputs as I                                          # noqa: E402
import sp07_tanks as TK                                     # noqa: E402
import sp07_conditions as C                                 # noqa: E402
import sp07_gz as GZ                                        # noqa: E402
from main import design                                     # noqa: E402
from optimize import hull_of                                # noqa: E402
from freeboard import freeboard                             # noqa: E402
from sp07_hull import Hull                                  # noqa: E402

LINES = []


def say(text=""):
    print(text, flush=True)
    LINES.append(text)


def is_check(x):
    """Closes x and runs IS Code 2.2 + 2.3 on HOM and LT (dep. and arr.) with the ballast they need.
    Returns a dict for the table."""
    out = dict(D=None, n_T=None, n_TD=None, hom=None, lt=None, ballast=None, T_mid=None, GM=None, ok=False, note="")
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = design(x, verbose=False)
            ship, hull = r["ship"], r["hull"]
            H = Hull(hull)
            rows, _ = TK.consumables(ship)
            need = {"MGO": rows[1]["volume_needed"], "HFO": rows[2]["volume_needed"], "LO": rows[3]["volume_needed"],
                    "FW": rows[4]["volume_needed"], "sludge": TK.SLUDGE_TANK, "sewage": rows[8]["volume_needed"],
                    "bilge": TK.BILGE_TANK}
            tk = TK.tanks(ship, hull, H, need)
            T_max = freeboard(ship["L"], ship["B"], ship["D"], ship["T"], ship["C_B"], hull["h"]["CWP"])["T_max"]
            out.update(D=ship["D"], n_T=ship["n_T"], n_TD=ship["n_TD"])
            res = []
            for mode in ("hom", "light"):
                cargo = C.containers(ship, hull, mode)[0]
                start = C.loaded_ballast(ship, hull, H, tk, rows, cargo)
                names, cs, asx, log = GZ.ballast_for_is(ship, hull, H, tk, rows, cargo, start, T_max)
                res.append((names is not None, log[-1][1], max(c["T_mid"] for c in cs), min(c["GM"] for c in cs)))
        out.update(hom=res[0][0], lt=res[1][0], ballast=max(q[1] for q in res), T_mid=max(q[2] for q in res),
                   GM=min(q[3] for q in res), ok=res[0][0] and res[1][0])
        if not out["ok"]:
            out["note"] = f"fails with {out['ballast']:.0f} t of ballast (T_mid {out['T_mid']:.2f} m, T_max {T_max:.2f} m)"
    except RuntimeError as e:                               # sp07_conditions: GM 0.30 m not reached with the DB full
        out["note"] = str(e)
    except ValueError as e:                                 # sp07_tanks: the tanks do not fit
        out["note"] = "tanks: " + str(e)
    return out


def main():
    path = os.path.join(HERE, "..", "program", "results", "D6_candidates.csv")
    rows = []
    for q in csv.DictReader(open(path)):
        if q["feasible"] == "True":
            x = dict(s_H=float(q["s_H"]), add_row=int(q["add_row"]), add_tier=int(q["add_tier"]),
                     n_bunker=int(q["n_bunker"]), LCB=float(q["LCB"]))
            rows.append(dict(x=x, MCR=float(q["MCR"]), RFR=float(q["RFR"]), TEU=int(q["TEU"])))
    rows.sort(key=lambda q: q["MCR"])
    say(f"D6 CHOICE WITH THE IS CODE CHECK (SP07.6): {len(rows)} feasible candidates of D6, checked by MCR")
    say(f"  {'s_H':>5} {'row':>3} {'tier':>4} {'N':>2} {'LCB':>5} {'MCR kW':>7} {'RFR':>7} {'TEU':>5} {'D m':>6} "
        f"{'hold':>4} {'deck':>4}  IS Code 2.2 + 2.3")
    checked, first = [], None
    for q in rows:
        if first and q["MCR"] > first["MCR"] * (1 + I.TIE_MCR):
            break
        q.update(is_check(q["x"]))
        checked.append(q)
        x = q["x"]
        verdict = (f"PASS with {q['ballast']:.0f} t ballast, GM >= {q['GM']:.2f} m" if q["ok"] else "FAIL: " + q["note"])
        say(f"  {x['s_H']:5.3f} {x['add_row']:3d} {x['add_tier']:4d} {x['n_bunker']:2d} {x['LCB']:5.1f} {q['MCR']:7.0f} "
            f"{q['RFR']:7.2f} {q['TEU']:5d} " + (f"{q['D']:6.2f} {q['n_T']:4d} {q['n_TD']:4d}" if q["D"] else
                                                 f"{'':6} {'':4} {'':4}") + f"  {verdict}")
        if q["ok"] and first is None:
            first = q
    if first is None:
        say("  no candidate passes")
        return
    tied = [q for q in checked if q["ok"] and q["MCR"] <= first["MCR"] * (1 + I.TIE_MCR)]
    light = max(tied, key=lambda q: (q["TEU"], -q["RFR"]))
    say(f"\n  least MCR that passes: {first['MCR']:.0f} kW; tied within {100 * I.TIE_MCR:.1f} %: {len(tied)}; "
        f"most TEU, then least RFR: s_H {light['x']['s_H']}, LCB {light['x']['LCB']} ({light['TEU']} TEU)")
    say("  the same hull with the other bunkering intervals:")
    same = [q for q in rows if hull_of(q["x"]) == hull_of(light["x"])]
    for q in same:
        if "ok" not in q:
            q.update(is_check(q["x"]))
            checked.append(q)
        say(f"    n_bunker {q['x']['n_bunker']}: MCR {q['MCR']:.0f} kW, RFR {q['RFR']:.2f} EUR/TEU, IS "
            + (f"PASS ({q['ballast']:.0f} t ballast)" if q["ok"] else "FAIL: " + q["note"]))
    best = min([q for q in same if q["ok"]], key=lambda q: q["RFR"])
    say(f"\n  CHOICE: x = {best['x']}  MCR {best['MCR']:.0f} kW, RFR {best['RFR']:.2f} EUR/TEU, {best['TEU']} TEU, "
        f"D {best['D']:.2f} m ({best['n_T']} tiers in the hold, {best['n_TD']} on deck)")
    with open(os.path.join(HERE, "sp07_d6_is.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["s_H", "add_row", "add_tier", "n_bunker", "LCB", "MCR", "RFR", "TEU", "D", "n_T", "n_TD", "HOM pass",
                    "LT pass", "ballast t", "T_mid max", "GM min", "IS pass", "note"])
        for q in checked:
            x = q["x"]
            w.writerow([x["s_H"], x["add_row"], x["add_tier"], x["n_bunker"], x["LCB"], round(q["MCR"]), round(q["RFR"], 2),
                        q["TEU"], q["D"] and round(q["D"], 3), q["n_T"], q["n_TD"], q["hom"], q["lt"],
                        q["ballast"] and round(q["ballast"]), q["T_mid"] and round(q["T_mid"], 2),
                        q["GM"] and round(q["GM"], 2), q["ok"], q["note"]])
    with open(os.path.join(HERE, "sp07_d6_is_output.txt"), "w") as f:
        f.write("\n".join(LINES) + "\n")
    print("wrote sp07_d6_is.csv, sp07_d6_is_output.txt")


if __name__ == "__main__":
    main()
