"""Hull for Stage 2: make_hull(CB, LCB, L, B, T, D) and hull_y(hull, x, z), the same calls as Demo 8.

PREFERRED: the hull of the Demo 8 notebook. Copy its cells that define make_hull and hull_y (and what they need)
into a file demo8_hull.py in this folder; this module then uses them automatically.

FALLBACK (only if demo8_hull.py is not there): a simple parametric hull, so that the project runs in VS Code
on its own. It is NOT the Demo 8 hull: a parallel middle body, power-law ends (fullness tuned to C_B), sections
that go from boxy amidships to V-shaped at the ends, flare above the waterline and a transom stern; its
LCB is tuned by moving the middle body. Use it to develop the code; count the final ship in the Demo 8 hull
(or your own lines, D8.2). x from AP (0) to FP (L), z from the base line, LCB in % L from midship (+ forward).
"""
import numpy as np

_trap = getattr(np, "trapezoid", None) or np.trapz      # numpy 2 / numpy 1

try:                                    # the Demo 8 hull, if the group has copied it here
    from demo8_hull import make_hull, hull_y   # noqa: F401
    SOURCE = "Demo 8 (demo8_hull.py)"
except ImportError:
    SOURCE = "simple parametric FALLBACK (hull_model.py), not Demo 8"

    def _half_breadth(h, x, z):
        """Half-breadth (m) at station x and height z, numpy-friendly."""
        L, B, T, D = h["L"], h["B"], h["T"], h["D"]
        xa, xf = h["x_pmb_aft"], h["x_pmb_fwd"]
        x = np.asarray(x, float)
        z = np.asarray(z, float)
        # how far into the end (0 at the middle body, 1 at the end), and which end
        xi_r = np.clip((xa - x) / max(xa, 1e-9), 0, 1)              # run (aft)
        xi_e = np.clip((x - xf) / max(L - xf, 1e-9), 0, 1)          # entrance (forward)
        aft = x < xa
        xi = np.where(aft, xi_r, xi_e)
        m = h["m"]
        # waterline half-breadth: transom keeps r_tw of B/2 at the waterline (aft); the bow closes to 0
        y_wl = np.where(aft, 1 - (1 - h["r_tw"]) * xi ** m, 1 - xi ** m) * B / 2
        # deck half-breadth: fuller (flare); transom keeps r_td of B/2 at the deck
        md = m * h["flare"]
        y_dk = np.where(aft, 1 - (1 - h["r_td"]) * xi ** md, 1 - xi ** md) * B / 2
        y_dk = np.maximum(y_dk, y_wl)
        # section below the waterline: 1 - (1 - z/T)^n, n from n_mid (boxy) to n_end (V) at the ends
        n = h["n_end"] + (h["n_mid"] - h["n_end"]) * (1 - xi) ** 2
        zeta = np.clip(z / T, 0, 1)
        below = y_wl * (1 - (1 - zeta) ** n)
        # above the waterline: straight from the waterline to the deck breadth
        frac = np.clip((z - T) / max(D - T, 1e-9), 0, 1)
        above = y_wl + (y_dk - y_wl) * frac
        y = np.where(z <= T, below, above)
        return np.where((x < 0) | (x > L), 0.0, y)

    def _cb_lcb(h, nx=241, nz=41):
        x = np.linspace(0, h["L"], nx)
        z = np.linspace(0, h["T"], nz)
        X, Z = np.meshgrid(x, z, indexing="ij")
        y = _half_breadth(h, X, Z)
        area = 2 * _trap(y, z, axis=1)                # section areas
        vol = _trap(area, x)
        CB = vol / (h["L"] * h["B"] * h["T"])
        LCB = (_trap(area * x, x) / vol - h["L"] / 2) / h["L"] * 100
        return CB, LCB

    def make_hull(CB, LCB, L, B, T, D):
        CM = 1.006 - 0.0056 * CB ** -3.56                      # Kerlen: midship section coefficient
        n_mid = CM / (1 - CM)                                  # 1 - (1 - z/T)^n has area n / (n + 1) = C_M
        p = float(np.clip(1.7 * (CB - 0.50), 0.0, 0.45))       # ASSUMED parallel middle body / L
        h = dict(L=L, B=B, T=T, D=D, n_mid=n_mid, n_end=1.6, r_tw=0.15, r_td=0.80, flare=1.8, m=2.0)

        def build(a, m):                                       # a: share of the ends given to the run (aft)
            Le_r = (1 - p) * L * a
            h.update(x_pmb_aft=Le_r, x_pmb_fwd=Le_r + p * L, m=m)
            return _cb_lcb(h)

        def solve_m(a):                                        # end fullness m that gives the target C_B
            lo, hi = 0.5, 12.0
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                if build(a, mid)[0] < CB:
                    lo = mid
                else:
                    hi = mid
            return 0.5 * (lo + hi)

        lo, hi = 0.30, 0.70                                    # longer run (larger a) -> LCB moves forward
        for _ in range(30):
            a = 0.5 * (lo + hi)
            m = solve_m(a)
            if build(a, m)[1] < LCB:
                lo = a
            else:
                hi = a
        a = 0.5 * (lo + hi)
        m = solve_m(a)
        CB_got, LCB_got = build(a, m)
        h.update(CB=CB_got, LCB=LCB_got, a_run=a, p_pmb=p)
        return h

    def hull_y(hull, x, z):
        return float(_half_breadth(hull, x, z))


if __name__ == "__main__":
    h = make_hull(0.664, -0.9, 151.8, 27.08, 9.2, 14.75)
    print("hull source:", SOURCE)
    if isinstance(h, dict) and "CB" in h:
        print(f"C_B {h['CB']:.4f}  LCB {h['LCB']:+.2f} % L  middle body {h['p_pmb']:.2f} L  m {h['m']:.2f}")
    for x in (5, 20, 40, 76, 110, 130, 140, 148):
        print(f"x {x:5.1f}: y(z=1.3) {hull_y(h, x, 1.3):5.2f}  y(T) {hull_y(h, x, 9.2):5.2f}  "
              f"y(D) {hull_y(h, x, 14.75):5.2f}")
