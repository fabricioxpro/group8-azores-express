"""inputs.py : EVERY input of the hold-capacity project, by stage, and where each number comes from.

This is the only file you need to change for your own ship. main.py, the stage files and deadweight.py read it.

THE BRIEF: Baseline A, Azores Express (0.2 Ship Design Project, slide 4)
    container ship, gearless, 1 300 TEU, forward superstructure, aft engine room, bow thruster
    Lisbon - Ponta Delgada - Praia da Vitoria - Lisbon, one round voyage a week
    18-19 kn (7-8 kn on the generators through a PTI); dual-fuel HFO/LNG, single shaft,
    LNG in tanks or tank containers aft
    the owner gives NO deadweight: it is built up from the cargo, the fuel and the stores (deadweight.py)
Other values: the reference ship of the Design Manual (a 596 TEU feeder, as in the Week 3 programs) and the voyage model
of Baseline A (Voyage_Model_A_Basic.py). Replace them by your own reference ships and say which you changed.
"""

# ==== STAGE 1. A. THE BRIEF and the designer's choices ================================================================
N_TEU = 1300           # total containers (TEU), from the owner's brief (Baseline A)
s_H = 0.45             # share carried in the hold (a choice). Used when a stage file runs alone; main.py sweeps it:
S_H_MIN, S_H_MAX = 0.30, 0.50  # main.py: the range of shares in the hold (the manual sweeps 0.30 to 0.50)
N_SHARES = 10          # main.py: how many shares, evenly spaced from S_H_MIN to S_H_MAX (both included)
add_row, add_tier = 1, 1   # 0 or 1: one more row or tier than the whole number of step 3

# ==== STAGE 1. B. FROM SIMILAR SHIPS: the lengths at the ends of the ship =============================================
# In metres (USE_RATIOS = False) or as fractions of the length L (USE_RATIOS = True).
USE_RATIOS = False
L_AP_m, L_ER_m, L_FP_m = 4.0, 17.6, 15.1     # aft peak, engine room, fore peak (m)
r_AP, r_ER, r_FP = 0.035, 0.156, 0.134       # the same three as fractions of L

# ==== STAGE 1. C. FROM A REFERENCE SHIP (Design Manual I.3, I.5, III.1), metres =======================================
w_DH, h_DB, h_CO, c_HC = 2.1, 0.8, 1.6, 0.49   # double hull, double bottom, coaming, margin under the hatch cover
LS_CALIB = 1.0        # G8 (STU-D5.1, 8 Dec 2026): 1.12 = the mean of light ship / model on 5 ships, kept as a SENSITIVITY only
#   (R01, R02, Vera Rambow, Elbblue, Raquel S: 0.96-1.27); the groups keep their centres. 1.0 = the course model
H_DB_SOLAS = True      # G8 (8 Dec 2026, course correction): h_DB = B/20 (SOLAS II-1/9.2), set in Stage 1 from the rows
t_cover = 0.6                                  # hatch cover
n_l = 2                                        # deck bays over the engine room
BRIDGE = "forward"                             # "forward", the deckhouse on the forecastle over the
                                               # fore peak (the brief); "aft", over the engine room
x_eye, h_eye = 10.8, 1.8                       # officer's eye: distance from the stern (aft bridge), height above the
                                               # bridge deck
x_eye_fwd = 4.0                                # m, the eye aft of the FP with the forward bridge (ASSUMED)
C_B_assumed = 0.68                             # assumed block coefficient: k_U, the first hull, the start of Stage 3

# ==== STAGE 1. D. FROM TABLES AND STANDARDS ===========================================================================
g_BC, g_BF = 0.15, 0.08                        # beam gaps, Table 2.9.2 (lower values)
b_c, h_c = 2.438, 2.896                        # high-cube container: width, height
gap = 0.013                                    # gap added to each tier (m)
# The bay is built from its parts. One hold is two
# 20 ft bays in one set of cell guides, plus the space for one transverse bulkhead:
#     hold_len = 2 l_c + 2 g_LB + g_LF + t_BH        bay = hold_len / 2
g_LB, g_LF, l_c = 0.115, 0.180, 6.058          # cell-guide clearances at the hold ends and between the two boxes;
                                               # 20 ft container length (m)
t_BH = 0.574           # length taken by one transverse bulkhead, per hold (m). 0.574 gives a bay of 6.55 m;
                       # a real box or corrugated bulkhead takes 0.8 to 1.2 m
hold_len = 2 * l_c + 2 * g_LB + g_LF + t_BH    # length of one hold, 13.10 m
bay = hold_len / 2                             # length of one bay, 6.55 m

# ==== STAGE 2. THE HULL FORM (make_hull.py) ===========================================================================
LCB = -1.0             # centre of buoyancy, per cent of L from midship (+ forward); the KCS has about -0.7
deck_pitch = 2.464     # m, container pitch across the deck

# ==== STAGE 3. A. FROM THE BRIEF ======================================================================================
V = 18.0               # knots, the CONTRACT speed of the brief (18-19 kn): it sizes the ship (C_B, power, MCR,
                       # machinery, propeller). The brief's lower end, so that the EEDI is met. The speed the ship
                       # sails at in the weekly service is V_OP, computed at the end of this file
                       # G8 (STU-D1.3, 6 Dec 2026): kept, Group 8 decision (Key decisions, contract speed). On the
                       # course hull 18.5 kn fails the EEDI (-1.5 %) and 19.0 kn (-8.8 %); V_OP sets the fuel

# ==== DEADWEIGHT (deadweight.py): not given by the owner, built up from the brief =====================================
t_per_TEU = 10.0       # t per TEU, design (homogeneous) weight: 1 300 x 10 = 13 000 t of cargo,
                       # as Weight_and_CoG_Basic.py (the voyage model uses 12 t per LOADED TEU, but the ship
                       # sails part empty)
ROUND_NM = 1709.0      # nm, one round voyage: 780 + 92 + 837 (Voyage_Model_A_Basic.py)
ROUND_DAYS = 7.0       # days, one round voyage a week
SEA_MARGIN = 1.03      # 3 % more time at sea for weather (voyage model)
N_BUNKER = 1           # round voyages between LNG bunkerings at Lisbon (STU-D1.4; a design variable of
                       # the optimization)
FUEL_RESERVE = 0.3     # round voyages of reserve (Papanikolaou 2.15.7: C = 1.2 to 1.4)
VOYAGES_ON_BOARD = N_BUNKER + FUEL_RESERVE   # fuel carried, in round voyages
SFOC_LNG = 147.0       # g/kWh, main engine in gas mode (ASSUMED, voyage model)
PILOT = 1.0            # g/kWh of gas oil as pilot fuel (ASSUMED, voyage model)
# The gensets burn the gas oil that electric.py gives.
# Water, stores, crew and constants are items, at the rates of Lecture 3.1
# (notebook H2), over the days of fuel on board (VOYAGES_ON_BOARD x ROUND_DAYS); CREW is in the building cost block
# G8: CREW = 21 persons on board (berths) since 7 Dec 2026, see the building cost block
CREW_T = 0.135         # t per person, crew and luggage
PROV_T_DAY = 0.010     # t per person per day, provisions
FW_T_DAY = 0.135       # t per person per day, fresh water
LUB_SHARE = 0.04       # lubricants, share of the fuel (Papanikolaou 2.15.7: 3-5 %)
# G8 (STU-D3.2/D3.4/SP07.1, 7 Dec 2026): the HFO back-up of the brief (dual-fuel LNG/HFO) and of Key decisions
# (reserves: one round voyage in diesel mode if an LNG delivery fails). It is carried full and not burnt in normal
# service: deadweight, double-bottom tanks, stability and port draughts, but no fuel cost and no CO2. Grade: a
# residual fuel oil (ISO 8217 RM grade) of at most 0.10 % sulphur (ULSFO), so the diesel mode meets the 0.10 % limit
# of the North-East Atlantic ECA (MEPC.407(84), 0.10 % S from 1 Sep 2028, mainland Portugal's EEZ) and of EU ports
# at berth with no scrubber; outside the ECA the global 0.50 % cap is met too.
HFO_BACKUP_VOYAGES = 1.0  # G8 round voyages of main engine in diesel mode at V_OP (Key decisions) (ASSUMED)
SFOC_HFO = 178.3          # G8 [EQUIPMENT] g/kWh, WinGD X62DF-S2.0 diesel mode, R1, ISO (wingd.com, checked 3 Dec)
RHO_HFO = 0.95            # G8 t/m3, residual fuel oil (ISO 8217 RMG 380 max. 0.991; ULSFO blends lighter) (ASSUMED)
RHO_FW, RHO_LO = 1.000, 0.90  # t/m3, fresh water and lubricating oil (gas oil: RHO_GO, Stage 4) (ASSUMED)
TANK_ALLOW = 0.04      # tank volume over the liquid's: 98 % filling and about 2 % structure (ASSUMED)
P_START = 9605.0       # kW, the power used for the fuel of the FIRST round only (voyage model); then Stage 3 gives it
                       # (the power at the operating speed V_OP)
TOL_DWT = 20.0         # t: the deadweight has settled when it moves less than this between rounds
DWT = None             # set by main.py from deadweight.py in every round (Stage 3 reads it): do not give it here

# ==== ELECTRIC LOAD (electric.py, STU-D3.3) ===========================================================
# Load balance: kW of each condition = sum of installed kW x load factor (Klein Woud and Stapersma 2002, 3.5), for the
# conditions of Papanikolaou (2026) 2.15: at sea, manoeuvring, in port. Each row:
# (consumer group, installed kW, load factor at sea, manoeuvring, in port). A kW given as a text is worked out by
# electric.py: "ME" = ME_AUX x MCR, "thruster" = the bow thruster, "ballast" = the ballast pumps, "reefers" = the plugs.
CONSUMERS = [("main-engine auxiliaries (pumps, fans)", "ME",       0.85, 0.6, 0.1),   # (ASSUMED)
             ("LNG fuel-gas system",                   60.0,       0.8,  0.8, 0.2),   # (ASSUMED)
             ("accommodation, HVAC, galley",           175.0,      0.6,  0.6, 0.6),   # 18 crew (ASSUMED)
                                                          # G8: 175 kW, was 150: x 21/18 persons (ASSUMED)
             ("navigation, communication, lighting",   40.0,       1.0,  1.0, 0.5),   # (ASSUMED)
             ("steering gear",                         80.0,       0.4,  0.6, 0.0),   # (ASSUMED)
             ("windlass and mooring winches",          240.0,      0.0,  0.4, 0.1),   # (ASSUMED)
             ("bow thruster",                          "thruster", 0.0,  0.8, 0.0),   # (ASSUMED load factors)
             ("ballast pumps",                         "ballast",  0.1,  0.2, 0.5),   # (ASSUMED load factors)
             ("bilge, fire, compressors, workshop",    60.0,       0.3,  0.5, 0.3),   # (ASSUMED)
             ("reefer containers",                     "reefers",  1.0,  1.0, 1.0)]   # the average draw (below)
ME_AUX = 0.025         # kW of main-engine auxiliaries per kW of MCR (ASSUMED; the EEDI's P_AE uses 0.025 MCR too)
N_REEFERS = 300        # reefer plugs: about 10 % of the slots (ASSUMED: the brief is silent)
                       # G8 (STU-D3.3, 6 Dec 2026): 300, was 150. Our D2 reference ships: median 22 % of TEU, range
                       # 15-28 %; Azores incumbent Acor B 22 %; chilled and frozen food both ways (group decision
                       # 27 Nov, D2 gf14). ASSUMED. Load factor 1.0 (every plug drawing) kept: conservative
KW_REEFER = 4.4        # kW per reefer, average: 4.38 kW (Yeh et al. 2022, as reported by Sustainable Ships 2026)
F_THRUSTER = 0.10      # kN per m2 of L x T, bow thruster (ASSUMED; Papanikolaou 2026, 5.4, after Brix 1993,
                       # Fig. 5.46). Checked: Bertram, Practical Ship Hydrodynamics: 0.08-0.12 kN/m2 of underwater
                       # lateral area; Carlton, Marine Propellers and Propulsion, Table 14.1, cargo ships 6-10 kp/m2
                       # (0.06-0.10 kN/m2); container ships of 130-200 m at C0 0.150: Cecilie Maersk 0.074 and Nuevo
                       # Leon 0.079 (Portacontentores), Philly CV2600 0.089, an 800 TEU feeder 0.110
C0_THRUSTER = 0.150    # kN per kW, specific thrust of a bow thruster (Papanikolaou 2026, 5.4)
N_BALLAST_PUMPS, BALLAST_HEAD, PUMP_ETA = 2, 30.0, 0.70   # pumps of BALLAST_PUMP_FLOW each; head, m;
                                                          # efficiency (ASSUMED)
PTO_MAX = 0.90         # the shaft generator carries at sea up to this share of its rating (ASSUMED)
ETA_PTO = 0.95         # shaft generator: electric kW / shaft kW (ASSUMED)
DG_MAX_LOAD = 0.85     # the gensets run at no more than this share of their rating (ASSUMED, as Baseline B)
T_MAN = 1.5            # h manoeuvring per call, in and out, part of T_FIXED (ASSUMED)
# Shore power (FuelEU Maritime, Regulation (EU) 2023/1805, Art. 6, as summarised by Lloyd's Register): from 2030,
# container ships over 5,000 GT at berth in TEN-T ports take all their electricity from shore; islands not on the
# mainland grid are exempt
OPS_PORTS = [True, False, False]   # Lisbon (TEN-T); Ponta Delgada and Praia da Vitoria exempt (not on the
                                   # mainland grid)
OPS_FROM = 2030        # first year
PRICE_SHORE = 0.15     # EUR per kWh from shore (ASSUMED)

# ==== STAGE 3. B. FROM THE REFERENCE SHIP AND THE MANUAL (sections 6.1 to 6.6) ========================================
C_N = 403.0                       # Admiralty constant of the reference ship (Manual 6.1): only the check printed
                                  # beside Holtrop-Mennen (power.py), and stage3.py run without a hull
# g_LB, g_LF, l_c: in Stage 1. D; Stage 3 also uses them for the hatch coamings, eq. (6)
C_ST, C_1 = 0.093, 0.40           # Schneekluth steel constant; C_BD constant (Manual 6.3: 0.25 small, 0.40 large flare)
                                  # one constant for Stage 3, freeboard and tonnage
K_OT, R_frac = 0.36, 0.02         # outfit, t per m2; reserve margin (Manual 6.5)
C_DH = [57, 55, 52, 53, 40]       # deckhouse weights, kp per m3, layers I-IV and wheelhouse (Manual 6.3)
dh_l, dh_layers = 12.0, 5         # deckhouse length (m) and number of layers
rpm, mach_exp = 100.0, 0.84       # engine speed; exponent of the main-engine weight 12 (MCR/rpm)^0.84, eq. (28)
                                  # G8 (STU-D3.3, 6 Dec 2026): 100 rpm, was 500. 2-stroke WinGD X62DF-S2.0, direct
                                  # drive: speed range 82-108 rpm (wingd.com). ASSUMED inside it; SP02 sets the
                                  # propeller rpm (B-series optimum) and the engine's point in its layout field
ME_MASS = (55.0, 45.0)            # G8 [EQUIPMENT] main-engine mass, t = a + b x cylinders: WinGD X62DF-S2.0, 6 cyl
                                  # 325 t, 7 cyl 370 t (wingd.com); 5 cyl 280 t by the same line (ASSUMED). Watson's
                                  # 12 (MCR/rpm)^0.84 gives about twice the maker's mass for this engine; None: Watson
                                  # 0.84 from Watson (1998); Papanikolaou 2.15.6 D prints no
                                  # exponent; the formula takes the MCR = P / ENGINE_LOAD

# ==== LNG FUEL TANK (lng_tank.py): one IMO type C tank on deck over the engine room ======================
LNG_RHO = 0.45         # t/m3 of LNG
LNG_FILL = 0.95        # loading limit: IGF Code 6.8, 98 % x the density ratio
LNG_HEEL = 0.05        # share of the tank left as heel, to keep it cold (ASSUMED)
TANK_T_M3 = 0.5        # t of empty tank per m3 of tank volume (ASSUMED: no published figure found, check a maker)
TANK_SIDE = 1.0        # m clear of each side (ASSUMED): the tank lies athwartships, its length the deck
                       # width less these
TANK_SIDE_IGF = True   # G8 (STU-D7.6, 7 Dec 2026) [RULE] the tank ends at least B/5 or 11.5 m, whichever is less,
                       # from the ship side: IGF Code 5.3.3.1 (deterministic). The course's 1.0 m fails it and passes only
                       # by the alternative 5.3.4 (fCN 0.0020 < 0.04, d7_igf.py). Cost on the D6 ship: GM -0.02 m, no TEU,
                       # no price change (the tank is shorter and fatter: 16.2 m x 7.13 m for 650 m3). False: the course
TANK_CLEAR_X = 0.5     # m clear forward and aft of the tank, along the ship (ASSUMED)
TANK_SADDLE = 1.0      # m from the deck to the bottom of the tank: the saddles (ASSUMED)

# ==== STAGE 3. C. THE POWER (power.py): Holtrop-Mennen on the hull =======================================
# Holtrop & Mennen (1982), Holtrop (1984); the chain of Lecture 2.4. The form (C_M, C_WP, LCB, bulb, transom) comes
# from the hull of make_hull; these are the appendages, the propeller and the margins.
ETA0 = 0.589           # open-water efficiency of the propeller (STU-D3.3). G8 (STU-SP02.3, 7 Dec 2026): the course's
                       # 0.60 checked by SP02 (Wageningen B4-72 at 108 rpm, 18.0 kn with the sea margin): 0.51 for
                       # D = 0.70 T (P/D 1.56, beyond the series), 0.589 for D = 0.80 T (P/D 1.12). Same value for every
                       # D6 candidate (limitation: the real value depends on each hull's draught)
ETA_SG = 0.99          # shaft line and reduction gear (ASSUMED)
                       # G8 (STU-D3.3, 6 Dec 2026): 0.99, was 0.97. Direct drive, no reduction gear: shaft line
                       # bearings only (ASSUMED, as our D3 Rev 6; Klein Woud and Stapersma 2002: 0.98-0.99)
SEA_POWER = 0.10       # sea margin on the power: weather and fouling (MAN; Papanikolaou: 10-25 %, typically 15 %)
                       # 0.10, the low end of the range
                       # G8 (STU-SP02.2, 6 Dec 2026): kept at 0.10, Group 8 decision (Key decisions, margins; was 0.15
                       # in our D1). The ship needs only V_OP of the 18.0 kn it is sized for: the speed reserve
                       # carries the weather. 0.15 and 0.20 are D6 sensitivity cases (0.20 fails the EEDI)
K2_APP = 1.5           # 1 + k2 of the rudder (Holtrop 1984: rudder behind skeg 1.5-2.0) (ASSUMED); its wetted area is
                       # 2 x RUDDER_H x RUDDER_L of the building cost block
C_STERN = 0.0          # afterbody shape: -25 pram, -10 V, 0 normal, +10 U sections (ASSUMED: normal)
DP_T = 0.80            # propeller diameter / draught (ASSUMED, single screw). G8 (STU-SP02.4, 7 Dec 2026): 0.70 -> 0.80
                       # for eta0 0.589 at 108 rpm (EEDI met); the propeller is immersed in ballast by the SP07 ballast
                       # plan (aft draught about 1.25 D)
Z_BLADES = 4           # blades
K_KELLER, AE_MIN = 0.2, 0.30   # Keller's constant for a single screw; the least blade area ratio used
SHAFT_H = 0.55         # height of the shaft above the keel / propeller diameter (ASSUMED)
D_THRUSTER, C_BTO = 1.5, 0.003 # bow thruster tunnel diameter, m (ASSUMED); its resistance coefficient (Holtrop 1984:
                               # 0.003-0.012, the lower value for openings in the cylindrical part of the bow)
SPEED_CURVE = (10.0, 20.0, 0.5)   # kn: from, to and step of the speed-power curve of the report (power.curve).

# ==== CONTROL (main.py) ===============================================================================================
MAX_ROUNDS = 6         # hull -> count -> close; a loop must have a limit
MAX_PASSES = 50        # passes of the draught loop of Stage 3
TOL_CB, TOL_T = 0.003, 0.05       # MOVED (the ship changed) if the closed C_B or T differ more than this
                                  # from the hull's
SHOW_PASSES = False    # True: print every pass of the draught loop
SHOW_ROUNDS = False    # True: print every round of every share (long); False: one line per share and the table

# ==== STAGE 4. STABILITY (stage4.py, main.py) ========================================================================
GM_MIN = 0.30          # m, minimum GM at departure and arrival (Papanikolaou 2.18.7: not less than about 0.30-0.35 m;
                       # the IS Code 2008 minimum is 0.15 m)
GM_HIGH = 0.60         # m, upper end of Table 2.39 for container ships: above it the ship is stiff (only a note)
KG_ST, KG_OT, KG_M = 0.59, 0.955, 0.41   # KG of steel, outfit, machinery as shares of D_S (Table 2.19)
KG_RES = 1.2           # the reserve sits 20 % above the KG of the groups
VCG_BOX = 0.45         # centre of gravity of a container, share of its height above its base (ASSUMED)
# the LNG is in its tank on deck, at the tank's centre (lng_tank.py)
KG_STORES = 0.60       # water, stores, crew, share of D (ASSUMED)
ARRIVAL = 0.10         # share of fuel and stores left at arrival
GM0_IS = 0.15          # m, IS Code minimum initial GM, checked in the two BALLAST conditions (information only)
FS_L, RHO_GO = 10.0, 0.85   # one slack gas-oil double-bottom tank each side at arrival: length (m), density (t/m3)
TANK_NET = 0.97        # share of a ballast tank's moulded volume that holds water (frames, girders) (ASSUMED)
RHO_BW = 1.025         # t/m3, sea water ballast
BALLAST_MODE = "add_to_dwt"   # "add_to_dwt": ballast is deadweight, Stage 3 closes the ship again (new T, Delta, power)
                              # "keep_draught": the ship keeps its draught; the same weight of containers stays ashore
TOL_BALLAST = 20.0     # t: the ballast has settled when it moves less than this between rounds
MAX_BALLAST_ROUNDS = 10        # rounds Stage 4 -> Stage 3; a loop must have a limit

# ==== MAIN. THE CANDIDATES (main.py) ==================================================================================
# main.py sweeps these (add_row, add_tier) versions for every share, 4 x N_SHARES candidates.
# They replace, in main.py only, the line "add_row, add_tier = 1, 1" of Stage 1 above
# (stage1.py run alone still uses it).
COMBOS = [(0, 0), (0, 1), (1, 0), (1, 1)]

# ==== STAGE 4. FREEBOARD (freeboard.py): ICLL 1966/88, type B, as Freeboard_Basic.py ==================================
FB_TYPE = "B"          # "A": liquid cargo in bulk only; "B": all other ships
FB_LF = 1.022          # freeboard length / L_PP (ASSUMED)
FB_C4 = C_1            # flare above the waterline, C_B at 0.85 D: 0.25 small, 0.40 large (container ships);
                       # the C_BD constant of Stage 3, one value
FB_TDECK = 0.015       # m, deck stringer plate
FB_E = 0.07            # effective length of enclosed superstructures / L: a forecastle of 0.07 L (ASSUMED)
FB_FC_H = 2.6          # m, height of the forecastle above the freeboard deck (ASSUMED)
FB_C_WF = 0.78         # waterplane coefficient of the fore body at 0.85 D (ASSUMED)

# ==== ECONOMICS (economics.py) ======================================================================================
# Sources: Voyage_Model_A_Basic.py (week 3) for the route, ports and prices; Tonnage_Basic.py (week 4) for the tonnage;
# Newbuilding_Cost_Basic.py (week 4) for the building cost; the course synthesis model (notebook H3) for the finance.
# Money in EUR; USD prices are converted at FX. [DESIGN] from the ship, [EQUIPMENT] from the equipment, [YARD] from the
# yard or the market, [ASSUMED] a value of this program to replace with your own and its source.

# ---- E1. THE ROUND VOYAGE (Voyage_Model_A_Basic.py, sections B and C) ------------------------------------------------
PORTS = ["Lisbon", "Ponta Delgada", "Praia da Vitoria"]
DIST = [780.0, 92.0, 837.0]       # nm, leg after each port; their sum is ROUND_NM of the deadweight block
LOAD = [1000, 460, 260]           # TEU loaded at each port (ASSUMED)
DISCH = [680, 650, 390]           # TEU discharged at each port (ASSUMED)
CRANES = [3, 2, 2]                # quay cranes at each port, the ship is gearless (ASSUMED)
CRANE_RATE = 25.0                 # moves per hour per crane (ASSUMED)
TEU_PER_BOX = 1.6                 # mix of 20 ft and 40 ft boxes (ASSUMED)
T_FIXED = 4.0                     # h per call: pilot, mooring, services, papers (ASSUMED)
BUFFER = 6.0                      # h kept spare in the week for delays (ASSUMED)
# G8 (STU-D4.1, 6 Dec 2026): LOAD, DISCH, CRANES, CRANE_RATE, TEU_PER_BOX, T_FIXED, BUFFER kept as the course values,
# To be checked: to be replaced by sourced values for Lisbon, Ponta Delgada and Praia da Vitoria. They set V_OP
# (Group 8 decision: fuel, costs, carbon and CII at V_OP). 20 moves/h -> 16.8 kn; buffer 12 h -> 16.3 kn
# G8 (STU-D1.1/D4.1, 7 Dec 2026), sources checked; values unchanged:
#   CRANES [3, 2, 2]: cranes AVAILABLE are sourced, the number working our ship is ASSUMED. Lisbon, Liscont
#     (Alcantara, YILPORT): 5 ship-to-shore cranes (yilport.com, Liscont page) -> 3 on a 1,300 TEU feeder. Ponta
#     Delgada: 3 mobile harbour cranes since the 2025 delivery (RTP Acores; Portos dos Acores tender 2023) -> 2.
#     Praia da Vitoria: 2 mobile harbour cranes since the 2025 delivery (Portos dos Acores, PRR sheet "Aquisicao de
#     grua movel", 2025; it had one before) -> 2. No STS gantry cranes in the Azores ports.
#   CRANE_RATE 25 moves/h: ASSUMED, no terminal figure found. Below the maker's peak for a feeder-size mobile
#     harbour crane (Liebherr LHM 180: up to 35 cycles/h), so a sustained gross rate; 20 moves/h in the D6 tornado.
#   LOAD, DISCH, TEU_PER_BOX, T_FIXED, BUFFER: ASSUMED (no source found); in the D6 tornado.
DAYS_OFF = 10                     # days a year out of service

# ---- E2. PRICES AND TARIFFS, NOVEMBER 2026 (Voyage_Model_A_Basic.py, section D; date yours) --------------------------
FX = 1.0989                       # USD per EUR, ECB reference rate
OC_DAY_USD = 9031.0               # USD per working day: OC + PM of a listed feeder owner, 2026
                                  # (8,785 a day over 355 days)
PRICE_LNG_USD = 1630.0            # USD/t of LNG, Rotterdam
PRICE_MGO_USD = 1191.0            # USD/t of gas oil (pilot fuel and generators)
PD_CALL = [6000, 5500, 5500]      # EUR per call: port and light dues, mooring, agency (ESTIMATE)
TP_CALL = [9000, 6000, 6000]      # EUR per call: pilotage and towage (ESTIMATE)
CHC_BOX = 200.0                   # EUR per box moved (liner terms: the owner pays)
BUNKER_CALL_EUR = 15000.0         # EUR per LNG bunkering at Lisbon: truck or barge fee (ASSUMED until a supplier's
                                  # quote); paid every N_BUNKER round voyages

# ---- E3. TONNAGE (Tonnage_Basic.py: ITC 69 Reg. 3 and 4; Papanikolaou 2.17.2, method B.3) ----------------------------
# The hull to the deck uses FB_C4 (flare) of the freeboard block; the hatchways are the holds' cell length x the hold
# width (B - 2 w_DH) x h_CO, as Stage 3 counts the coamings.
S_F, S_A = 0.0, 0.0               # m, sheer at the forward and aft perpendicular (0: straight deck)
CAMBER, C3 = 0.0, 0.55            # m, camber of the upper deck at the centreline (0: flat deck); fullness of its area
ERECTION_LAYER = 2.8              # m, height of one deckhouse layer (ASSUMED, Tonnage_Basic.py)
ERECTIONS = [                     # (name, length, breadth, height) in m, each a box (ASSUMED, as the example
                                  # of Tonnage_Basic.py). The deckhouse length and layers are those of Stage 3
                                  # (dh_l, dh_layers), so one change moves both its weight and its volume
    ("forecastle", 9.0, 18.0, 2.6),
    ("deckhouse", dh_l, 18.0, dh_layers * ERECTION_LAYER),
    ("wheelhouse", 8.0, 24.0, 3.0),
    ("engine casing", 10.0, 8.0, 3.0),
]
K_HOLD = 0.62                     # cargo spaces / hull volume below the upper deck (0.60 to 0.77)
N1_PAX, N2_PAX = 0, 0             # passengers (cargo ship: 0)

# ---- E4. BUILDING COST (Newbuilding_Cost_Basic.py, the nine groups; its example is a 1,300 TEU feeder) ---------------
# The design values (L, B, D, T, C_B, speed, GT, hold volume, steel weight, power, TEU, hatches) come from the closed
# ship. The engine: 4-stroke medium-speed dual-fuel engine at rpm (Stage 3), reduction gear, controllable-pitch
# propeller and a PTO/PTI on the shaft (the brief's 7-8 kn on the generators through a PTI) (ASSUMED).
# G8 (STU-D3.3, 6 Dec 2026): Group 8 decision: 2-stroke low-speed dual-fuel engine (Otto, low pressure: WinGD
# X62DF-S2.0 type), direct drive, fixed-pitch propeller (Wageningen B-series, SP02), shaft generator/motor on the
# shaft line with a frequency converter for the PTO and the PTI get-home. Changed below: KW_PER_CYL, BORE, STROKES,
# GEAR_T, PITCH; with rpm, ETA_SG, ME_MASS (Stage 3) and C_SLIP (carbon).
ENGINE_LOAD = 0.90                # service power / MCR (ASSUMED): a 10 % engine margin (the voyage model,
                                  # Voyage_Model_A_Basic.py, runs at 85 %: 9,605 kW of 11,300 kW)
KW_PER_CYL = 2110.0               # [EQUIPMENT] kW per cylinder of a 51 cm bore medium-speed DF engine
                                  # (ASSUMED, check maker)
                                  # G8: 2,110 kW, was 1,050: WinGD X62DF-S2.0 R1 rating, 108 rpm (wingd.com)
BORE = 620.0                      # [EQUIPMENT] cylinder bore, mm (ASSUMED)  G8: 620, was 510 (X62DF)
STROKES = 2                       # [EQUIPMENT] 2- or 4-stroke main engine  G8: 2, was 4
GEAR_T = 0.0                      # [EQUIPMENT] reduction gear mass, t (ASSUMED)  G8: 0, was 35: direct drive
PITCH = "fixed"                   # [EQUIPMENT] "fixed" or "controllable" propeller  G8: fixed, was controllable
N_ENGINES, N_PROPELLERS, SHAFT_LEN = 1, 1, 20.0          # [DESIGN] single shaft; shaft line length, m
N_ER_FANS, ER_FAN_FLOW = 4, 40000.0                       # [EQUIPMENT] engine room fans, m3/h each
LABOUR_COST = 30.0                # [YARD] EUR per hour per worker
CREW, PASSENGERS = 21, 0          # [DESIGN] crew members; passengers
CABIN_AREA = 408.0                # [DESIGN] total area of the cabins, m2 (ASSUMED)
# G8 (STU-D3.2/D4, 7 Dec 2026): the crew split of Key decisions. CREW = 21, was 18: the persons on board the ship is
# designed for (berths: 16 crew + a gas-system engineer + 4 spare for riding crew, cadets, superintendents), so the
# stores, the accommodation and the life-saving appliances are sized for the most people who can be on board.
# CABIN_AREA 350 -> 408 m2, the course's 19.4 m2 per person x 21 (ASSUMED). The 16 who sail in normal service
# (CREW_SERVICE) are paid through OC_DAY_USD, a lump sum per day of a listed feeder owner that already includes the
# manning of a feeder of this size: the program has no per-person wage, so CREW_SERVICE enters no equation; it is
# the number D4 quotes for the operating cost. Actual minimum: the flag's safe-manning document (DGRM).
CREW_SERVICE = 16                 # G8 [DESIGN] crew in normal service (Key decisions; D2 gf15) (ASSUMED)
MH_PER_T, F1, WASTE = 40.0, 0.15, 0.08                    # [YARD] man-hours per t of steel; consumables share;
                                                          # cutting loss
STEEL_PRICE = 750.0               # [YARD] EUR per t of plates and profiles
N_DELIVERIES, COST_DELIVERY = 30, 2000.0                  # [YARD] steel deliveries to the yard, EUR each
S_UW, S_AW, S_IN = 5000.0, 3500.0, 30000.0                # [DESIGN] painted areas, m2 (ASSUMED): under water,
                                                          # above water, inside
T_UW, T_AW, T_IN = 300.0, 250.0, 200.0                    # [EQUIPMENT] coating thickness, micron
N_ANCHORS, ANCHOR_T = 2, 5.0      # [EQUIPMENT] anchors, t each
CHAIN_D, CHAIN_LEN, CHAIN_GRADE = 64.0, 550.0, 2          # [EQUIPMENT] chain diameter mm, length m, grade 1-3
N_CRANES, CRANE_T, CRANE_REACH = 0, 0.0, 0.0              # [EQUIPMENT] ship cranes (gearless)
RUDDER_L, RUDDER_H = 5.0, 8.0     # [DESIGN] rudder chord and height, m (ASSUMED)
WINDLASS_CHAIN_D, CAPSTAN_T = 64.0, 10.0                  # [EQUIPMENT] windlass chain mm; capstan traction t
WINCH_PULL_KN, WINCH_DRUMS = 150.0, 2                     # [EQUIPMENT] mooring winch pull kN, drums
DECK_LABOUR_FIX = True            # True: deck-group labour counted in EUR, outside the hours bracket (correction of the
                                  # printed cost model, which counts 0.2 x equipment EUR as hours: about +14 M EUR)
STEAM_T_H = 1.5                   # [EQUIPMENT] steam, t/h
N_COMPRESSORS, COMPRESSOR_FLOW = 2, 100.0                 # [EQUIPMENT] starting air compressors, m3/h each
N_FUEL_PUMPS, FUEL_PUMP_FLOW = 2, 20.0                    # [EQUIPMENT] fuel transfer pumps, m3/h each
N_LO_PUR, N_DO_PUR, N_FO_PUR = 2, 1, 2                    # [EQUIPMENT] purifiers: lube oil, diesel oil, fuel oil
LO_PUR_FLOW, DO_PUR_FLOW, FO_PUR_FLOW = 2.0, 1.5, 3.0     # [EQUIPMENT] m3/h each
SELF_CLEANING, FO_VISCOSITY = True, 1500                  # [EQUIPMENT] purifiers; fuel oil viscosity, Redwood s
BILGE_PUMP_FLOW, FIRE_PUMP_FLOW, BALLAST_PUMP_FLOW = 100.0, 120.0, 600.0   # [EQUIPMENT] m3/h
PROTECTED_VOLUME = 3000.0         # [DESIGN] volume of the fixed firefighting system, m3 (ASSUMED)
N_BOW_THRUSTERS, LATERAL_AREA = 1, 1800.0                 # [DESIGN] bow thrusters; lateral wind area, m2 (ASSUMED)
SCRUBBER = "none"                 # [EQUIPMENT] none: LNG, and gas oil in the ECA
N_DG, DG_CYL, DG_BORE, DG_KW, DG_RPM = 4, 6, 270.0, 900.0, 900.0   # [EQUIPMENT] diesel generators
                                  # G8 (STU-D3.3, 6 Dec 2026): 4, was 3. With the fixed-pitch propeller the gensets
                                  # carry the whole manoeuvring load incl. the bow thruster (~2,500 kW with 300
                                  # reefers); with one out, 3 x 900 = 2,700 kW must carry it (ASSUMED, same unit)
N_TG, TG_KW, N_CLUTCH_G, CLUTCH_G_KW = 0, 500.0, 0, 500.0          # [EQUIPMENT] turbo- and clutch generators: none
N_SHAFT_G, SHAFT_G_KW = 1, 2000.0  # [EQUIPMENT] the PTO/PTI on the shaft, kW (ASSUMED)
                                  # G8 (STU-D3.3/SP02.7, 6 Dec 2026): 2,000 kW, was 800: carries the whole load at
                                  # sea with 300 reefers (1,765 kW <= PTO_MAX x 2,000 = 1,800 kW), so the gensets stop
                                  # at sea; as PTI it drives the ship home on the gensets (brief: 7-8 kn). ASSUMED;
                                  # SP02.7 checks the PTO/PTI modes and the frequency converter
P_INSTALLED_KW = 3000.0           # [DESIGN] electrical power installed, kW (ASSUMED)
COLD_STORE_M3 = 60.0              # [DESIGN] refrigerated provision stores, m3
N_FW_GEN, FW_GEN_T_DAY = 1, 25.0  # [EQUIPMENT] fresh water generators, t/day
NAV_LEVEL = "medium"              # [EQUIPMENT] "low", "medium" or "high"
BOATS = dict(ROWBOATS=(0, 0), OPEN_BOATS=(1, 6), SEMI_CLOSED=(0, 0), CLOSED_BOATS=(0, 0),
             FIRE_RES_BOATS=(1, 25), LIFERAFTS=(2, 25))  # [EQUIPMENT] number, people each
RATE_LNG_M3, LAB_LNG = 3500.0, 0.15        # EUR per m3 of LNG tank incl. fuel gas supply; labour share (ASSUMED)
RATE_DF_KW, LAB_DF = 60.0, 0.0             # EUR per kW, dual-fuel engine extra over a diesel engine (ASSUMED)
RATE_CELL_TEU, LAB_CELL = 500.0, 0.30      # EUR per TEU in the hold, cell guides (ASSUMED)
RATE_SHORE, LAB_SHORE = 600000.0, 0.30     # EUR lump sum, shore connection on board (ASSUMED)
# LNG_RHO, LNG_FILL: in the block LNG FUEL TANK; the tank volume comes from lng_tank.py
DESIGN_ENGINEERING, CLASS_CERTIFICATION, YARD_OVERHEADS, CONTINGENCY, PROFIT = 0.06, 0.015, 0.15, 0.05, 0.08  # ASSUMED

# ---- E5. FINANCE (course synthesis model, notebook H3; Buxton 1976) --------------------------------------------------
DISCOUNT = 0.08                   # owner's required return before tax (ASSUMED)
LIFE = 25                         # economic life, years
LOAN_SHARE, LOAN_RATE, LOAN_YEARS = 0.70, 0.055, 12       # loan: share of the price, rate (6M Euribor + margin), years
SCRAP_USD_LDT = 270.0             # USD per tonne of light ship, demolition, Sep 2026
FREIGHT_SCAN = [0.8, 0.9, 1.0, 1.1, 1.2]                  # the NPV curve: market freight as multiples of the RFR

# ==== COMPLIANCE (compliance.py) AND CARBON (economics.py, part 6) ================================================
# Sources: MARPOL Annex VI Reg. 24 and the 2022 EEDI Guidelines, MEPC.364(79); Reg. 28 and MEPC.338(76), MEPC.353(78),
# MEPC.354(78), MEPC.400(83) (CII); MEPC.407(84) (North-East Atlantic ECA); Directive 2003/87/EC as amended by
# Directive (EU) 2023/959 (EU ETS); Regulation (EU) 2023/1805 (FuelEU Maritime). [RULE] a value a rule sets.

# ---- C1. THE CALENDAR ------------------------------------------------------------------------------------------------
CONTRACT_YEAR = 2027              # building contract (ASSUMED)
DELIVERY_YEAR = 2029              # first year in service (ASSUMED); the life is DELIVERY_YEAR to
                                  # DELIVERY_YEAR + LIFE - 1

# ---- C2. THE FUELS, per gram of fuel ---------------------------------------------------------------------------------
#              CO2      CH4      N2O      LCV MJ/g  WtT gCO2e/MJ    [RULE] FuelEU Annex II (CO2 as MEPC.364(79))
FUELS = {"LNG": (2.750, 0.0,     0.00011, 0.0491,   18.5),
         "MGO": (3.206, 0.00005, 0.00018, 0.0427,   14.4)}
C_SLIP = 1.7                      # [RULE] % of the LNG slipped unburnt: LNG Otto, dual fuel, medium speed (FuelEU
                                  # Annex II default); taken for the ETS too (ASSUMED: the same default)
                                  # G8 (STU-D4.2, 6 Dec 2026): 1.7, was 3.1: FuelEU Annex II default for LNG Otto
                                  # (dual fuel slow speed), the 2-stroke X-DF. The gensets burn gas oil: no slip
GWP_FUELEU = (25.0, 298.0)        # [RULE] CH4, N2O, 100 years: Directive (EU) 2018/2001, Annex V C.4 (FuelEU)
GWP_ETS = (28.0, 265.0)           # [RULE] CH4, N2O, 100 years: Delegated Regulation (EU) 2020/1044 (MRV, ETS)

# ---- C3. EEDI (STU-D7.1) ---------------------------------------------------------------------------------------------
EEDI_REF = (174.22, 0.201)        # [RULE] container ship reference line, a x DWT^-c (Reg. 24, Table 2)
EEDI_CAPACITY = 0.70              # [RULE] container ships: Capacity = 70 % of the DWT (MEPC.364(79), 2.2.3.3)
EEDI_PTO = True                   # count the shaft generator (N_SHAFT_G x SHAFT_G_KW) in the EEDI, option 1 of
                                  # MEPC.364(79) 2.2.5.2: it supplies the ship at sea
SFC_AE = 200.0                    # g/kWh of gas oil, diesel generators (ASSUMED, check maker)

# ---- C4. CII (STU-D7.1) ----------------------------------------------------------------------------------------------
CII_REF = (1984.0, 0.489)         # [RULE] container ship reference line, a x DWT^-c (MEPC.353(78))
CII_BANDS = (0.83, 0.94, 1.07, 1.19)   # [RULE] exp(d1..d4), container ships (MEPC.354(78)): A | B | C | D | E
CII_Z = {2023: 5.0, 2024: 7.0, 2025: 9.0, 2026: 11.0,             # [RULE] % below the 2019 line: MEPC.338(76)
         2027: 13.625, 2028: 16.25, 2029: 18.875, 2030: 21.5}    # [RULE] MEPC.400(83)
CII_Z_STEP = 2.625                # % a year after 2030: the 2027-2030 trend (ASSUMED: not yet set by IMO)
# G8 (STU-D7.1, 6 Dec 2026): the reefer correction of the CII, MEPC.355(78) (CII Guidelines G5) 4.3.1 and
# Appendix 1 Part A: the fuel for the reefers' electricity, times (0.75 - 0.03 y), y = year - 2023, is taken off the
# CO2 of the attained CII. Ship without reefer monitoring: C_x = 2.75 kW per reefer, 24 h a day, at sea and in port.
CII_G5_REEFER = True              # G8 [RULE] apply the G5 reefer correction (False: the course CII, no correction)
CII_REEFER_KW = 2.75              # G8 [RULE] C_x, kW per reefer, G5 App. 1 Part A (default without monitoring;
                                  # a metered ship deducts its measured kWh: our load table uses KW_REEFER)
CII_G5_YEAR0 = 2023               # G8 [RULE] y = 0 in 2023, the factor reaches 0 in 2048 (ASSUMED: not below 0)

# ---- C5. THE NORTH-EAST ATLANTIC ECA (STU-D7.5, MEPC.407(84)): Lisbon inside, the Azores EEZ outside --------------
ECA_TIER3_CONTRACT = 2027         # [RULE] NOx Tier III for ships contracted from 1 Jan 2027 (in force 1 Sep 2027)
ECA_SOX_YEAR = 2028               # [RULE] 0.10 % sulphur from 1 Sep 2028
ECA_NM = [200.0, 0.0, 200.0]      # nm of each leg inside the ECA: the mainland EEZ, 200 nm (ASSUMED)
                                  # G8 (STU-D7.5, 7 Dec 2026): [RULE] North-East Atlantic ECA, MEPC.407(84), adopted
                                  # 1 May 2026, in force 1 Sep 2027, 0.10 % S from 1 Sep 2028: EEZs of the mainlands
                                  # of PT, ES, FR, UK, IE, IS, FO, GL up to 200 nm. The Azores EEZ is not in it, so
                                  # 200 nm of the Lisbon legs and none of Ponta Delgada - Praia da Vitoria
MGO_S = 0.10                      # % sulphur of the gas oil, DMA (ASSUMED)
TIER3_GAS_MODE = True             # the dual-fuel engine meets Tier III in gas mode (ASSUMED, check maker)

# ---- C6. PORT DRAUGHTS (STU-D7.3), even keel ------------------------------------------------------------------------
PORT_T_MAX = [14.5, 10.0, 10.0]   # m. Lisbon: Liscont berth 1 (Yilport). Ponta Delgada: over 10 m is restricted
                                  # manoeuvrability (port rules, Edital 01/2008). Praia da Vitoria: ASSUMED, to confirm
                                  # G8 (STU-D1.1/D7.3, 7 Dec 2026), checked, values unchanged. Lisbon 14.5 m: Liscont
                                  # berth 1, 400 m (yilport.com). Ponta Delgada 10.0 m kept: the -12 m berth (565 m)
                                  # allows 10.5 m (portosdosacores.pt), the port rule above is stricter. Praia da
                                  # Vitoria 10.0 m now SOURCED: -12 m berth (~350 m), max. draught 10 m, max. length
                                  # 270 m (portosdosacores.pt, Port of Praia da Vitoria page)
T_PER_TEU_VOY = 12.0              # t per loaded TEU (Voyage_Model_A_Basic.py)
BUNKER_PORT = 0                   # the port where the tanks are filled: Lisbon (ASSUMED)

# ---- C7. CARBON PRICES AND SHARES (economics.py, part 6; STU-D4.2) -------------------------------------------------
EUA = 90.5                        # EUR per t CO2e (Voyage_Model_A_Basic.py, Nov 2026), constant prices
ETS_FREE_UNTIL = 2030             # [RULE] ETS Art. 12(3-b): no allowances for mainland - outermost region
                                  # voyages to 2030
ETS_SHARE = 1.0                   # [RULE] then 100 %: voyages between ports of one Member State and stays in port
FE_REF = 91.16                    # [RULE] gCO2e/MJ, FuelEU Art. 4(2)
FE_CUT = {2025: 2.0, 2030: 6.0, 2035: 14.5, 2040: 31.0, 2045: 62.0, 2050: 80.0}    # [RULE] % below FE_REF, Art. 4(2)
FE_LEG = [0.5, 0.5, 0.5]          # [RULE] share of the energy of each leg: to or from an outermost region, Art. 2(1)(c)
FE_PORT = [1.0, 1.0, 1.0]         # [RULE] share of the energy of the stay in each port, Art. 2(1)(a)
FE_FREE_UNTIL_LEG = [0, 2029, 0]  # [RULE] Art. 2(4): Portugal exempts the Azores inter-island routes to 2029 (0: none)
FE_FREE_UNTIL_PORT = [0, 2029, 2029]   # and the stays in the Azores ports (ASSUMED: the notice lists the routes)
FE_PENALTY, FE_MJ_T = 2400.0, 41000.0  # [RULE] EUR per t of VLSFO-equivalent and its MJ (Annex IV B); no multiplier

# ==== THE OPERATING SPEED: the least speed that keeps one round voyage a week ========================================
# Voyage_Model_A_Basic.py, sections 1 to 3: the boxes moved and the hours in each port (a fixed time per call and the
# boxes over the cranes), then V_OP = SEA_MARGIN x the round distance / (the week - the hours in port - BUFFER).
# The ship is sized for the contract speed V; it SAILS at V_OP, which sets the hours at sea, the
# fuel, the voyage costs, the carbon and the CII. economics.py prints how it is made and checks V_OP <= V.
def operating_speed():
    """The boxes, the port hours and V_OP from the voyage inputs above. A function, so that
    optimize.py can run it again when it changes a port input (the sensitivity); called once here."""
    global BOXES, T_PORT, V_OP
    BOXES = [(LOAD[i] + DISCH[i]) / TEU_PER_BOX for i in range(len(PORTS))]          # boxes moved in each port
    T_PORT = [T_FIXED + BOXES[i] / (CRANES[i] * CRANE_RATE) for i in range(len(PORTS))]   # h in each port
    V_OP = SEA_MARGIN * sum(DIST) / (ROUND_DAYS * 24 - sum(T_PORT) - BUFFER)            # kn, the operating speed


operating_speed()

# ==== OPTIMIZATION (optimize.py, STU-D6) ============================================================================
LCB_RANGE = [-1.0, -2.0, -3.0, -4.0]   # % L, the LCB of the hull: a design variable
TIE_MCR = 0.005                   # MCRs within 0.5 % of the least are tied: the most TEU is taken
D6_IS_X = dict(s_H=0.5, add_row=0, add_tier=1, n_bunker=1, LCB=-2.0)   # G8 (8 Dec 2026, decision i): the D6
# choice with h_DB = B/20 and the IS Code 2008 Part A 2.2 + 2.3 check of SP07 as one more constraint (../sp07/
# sp07_d6_is.py, same rule as optimize.choose). optimize.choose takes it when it is feasible; None = the course rule
# The grid: the shares and versions of main.py (S_H_MIN..S_H_MAX, N_SHARES, COMBOS) times the bunkering intervals.
# The choice: the least installed power (MCR at the contract speed) among the feasible ships; for that hull, the
# bunkering interval with the least RFR.
N_BUNKER_RANGE = [1, 2, 3, 4]     # round voyages between LNG bunkerings (STU-D1.4)
SHIP_JSON = "baseline_A.json"     # G8 (STU-D10, 9 Dec 2026, change 20): report.py writes our ship to baseline_A.json, as
                                  # the course intends (the course SP02 package reads it), and a copy to SHIP_COPY for our
                                  # own modules. The course's 0.8 m file stays in git (tag course-v5.1). Was "group8_ship.json"
SHIP_COPY = "group8_ship.json"    # G8 (change 20): same content as SHIP_JSON; None = no copy
REPORT_DOCX = "Group8_draft_report.docx"   # G8: the draft report of report_doc.py, in results/
D2_BOUNDS = False                 # G8 (STU-D6.1, 7 Dec 2026): True keeps LOA, B and D inside the 95 % prediction
                                  # intervals of our D2 reference ships (d2_bounds.py); `python optimize.py --d2`
CII_WORST_2029 = "C"              # the worst CII rating accepted in the first year (an owner's target)
HM_RANGE = {"Fn": (0.0, 0.45), "C_P": (0.55, 0.67), "L/B": (6.0, 9.5), "B/T": (3.0, 4.0)}   # Holtrop-Mennen's
                                  # container ships (as compiled in the course notes; to check in the 1982/1984 papers)
EPS_EEDI = [0.0, 0.02, 0.04, 0.06, 0.08]    # epsilon-constraint: the least MCR with EEDI margin >= each value
TORNADO = 0.10                    # +/- share for the sensitivity of the chosen ship
TORNADO_STEP = {"ENGINE_LOAD": 0.05}   # inputs with their own step: 0.90 x 1.10 = 0.99 is no engine margin
TORNADO_INPUTS = ["PRICE_LNG_USD", "PRICE_MGO_USD", "EUA",                 # fuel prices and carbon
                  "CRANE_RATE", "T_FIXED", "SFOC_LNG",                    # port times (they move V_OP) and SFOC
                  "STEEL_PRICE", "LABOUR_COST", "OC_DAY_USD", "DISCOUNT",  # costs and finance
                  "SEA_POWER", "ENGINE_LOAD", "ETA0", "t_per_TEU"]         # design factors: the ship is closed again
