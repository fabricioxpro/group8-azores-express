"""stage1.py : STAGE 1, main dimensions from the number of containers (as Hold_Capacity_Stage1_Basic.py).

    from stage1 import run, length
    s1 = run()              # a dictionary: N_H, N_D, L0, B0, D0, T0, n_R, n_T, n_B, L, B, D, n_TD, k_U, ratios
    L = length(16)          # the length for another number of bays
"""
from math import exp, log, floor, ceil
import inputs as I


# ---- the allowances at the ends (step 5). Exercise: replace the body by a calculation (engine room from the power) --
def L_AP(L):
    return I.r_AP * L if I.USE_RATIOS else I.L_AP_m

def L_ER(L):
    return I.r_ER * L if I.USE_RATIOS else I.L_ER_m

def L_FP(L):
    return I.r_FP * L if I.USE_RATIOS else I.L_FP_m

def length(n_B):
    """L for n_B bays: the bays plus the three allowances (repeated until it settles when they are ratios)."""
    L = I.bay * n_B
    for _ in range(20):
        L = I.bay * n_B + L_AP(L) + L_ER(L) + L_FP(L)
    return L


def run(verbose=True):
    k_U = 0.5 * I.C_B_assumed + 0.4                # eq. (8): hold utilisation

    # 1. split
    N_H = round(I.s_H * I.N_TEU)
    N_D = I.N_TEU - N_H

    # 2. first estimate from statistics (Panama fit, B <= 32.2 m)
    L0 = 113.5 + 0.082 * N_H - 3607.5 / N_H
    B0 = exp(0.674 - 2.7e-4 * N_H + 0.44 * log(N_H))
    D0 = exp(0.249 - 5.36e-6 * N_H + 0.375 * log(N_H))
    T0 = -6.05 + 2.49 * log(N_H)

    # 3. whole rows and tiers
    n_R = floor((B0 - 2 * I.w_DH) / 2.54) + I.add_row
    # G8 STU-D3.1 (2026-12-08) [RULE] SOLAS II-1/9.2: the breadth follows from the rows alone, so it is found here,
    # before the tiers, and the double bottom is set to B/20 (0.76 to 2.0 m). I.h_DB is overwritten on purpose: every
    # later stage, economics.py and the G8 modules read I.h_DB of the ship just designed (call design(x) first).
    B = 2 * I.w_DH + 2 * I.g_BC + n_R * I.b_c + I.g_BF * (n_R - 1)
    if getattr(I, "H_DB_RULE", False):
        I.h_DB = max(I.H_DB_MIN, min(I.H_DB_MAX, B / 20))
    n_T = floor((D0 + I.h_CO - I.h_DB - I.c_HC) / (I.h_c + I.gap)) + I.add_tier

    # 4. bays: the smallest even number that holds N_H
    n_B = ceil(N_H / (n_R * n_T * k_U) - 1e-9)
    if n_B % 2 == 1:
        n_B += 1

    # 5. the dimensions
    L = length(n_B)
    # G8: B found in step 3 (same formula), for the double bottom rule
    D =n_T * (I.h_c + I.gap) + I.h_DB + I.c_HC - I.h_CO

    # 6. ratio check: the manual's table, Panama row chosen by N_H
    if N_H < 1000:
        rng = {"L/B": (5.2, 6.5), "B/D": (1.7, 2.2), "B/T": (2.4, 3.2), "L/D": (10.5, 13.0), "T/D": (0.63, 0.79)}
    elif N_H < 1500:
        rng = {"L/B": (5.7, 7.5), "B/D": (1.6, 1.9), "B/T": (2.4, 3.1), "L/D": (10.5, 12.7), "T/D": (0.57, 0.70)}
    else:
        rng = {"L/B": (6.5, 8.5), "B/D": (1.5, 1.7), "B/T": (2.4, 2.9), "L/D": (11.0, 13.5), "T/D": (0.55, 0.65)}
    value = {"L/B": L / B, "B/D": B / D, "B/T": B / T0, "L/D": L / D, "T/D": T0 / D}
    ratios = {k: (value[k], lo, hi) for k, (lo, hi) in rng.items()}

    # 7. deck tiers (the sight line is checked bay by bay in Stage 2)
    per_tier = (n_B + I.n_l) * (n_R + 2)
    for n_TD in range(1, 6):
        if per_tier * n_TD >= N_D:
            break

    if verbose:
        print("STAGE 1")
        print(f"hold {N_H} + deck {N_D} = {I.N_TEU} TEU")
        print(f"first estimate  L0 {L0:.1f}  B0 {B0:.2f}  D0 {D0:.2f}  T0 {T0:.2f} m")
        print(f"rows {n_R}, tiers {n_T}, bays {n_B}  ->  L {L:.1f}  B {B:.2f}  D {D:.2f} m;  deck tiers {n_TD}")
        print(f"double bottom h_DB {I.h_DB:.3f} m" + (" (SOLAS II-1/9.2, B/20)" if getattr(I, "H_DB_RULE", False)
                                                     else " (fixed input)"))   # G8 STU-D3.1
        print("  " + ",  ".join(f"{k} {v:.2f} [{lo}-{hi}] {'ok' if lo <= v <= hi else 'OUT'}"
                                for k, (v, lo, hi) in ratios.items()))

    return dict(N_H=N_H, N_D=N_D, L0=L0, B0=B0, D0=D0, T0=T0, n_R=n_R, n_T=n_T, n_B=n_B,
                L=L, B=B, D=D, n_TD=n_TD, k_U=k_U, ratios=ratios, h_DB=I.h_DB)   # G8: h_DB used


if __name__ == "__main__":          # python stage1.py : Stage 1 alone
    run()
