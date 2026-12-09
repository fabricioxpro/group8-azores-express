"""a2: IS Code 2.2 + 2.3 screening of the feasible candidates of a1, in order of MCR (fast version of sp07_d6_is.py).

    python a2_is_screen.py [max MCR kW] [k/n]        e.g. python a2_is_screen.py 9745     (about 15 min)
Ballast is added four double-bottom or LOW wing pairs at a time (an upper bound of the ballast needed), up to T_max.
Reads out/D6_candidates_solas.csv, writes out/is_screen_<k>.csv. The exact search of one ship: a3_is_check_one.py.
"""
import csv, os, sys
import _setup as S
import sp07_conditions as C, sp07_gz as GZ

mcr_max = float(sys.argv[1]) if len(sys.argv) > 1 else 9745.0
k, n = map(int, sys.argv[2].split("/")) if len(sys.argv) > 2 else (0, 1)
S.set_double_bottom(True)


def fast(ship, hull, H, tk, rows, cargo, start, T_max, stride=4):
    L = ship["L"]; pairs = C.pair_names(tk)
    mid = lambda p: abs(next(t["x"] for t in tk if t["name"] == pairs[p][0]) - L / 2)
    order = sorted([p for p in pairs if p.startswith("DB")], key=mid) + sorted([p for p in pairs if p.startswith("LOW")], key=mid)
    order = [p for p in order if pairs[p][0] not in start]
    names = list(start); W = 0.0; cs = []
    for j in [0] + list(range(stride, len(order), stride)) + [len(order)]:
        nm = names + [x for p in order[:j] for x in pairs[p]]
        cs = [C.solve(tag, C.lightship(ship, hull) + cargo + C.consumable_items(ship, hull, tk, rows, s_) + C.ballast_items(tk, nm), H, L)
              for tag, s_ in (("D", 1.0), ("A", S.I.ARRIVAL))]
        asx = [GZ.assess(ship, hull, H, c, True) for c in cs]
        W = sum(t["mass"] for t in tk if t["name"] in nm)
        if max(c["T_mid"] for c in cs) > T_max:
            return False, W, cs
        if all(a["ok"] for a in asx):
            return True, W, cs
    return False, W, cs


cand = [r for r in csv.DictReader(open(os.path.join(S.OUT, "D6_candidates_solas.csv"))) if r["feasible"] == "True" and float(r["MCR"]) <= mcr_max]
cand.sort(key=lambda r: float(r["MCR"]))
with open(os.path.join(S.OUT, f"is_screen_{k}.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["s_H", "add_row", "add_tier", "n_bunker", "LCB", "MCR", "RFR", "TEU", "D", "n_TD", "HOM pass", "HOM ballast t", "LT pass", "LT ballast t", "note"])
    for r in cand[k::n]:
        x = S.parse_x(",".join(r[c] for c in ("s_H", "add_row", "add_tier", "n_bunker", "LCB")))
        res, note = [], ""
        try:
            d = S.quiet(S.design, x); ship, hull = d["ship"], d["hull"]
            H, tk, rows, T_max = S.quiet(S.build_conditions, ship, hull)
            for mode in ("hom", "light"):
                cargo = C.containers(ship, hull, mode)[0]
                start = S.quiet(C.loaded_ballast, ship, hull, H, tk, rows, cargo)
                ok, Wb, cs = S.quiet(fast, ship, hull, H, tk, rows, cargo, start, T_max)
                res += [ok, round(Wb)]
        except Exception as e:
            note = str(e)[:70]; res = ["", "", "", ""]
        w.writerow([x["s_H"], x["add_row"], x["add_tier"], x["n_bunker"], x["LCB"], round(float(r["MCR"])), round(float(r["RFR"]), 2), r["TEU"], r["D"], r["n_TD"]] + res + [note])
        f.flush()
        print(x, res, note, flush=True)
