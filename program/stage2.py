"""stage2.py : STAGE 2, count the containers in the real hull (as Hold_Capacity_Stage2_Basic.py).

    from make_hull import make_hull
    from stage2 import count
    hull = make_hull(C_B, LCB, L, B, T, D, warn=False)
    hold, deck = count(hull, n_B, n_R, n_T, n_TD, tank_bays)

For every hold (two bays) and every tier it asks the hull for its half-breadth and counts the rows that fit across.
On deck: the rows across the deck edge, and the tiers under the sight line (SOLAS), bay by bay. The deck bays under
the LNG tank (tank_bays, from the aftmost over the engine room) carry nothing.
"""
from math import floor, ceil
from make_hull import hull_y
import inputs as I
from stage1 import L_AP, L_ER


def rows_in_hold(hull, xs, z_bottom, z_top):
    """Rows that fit across a hold: the narrowest section along its length rules (the cell guides are continuous)."""
    y = min(min(hull_y(hull, x, z_bottom), hull_y(hull, x, z_top)) for x in xs)
    room = 2 * (y - I.w_DH) - 2 * I.g_BC
    return max(0, floor((room + I.g_BF) / (I.b_c + I.g_BF) + 0.01))   # 0.01: tolerance for rounded offsets


def rows_on_deck(hull, x):
    return floor((2 * (hull_y(hull, x, hull["D"]) + 0.15) + (I.deck_pitch - I.b_c)) / I.deck_pitch + 0.01)


def tiers_visible(hull, x_fwd):
    """Deck tiers a bay can carry under the sight line. SIMPLIFIED: one straight line on the centerline, at the
    draught of the hull, from the eye to the sea 2 L or 500 m ahead of the bow (SOLAS V/22.1). the
    eye is aft (x_eye from the stern) or forward (BRIDGE = "forward", x_eye_fwd aft of the FP); a bay aft of the eye
    does not block the view ahead, so the line does not cap it."""
    L, D, T = hull["L"], hull["D"], hull["T"]
    x_eye = L - I.x_eye_fwd if I.BRIDGE == "forward" else I.x_eye
    if x_fwd <= x_eye:
        return 99                                  # aft of the eye: no cap from the sight line
    z_BR = 0.22 * L + 0.28 * D ** 1.56 - 0.02 * L ** 0.806 * D ** 1.1     # bridge deck height (eq. 15)
    z_eye, x_sea = z_BR + I.h_eye, L + min(2 * L, 500)
    z_line = T + (z_eye - T) * (x_sea - x_fwd) / (x_sea - x_eye)               # x_eye
    return max(0, floor((z_line - (D + I.h_CO + I.t_cover)) / (I.h_c + I.gap)))


def deck_bay(hull, k, n_TD):
    """Containers on deck bay k, counted from the aftmost bay (k < n_l: over the engine room).
    A function of its own, so that the bays under the LNG tank can be counted alone (the TEU lost)."""
    L_AP_ER = L_AP(hull["L"]) + L_ER(hull["L"])
    x0 = L_AP_ER + I.bay * (k - I.n_l)
    r = min(rows_on_deck(hull, x0 + 0.3), rows_on_deck(hull, x0 + I.bay - 0.3))
    tiers = n_TD if k < I.n_l else min(n_TD, tiers_visible(hull, x0 + I.bay))
    return r * tiers


def count(hull, n_B, n_R, n_T, n_TD, tank_bays=0):
    """Containers in the hold and on deck of this hull with n_B bays; the first tank_bays deck bays carry the LNG
    tank. Returns (hold, deck)."""
    L, D = hull["L"], hull["D"]
    L_AP_ER = L_AP(L) + L_ER(L)                    # the aft block with no cargo

    hold = 0
    for k in range(0, n_B, 2):                     # a hold is two bays: they share the cell guides
        x_aft = L_AP_ER + I.bay * k + 0.3          # a little inside the hold ends
        x_fwd = L_AP_ER + I.bay * (k + 2) - 0.3
        xs = [x_aft + (x_fwd - x_aft) * q / 4 for q in range(5)]   # five stations along the hold
        for t in range(n_T):
            z0 = I.h_db(hull["B"]) + t * (I.h_c + I.gap)   # G8: h_db(B), was h_DB
            z1 = min(z0 + I.h_c, D)
            r = min(rows_in_hold(hull, xs, z0, z1), n_R)
            r = max(0, n_R - 2 * ceil((n_R - r) / 2))   # rows leave in symmetric pairs (7 -> 5 -> 3)
            hold += 2 * r                               # both bays of the hold get the same rows

    # the bays over the engine room count too; not those under the LNG tank
    deck = sum(deck_bay(hull, k, n_TD) for k in range(tank_bays, n_B + I.n_l))
    return hold, deck


if __name__ == "__main__":          # python stage2.py : Stage 2 alone, on the Stage 1 ship and the assumed C_B, T0
    from make_hull import make_hull
    import stage1
    s1 = stage1.run(verbose=False)
    hull = make_hull(I.C_B_assumed, I.LCB, s1["L"], s1["B"], s1["T0"], s1["D"])
    hold, deck = count(hull, s1["n_B"], s1["n_R"], s1["n_T"], s1["n_TD"])
    print(f"STAGE 2  hold {hold} (target {s1['N_H']}), deck {deck} (target {s1['N_D']})")
