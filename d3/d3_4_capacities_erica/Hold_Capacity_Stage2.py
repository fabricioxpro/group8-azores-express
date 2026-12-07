"""Hold Capacity · Stage 2: count the containers in the real hull form (Demo 8).
Group 8 · Azores Express (Baseline A): 1,300 TEU, forward superstructure, LNG storage aft.

Adapted from Hold_Capacity_Stage2_Basic.py (T. Santos, L. Batista · Ship and Ocean Systems Design 2026).
Run it after the cells of the Demo 8 notebook that define make_hull and hull_y (or paste it in a new cell at the end
of that notebook). In VS Code, outside the notebook, it uses hull_model.py from this folder: if you copy the Demo 8
make_hull and hull_y into a file demo8_hull.py, hull_model.py uses them; if not, it uses a SIMPLE FALLBACK hull
(parallel middle body, power-law ends tuned to C_B and LCB). The fallback is for developing the code: count the
final ship in the Demo 8 hull. For every bay and every tier it asks the hull for its half-breadth and counts the rows.
WHAT CHANGED against the feeder of the Manual:
  - the first hold forward of the engine room is the LNG hold: it is counted, and its containers are reported as LOST
  - the bays are counted from x = L_AP + L_ER + LNG hold; the forward deckhouse block has no cargo
  - forward bridge: no sight-line limit on the deck tiers aft of it; deck tiers = the fewest that carry N_D
  - like the handout, it counts n_B and n_B + 2 (L follows the bays) so you can see which number of bays is enough
Python 3, numpy.
"""
from math import floor, ceil

# ---- INPUTS: the Stage 1 result and the hull form --------------------------------
L, B, D, T = 151.8, 27.08, 14.75, 9.20   # from Stage 1 (T = T0 of the regression). L is rebuilt from n_B below
n_R, n_T, n_B = 9, 5, 14                 # rows, tiers, cargo bays of the chosen grid
N_H, N_D = 455, 845                      # hold target, deck target
CB, LCB = 0.664, -0.9                    # hull form: round 1 the regression C_B; round 2 the C_B, T closed by Stage 3
N_TD_MAX = 6                             # most deck tiers accepted

# ---- the same data as Stage 1 (metres) -----------------------------------------------
L_AP, L_ER, L_DHF, L_FP = 6.0, 20.0, 12.0, 9.0   # aft peak, engine room, forward deckhouse block, fore peak
n_B_LNG, DECK_OVER_LNG = 2, True                 # LNG hold (bays) aft; deck containers over it
w_DH = 2.1                                       # FROM A REFERENCE SHIP: double hull
h_DB = 1.32                                      # SOLAS II-1/9: double bottom B/20
n_l = 2                                          # deck bays over the engine room
g_BC, g_BF = 0.15, 0.08                          # FROM TABLES: beam gaps (Table 2.9.2, lower values)
b_c, h_c, gap, bay = 2.438, 2.896, 0.013, 6.55   # STANDARD DATA: high-cube container, tier gap, bay length

try:                                             # in the Demo 8 notebook make_hull and hull_y already exist
    make_hull, hull_y
    HULL = "Demo 8 notebook"
except NameError:                                # in VS Code: hull_model.py (Demo 8 copy or the fallback)
    from hull_model import make_hull, hull_y, SOURCE as HULL


def rows_in_hold(hull, xs, z_bottom, z_top):
    """Rows that fit across a hold: the narrowest section along its length rules (the cell guides are continuous)."""
    y = min(min(hull_y(hull, x, z_bottom), hull_y(hull, x, z_top)) for x in xs)   # narrowest of all stations and both heights
    room = 2 * (y - w_DH) - 2 * g_BC                                # between the double hulls
    return max(0, floor((room + g_BF) / (b_c + g_BF) + 0.01))   # 0.01: tolerance for rounded offsets


def rows_on_deck(hull, x):
    return floor((2 * (hull_y(hull, x, D) + 0.15) + (2.464 - b_c)) / 2.464 + 0.01)


def count(n_B):
    L = L_AP + L_ER + bay * (n_B_LNG + n_B) + L_DHF + L_FP     # another number of bays is another length
    hull = make_hull(CB, LCB, L, B, T, D)                     # <- the hull-generating function of Demo 8
    x0 = L_AP + L_ER                                          # aft end of the LNG hold

    # ---- hold: every hold (two bays), every tier ----------------------------------------
    hold, lost, per_hold = 0, 0, []
    for k in range(0, n_B_LNG + n_B, 2):                      # a hold is two bays: they share the cell guides
        x_aft = x0 + bay * k + 0.3                            # a little inside the hold ends
        x_fwd = x0 + bay * (k + 2) - 0.3
        xs = [x_aft + (x_fwd - x_aft) * q / 4 for q in range(5)]   # five stations along the hold
        teu = 0
        for t in range(n_T):
            z0 = h_DB + t * (h_c + gap)                       # bottom of this tier
            z1 = min(z0 + h_c, D)                             # top of this tier
            r = min(rows_in_hold(hull, xs, z0, z1), n_R)
            r = max(0, n_R - 2 * ceil((n_R - r) / 2))         # rows leave in symmetric pairs (9 -> 7 -> 5): fixed guides
            teu += 2 * r                                      # both bays of the hold get the same rows
        if k < n_B_LNG:
            lost += teu                                       # the LNG tank sits in this hold
        else:
            hold += teu
            per_hold.append(teu)

    # ---- deck: rows across the deck edge, 2.464 m pitch; no sight-line limit (forward bridge) ----
    per_tier = 0
    for k in range(-n_l, n_B_LNG + n_B):                      # k < 0: the bays over the engine room
        if 0 <= k < n_B_LNG and not DECK_OVER_LNG:
            continue
        xa = x0 + bay * k
        per_tier += min(rows_on_deck(hull, xa + 0.3), rows_on_deck(hull, xa + bay - 0.3))
    n_TD = next((n for n in range(1, N_TD_MAX + 1) if per_tier * n >= N_D), N_TD_MAX)
    return dict(L=L, hold=hold, lost=lost, per_hold=per_hold, per_tier=per_tier, n_TD=n_TD, deck=per_tier * n_TD)


print(f"hull: {HULL}, made at C_B {CB:.4f}, T {T:.2f} m")
for nb in (n_B, n_B + 2):
    c = count(nb)
    k_U_real = c["hold"] / (nb * n_R * n_T)
    print(f"\n{nb} bays, L {c['L']:.1f} m:")
    print(f"  hold: {c['hold']} TEU in the real hull (target {N_H}){'' if c['hold'] >= N_H else ' -> TOO FEW'}, "
          f"real k_U = {k_U_real:.3f} (Stage 1 used 0.732)")
    print(f"  per hold, aft to fwd: {c['per_hold']};  LNG hold: {c['lost']} TEU LOST")
    print(f"  deck: {c['per_tier']} per tier x {c['n_TD']} tiers = {c['deck']} TEU (target {N_D})")
    print(f"  total {c['hold'] + c['deck']} TEU against {N_H + N_D} asked")
