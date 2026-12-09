"""sp02_course_eedi.py : the attained EEDI of our ship with the engine rating of the course SP02 package (STU-SP02, D7.1)

The D6 program sizes the MCR without a design margin (sea margin 10 %, eta0 0.589). The course SP02 package
(program/specializations, my_design.py) adds the course's 5 % design margin and caps the propeller at D <= 0.70 T, so
its WinGD 5X62DF-S2.0 needs a larger SMCR. This script re-computes the EEDI (the program's own compliance.eedi, MARPOL
Annex VI Reg. 24) with each MCR, nothing else changed: the hull, V_ref method, fuels and P_AE rule are the program's.
Only the EEDI is re-computed: the CII, price and RFR would also move with the engine (not done here).

Run from this folder:  python sp02_course_eedi.py      (seconds)
"""
import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.join(HERE, "..", "program")
sys.path.insert(0, PROG)
os.chdir(PROG)

import baseline                         # noqa: E402  (the course reader of baseline_A.json, SHA-256 checked)
import compliance                       # noqa: E402
import main                             # noqa: E402

# the engine ratings compared (kW): the program's MCR is read from the design itself
CASES = [("SP02 package, my_design.py (design margin 5 %): WinGD 5X62DF-S2.0 at 108 rpm", 10450.0),
         ("SP02 package, sensitivity without the design margin: 106 rpm", 9900.0)]


def main_run():
    x = baseline.load()["x"]
    r = main.design(x)
    ev = main.evaluate(r)
    econ, comp = ev["econ"], ev["comp"]
    ship, hull, sm = r["ship"], r["hull"], comp["summer"]
    rows = [("D6 program (no design margin, eta0 0.589)", econ["bc"]["MCR"], comp["eedi"])]
    for label, mcr in CASES:
        e2 = copy.deepcopy(econ)
        e2["bc"]["MCR"] = mcr
        rows.append((label, mcr, compliance.eedi(ship, hull, sm, e2)))
    print(f"Ship x = {x}; DWT {sm['DWT']:,.0f} t; required EEDI {rows[0][2]['required']:.2f} g CO2/(t nm)")
    print(f"{'case':78s} {'MCR kW':>8s} {'P_ME kW':>8s} {'V_ref kn':>8s} {'attained':>9s} {'margin':>8s}  result")
    for label, mcr, e in rows:
        print(f"{label:78s} {mcr:8,.0f} {e['P_ME']:8,.0f} {e['V_ref']:8.2f} {e['attained']:9.2f} "
              f"{e['margin']:+8.1%}  {'PASS' if e['ok'] else 'FAIL'}")
    return rows


if __name__ == "__main__":
    main_run()
