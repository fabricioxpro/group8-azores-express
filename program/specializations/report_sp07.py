"""report_sp07.py : rebuilds the whole SP07 report automatically, for YOUR ship

    python specializations/report_sp07.py          about 2 min
    python specializations/report_sp07.py --quick  no Word file: the tables, the figures and the verdict only

It does, in one go and with no choice to make:
  1. takes your ship: the design variables of MY_X in specializations/my_ship.py (the same file the Ship Plug
     reads), or, if MY_X is None, the ship your program closes from your baseline file and your inputs.py;
  2. runs SP07 (tanks, the six loading conditions, ballast plan, strength, GZ and the IS Code, ballast water);
  3. writes specializations/results/SP07_*.csv, fig_SP07_*.png and D9_SP07_draft.docx (the same files as
     sp07_stability.py: the calculation is the same function, only the ship is now yours);
  4. prints one verdict table and writes it to results/SP07_verdict.txt, with the ship, the date and the inputs
     that are ASSUMED, so that each report says which ship it belongs to.

Run it again after ANY change in inputs.py, my_ship.py or an assumed value: the report is redone from scratch.
(The file is not called report.py on purpose: your program already has a report.py that the Word drafts import.)
"""
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))


def your_ship():
    """Closes MY_X (if given) and puts the ship where common.ship_A() finds it. Returns the label of the ship."""
    import common
    try:
        import my_ship
        mx = my_ship.MY_X
    except ImportError:
        mx = None
    if not mx:
        A, r = common.ship_A()
        return "the ship of the program folder", dict(A["x"])
    import main as M
    r = M.design(dict(mx))
    if r is None or r["status"] == "REJECTED":
        raise SystemExit("my_ship.py: this ship does not close (rejected by the program): change MY_X")
    r["ev"] = M.evaluate(r)
    common._CACHE["A"] = (None, r)
    return "MY_X of my_ship.py", dict(mx)


def verdict(out, where, x):
    s = out["r"]["ship"]
    st = out["st"]
    L = [f"SP07 report, {datetime.datetime.now():%Y-%m-%d %H:%M}",
         f"ship: {where}  " + ", ".join(f"{k} {v}" for k, v in x.items()),
         f"      L {s['L']:.1f} m, B {s['B']:.2f} m, D {s['D']:.2f} m",
         "",
         f"{'cond.':<6}{'Delta t':>9}{'T_A m':>7}{'T_F m':>7}{'trim m':>8}{'GM_f m':>8}{'GM_req m':>9}"
         f"{'ballast t':>10}   result"]
    ok_all = True
    for c in st["res"]:
        e = c["eq"]
        bad = list(c["fails"])
        if "is" in c:
            bad += [g[0] for g in c["is"]["general"] if not g[4]]
            if not c["is"]["weather"]["ok"]:
                bad.append("weather criterion")
        ok_all &= not bad
        L.append(f"{c['key']:<6}{c['Delta']:9.0f}{e['T_A']:7.2f}{e['T_F']:7.2f}{e['trim']:8.2f}{c['GM_f']:8.2f}"
                 f"{c.get('GM_req', 0.0):9.2f}{c['ballast_t']:10.0f}   " + ("all met" if not bad else "NOT met: " + "; ".join(bad)))
    n_heel = [p for p in out["port"] if not p[3]]
    b = out["bwm"]
    pump = ("" if b["flow_inst"] >= b["flow_need"] else
            "  <- BELOW the need: the ballast cannot be changed within the shortest port stay")
    L += ["",
          "heel in port: " + ("all conditions within the limit" if not n_heel else "over the limit in " + ", ".join(p[0] for p in n_heel)),
          f"ballast water: pumps needed {out['bwm']['flow_need']:.0f} m3/h, installed {out['bwm']['flow_inst']:.0f} m3/h" + pump,
          "", "OVERALL: " + ("every check met" if ok_all else "some checks are NOT met (see above): discuss them in the report"),
          "", "Assumed inputs (replace them with your own values and run again): results/SP07_assumed.csv"]
    return "\n".join(L)


def main():
    quick = "--quick" in sys.argv
    import sp07_stability as S
    where, x = your_ship()
    print(f"SP07 report for {where}")
    out = S.run()
    out["a"].show()
    files = S.write(out)
    text = verdict(out, where, x)
    path = None if quick else S.report(out)
    import common
    with open(os.path.join(common.OUT, "SP07_verdict.txt"), "w", encoding="utf8") as f:
        f.write(text + "\n")
    print("\n" + text + "\n")
    print(f"WRITTEN  {len(files)} tables, the figures, SP07_verdict.txt" + ("" if quick else f" and {os.path.relpath(path)}"))


if __name__ == "__main__":
    main()
