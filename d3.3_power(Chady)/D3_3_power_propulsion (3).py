# Power and propulsion
# Azores Express, SOSD 2026
#
# steps:
#   1) resistance with Holtrop & Mennen 1982
#   2) power (sea margin + CSR) -> MCR
#   3) propeller with B-series + Keller
#   4) check the engine layout field
#   5) bow thruster
#   6) electric load balance
#   7) fuel for one round voyage + LNG tank volume
#
# if the inputs change just change them here and run again
# needs numpy and matplotlib

import math
import os
import numpy as np
import matplotlib.pyplot as plt

folder = os.path.dirname(os.path.abspath(__file__))
fig_folder = os.path.join(folder, "figures")
os.makedirs(fig_folder, exist_ok=True)

# ---------------------------------------------------------------
# INPUTS
# ---------------------------------------------------------------
# main dimensions (first estimate from the reference ships)
Lpp = 149.0      # m
B = 26.3         # m
D = 14.0         # m
T = 9.1          # m, design draught (max 10.0 m in Praia da Vitoria)
CB = 0.664
Delta = 24300.0  # t
V = 18.5         # kn, service speed

# margins
SM = 0.15        # sea margin
CSR = 0.90       # engine at 90% MCR in service
LRM = 0.05       # light running margin (rpm)

# constants
rho = 1.025      # t/m3 sea water
g = 9.81
nu = 1.1883e-6   # m2/s at 15 deg
kn = 0.514444    # 1 knot in m/s

# hull things we dont know yet (no lines plan), typical values
LWL = 1.02 * Lpp
LCB = -1.0       # % of L, minus = aft of midship
Cstern = 10      # U shaped stern
S_app = 60.0     # m2, rudder + brackets
k2 = 1.5         # 1+k2 for the appendages

# propeller
Dp = 0.70 * T    # m
Z = 4            # blades
eta_0 = 0.60     # from the scope sheet, checked later with B-series
eta_S = 0.99     # shaft

# route: great circle distances x 1.02 (routing factor)
legs = [778.9 * 1.02, 87.9 * 1.02, 836.5 * 1.02]   # Lisbon-PD, PD-PV, PV-Lisbon (nm)

# fuel
SEC_ME = 7.3     # MJ/kWh main engine gas mode (WinGD 6.98 + 5% tolerance)
SPOC = 1.0       # g/kWh pilot fuel of the X62DF-S2.0
SEC_DG = 8.1     # MJ/kWh gensets gas mode, 1% of it is pilot (guess)
LHV_LNG = 49.0   # MJ/kg
LHV_MDO = 42.7   # MJ/kg

# reefers: 300 plugs, all in use, 4.5 kW average each
P_reefer = 300 * 4.5


# ---------------------------------------------------------------
# 1) HOLTROP & MENNEN
# ---------------------------------------------------------------
Vol = Delta / (rho * 1.007)                # displaced volume, 1.007 is for shell plating
Fn_service = V * kn / math.sqrt(g * Lpp)
CM = 1 - 0.062 * Fn_service**0.792         # midship coef.
CWP = (1 + 2 * CB) / 3                     # waterplane coef.
AM = CM * B * T
ABT = 0.08 * AM                            # bulb area
hB = 0.4 * T                               # bulb centre height
AT = 0.03 * AM                             # transom area


def holtrop(V_kn):
    L = LWL
    Vs = V_kn * kn
    Fn = Vs / math.sqrt(g * L)
    cb = Vol / (L * B * T)     # CB on LWL
    cp = cb / CM
    q = 0.5 * 1025 * Vs**2

    # wetted surface and friction (ITTC 57)
    S = L * (2 * T + B) * math.sqrt(CM) * (0.453 + 0.4425 * cb - 0.2862 * CM - 0.003467 * B / T + 0.3696 * CWP) + 2.38 * ABT / cb
    Rn = Vs * L / nu
    CF = 0.075 / (math.log10(Rn) - 2)**2
    RF = q * S * CF

    # form factor 1+k1
    LR = L * (1 - cp + 0.06 * cp * LCB / (4 * cp - 1))
    if T / L > 0.05:
        c12 = (T / L)**0.2228446
    else:
        c12 = 48.20 * (T / L - 0.02)**2.078 + 0.479948
    c13 = 1 + 0.003 * Cstern
    k1 = c13 * (0.93 + c12 * (B / LR)**0.92497 * (0.95 - cp)**-0.521448 * (1 - cp + 0.0225 * LCB)**0.6906)

    # appendages
    Rapp = q * S_app * k2 * CF

    # wave resistance (formula for Fn < 0.4)
    if B / L <= 0.11:
        c7 = 0.229577 * (B / L)**0.33333
    elif B / L <= 0.25:
        c7 = B / L
    else:
        c7 = 0.5 - 0.0625 * L / B
    iE = 1 + 89 * math.exp(-(L / B)**0.80856 * (1 - CWP)**0.30484 * (1 - cp - 0.0225 * LCB)**0.6367
                            * (LR / B)**0.34574 * (100 * Vol / L**3)**0.16302)
    c1 = 2223105 * c7**3.78613 * (T / B)**1.07961 * (90 - iE)**-1.37565
    c3 = 0.56 * ABT**1.5 / (B * T * (0.31 * math.sqrt(ABT) + T - hB))
    c2 = math.exp(-1.89 * math.sqrt(c3))
    c5 = 1 - 0.8 * AT / (B * T * CM)
    lam = 1.446 * cp - 0.03 * L / B
    c16 = 8.07981 * cp - 13.8673 * cp**2 + 6.984388 * cp**3
    m1 = 0.0140407 * L / T - 1.75254 * Vol**(1 / 3) / L - 4.79323 * B / L - c16
    if L**3 / Vol < 512:
        c15 = -1.69385
    elif L**3 / Vol < 1727:
        c15 = -1.69385 + (L / Vol**(1 / 3) - 8) / 2.36
    else:
        c15 = 0.0
    m2 = c15 * cp**2 * math.exp(-0.1 / Fn**2)
    RW = c1 * c2 * c5 * Vol * 1025 * g * math.exp(m1 * Fn**-0.9 + m2 * math.cos(lam / Fn**2))

    # bulbous bow
    pB = 0.56 * math.sqrt(ABT) / (T - 1.5 * hB)
    Fni = Vs / math.sqrt(g * (T - hB - 0.25 * math.sqrt(ABT)) + 0.15 * Vs**2)
    RB = 0.11 * math.exp(-3 * pB**-2) * Fni**3 * ABT**1.5 * 1025 * g / (1 + Fni**2)

    # transom (it is dry if FnT > 5)
    FnT = Vs / math.sqrt(2 * g * AT / (B + B * CWP))
    c6 = 0.2 * (1 - 0.2 * FnT) if FnT < 5 else 0.0
    RTR = q * AT * c6

    # correlation allowance
    c4 = min(T / L, 0.04)
    CA = 0.006 * (L + 100)**-0.16 - 0.00205 + 0.003 * math.sqrt(L / 7.5) * cb**4 * c2 * (0.04 - c4)
    RA = q * S * CA

    RT = RF * k1 + Rapp + RW + RB + RTR + RA

    # wake, thrust deduction and eta_R (single screw)
    c8 = B * S / (L * Dp * T)          # B/T < 5
    c9 = c8 if c8 < 28 else 32 - 16 / (c8 - 24)
    c11 = T / Dp if T / Dp < 2 else 0.0833333 * (T / Dp)**3 + 1.33333
    cp1 = 1.45 * cp - 0.315 - 0.0225 * LCB
    CV = (k1 + (k2 - k1) * S_app / (S + S_app)) * CF + CA
    w = (c9 * CV * (L / T) * (0.0661875 + 1.21756 * c11 * CV / (1 - cp1))
         + 0.24558 * math.sqrt(B / (L * (1 - cp1))) - 0.09726 / (0.95 - cp) + 0.11434 / (0.95 - cb)
         + 0.75 * Cstern * CV + 0.002 * Cstern)
    c10 = B / L if L / B > 5.2 else 0.25 - 0.003328402 / (B / L - 0.134615385)
    t = 0.001979 * L / (B - B * cp1) + 1.0585 * c10 - 0.00524 - 0.1418 * Dp**2 / (B * T) + 0.0015 * Cstern
    eta_R = 0.9922 - 0.05908 * 0.55 + 0.07424 * (cp - 0.0225 * LCB)   # AE/A0 = 0.55 here

    # 2) power chain
    PE = RT * Vs / 1000                       # kW
    eta_H = (1 - t) / (1 - w)
    eta_D = eta_H * eta_0 * eta_R
    PB = PE / eta_D / eta_S
    return {"V": V_kn, "Fn": Fn, "S": S, "k1": k1, "cp": cp,
            "RF": RF * k1 / 1000, "RW": RW / 1000, "RA": RA / 1000, "Rapp": Rapp / 1000, "RB": RB / 1000,
            "RTR": RTR / 1000, "RT": RT / 1000, "PE": PE, "w": w, "t": t, "eta_R": eta_R,
            "eta_H": eta_H, "eta_D": eta_D, "PD": PE / eta_D, "PB": PB, "Pserv": PB * (1 + SM)}


speeds = [10, 11, 12, 13, 14, 15, 16, 17, 18, 18.5, 19, 20, 21, 22]
res = [holtrop(v) for v in speeds]
r = holtrop(V)               # service speed
MCR = r["Pserv"] / CSR

print("Resistance and power")
print(" V(kn)  RT(kN)  PE(kW)  PB(kW)  PB+SM(kW)")
for x in res:
    print(f"{x['V']:5.1f} {x['RT']:7.1f} {x['PE']:7.0f} {x['PB']:7.0f} {x['Pserv']:9.0f}")

print(f"\nat {V} kn: Fn = {r['Fn']:.3f}, CP = {r['cp']:.3f}, S = {r['S']:.0f} m2, 1+k1 = {r['k1']:.3f}")
print(f"RF(1+k1) = {r['RF']:.1f}, RW = {r['RW']:.1f}, RA = {r['RA']:.1f}, Rapp = {r['Rapp']:.1f}, RB = {r['RB']:.1f}, RTR = {r['RTR']:.1f} kN")
print(f"RT = {r['RT']:.1f} kN, PE = {r['PE']:.0f} kW")
print(f"w = {r['w']:.3f}, t = {r['t']:.3f}, eta_R = {r['eta_R']:.3f}, eta_H = {r['eta_H']:.3f}, eta_D = {r['eta_D']:.3f}")
print(f"PD = {r['PD']:.0f} kW, PB = {r['PB']:.0f} kW, PB(1+SM) = {r['Pserv']:.0f} kW")
print(f"MCR = {MCR:.0f} kW")

# top speed = speed where calm water PB = MCR (100% MCR, clean hull)
V_top = np.interp(MCR, [x["PB"] for x in res], speeds)
print(f"top speed = {V_top:.2f} kn")


# ---------------------------------------------------------------
# 2b) ADMIRALTY CHECK
# ---------------------------------------------------------------
# our hull is outside the container ship range of Holtrop, so check with a second method
# parent ship from the reference ship database: Tropic Hope (1148 TEU, 2018)
# Lpp 150 m (closest length to ours), displacement = DWT + lightship
Delta_p = 20325 + 7220   # t
V_p = 20.0               # kn
P_p = 14280.0            # kW installed
C_adm = Delta_p**(2 / 3) * V_p**3 / P_p
print(f"\nAdmiralty: parent C = {C_adm:.0f}")
print(" V(kn)  SMCR HM(kW)  Admiralty(kW)  implied C")
for x in res:
    if x["V"] >= 16 and x["V"] <= 20:
        P_adm = Delta**(2 / 3) * x["V"]**3 / C_adm
        SMCR_HM = x["Pserv"] / CSR
        print(f"{x['V']:5.1f} {SMCR_HM:11.0f} {P_adm:13.0f} {Delta**(2 / 3) * x['V']**3 / SMCR_HM:10.0f}")
P_adm = Delta**(2 / 3) * V**3 / C_adm
print(f"at {V} kn: Admiralty {P_adm:.0f} kW, HM is {MCR / P_adm - 1:+.0%}")
# if the 20 kn of the parent is a trial speed (calm water, 100% MCR) the Admiralty power is calm water power
print(f"if 20 kn is a trial speed: SMCR = {P_adm * (1 + SM) / CSR:.0f} kW, HM is {MCR / (P_adm * (1 + SM) / CSR) - 1:+.0%}")
# power exponent between 18.5 and 20 kn (Admiralty assumes 3)
m = math.log(holtrop(20)["PB"] / r["PB"]) / math.log(20 / V)
print(f"power exponent m between {V} and 20 kn = {m:.1f}")


# ---------------------------------------------------------------
# 3) PROPELLER: B-SERIES + KELLER
# ---------------------------------------------------------------
# KT and KQ polynomials, Oosterveld & van Oossanen 1975
# (coefficient, power of J, P/D, AE/A0, Z)
KT_COEF = [
    (+0.00880496, 0, 0, 0, 0),
    (-0.20455400, 1, 0, 0, 0),
    (+0.16635100, 0, 1, 0, 0),
    (+0.15811400, 0, 2, 0, 0),
    (-0.14758100, 2, 0, 1, 0),
    (-0.48149700, 1, 1, 1, 0),
    (+0.41543700, 0, 2, 1, 0),
    (+0.01440430, 0, 0, 0, 1),
    (-0.05300540, 2, 0, 0, 1),
    (+0.01434810, 0, 1, 0, 1),
    (+0.06068260, 1, 1, 0, 1),
    (-0.01258940, 0, 0, 1, 1),
    (+0.01096890, 1, 0, 1, 1),
    (-0.13369800, 0, 3, 0, 0),
    (+0.00638407, 0, 6, 0, 0),
    (-0.00132718, 2, 6, 0, 0),
    (+0.16849600, 3, 0, 1, 0),
    (-0.05072140, 0, 0, 2, 0),
    (+0.08545590, 2, 0, 2, 0),
    (-0.05044750, 3, 0, 2, 0),
    (+0.01046500, 1, 6, 2, 0),
    (-0.00648272, 2, 6, 2, 0),
    (-0.00841728, 0, 3, 0, 1),
    (+0.01684240, 1, 3, 0, 1),
    (-0.00102296, 3, 3, 0, 1),
    (-0.03177910, 0, 3, 1, 1),
    (+0.01860400, 1, 0, 2, 1),
    (-0.00410798, 0, 2, 2, 1),
    (-0.00060685, 0, 0, 0, 2),
    (-0.00498190, 1, 0, 0, 2),
    (+0.00259830, 2, 0, 0, 2),
    (-0.00056053, 3, 0, 0, 2),
    (-0.00163652, 1, 2, 0, 2),
    (-0.00032879, 1, 6, 0, 2),
    (+0.00011650, 2, 6, 0, 2),
    (+0.00069090, 0, 0, 1, 2),
    (+0.00421749, 0, 3, 1, 2),
    (+0.00005652, 3, 6, 1, 2),
    (-0.00146564, 0, 3, 2, 2),
]

KQ_COEF = [
    (+0.00379368, 0, 0, 0, 0),
    (+0.00886523, 2, 0, 0, 0),
    (-0.03224100, 1, 1, 0, 0),
    (+0.00344778, 0, 2, 0, 0),
    (-0.04088110, 0, 1, 1, 0),
    (-0.10800900, 1, 1, 1, 0),
    (-0.08853810, 2, 1, 1, 0),
    (+0.18856100, 0, 2, 1, 0),
    (-0.00370871, 1, 0, 0, 1),
    (+0.00513696, 0, 1, 0, 1),
    (+0.02094490, 1, 1, 0, 1),
    (+0.00474319, 2, 1, 0, 1),
    (-0.00723408, 2, 0, 1, 1),
    (+0.00438388, 1, 1, 1, 1),
    (-0.02694030, 0, 2, 1, 1),
    (+0.05580820, 3, 0, 1, 0),
    (+0.01618860, 0, 3, 1, 0),
    (+0.00318086, 1, 3, 1, 0),
    (+0.01589600, 0, 0, 2, 0),
    (+0.04717290, 1, 0, 2, 0),
    (+0.01962830, 3, 0, 2, 0),
    (-0.05027820, 0, 1, 2, 0),
    (-0.03005500, 3, 1, 2, 0),
    (+0.04171220, 2, 2, 2, 0),
    (-0.03977220, 0, 3, 2, 0),
    (-0.00350024, 0, 6, 2, 0),
    (-0.01068540, 3, 0, 0, 1),
    (+0.00110903, 3, 3, 0, 1),
    (-0.00031391, 0, 6, 0, 1),
    (+0.00359850, 3, 0, 1, 1),
    (-0.00142121, 0, 6, 1, 1),
    (-0.00383637, 1, 0, 2, 1),
    (+0.01268030, 0, 2, 2, 1),
    (-0.00318278, 2, 3, 2, 1),
    (+0.00334268, 0, 6, 2, 1),
    (-0.00183491, 1, 1, 0, 2),
    (+0.00011245, 3, 2, 0, 2),
    (-0.00002972, 3, 6, 0, 2),
    (+0.00026955, 1, 0, 1, 2),
    (+0.00083265, 2, 0, 1, 2),
    (+0.00155334, 0, 2, 1, 2),
    (+0.00030268, 0, 6, 1, 2),
    (-0.00018430, 0, 0, 2, 2),
    (-0.00042540, 0, 3, 2, 2),
    (+0.00008692, 3, 3, 2, 2),
    (-0.00046590, 0, 6, 2, 2),
    (+0.00005542, 1, 6, 2, 2),
]


def KT_KQ(J, PD, AE):
    KT = sum(c * J**s * PD**t * AE**u * Z**v for c, s, t, u, v in KT_COEF)
    KQ = sum(c * J**s * PD**t * AE**u * Z**v for c, s, t, u, v in KQ_COEF)
    return KT, KQ


def propeller(PD, AE, Thrust, VA):
    # the thrust fixes KT/J^2, so look for the J where the KT curve crosses it
    c = Thrust * 1000 / (1025 * VA**2 * Dp**2)
    J = np.linspace(0.2, 1.4, 1201)
    KT, KQ = KT_KQ(J, PD, AE)
    diff = KT / J**2 - c
    i = np.where(np.sign(diff[:-1]) != np.sign(diff[1:]))[0][0]
    J0 = J[i] - diff[i] * (J[i + 1] - J[i]) / (diff[i + 1] - diff[i])     # linear interpolation
    kt, kq = KT_KQ(J0, PD, AE)
    n = VA / (J0 * Dp)                                                    # rps
    return {"J": J0, "KT": kt, "KQ": kq, "eta0": J0 * kt / (2 * math.pi * kq), "rpm": n * 60,
            "n": n, "PD_kW": 2 * math.pi * 1025 * n**3 * Dp**5 * kq / 1000}


VA = V * kn * (1 - r["w"])                     # advance speed
Thrust = r["RT"] * (1 + SM) / (1 - r["t"])     # thrust with sea margin
h = T - 0.55 * Dp                              # depth of shaft

# Keller for the blade area
p0 = 101325 + 1025 * g * h
pv = 1700
AE_min = (1.3 + 0.3 * Z) * Thrust * 1000 / ((p0 - pv) * Dp**2) + 0.2
AE = math.ceil(AE_min * 100) / 100

# try a lot of P/D to see where eta0 is max
PD_list = np.round(np.arange(0.60, 1.31, 0.02), 2)
eta_list = []
rpm_list = []
for PD in PD_list:
    p = propeller(PD, AE, Thrust, VA)
    eta_list.append(p["eta0"])
    rpm_list.append(p["rpm"])
i_best = int(np.argmax(eta_list))

print("\nPropeller")
print(f"D = {Dp:.2f} m, VA = {VA:.2f} m/s, T = {Thrust:.1f} kN, h = {h:.2f} m")
print(f"Keller: AE/A0 >= {AE_min:.3f} -> {AE:.2f}")
print(f"best P/D = {PD_list[i_best]:.2f}, eta0 = {eta_list[i_best]:.3f}, n = {rpm_list[i_best]:.1f} rpm")


# ---------------------------------------------------------------
# 4) ENGINE
# ---------------------------------------------------------------
# rpm at SMCR: follow the propeller curve (P ~ n^3) up to MCR and add the light running margin
k_rpm = (1 / CSR)**(1 / 3) * (1 + LRM)


def p_max(R1, R3, n_max, n_min, cyl, n):
    # top line of the layout field (R3 -> R1)
    return cyl * (R3 + (R1 - R3) * (n - n_min) / (n_max - n_min))


def p_min(R2, R4, n_max, n_min, cyl, n):
    # bottom line of the layout field (R4 -> R2)
    return cyl * (R4 + (R2 - R4) * (n - n_min) / (n_max - n_min))


# X52DF-S2.0 (WinGD): R1 1500, R2 1250 kW/cyl at 120 rpm, R3 1005, R4 830 at 80 rpm
n1 = rpm_list[i_best] * k_rpm
print(f"\nEngine, MCR = {MCR:.0f} kW")
print(f"8X52DF-S2.0 at {n1:.1f} rpm: max {p_max(1500, 1005, 120, 80, 8, n1):.0f} kW -> too small (12000 kW even at 120 rpm)")

# X62DF-S2.0 (WinGD): R1 2110, R2 1755 kW/cyl at 108 rpm, R3 1600, R4 1335 at 82 rpm
# with the best P/D the rpm is too high for this engine (max 108), so the pitch goes up to 1.01
PD_final = 1.01
prop = propeller(PD_final, AE, Thrust, VA)
n_SMCR = prop["rpm"] * k_rpm
for cyl in [5, 6, 7]:
    pmax = p_max(2110, 1600, 108, 82, cyl, n_SMCR)
    pmin = p_min(1755, 1335, 108, 82, cyl, n_SMCR)
    ok = pmin <= MCR <= pmax
    print(f"{cyl}X62DF-S2.0 at {n_SMCR:.1f} rpm: max {pmax:.0f}, min {pmin:.0f} kW, MCR/max = {MCR / pmax:.1%}, ok: {ok}")
print("-> 6X62DF-S2.0")

print(f"\nfinal propeller B4-{round(AE * 100)}: P/D = {PD_final}, J = {prop['J']:.3f}, KT = {prop['KT']:.4f}, 10KQ = {10 * prop['KQ']:.4f}")
print(f"eta0 = {prop['eta0']:.3f}, n = {prop['rpm']:.1f} rpm, PD = {prop['PD_kW']:.0f} kW, tip speed = {math.pi * prop['n'] * Dp:.1f} m/s")
prop_trial = propeller(PD_final, AE, r["RT"] / (1 - r["t"]), VA)    # same propeller without sea margin
print(f"without sea margin: eta0 = {prop_trial['eta0']:.3f}")


# ---------------------------------------------------------------
# 5) BOW THRUSTER
# ---------------------------------------------------------------
# side area: hull above water + containers on deck + deckhouse
A_hull = (D - T) * Lpp
A_cont = 0.75 * Lpp * (1.6 + 0.6 + 4 * 2.591)    # coaming + hatch cover + 4 tiers, over 75% of Lpp (check with the container arrangement)
A_dh = 15 * 20                                   # deckhouse 15 m long, 20 m high (guess)
A_L = A_hull + A_cont + A_dh

F = 0.5 * 1.225 * 0.9 * A_L * (25 * kn)**2 / 1000   # kN, beam wind 25 kn, Cy = 0.9
T_bt = F / 2                                        # bow takes half of it
P_bt = T_bt / 0.13                                  # 0.13 kN/kW
print(f"\nBow thruster: A_L = {A_L:.0f} m2, F = {F:.0f} kN, T = {T_bt:.0f} kN, P = {P_bt:.0f} kW -> 900 kW")


# ---------------------------------------------------------------
# 6) ELECTRIC LOAD BALANCE
# ---------------------------------------------------------------
cond = ["Sea", "Manoeuvring", "Port, cargo", "Port, idle", "PTI 7.5 kn"]
# name, number, kW each, load factors for the 5 conditions
consumers = [
    ["ME auxiliaries", 1, 300, [0.70, 0.75, 0.10, 0.10, 0.10]],
    ["ER ventilation fans", 4, 30, [0.80, 0.80, 0.50, 0.50, 0.80]],
    ["Fuel gas supply", 1, 90, [0.70, 0.70, 0.30, 0.30, 0.40]],
    ["Separators", 3, 12, [0.70, 0.70, 0.40, 0.40, 0.70]],
    ["Air compressors", 2, 40, [0.10, 0.50, 0.10, 0.10, 0.10]],
    ["Steering gear", 2, 37, [0.25, 0.60, 0.00, 0.00, 0.40]],
    ["Bow thruster", 1, 900, [0.00, 0.50, 0.00, 0.00, 0.00]],
    ["Mooring winches", 4, 50, [0.00, 0.60, 0.05, 0.00, 0.00]],
    ["Ballast pumps", 2, 75, [0.05, 0.10, 0.60, 0.10, 0.05]],
    ["Fire, bilge and GS pumps", 2, 40, [0.20, 0.30, 0.30, 0.20, 0.20]],
    ["Hold ventilation", 4, 15, [0.70, 0.70, 0.70, 0.70, 0.70]],
    ["HVAC (21 berths)", 1, 110, [0.70, 0.70, 0.70, 0.70, 0.70]],
    ["Galley and laundry", 1, 50, [0.40, 0.40, 0.40, 0.40, 0.40]],
    ["Lighting", 1, 60, [0.50, 0.70, 0.90, 0.60, 0.50]],
    ["Navigation and comms", 1, 15, [0.90, 1.00, 0.50, 0.50, 0.90]],
    ["FW generator, sewage, misc.", 1, 40, [0.50, 0.50, 0.40, 0.40, 0.50]],
]
ship_load = [0, 0, 0, 0, 0]
for name, n, kw, lf in consumers:
    for c in range(5):
        ship_load[c] += n * kw * lf[c]

# PTI: shaft motor drives the propeller, main engine off
eta_PTI = 0.97 * 0.96 * 0.98                          # converter, motor, gear
P_PTI = holtrop(7.5)["PB"] * eta_S * (1 + SM) / eta_PTI
P_PTI_8 = holtrop(8.0)["PB"] * eta_S * (1 + SM) / eta_PTI   # to size the motor (owner says 7-8 kn)

load = [x + P_reefer for x in ship_load]
load[4] += P_PTI

# gensets: 3 x Wartsila 8L20DF of 1498 kWe
# (6L20DF with 1123 kWe is not enough, 2 sets at 85% = 1909 kW < sea load)
gen = 1498
print(f"\nElectric load (reefers {P_reefer:.0f} kW)")
sets_running = []
for c in range(5):
    n_sets = math.ceil(load[c] / (0.85 * gen))      # start one more set above 85%
    if c == 1:
        n_sets = max(n_sets, 2)                     # always 2 sets when manoeuvring
    sets_running.append(n_sets)
    print(f"{cond[c]:12s} ship {ship_load[c]:5.0f}  total {load[c]:5.0f} kW -> {n_sets} sets at {load[c] / (n_sets * gen):.0%}")
print(f"PTI motor: {P_PTI:.0f} kW at 7.5 kn, {P_PTI_8:.0f} kW at 8 kn -> 900 kW")


# ---------------------------------------------------------------
# 7) FUEL FOR ONE ROUND VOYAGE
# ---------------------------------------------------------------
# fuel blend: 100% of the voyage in gas mode, 0% in diesel mode (MDO only as pilot fuel)
t_sea = [x / V for x in legs]
t_man = 2.0                                  # h of manoeuvring per port call
t_port = 168 - sum(t_sea) - 3 * t_man        # what is left of the week
port_share = [0.50, 0.30, 0.20]              # Lisbon, Ponta Delgada, Praia da Vitoria (guess for now)


def fuel(hours, P_ME, P_el, extra=1.0):
    # returns hours, ME energy, DG energy (kWh), LNG and pilot fuel (t)
    E_ME = P_ME * hours
    E_DG = P_el / 0.95 * hours               # 0.95 = alternator
    pilot = E_ME * SPOC * extra / 1e6 + E_DG * SEC_DG * 0.01 / LHV_MDO / 1000
    lng = (E_ME * SEC_ME * extra - E_ME * SPOC * extra / 1000 * LHV_MDO) / LHV_LNG / 1000 \
        + E_DG * SEC_DG * 0.99 / LHV_LNG / 1000
    return np.array([hours, E_ME, E_DG, lng, pilot])


ports = ["Lisbon", "Ponta Delgada", "Praia da Vitoria"]
sea_names = ["Lisbon - Ponta Delgada", "Ponta Delgada - Praia da Vitoria", "Praia da Vitoria - Lisbon"]
stages = {}
for i in range(3):
    tp = t_port * port_share[i]
    stages[ports[i]] = (fuel(t_man, 0.15 * MCR, load[1], 1.10)    # manoeuvring, +10% at low load
                        + fuel(0.8 * tp, 0, load[2])              # cargo work 80% of the time
                        + fuel(0.2 * tp, 0, load[3]))             # idle
    stages[sea_names[i]] = fuel(t_sea[i], r["Pserv"], load[0])
total = sum(stages.values())
LNG, pilot = total[3], total[4]

print(f"\nRound voyage: sea {sum(t_sea):.1f} h ({sum(legs):.0f} nm), manoeuvring {3 * t_man:.0f} h, port {t_port:.1f} h")
print("stage                               h   E_ME(MWh)  E_DG(MWh)  LNG(t)  pilot(t)")
for name, s in stages.items():
    print(f"{name:33s} {s[0]:5.1f} {s[1] / 1000:9.1f} {s[2] / 1000:9.1f} {s[3]:7.1f} {s[4]:7.2f}")
print(f"{'Total':33s} {total[0]:5.1f} {total[1] / 1000:9.1f} {total[2] / 1000:9.1f} {LNG:7.1f} {pilot:7.2f}")

print(f"pilot fuel share of the main engine energy = {SPOC / 1000 * LHV_MDO / SEC_ME:.1%}")

CO2 = LNG * 2.750 + pilot * 3.206
CO2e = CO2 + 0.017 * LNG * 28        # 1.7% methane slip, GWP 28
print(f"CO2 = {CO2:.0f} t, CO2e = {CO2e:.0f} t")

# LNG tank: bunkering every 2 round voyages + 10% reserve
V_net = 2 * LNG * 1.10 / 0.45
print(f"LNG tank: {V_net:.0f} m3 net, {V_net / 0.95:.0f} m3 with 95% filling")


# ---------------------------------------------------------------
# PLOTS
# ---------------------------------------------------------------

# fig 1: resistance and power
plt.figure(figsize=(10, 4))
plt.subplot(1, 2, 1)
plt.plot(speeds, [x["RT"] for x in res], "o-", label="RT")
plt.plot(speeds, [x["RF"] for x in res], label="RF(1+k1)")
plt.plot(speeds, [x["RW"] for x in res], label="RW")
plt.plot(speeds, [x["RA"] + x["Rapp"] + x["RB"] for x in res], label="RA+Rapp+RB")
plt.xlabel("V [kn]")
plt.ylabel("R [kN]")
plt.title("(a)")
plt.legend()
plt.grid()

plt.subplot(1, 2, 2)
plt.plot(speeds, [x["PE"] / 1000 for x in res], label="PE")
plt.plot(speeds, [x["PB"] / 1000 for x in res], label="PB")
plt.plot(speeds, [x["Pserv"] / 1000 for x in res], label="PB with sea margin")
plt.axhline(MCR / 1000, color="k", linestyle="--", label="SMCR")
plt.plot(V, r["Pserv"] / 1000, "ro")
plt.plot(V_top, MCR / 1000, "ks")
plt.xlabel("V [kn]")
plt.ylabel("P [MW]")
plt.title("(b)")
plt.legend()
plt.grid()
plt.tight_layout()
plt.savefig(os.path.join(fig_folder, "fig1_resistance_power.png"), dpi=150)

# fig 2: open water diagram and eta0 vs P/D
J = np.linspace(0.05, 1.08, 200)
KT, KQ = KT_KQ(J, PD_final, AE)
plt.figure(figsize=(10, 4))
plt.subplot(1, 2, 1)
plt.plot(J, KT, label="KT")
plt.plot(J, 10 * KQ, label="10KQ")
plt.plot(J, J * KT / (2 * np.pi * KQ), label="eta0")
plt.plot(J, Thrust * 1000 / (1025 * VA**2 * Dp**2) * J**2, "k:", label="KT needed")
plt.plot(prop["J"], prop["KT"], "ko")
plt.ylim(0, 0.8)
plt.xlabel("J [-]")
plt.title("(a) B4-59, P/D = 1.01")
plt.legend()
plt.grid()

plt.subplot(1, 2, 2)
plt.plot(PD_list, eta_list, "o-")
plt.axhline(0.60, color="r", linestyle="--", label="eta0 = 0.60")
plt.plot(PD_final, prop["eta0"], "ks", label="P/D = 1.01")
plt.xlabel("P/D [-]")
plt.ylabel("eta0 [-]")
plt.title("(b)")
plt.legend()
plt.grid()
plt.tight_layout()
plt.savefig(os.path.join(fig_folder, "fig2_propeller.png"), dpi=150)

# fig 3: engine layout fields (corners R4, R2, R1, R3, R4)
n_line = np.linspace(70, 125, 100)
n_MCR = prop["rpm"] * (1 / CSR)**(1 / 3)
plt.figure(figsize=(8, 5))
plt.plot([80, 120, 120, 80, 80], [8 * 0.830, 8 * 1.250, 8 * 1.500, 8 * 1.005, 8 * 0.830], label="8X52DF-S2.0")
plt.plot([82, 108, 108, 82, 82], [6 * 1.335, 6 * 1.755, 6 * 2.110, 6 * 1.600, 6 * 1.335], label="6X62DF-S2.0")
plt.plot([82, 108, 108, 82, 82], [7 * 1.335, 7 * 1.755, 7 * 2.110, 7 * 1.600, 7 * 1.335], label="7X62DF-S2.0")
plt.plot(n_line, MCR / 1000 * (n_line / n_MCR)**3, "k--", label="propeller curve")
plt.plot(n_line, MCR / 1000 * (n_line / n_SMCR)**3, "k:", label="light running")
plt.plot(prop["rpm"], r["Pserv"] / 1000, "ro", label="service")
plt.plot(n_SMCR, MCR / 1000, "ks", label="SMCR")
plt.xlim(70, 125)
plt.ylim(5, 16)
plt.xlabel("n [rpm]")
plt.ylabel("P [MW]")
plt.legend(bbox_to_anchor=(1.02, 1), loc="upper left")
plt.grid()
plt.tight_layout()
plt.savefig(os.path.join(fig_folder, "fig3_engine.png"), dpi=150)

# fig 4: electric load
x = np.arange(5)
plt.figure(figsize=(8, 4))
plt.bar(x, ship_load, label="ship consumers")
plt.bar(x, [P_reefer] * 5, bottom=ship_load, label="reefers")
plt.bar(x, [0, 0, 0, 0, P_PTI], bottom=[s + P_reefer for s in ship_load], label="PTI motor")
plt.axhline(0.85 * 2 * gen, color="k", linestyle="--", label="2 sets at 85%")
plt.axhline(0.85 * 3 * gen, color="k", linestyle=":", label="3 sets at 85%")
plt.xticks(x, cond)
plt.ylabel("P [kW]")
plt.ylim(0, 5000)
plt.legend(loc="upper left", ncol=2)
plt.grid(axis="y")
plt.tight_layout()
plt.savefig(os.path.join(fig_folder, "fig4_electric.png"), dpi=150)

plt.show()

