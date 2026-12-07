"""Hold Capacity · Stage 3: from the capacity to the displacement (close the ship by draught).
Group 8 · Azores Express (Baseline A): 1,300 TEU, forward superstructure, LNG storage aft.

Adapted from Hold_Capacity_Stage3_Displacement_Basic.py (T. Santos, L. Batista · Ship and Ocean Systems Design 2026).
Stage 1 gave n_B, L, B and D. Now the ship must float at the weight it really has, and two numbers are still open: the
draught T and the block coefficient C_B. The hull carries 1.030 x C_B x L x B x T tonnes. The ship weighs light ship +
deadweight, and the light ship depends on T and C_B. So we guess, compute, correct and repeat until T moves less than 1 cm.
At the end the script compares the closed C_B and T with the ones the hull of Stage 2 was made with. If they MOVED, make
the hull again at the new values (Stage 2), count again, and bring the new number of bays back here.
WHAT CHANGED against the feeder of the Manual:
  - L = L_AP + L_ER + LNG hold + cargo bays + forward deckhouse block + L_FP (the same sum as Stage 1)
  - holds for the coamings: the cargo holds + the LNG hold (it also has a hatch)
  - forward deckhouse: its height from the number of layers, not from eq. (15) (that one is for a house aft)
  - V and DWT from our brief / regression; the power stays by Admiralty, as in the original, only to get the
    machinery weight (the propulsion is studied elsewhere, D3.3 / SP02)
Check (with the FALLBACK hull of hull_model.py, DWT 17,300 t; the Demo 8 hull will give other numbers):
  round 1: hull C_B 0.664, T 9.20, 14 bays -> closes T 9.298 m, C_B 0.6024, 23,719 t: MOVED
  round 2: hull C_B 0.602, T 9.30: 14 and 16 bays too few, 18 bays -> T 8.100 m, C_B 0.6290, 25,297 t: MOVED
  round 3: hull C_B 0.629, T 8.10, 18 bays (544 in the hold)            -> same values: NOT MOVED
  (16 bays closes at T 8.640 m, C_B 0.6160, 24,481 t, but holds 454 of 455 in the hold: the swing 16 / 18 of the handout,
   rule: keep the larger number of bays; or lower s_H a little and keep 16. A design decision of the group.)
Plain steps, Python 3, no extra packages.
"""
from math import sqrt

# ==== INPUTS =================================================================

# ---- A. FROM STAGE 1 AND STAGE 2 (the capacity is settled) --------------------
n_B = 14                          # cargo bays (the n_B that Stage 2 found enough in the real hull)
n_B_LNG = 2                       # bays of the LNG hold aft (as in Stage 1)
L_AP, L_ER, L_DHF, L_FP = 6.0, 20.0, 12.0, 9.0   # aft peak, engine room, forward deckhouse block, fore peak (m)
L = L_AP + L_ER + 6.55 * (n_B_LNG + n_B) + L_DHF + L_FP   # m: 151.8 for 14 bays. Another number of bays is another length.
B, D = 27.082, 14.751             # m: from the rows and tiers (Stage 1)
T0 = 9.20                         # m: first draught of our regression. Used for the first hull only.
C_B_hull, T_hull = 0.664, 9.20    # the C_B and T the real hull of Stage 2 was made with (round 1: the regression ones;
                                  # round 2: the closed ones printed below)

# ---- B. FROM THE BRIEF AND OUR REGRESSION ---------------------------------------------
V = 18.5                          # service speed, knots (brief: 18-19 kn)
DWT = 17300.0                     # deadweight, t: our D2 regression. Alternative for the design condition: 13,000 t of
                                  # cargo (1,300 TEU x 10 t) + consumables (~500 t) = about 13,500 t. Say which one you use.

# ---- C. FROM THE REFERENCE SHIP AND THE MANUAL (sections 6.1 to 6.6) --------------
C_N = 403.0                       # Admiralty constant of the Manual's reference ship (6.1): replace by one from our D2 ships
w_DH, h_CO = 2.1, 1.6             # double hull, hatch coaming (m)
g_LB, g_LF, l_c = 0.115, 0.180, 6.058          # guide clearances and 20 ft container length (m)
C_ST, C_1 = 0.093, 0.25           # Schneekluth steel constant; C_BD constant (Manual 6.3)
K_OT, R_frac = 0.36, 0.02         # outfit, t per m2; reserve margin (Manual 6.5)
C_DH = [57, 55, 52, 53, 40]       # deckhouse weights, kp per m3, layers I-IV and wheelhouse (Manual 6.3)
dh_l, dh_layers, h_layer = 12.0, 5, 2.8        # forward deckhouse: length (m), layers, height of one layer (m)
rpm, mach_exp = 500.0, 1.0        # medium-speed dual-fuel engine; exponent of the machinery weight as printed (eq. 28)

# ---- D. THE ASSUMED STARTING VALUES -------------------------------------------
C_B = 0.68                        # first block coefficient (Manual, Step 2): replaced in the first pass
T = B / 2.9                       # first draught, only to start the loop

# ==== STEPS 5 AND 6: THE DRAUGHT LOOP ======================================
n_HO = (n_B + n_B_LNG) // 2                       # holds (two bays each), the LNG hold included
l_hold = 2 * g_LB + 2 * l_c + g_LF                # length of one hold, eq. (6)
bridge = D + dh_layers * h_layer                  # bridge deck above the base line (forward deckhouse on the main deck)
h_dh = bridge - D                                 # height of the deckhouse
h_layer = h_dh / dh_layers

print(f"START: L {L:.1f} m, B {B:.3f} m, D {D:.3f} m, deadweight {DWT:.0f} t")
print(f"       assumed C_B {C_B:.2f} and first draught T {T:.2f} m (B / 2.9)")
print()

MAX_PASSES = 50                                  # a loop must have a limit: never an endless loop
for i in range(MAX_PASSES):
    # 1. What the hull displaces at the present C_B and T
    hull = 1.030 * C_B * L * B * T

    # 2. The power for that displacement (Admiralty, eq. 21): only for the machinery weight
    P = hull ** (2 / 3) * V ** 3 / C_N

    # 3. The light ship at the present T and C_B and that power
    C_BD = C_B + C_1 * (D - T) / T * (1 - C_B)                       # block coefficient up to the deck
    vol_U = L * B * D * C_BD + n_HO * l_hold * (B - 2 * w_DH) * h_CO # volume under the deck, with the coamings
    w_steel = (vol_U * C_ST * (1 + 2e-6 * (L - 120) ** 2) * (1 + 0.057 * (L / D - 12)) * sqrt(30 / (D + 14))
               * (1 + 0.1 * (B / D - 2.1) ** 2) * (1 + 0.2 * (T / D - 0.85)) * (0.92 + (1 - C_BD) ** 2))   # eq. (23)
    k1 = 1 + 0.02 * (h_layer - 2.6)
    k3 = min(1.0, max(0.95, 0.95 + 0.05 * (L - 100) / 20))
    w_deckhouse = sum(C_DH[:dh_layers]) / 1000 * dh_l * B * h_layer * k1 * k3                               # eq. (25)
    w_outfit = K_OT * L * B                                                                                 # outfit
    w_machinery = 12 * (P / rpm) ** mach_exp + 0.69 * P ** 0.70                                             # eq. (28)
    groups = w_steel + w_deckhouse + w_outfit + w_machinery
    LWT = groups * (1 + R_frac)                                                                             # light ship with reserve

    # 4. The weight the ship really has, and the shortfall of the hull
    weight = LWT + DWT
    shortfall = weight - hull                     # negative: at this T the hull carries more than the ship weighs, so T must fall

    # 5. New C_B and T for that weight, TOGETHER (Katsoulis, eq. 19). Another small loop:
    T_try = B / 2.9
    for j in range(50):
        C_B_new = 0.8217 * L ** 0.42 * B ** -0.3072 * T_try ** 0.1721 * V ** -0.6135    # C_B from the draught
        T_new = weight / (1.030 * C_B_new * L * B)                                      # draught from C_B and the weight
        if abs(T_new - T_try) < 0.01:
            break
        T_try = T_new

    print(f"pass {i + 1}: T {T:.2f} m, light ship + deadweight {weight:.0f} t, hull {hull:.0f} t, "
          f"shortfall {shortfall:+.0f} t -> T {T_new:.2f} m, C_B {C_B_new:.3f}")

    # 6. Compare the new draught with the one this pass started from
    moved = abs(T_new - T)
    C_B, T = C_B_new, T_new                       # C_B and T from the SAME pass go to the next one
    if moved < 0.01:
        break
else:
    print(f"NOT CONVERGED: {MAX_PASSES} passes and T still moves ({moved * 100:.1f} cm per pass). Do not use these numbers.")

# ==== THE CLOSED DESIGN =====================================================
Delta = 1.030 * C_B * L * B * T
print()
print(f"CLOSED: T {T:.3f} m, C_B {C_B:.4f}, displacement {Delta:.0f} t, power {Delta ** (2 / 3) * V ** 3 / C_N:.0f} kW, "
      f"light ship {LWT:.0f} t (steel {w_steel:.0f}, deckhouse {w_deckhouse:.0f}, outfit {w_outfit:.0f}, "
      f"machinery {w_machinery:.0f}, reserve {LWT - groups:.0f})")
print(f"Regression: T 9.2 m, C_B 0.664, displacement 24,300 t, DWT 17,300 t")

# ==== BACK TO THE HULL: DO THE ASSUMED VALUES STILL HOLD? =====================
print()
print(f"Hull of Stage 2 was made at C_B {C_B_hull:.3f}, T {T_hull:.2f} m; the ship closed at C_B {C_B:.3f}, T {T:.2f} m.")
if abs(C_B - C_B_hull) > 0.003 or abs(T - T_hull) > 0.05:
    print("MOVED (C_B by more than 0.003 or T by more than 0.05 m): make the hull again at the new C_B and T,")
    print("count the containers again, correct the bays if the count changed, and close the weights again (a new round).")
else:
    print("NOT MOVED: the hull of Stage 2 is the hull of the closed ship.")
