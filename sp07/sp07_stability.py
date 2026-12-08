"""sp07_stability.py : SP07 Preliminary Stability Calculation, Group 8 Azores Express (STU-SP07.1 to SP07.7)

G8 (7 Dec 2026). Runs every SP07 module on the D6 ship (x = s_H 0.344 since 8 Dec h_DB = B/20; was 0.322, add_row 1, add_tier 0, n_bunker 2, LCB -4 %)
and writes sp07_output.txt (all printouts), the CSVs and the figures next to itself. About 2 minutes (most of it the
deck-cargo limit of SP07.6). Run from this folder:  python sp07_stability.py

    sp07_hull.py        the hull calculations: trimmed and heeled hydrostatics, free trim, KN / GZ (stage 1)
    sp07_check_hull.py  their checks against the course program (make_hull, Stage 4)
    sp07_tanks.py       SP07.1 consumables, SP07.2 tanks and the tank and capacity plan (stage 2)
    sp07_conditions.py  SP07.3 loading conditions, SP07.4 ballast plan (stage 3)
    sp07_strength.py    SP07.5 still-water shear force and bending moment (stage 4)
    sp07_gz.py          SP07.6 GZ curves, IS Code 2008 Part A 2.2 and 2.3, deck-cargo limit (stage 5)
    sp07_bwm.py         SP07.7 BWM Convention D-2, treatment system, ballast pumps (stage 6)
Group 8 decisions used (Key decisions, 7 Dec 2026): (a) T_A >= 6.5 m in ballast; (b) light containers 8.07 t/TEU in
every slot; (c) S11A wave loads + S11 W_min; (d) hull to the deck, ER vent for phi_f; (e) D-2 UV fitted;
(f) consumables for 2.3 round voyages; (g) seagoing ballast without the hold 1 wings; (h) keep the D6 ship, report the
IS Code failure and the deck-cargo limit. No file of the course program (../program) is changed.
"""
import contextlib
import io
import os
import runpy
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MODULES = ["sp07_check_hull.py", "sp07_tanks.py", "sp07_conditions.py", "sp07_strength.py", "sp07_gz.py",
           "sp07_bwm.py"]


def main():
    out = io.StringIO()
    t0 = time.time()
    for m in MODULES:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            runpy.run_path(os.path.join(HERE, m), run_name="__main__")
        text = "\n".join(l for l in buf.getvalue().splitlines() if not l.lstrip().startswith("s_H"))
        out.write(f"\n{'=' * 118}\n{m}\n{'=' * 118}\n{text}\n")
        print(f"{m:<22} done ({time.time() - t0:5.0f} s)", file=sys.stderr)
    with open(os.path.join(HERE, "sp07_output.txt"), "w") as f:
        f.write("SP07 Preliminary Stability Calculation, Group 8 Azores Express (sp07_stability.py)\n" + out.getvalue())
    print("wrote sp07_output.txt", file=sys.stderr)


if __name__ == "__main__":
    main()
