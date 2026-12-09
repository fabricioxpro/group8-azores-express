"""a1: the D6 sweep (640 candidates) with the double bottom at B/20, quick version of the sweep inside report.py.

    python a1_sweep_solas.py            whole grid, one process (about 20 min)
    python a1_sweep_solas.py 0/2        half of the grid (run 1/2 in a second terminal, then: python a1_sweep_solas.py --merge)
Writes out/sweep_<k>.jsonl and, with --merge, out/D6_candidates_solas.csv (the input of a2).
Set inputs.LS_CALIB = 1.12 before running to get the light-ship sensitivity of the validation note.
"""
import csv, glob, json, os, sys
import _setup as S
import economics, optimize

if "--merge" in sys.argv:
    rows = [json.loads(l) for f in sorted(glob.glob(os.path.join(S.OUT, "sweep_*.jsonl"))) for l in open(f)]
    with open(os.path.join(S.OUT, "D6_candidates_solas.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["s_H", "add_row", "add_tier", "n_bunker", "LCB", "feasible", "MCR", "RFR", "TEU", "L", "B", "D", "T", "n_T", "n_TD", "h_DB", "failed"])
        for r in rows:
            x, s = r["x"], r.get("ship") or {}
            w.writerow([x["s_H"], x["add_row"], x["add_tier"], x["n_bunker"], x["LCB"], r["feasible"], r.get("MCR", ""), r.get("RFR", ""),
                        r.get("TEU", ""), s.get("L", ""), s.get("B", ""), s.get("D", ""), s.get("T", ""), s.get("n_T", ""), s.get("n_TD", ""),
                        r.get("h_DB", ""), " ".join(r.get("failed", []) or [])])
    print(f"{len(rows)} candidates, {sum(r['feasible'] for r in rows)} feasible -> out/D6_candidates_solas.csv")
    sys.exit()

k, n = map(int, sys.argv[1].split("/")) if len(sys.argv) > 1 else (0, 1)
S.set_double_bottom(True)
wk = economics.speed_for_week()
with open(os.path.join(S.OUT, f"sweep_{k}.jsonl"), "w") as out:
    for i, x in enumerate(optimize.grid()[k::n]):
        try:
            r = S.quiet(S.design, x)
            ev = S.quiet(S.evaluate, r, wk) if r is not None and r["status"] != "REJECTED" else None
            q = S.quiet(optimize.row, x, r, ev)
        except Exception as e:                       # a candidate that does not close
            q = dict(x=x, feasible=False, failed=[str(e)[:60]])
        q = {kk: (vv if isinstance(vv, (int, float, str, bool, dict, list, type(None))) else str(vv)) for kk, vv in q.items()}
        q["h_DB"] = S.I.h_DB
        out.write(json.dumps(q, default=str) + "\n"); out.flush()
        if i % 20 == 0:
            print(f"{i} done", flush=True)
