"""d2_bounds.py : the D2 regression bounds as constraints of the D6 sweep (Group 8, STU-D2.2 / STU-D6.1)

G8 (7 Dec 2026). Not a course file. The second D6 run of the Group 8 decision of 7 Dec 2026 keeps the main
dimensions inside the 95 % prediction intervals of our own D2 reference ships (Papanikolaou App. A.3: a power law
fitted by least squares on the logarithms, then the prediction interval of one new ship). The fits are made here from
../d2/d2_reference_ships.csv with the same method as d2/d2_regressions.py, so they reproduce the D2 tab.

    LOA  vs TEU  at N_TEU (1,300)            LOA of the candidate = L / LPP_LOA (L is between perpendiculars)
    B    vs TEU  at N_TEU
    D    vs DWT  at the D2 target DWT0 = N_TEU x t_per_TEU / 0.75 (17,333 t, the D2 first estimate)

D is a function of DWT in D2 (there is no D-TEU fit). It is taken at the D2 target DWT0, not at the candidate's
deadweight: the D2 ships' DWT is their summer (scantling) deadweight, while the course builds DWT up item by item at
the design draught (about 13,300 t), so the two are not the same quantity. T is not bounded, for the same reason:
the summer draught of the reference ships (8.1-10.5 m) is a loading result, and the draught is already limited by the
ports (PORT_T_MAX) and by the load line.

    from d2_bounds import BOUNDS, margin
    BOUNDS -> {"LOA": (lo, mid, hi), "B": (...), "D": (...)}   m
    margin(ship) -> the smallest margin of the three, as a share of the band width (>= 0: inside)
"""
import csv
import os
from math import exp, log, sqrt

import inputs as I

CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "d2", "d2_reference_ships.csv")
LPP_LOA = 0.955          # G8 Lpp / LOA, mean of the 5 D2 ships with both (range 0.939-0.981) (ASSUMED, as in D2)
PAYLOAD_SHARE = 0.75     # G8 D2 first estimate: DWT0 = cargo / 0.75 (Kristensen, Papanikolaou Fig. A.49)

# Student t, two-sided 95 %, by degrees of freedom (no scipy needed)
T975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
        11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086}


def _column(rows, k):
    return [float(r[k]) if r.get(k) not in (None, "") else None for r in rows]


def _fit(xs, ys, x0):
    """Power law y = a x^b by least squares on logs; returns (estimate, lower, upper) of the 95 % prediction interval
    for one new ship at x0 (d2_regressions.powerfit, the same formula)."""
    pts = [(log(x), log(y)) for x, y in zip(xs, ys) if x and y]
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    b = sum((p[0] - mx) * (p[1] - my) for p in pts) / sxx
    lna = my - b * mx
    s = sqrt(sum((p[1] - lna - b * p[0]) ** 2 for p in pts) / (n - 2))
    half = T975[n - 2] * s * sqrt(1 + 1 / n + (log(x0) - mx) ** 2 / sxx)
    mid = lna + b * log(x0)
    xmin, xmax = min(exp(p[0]) for p in pts), max(exp(p[0]) for p in pts)
    assert xmin <= x0 <= xmax, f"x0 {x0} outside the D2 data range {xmin}-{xmax} (no extrapolation)"
    return exp(mid - half), exp(mid), exp(mid + half)


def bounds():
    with open(CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    teu, dwt = _column(rows, "TEU"), _column(rows, "DWT")
    dwt0 = I.N_TEU * I.t_per_TEU / PAYLOAD_SHARE
    return {"LOA": _fit(teu, _column(rows, "LOA"), I.N_TEU),
            "B": _fit(teu, _column(rows, "B"), I.N_TEU),
            "D": _fit(dwt, _column(rows, "D"), dwt0)}


BOUNDS = bounds()


def values(ship):
    """The candidate's dimensions as D2 measures them."""
    return {"LOA": ship["L"] / LPP_LOA, "B": ship["B"], "D": ship["D"]}


def margin(ship):
    """The smallest distance inside the bands, as a share of the band width (negative: outside)."""
    v = values(ship)
    return min(min(v[k] - lo, hi - v[k]) / (hi - lo) for k, (lo, mid, hi) in BOUNDS.items())


if __name__ == "__main__":
    for k, (lo, mid, hi) in BOUNDS.items():
        print(f"{k:4s} {mid:7.2f} m  (95 % PI {lo:.2f}-{hi:.2f})")
    print(f"Lpp band for the program's L: {BOUNDS['LOA'][0] * LPP_LOA:.1f}-{BOUNDS['LOA'][2] * LPP_LOA:.1f} m")
