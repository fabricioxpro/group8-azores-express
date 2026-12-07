"""Hold Capacity · Stage 1: main dimensions from the number of containers (no hull lines yet).
Group 8 · Azores Express (Baseline A): 1,300 TEU, dual-fuel HFO/LNG, forward superstructure, LNG storage aft.

Adapted from Hold_Capacity_Stage1_Basic.py (T. Santos, L. Batista · Ship and Ocean Systems Design 2026).
Plain steps of the Design Manual (Alvarino, Azpiroz and Meizoso 1997, section 2.9.3):
  1 split the containers in hold and deck       2 first estimate of L, B, D, T (OUR D2 regression)
  3 whole rows and tiers in the hold            4 bays   5 L, B, D from the bays, rows and tiers
  6 ratio check                                 7 deck tiers and the sight line of the FORWARD bridge
WHAT CHANGED against the feeder of the Manual (the two cases its disclaimer leaves out):
  - LNG storage aft: the first hold forward of the engine room (n_B_LNG bays) holds the Type C tank, not cargo.
    Its length goes into L; its hold containers are lost (counted in Stage 2).
  - forward superstructure: a block L_DHF under the deckhouse, between the foremost hold and the fore peak.
    The containers aft of the bridge do not hide the sea ahead, so the sight line no longer limits the deck tiers:
    they are set by N_D. The sight line is checked over the bow (forecastle + bulwark), SOLAS V/22.1.1.
  - step 2 from our own regression (Lpp 149 m, B 26.3 m, T 9.2 m, C_B 0.664); k_U from C_B 0.664.
  - double bottom by SOLAS II-1/9 (B/20 = 1.32 m) instead of the feeder's 0.8 m.
Not modelled separately (omitted for clarity): bulkheads between holds, ends of the hatch coamings, tank top, girders,
cell guides, contents of the engine room. Their space is inside the 6.55 m per bay and inside the end allowances.
Python 3, no extra packages. Change N_TEU and s_H and run it. Set SWEEP = True to see s_H from 0.30 to 0.50.
"""
from math import exp, log, floor, ceil

# ==== INPUTS: everything the program is given, with where each number comes from =====

# ---- A. THE BRIEF and the designer's choices --------------------------------
N_TEU = 1300         # total containers (TEU), from the owner's brief (Baseline A)
s_H = 0.35           # share carried in the hold (a choice; the manual sweeps 0.30 to 0.50). 0.35: L closest to our
                     # regression with 9 rows x 5 tiers (0.45 gives L 178 m: run SWEEP = True to see why)
add_row, add_tier = 1, 1   # 0 or 1: one more row or tier than the whole number of step 3
N_TD_MAX = 6         # most deck tiers accepted (lashing, stability: checked later in SP07)
SWEEP = False        # True: print the table of s_H, add_row, add_tier instead of one ship

# ---- B. OUR D2 REGRESSION (first estimate) ------------------------------------
USE_OWN_REGRESSION = True                      # False: the Manual's Panama statistics (as in the original)
L0_reg, B0_reg, T0_reg = 149.0, 26.3, 9.2      # Lpp, B, T (m) from our regressions
D0_reg = None                                  # our depth regression, if we have one (m); None: Manual statistics
C_B_assumed = 0.664                            # regression C_B, only to get k_U

# ---- C. LENGTHS ALONG THE SHIP, from AP: aft peak | engine room | LNG hold | cargo holds | deckhouse block | fore peak
L_AP_m, L_ER_m = 6.0, 20.0     # FROM SIMILAR SHIPS: aft peak, engine room (DF engine + gearbox + gensets) (m)
L_DHF_m = 12.0                 # ASSUMED: block under the forward deckhouse, no cargo (stores, bow thruster, tanks) (m)
L_FP_m = 9.0                   # collision bulkhead 0.05 L to 0.08 L aft of the FP (SOLAS II-1/12): 7.5-12 m (m)
n_B_LNG = 2                    # bays (one hold) taken by the LNG tank aft: its hold TEU are lost
DECK_OVER_LNG = True           # ASSUMED: deck containers on the hatch over the LNG hold (confirm with the IGF layout)

# ---- D. FROM A REFERENCE SHIP (Design Manual I.3, I.5, III.1), metres ----------
w_DH, h_CO, c_HC = 2.1, 1.6, 0.49              # double hull, coaming, margin under the hatch cover
h_DB = max(0.76, min(2.0, B0_reg / 20))        # double bottom, SOLAS II-1/9: B/20, 0.76 to 2.0 m -> 1.32 m
t_cover = 0.6                                  # hatch cover (used for the deck, step 7)
n_l = 2                                        # deck bays over the engine room (the funnel casing takes the rest)
dh_layers, h_layer = 5, 2.8                    # ASSUMED: forward deckhouse, layers I-IV + wheelhouse, height of one
h_eye = 1.8                                    # officer's eye above the bridge deck
h_FC, h_bulwark = 2.5, 1.0                     # ASSUMED: forecastle above the main deck, its bulwark (m)

# ---- E. FROM TABLES AND STANDARDS ---------------------------------------------
g_BC, g_BF = 0.15, 0.08                        # beam gaps, Table 2.9.2 (lower values)
b_c, h_c = 2.438, 2.896                        # high-cube container: width, height
gap, bay = 0.013, 6.55                         # gap added to each tier; length of one bay

# ---- derived from the inputs above ---------------------------------------------
k_U = 0.5 * C_B_assumed + 0.4                  # eq. (8): hold utilisation = 0.732


def stage1(s_H, add_row, add_tier, show=True):
    # ---- 1. split ---------------------------------------------------------------
    N_H = round(s_H * N_TEU)         # containers in the hold
    N_D = N_TEU - N_H                # containers on deck

    # ---- 2. first estimate: our regression (or the Manual's Panama fit, B <= 32.2 m) ----
    D0_stat = exp(0.249 - 5.36e-6 * N_H + 0.375 * log(N_H))
    if USE_OWN_REGRESSION:
        L0, B0, T0 = L0_reg, B0_reg, T0_reg
        D0 = D0_reg if D0_reg else D0_stat
    else:
        L0 = 113.5 + 0.082 * N_H - 3607.5 / N_H
        B0 = exp(0.674 - 2.7e-4 * N_H + 0.44 * log(N_H))
        D0 = D0_stat
        T0 = -6.05 + 2.49 * log(N_H)

    # ---- 3. whole rows and tiers -------------------------------------------------
    n_R = floor((B0 - 2 * w_DH) / 2.54) + add_row
    n_T = floor((D0 + h_CO - h_DB - c_HC) / (h_c + gap)) + add_tier

    # ---- 4. bays: the smallest even number that holds N_H -------------------------
    n_B = ceil(N_H / (n_R * n_T * k_U) - 1e-9)
    if n_B % 2 == 1:        # % is the remainder after dividing by 2: 1 means an odd number
        n_B = n_B + 1       # add one bay, because bays go in pairs

    # ---- 5. the dimensions ---------------------------------------------------------
    L = L_AP_m + L_ER_m + bay * (n_B_LNG + n_B) + L_DHF_m + L_FP_m   # the LNG hold and the deckhouse block added
    B = 2 * w_DH + 2 * g_BC + n_R * b_c + g_BF * (n_R - 1)
    D = n_T * (h_c + gap) + h_DB + c_HC - h_CO

    # ---- 6. ratio check: the manual's table, Panama row chosen by N_H -------------------
    if N_H < 1000:
        rng = {"L/B": (5.2, 6.5), "B/D": (1.7, 2.2), "B/T": (2.4, 3.2), "L/D": (10.5, 13.0), "T/D": (0.63, 0.79)}
    elif N_H < 1500:
        rng = {"L/B": (5.7, 7.5), "B/D": (1.6, 1.9), "B/T": (2.4, 3.1), "L/D": (10.5, 12.7), "T/D": (0.57, 0.70)}
    else:
        rng = {"L/B": (6.5, 8.5), "B/D": (1.5, 1.7), "B/T": (2.4, 2.9), "L/D": (11.0, 13.5), "T/D": (0.55, 0.65)}
    value = {"L/B": L / B, "B/D": B / D, "B/T": B / T0, "L/D": L / D, "T/D": T0 / D}

    # ---- 7. deck tiers (FORWARD bridge) and the sight line over the bow -------------------
    # The bridge is forward: no containers stand between the eye and the sea ahead, so the deck tiers come from N_D.
    deck_bays = n_B + n_l + (n_B_LNG if DECK_OVER_LNG else 0)
    per_tier = (deck_bays) * (n_R + 2)              # containers in one deck tier
    n_TD = None
    for n in range(1, N_TD_MAX + 1):
        if per_tier * n >= N_D:
            n_TD = n
            break
    # SIMPLIFIED (as in the original): one straight line, on the centreline, at the draught T0, no trim.
    z_BR = D + dh_layers * h_layer                  # bridge deck height (forward deckhouse; eq. 15 is for aft houses)
    z_eye = z_BR + h_eye
    x_eye = L - L_FP_m - 1.0                        # bridge front, just aft of the fore peak
    x_sea = L + min(2 * L, 500)                     # SOLAS V/22.1.1: sea visible from 2 L or 500 m ahead of the bow
    z_line_bow = T0 + (z_eye - T0) * (x_sea - L) / (x_sea - x_eye)
    z_bow = D + h_FC + h_bulwark
    blind = (L - x_eye) * (z_eye - T0) / (z_eye - z_bow) - (L - x_eye)   # where the line over the bow meets the sea
    stack_top = D + h_CO + t_cover + (n_TD or N_TD_MAX) * (h_c + gap)

    if show:
        print(f"hold {N_H} + deck {N_D} = {N_TEU} TEU")
        print(f"first estimate  L0 {L0:.1f}  B0 {B0:.2f}  D0 {D0:.2f}  T0 {T0:.2f} m")
        print(f"rows {n_R}, tiers {n_T}, bays {n_B} (+ {n_B_LNG} LNG)  ->  L {L:.1f}  B {B:.2f}  D {D:.2f} m")
        print(f"  L = AP {L_AP_m} + ER {L_ER_m} + LNG {bay * n_B_LNG:.1f} + cargo {bay * n_B:.1f} + deckhouse {L_DHF_m}"
              f" + FP {L_FP_m}")
        for name, (lo, hi) in rng.items():
            print(f"  {name} {value[name]:5.2f}  [{lo}-{hi}]  {'ok' if lo <= value[name] <= hi else 'OUT'}")
        print(f"deck: {deck_bays} bays x {n_R + 2} rows = {per_tier} per tier -> {n_TD} tiers needed "
              f"(top of the stacks {stack_top:.1f} m)")
        print(f"sight line: eye {z_eye:.1f} m, line over the bow {z_line_bow:.1f} m, bow top {z_bow:.1f} m -> "
              f"{'ok' if z_line_bow > z_bow else 'BLOCKED'}; blind {blind:.0f} m ahead of the bow "
              f"(limit {min(2 * L, 500):.0f} m)")
        print(f"for Stage 2: L, B, D, T = {L:.1f}, {B:.2f}, {D:.2f}, {T0:.2f};  n_R, n_T, n_B = {n_R}, {n_T}, {n_B};"
              f"  N_H, N_D, n_TD = {N_H}, {N_D}, {n_TD}")
    return dict(N_H=N_H, n_R=n_R, n_T=n_T, n_B=n_B, L=L, B=B, D=D, n_TD=n_TD,
                out=[k for k in rng if not rng[k][0] <= value[k] <= rng[k][1]])


if SWEEP:
    print(" s_H  +row +tier  N_H rows tiers bays     L      B      D  deck tiers  ratios OUT   L - L_reg")
    for ar in (0, 1):
        for at in (0, 1):
            for s in (0.30, 0.325, 0.35, 0.375, 0.40, 0.425, 0.45, 0.50):
                r = stage1(s, ar, at, show=False)
                print(f"{s:5.3f} {ar:4d} {at:4d}  {r['N_H']:4d} {r['n_R']:3d} {r['n_T']:4d} {r['n_B']:4d}  {r['L']:6.1f}"
                      f" {r['B']:6.2f} {r['D']:6.2f}  {str(r['n_TD']):>6}      {','.join(r['out']) or '-':12s}"
                      f"{r['L'] - L0_reg:+6.1f}")
else:
    stage1(s_H, add_row, add_tier)
