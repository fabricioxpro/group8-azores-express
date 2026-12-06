"""references.py : Baseline A against the container-ship regressions of Appendix A.3

T. Santos, L. Batista · Ship and Ocean Systems Design 2026 · project skeleton, Baseline A defaults

    import references
    rows = references.compare(r, ev)     # r = main.design(x), ev = main.evaluate(r)
    references.report(rows)

STU-D2.2 (regressions and bounds) and STU-D5.1 (the error of each quantity against the reference ships): each value of
the closed ship beside the fit of Appendix A.3 at its summer deadweight, and the difference in per cent.

SOURCE  Papanikolaou, A. (2026) Ship Design: Methodologies of Preliminary Design, Appendix A.3 "Containerships". The
        fits A.29 to A.46 are those of Kalokairinos et al. (2000-2005); A.49 is Kristensen (2000) in Friis et al.
        (2002). Each fit is written as printed on its figure; notebook H0 uses the same ones. The data of the fits go
        from about 4,000 to 105,000 t of deadweight (notebook H0): outside that, the fit is an extrapolation.
NOT USED  A.40 to A.42 (their x is the length overall, which the program does not compute), A.47, A.48 and A.50 (no
        equation is printed on them). Replace or add fits of your own reference ships in FITS (STU-D2).
"""
from math import exp, log
import inputs as I

DWT_RANGE = (4000.0, 105000.0)      # t, the deadweight range of the data of the fits (notebook H0)

# (figure, quantity, the fit as a function of the summer DWT d (or of the ship's own value s, see "x"), the Baseline
#  value as a function of v = the values of the closed ship, x = what the fit is read at: "DWT", "T" or "B")
FITS = [
    ("A.29", "DWT / displacement",    lambda d: 0.5608 * d ** 0.024,         lambda v: v["DWT"] / v["Delta"],    "DWT"),
    ("A.30", "displacement [t]",      lambda d: 1.77955 * d ** 0.975578,     lambda v: v["Delta"],               "DWT"),
    ("A.31", "length L_BP [m]",       lambda d: 3.54132 * d ** 0.388442,     lambda v: v["L"],                   "DWT"),
    ("A.32", "beam B [m]",            lambda d: 1.55219 * d ** 0.284381,     lambda v: v["B"],                   "DWT"),
    ("A.33", "depth D [m]",           lambda d: 0.299394 * d ** 0.38902,     lambda v: v["D"],                   "DWT"),
    ("A.34", "draught T [m]",         lambda d: -17.1581 + 2.72338 * log(d), lambda v: v["T"],                   "DWT"),
    ("A.35", "L x B x D [m3]",        lambda d: 1.64898 * d ** 1.06169,      lambda v: v["L"] * v["B"] * v["D"], "DWT"),
    ("A.36", "light ship [t]",        lambda d: 0.973087 * d ** 0.91242,     lambda v: v["LWT"],                 "DWT"),
    ("A.37", "light ship / displ.",   lambda d: 0.519596 * d ** -0.0622426,  lambda v: v["LWT"] / v["Delta"],    "DWT"),
    ("A.38", "block coefficient C_B", lambda d: 0.908683 * d ** -0.0320423,  lambda v: v["C_B"],                 "DWT"),
    ("A.39", "L / volume^(1/3)",      lambda d: 0.00002 * d + 5.0089,        lambda v: v["L"] / v["vol"] ** (1 / 3),
     "DWT"),
    ("A.43", "DWT [t], from B",       lambda s: 1.0529 * s ** 3.0358,        lambda v: v["DWT"],                 "B"),
    ("A.44", "GT (the fit: GRT)",     lambda d: 0.9553 * d ** 0.9858,        lambda v: v["GT"],                  "DWT"),
    ("A.45", "DWT [t], from T",       lambda s: 520.07 * exp(0.3689 * s),    lambda v: v["DWT"],                 "T"),
    ("A.46", "speed V [kn]",          lambda d: 3.7087 * d ** 0.1566,        lambda v: v["V"],                   "DWT"),
    ("A.49", "cargo / DWT",           lambda d: 0.75,                        lambda v: v["cargo"] / v["DWT"],    "DWT"),
]


def values(r, ev):
    """The values of the closed ship the fits are compared with: at the summer draught (compliance.py), as the
    databases give them; the contract speed; the light ship of Stage 3; the GT of economics.py."""
    s, sm = r["ship"], ev["comp"]["summer"]
    return dict(DWT=sm["DWT"], Delta=sm["Delta"], T=sm["T"], vol=sm["Delta"] / 1.030, L=s["L"], B=s["B"], D=s["D"],
                LWT=s["LWT"], C_B=s["C_B"], GT=ev["econ"]["ton"]["GT"], V=I.V, cargo=s["cargo"])


def compare(r, ev):
    """Returns (rows, v): rows of (figure, quantity, Baseline value, fit, difference %), v the values used."""
    v = values(r, ev)
    rows = []
    for fig, name, fit, mine, x in FITS:
        f = fit(v[x])
        b = mine(v)
        rows.append((fig, name, b, f, 100 * (b / f - 1)))
    return rows, v


def report(rows, v):
    inside = DWT_RANGE[0] <= v["DWT"] <= DWT_RANGE[1]
    print(f"REFERENCES (STU-D2.2, D5.1)  Appendix A.3 container-ship fits at the summer DWT {v['DWT']:,.0f} t "
          + ("(inside the data, 4,000-105,000 t)" if inside else "(OUTSIDE the data of the fits: an extrapolation)"))
    print(f"         {'fig':<5} {'quantity':<24} {'Baseline A':>11} {'fit':>11} {'difference':>11}")
    for fig, name, b, f, d in rows:
        fmt = ",.0f" if abs(f) >= 100 else ".3f"
        print(f"         {fig:<5} {name:<24} {b:>11{fmt}} {f:>11{fmt}} {d:>+10.1f}%")


if __name__ == "__main__":          # python references.py : the fits at a few deadweights (a check of the formulas)
    for d in (5000, 15000, 40000):
        print(f"DWT {d:>6}: " + ", ".join(f"{fig} {fit(d):,.3g}" for fig, _, fit, _, x in FITS if x == "DWT"))
