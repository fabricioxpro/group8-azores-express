"""d7_igf.py : IGF Code check of the LNG fuel tank location (Group 8, STU-D7.6)

G8 (7 Dec 2026). Not a course file. Checks the course's LNG tank (lng_tank.py: one IMO type C tank lying athwartships
on deck over the engine room) against the IGF Code (MSC.391(95), as amended), section 5.3:

    5.3.3.1  tank at least B/5 or 11.5 m, whichever is less, inboard from the ship side, measured at right angles to
             the centreline at the level of the summer load line draught
    5.3.3.4  tank boundary not closer to the shell than 0.8 m for a cargo ship with Vc <= 1,000 m3 (the linear range
             1,000-5,000 m3 is coded too)
    5.3.3.5  lowermost boundary at least B/15 or 2.0 m, whichever is less, above the bottom shell
    5.3.4    the alternative: fCN = fl * ft * fv < 0.04 for a cargo ship, where
               fl = p(x1, x2), the SOLAS II-1/7-1 p-factor of the tank's longitudinal extent
               ft = 1 - r(x1, x2, b), the SOLAS II-1/7-1 r-factor, b = transverse distance from the shell to the tank
               fv = 1 - 0.8 (H - d)/7.8 if H - d <= 7.8 m, else 0.2 - 0.2 ((H - d) - 7.8)/4.7, in [0, 1]
                    H = height of the lowermost tank boundary above the baseline, d = the deepest draught
The SOLAS 2009 p and r formulas (regulation 7-1, MSC.216(82)) are coded below with the constants of the regulation;
self_test() checks them against the regulation's own limits (a compartment over the whole length has p = 1; b = B/2
gives r = 1; b = 0 gives r = 0).

    python d7_igf.py           the check of the D6 ship (the x of the free D6 run), and the compliant alternative
"""
from math import sqrt
import inputs as I

# ---- SOLAS II-1/7-1, factor p (MSC.216(82)) -------------------------------------------------------------------------
J_MAX, J_KN, P_K, L_MAX, L_STAR = 10 / 33, 5 / 33, 11 / 12, 60.0, 260.0
B0 = 2 * (P_K / J_KN - (1 - P_K) / (J_MAX - J_KN))


def _jk(Jm):
    return Jm / 2 + (1 - sqrt(1 + (1 - 2 * P_K) * B0 * Jm + 0.25 * B0 ** 2 * Jm ** 2)) / B0


def _coeffs(Ls):
    """Jm, Jk, b11, b12, b21, b22 of SOLAS II-1/7-1.1.1."""
    if Ls <= L_STAR:
        Jm = min(J_MAX, L_MAX / Ls)
        Jk = _jk(Jm)
        b12 = B0
    else:
        Jm_s = min(J_MAX, L_MAX / L_STAR)
        Jk_s = _jk(Jm_s)
        Jm, Jk = Jm_s * L_STAR / Ls, Jk_s * L_STAR / Ls
        b12 = 2 * (P_K / Jk - (1 - P_K) / (Jm - Jk))
    b11 = 4 * (1 - P_K) / ((Jm - Jk) * Jk) - 2 * P_K / Jk ** 2
    b21 = -2 * (1 - P_K) / (Jm - Jk) ** 2
    b22 = -b21 * Jm
    return Jm, Jk, b11, b12, b21, b22


def p_factor(x1, x2, Ls):
    """p(x1, x2): x1, x2 from the aft terminal of Ls, m."""
    Jm, Jk, b11, b12, b21, b22 = _coeffs(Ls)
    J = (x2 - x1) / Ls
    if x1 <= 0 and x2 >= Ls:
        return 1.0
    Jn = min(J, Jm)
    if J <= Jk:
        p = J ** 2 * (b11 * J + 3 * b12) / 6
    else:
        p = (-b11 * Jk ** 3 / 3 + (b11 * J - b12) * Jk ** 2 / 2 + b12 * J * Jk
             - b21 * (Jn ** 3 - Jk ** 3) / 3 + (b21 * J - b22) * (Jn ** 2 - Jk ** 2) / 2 + b22 * J * (Jn - Jk))
    if x1 <= 0 or x2 >= Ls:                                # the compartment touches a terminal
        p = (p + J) / 2
    return p


def r_factor(x1, x2, b, Ls, B):
    """r(x1, x2, b) of SOLAS II-1/7-1.1.2: the probability that a damage of the zone does not reach b inboard."""
    Jm, Jk, b11, b12, b21, b22 = _coeffs(Ls)
    J = (x2 - x1) / Ls
    Jb = b / (15 * B)
    C = 12 * Jb * (-45 * Jb + 4)
    if J >= Jk:
        G = 0.5 * b11 * Jb ** 2 + b12 * Jb
    else:
        J0 = min(J, Jb)
        G = -b11 * J0 ** 3 / 3 + (b11 * J - b12) * J0 ** 2 / 2 + b12 * J * J0
    p = p_factor(x1, x2, Ls)
    return min(1.0, max(0.0, 1 - (1 - C) * (1 - G / p)))


def fv(H, d):
    """IGF 5.3.4.2, the vertical factor."""
    h = H - d
    v = 1 - 0.8 * h / 7.8 if h <= 7.8 else 0.2 - 0.2 * (h - 7.8) / 4.7
    return min(1.0, max(0.0, v))


def shell_min(Vc):
    """IGF 5.3.3.4.2, cargo ships: the least distance of the tank boundary from the shell, m (to 5,000 m3)."""
    if Vc <= 1000:
        return 0.8
    if Vc < 5000:
        return 0.75 + Vc * 0.2 / 4000
    raise ValueError("Vc over 5,000 m3: add the next range of IGF 5.3.3.4.2")


def self_test():
    Ls, B = 180.0, 27.0
    assert abs(p_factor(0, Ls, Ls) - 1) < 1e-12
    assert abs(r_factor(50, 60, B / 2, Ls, B) - 1) < 1e-9            # C = 1 at b = B/2
    assert abs(r_factor(50, 60, 0.0, Ls, B)) < 1e-12                 # b = 0: the damage always reaches
    # the p of adjacent zones and of their union (SOLAS: p of a group = sum of singles + pair corrections), and the
    # density integrates to 1: a zone touching the aft terminal and running to Ls has p = 1
    assert abs(p_factor(0, Ls + 1e-9, Ls) - 1) < 1e-12
    assert 0 < p_factor(20, 25, Ls) < p_factor(20, 40, Ls) < 1
    return True


# ---- the check of a closed ship -------------------------------------------------------------------------------------
def check(r, Ls=None, side=None):
    """r: main.design(x). Returns a dictionary of the checks. Ls defaults to L (ASSUMED: L_BP for the subdivision
    length); side defaults to TANK_SIDE (the clear distance of each tank end from the ship side)."""
    from freeboard import freeboard
    from stage4 import positions
    s, hull = r["ship"], r["hull"]
    L, B, D = s["L"], s["B"], s["D"]
    Ls = Ls or L
    if side is None:                                           # the clear distance the tank model used
        side = max(I.TANK_SIDE, min(B / 5, 11.5)) if I.TANK_SIDE_IGF else I.TANK_SIDE
    fb = freeboard(L, B, D, s["T"], s["C_B"])
    d = fb["T_max"]                                            # summer load line draught: the deepest draught
    x_t = positions(s, hull)["tank"]
    x1, x2 = x_t - s["tank_D"] / 2, x_t + s["tank_D"] / 2       # the tank's extent along the ship
    H = D + I.TANK_SADDLE                                      # the lowermost boundary of the tank on its saddles
    req_side = min(B / 5, 11.5)
    fl = p_factor(x1, x2, Ls)
    ft = 1 - r_factor(x1, x2, side, Ls, B)
    f_v = fv(H, d)
    return dict(B=B, Vc=s["tank_m3"], side=side, req_side=req_side, ok_side=side >= req_side,
                shell=side, req_shell=shell_min(s["tank_m3"]), ok_shell=side >= shell_min(s["tank_m3"]),
                H=H, req_bottom=min(B / 15, 2.0), ok_bottom=H >= min(B / 15, 2.0),
                x1=x1, x2=x2, Ls=Ls, d=d, fl=fl, ft=ft, fv=f_v, fCN=fl * ft * f_v, ok_fCN=fl * ft * f_v < 0.04,
                tank_len=s["tank_len"], tank_D=s["tank_D"], bays=s["tank_bays"], teu_lost=s["teu_lost"])


def report(c, title):
    print(title)
    print(f"  tank {c['Vc']:.0f} m3, {c['tank_len']:.1f} m athwartships x {c['tank_D']:.2f} m diameter, "
          f"x {c['x1']:.1f}-{c['x2']:.1f} m from the AP, bottom H {c['H']:.2f} m; "
          f"{c['bays']} deck bay(s), {c['teu_lost']} TEU lost")
    ok = lambda b: "OK" if b else "FAILS"
    print(f"  5.3.3.1 side   {c['side']:.2f} m  >= B/5 or 11.5 m = {c['req_side']:.2f} m   {ok(c['ok_side'])}")
    print(f"  5.3.3.4 shell  {c['shell']:.2f} m  >= {c['req_shell']:.2f} m (Vc {c['Vc']:.0f} m3)    {ok(c['ok_shell'])}")
    print(f"  5.3.3.5 bottom {c['H']:.2f} m >= B/15 or 2.0 m = {c['req_bottom']:.2f} m  {ok(c['ok_bottom'])}")
    print(f"  5.3.4   fCN = fl {c['fl']:.4f} x ft {c['ft']:.3f} x fv {c['fv']:.3f} = {c['fCN']:.4f}  < 0.04  "
          f"{ok(c['ok_fCN'])}   (Ls {c['Ls']:.1f} m, d {c['d']:.2f} m, H - d {c['H'] - c['d']:.2f} m)")
    det = c["ok_side"] and c["ok_shell"] and c["ok_bottom"]
    alt = c["ok_shell"] and c["ok_bottom"] and c["ok_fCN"]
    print(f"  -> deterministic 5.3.3: {ok(det)}; alternative 5.3.4 (with 5.3.3.4 and 5.3.3.5): {ok(alt)}")


if __name__ == "__main__":
    self_test()
    from main import design
    x = dict(s_H=0.344, add_row=1, add_tier=0, n_bunker=2, LCB=-4.0)       # D6 run with h_DB = B/20 (report_15_hdb_b20.txt; was 0.322)
    I.TANK_SIDE_IGF = False                                                # the course layout, TANK_SIDE 1.0 m
    r = design(x)
    report(check(r), f"IGF 5.3, course tank layout (TANK_SIDE {I.TANK_SIDE} m), D6 ship x = {x}")
    I.TANK_SIDE_IGF = True                                                 # Group 8: B/5 from each side
    r2 = design(x)
    report(check(r2), f"IGF 5.3, Group 8 layout (TANK_SIDE_IGF: B/5 = {r2['ship']['B'] / 5:.2f} m), same x")
