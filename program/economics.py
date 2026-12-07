"""economics.py : the economics of one closed ship

    from economics import run, speed_for_week
    wk = speed_for_week()     # before the ship exists: the ports' times and the speed one round voyage a week needs
    e = run(ship, d_summer)   # ship: the closed ship, main.design(x)["ship"]; d_summer: its summer draught,
                              # compliance.summer_draught(r) (for the net tonnage). A dictionary of the results below

Six parts, each the equations of a course program or a rule made into a function, with the ship's own values put in:
    1. speed_for_week()   the cargo, the port times and the least speed that keeps the week   Voyage_Model_A_Basic.py
    2. tonnage()          gross and net tonnage from the main dimensions (STU-D3.1)           Tonnage_Basic.py
    3. voyage_year()      one round voyage and one year: fuel, costs, TEU carried (STU-D4.1)  Voyage_Model_A_Basic.py
    4. building_cost()    the nine groups, the external items, the price (STU-D4.2)           Newbuilding_Cost_Basic.py
    5. finance()          capital, the required freight rate (RFR), the NPV curve             notebook H3, Buxton (1976)
    6. carbon()           EU ETS and FuelEU, year by year over the life (STU-D4.2)            Directive 2003/87/EC,
                                                                                              Reg. 2023/1805


Money in EUR (USD prices converted at FX of inputs.py). The engine MCR is the Stage 3 service power (Holtrop-Mennen
with the sea margin) / ENGINE_LOAD; the LNG tank volume is that of lng_tank.py. The ETS and FuelEU costs
change from year to year, so the finance adds them year by year: the RFR is the level freight that gives NPV = 0
with them.

Two required freight rates: RFR, of all the yearly costs (as the voyage model), and RFR_ship, of the ship's own costs
only (capital, operating cost, fuel): the port dues, pilots and tugs, and cargo handling are charged per call and per
box, the same for every ship of the service, so RFR_ship shows the differences between candidates.
"""
import math
import inputs as I
from stage1 import L_ER


# ==== 1. THE SPEED THE WEEK NEEDS (Voyage_Model_A_Basic.py, sections 1 to 3) =========================================
def speed_for_week():
    """The cargo on board, the boxes moved, the hours in port, and the least speed that keeps one round voyage in
    the week with the buffer: V = margin x distance / (week - port hours - buffer). Independent of the ship's size.
    The boxes, the port hours and this speed are computed in inputs.py (V_OP, the operating
    speed: the ship is sized for the contract speed V and sails at V_OP); this function checks the cargo and gathers
    them."""
    n = len(I.PORTS)
    assert abs(sum(I.DIST) - I.ROUND_NM) < 0.5, "DIST must add up to ROUND_NM of the deadweight block"
    on_board, teu = [], 0
    for i in range(n):
        teu = teu - I.DISCH[i] + I.LOAD[i] if i > 0 else I.LOAD[0]   # the ship leaves port 1 with what port 1 loads
        on_board.append(teu)
    assert on_board[-1] == I.DISCH[0], "the cargo does not close: what arrives in port 1 must be what it discharges"
    week = I.ROUND_DAYS * 24
    return dict(on_board=on_board, boxes=I.BOXES, t_port=I.T_PORT, Tp=sum(I.T_PORT), week=week, V_week=I.V_OP,
                keeps=I.V_OP <= I.V)                 # can the ship, at its contract speed, keep it?


# ==== 2. TONNAGE (Tonnage_Basic.py: ITC 69 Reg. 3 and 4; Papanikolaou 2.17.2, method B.3) =============================
def tonnage(ship, d_summer):
    """GT and NT before the general arrangement exists: the hull to the deck, the hatchways and the erections as boxes.
    d_summer: the summer load-line draught, which ITC 69 (Reg. 2) puts in the net tonnage; Tonnage_Basic.py uses the
    design draught T in its place. The volumes are those of the design draught T."""
    L, B, D, T, C_B = ship["L"], ship["B"], ship["D"], ship["T"], ship["C_B"]
    C_BD = C_B + I.FB_C4 * (D - T) / T * (1 - C_B)        # block coefficient up to the depth D
    V_D = L * B * D * C_BD                                 # hull up to the depth D
    V_S = L * B * (I.S_F + I.S_A) / 6                      # sheer
    V_B = L * B * I.CAMBER * I.C3                          # camber
    n_HO = ship["n_B"] // 2                                # holds, two bays each
    l_cell = I.hold_len - I.t_BH                           # the hatchway of a hold: the cells, without the bulkhead
    V_H = n_HO * l_cell * (B - 2 * I.w_DH) * I.h_CO        # hatchways above the deck, as Stage 3 counts the coamings
    V_UD = V_D + V_S + V_B + V_H
    V_E = sum(l * b * h for _, l, b, h in I.ERECTIONS)
    V = V_UD + V_E                                         # all enclosed spaces
    Vc = I.K_HOLD * (V_UD - V_H) + V_H                     # cargo spaces: the holds and the hatchways over them
    K1 = 0.2 + 0.02 * math.log10(V)
    GT = K1 * V
    K2 = 0.2 + 0.02 * math.log10(Vc)
    K3 = 1.25 * (GT + 10000) / 10000
    f_d = min((4 * d_summer / (3 * D)) ** 2, 1.0)          # (4d/3D)^2, not more than 1; d = the summer draught
    term_c = max(K2 * Vc * f_d, 0.25 * GT)                 # not less than 0.25 GT
    N1, N2 = (I.N1_PAX, I.N2_PAX) if I.N1_PAX + I.N2_PAX >= 13 else (0, 0)
    NT = max(term_c + K3 * (N1 + N2 / 10), 0.30 * GT)
    return dict(C_BD=C_BD, V_UD=V_UD, V_H=V_H, V_E=V_E, V=V, Vc=Vc, GT=GT, NT=NT, d_summer=d_summer)


# ==== 3. ONE ROUND VOYAGE AND ONE YEAR (Voyage_Model_A_Basic.py, sections 4 to 6) =====================================
def voyage_year(ship, wk):
    """Fuel, costs and cargo of one round voyage at the service speed V, and of one year. The fuel of one round voyage
    is the deadweight's fuel (deadweight.py, at the ship's power) for one voyage: the same equation, not repeated."""
    Tn = I.SEA_MARGIN * sum(I.DIST) / I.V_OP               # h at sea at the operating speed
    Tv = Tn + wk["Tp"]
    lng = ship["lng"] / ship["vob"]                        # t of LNG, one round voyage
    gas_oil = ship["gas_oil"] / ship["vob"]                # t of gas oil: pilot fuel + generators
    FC = (lng * I.PRICE_LNG_USD + gas_oil * I.PRICE_MGO_USD) / I.FX
    PD, TP = sum(I.PD_CALL), sum(I.TP_CALL)
    CD, ETS = 0.0, 0.0                                     # no canal; ETS and FuelEU: by year, part 6
    CHC = sum(wk["boxes"]) * I.CHC_BOX
    BK = I.BUNKER_CALL_EUR / ship["n_bunker"]              # bunkering, one call every n_bunker voyages
    VC = FC + PD + TP + CD + ETS + BK
    OC = I.OC_DAY_USD / I.FX * wk["week"] / 24             # the ship's time: one week of operating cost
    Z = (365 - I.DAYS_OFF) / (wk["week"] / 24)             # round voyages a year
    teu_year = sum(I.LOAD) * Z                             # TEU carried a year
    return dict(Tn=Tn, Tv=Tv, spare=wk["week"] - Tv, lng=lng, gas_oil=gas_oil,
                FC=FC, PD=PD, TP=TP, CD=CD, ETS=ETS, BK=BK,
                el=ship["el"],                     # the electric load, for the fuel by place
                bunker_calls=Z / ship["n_bunker"],
                CHC=CHC, VC=VC, OC=OC, C_RT=OC + VC + CHC, Z=Z, teu_year=teu_year,
                lng_year=lng * Z, gas_oil_year=gas_oil * Z, oc_year=OC * Z, voyage_year=(VC + CHC) * Z,
                ship_year=(OC + FC + ETS + BK) * Z)  # the ship's own costs: time, fuel, bunkering
                                                     # (no port, pilots, boxes)


# ==== 4. BUILDING COST (Newbuilding_Cost_Basic.py, PART 2, the nine groups) ===========================================
def building_cost(ship, ton):
    """Direct cost by the nine groups, the external items and the price, in EUR. The design values come from the
    closed ship; the equipment from inputs.py, block E4. The equations are those of the week 4 program."""
    L, B, D = ship["L"], ship["B"], ship["D"]
    SPEED, GT = I.V, ton["GT"]
    HOLD_VOLUME = ton["Vc"]                                # the cargo spaces of the tonnage
    ER_LENGTH = L_ER(L)                                    # the engine room of Stage 1
    ER_HEIGHT = D - I.h_db(B)                              # from the tank top to the deck  G8: h_db(B)
    MCR_KW = ship["P"] / I.ENGINE_LOAD                     # the service power of Stage 3 at ENGINE_LOAD
    P_BHP = MCR_KW * 1.341
    RPM = I.rpm                                            # the engine speed of Stage 3
    N_CYL = math.ceil(MCR_KW / I.KW_PER_CYL)
    W = ship["steel"] + ship["deckhouse"]                  # the steel weight of Stage 3, hull and deckhouse
    TEU_ON_DECK = ship["deck"]
    n_HO = ship["n_B"] // 2
    N_HATCHES, HATCH_L, HATCH_B = 2 * n_HO, I.hold_len - I.t_BH, (B - 2 * I.w_DH) / 2   # two pontoon covers per hold
    LABOUR_COST = I.LABOUR_COST
    people = I.PASSENGERS + I.CREW

    # ---- 1. steel structure
    steel_bought = W * (1 + I.WASTE)
    s1_labour = W * I.MH_PER_T * LABOUR_COST
    s1_consumables = I.F1 * s1_labour
    s1_steel = steel_bought * I.STEEL_PRICE
    s1_logistics = 240 * steel_bought + I.N_DELIVERIES * I.COST_DELIVERY
    s1_paint = 0.036 * I.S_UW * I.T_UW + 0.023 * I.S_AW * I.T_AW + 0.018 * I.S_IN * I.T_IN
    s1_piping_coating = 1.4 * (0.1 * P_BHP + 0.3 * L)
    s1_galvanising = 0.075 * s1_paint
    s1_anodes = 2.5 * I.S_UW
    G1_EQUIP = s1_consumables + s1_steel + s1_logistics + s1_paint + s1_piping_coating + s1_galvanising + s1_anodes
    G1_LABOUR = s1_labour

    # ---- 2. deck and cargo handling (container family: loose lashing gear on deck)
    K_CHAIN = {1: 0.067, 2: 0.074, 3: 0.081}[I.CHAIN_GRADE]
    s2_anchors = 4050 * I.N_ANCHORS * I.ANCHOR_T
    s2_chains = K_CHAIN * I.CHAIN_LEN * I.CHAIN_D ** 2
    s2_cranes = 4074 * I.CRANE_T ** 0.765 * I.CRANE_REACH ** 0.85 * I.N_CRANES
    s2_ventilation = 21 * (10 * HOLD_VOLUME) ** 0.5
    s2_hatches = 98.61 * HATCH_L * HATCH_B ** 1.77 * N_HATCHES
    s2_rudder = 66 * I.RUDDER_H * I.RUDDER_L ** 2
    M_rudder = 0.0045 * 0.12 * I.RUDDER_H * (I.RUDDER_H + I.RUDDER_L) * (SPEED + 0.007 * L ** 2)
    s2_steering = 6163 * M_rudder ** (2 / 3)
    s2_windlass = 300 * I.WINDLASS_CHAIN_D ** 1.3
    s2_mooring = 3748 * I.CAPSTAN_T ** 1.6 if I.CAPSTAN_T < 5 else 3500 * I.WINCH_PULL_KN ** 0.65 * I.WINCH_DRUMS
    s2_family = 72 * TEU_ON_DECK
    G2_EQUIP = (s2_anchors + s2_chains + s2_cranes + s2_ventilation + s2_hatches + s2_rudder + s2_steering
                + s2_windlass + s2_mooring + s2_family)
    deck_hours = (27 * (I.ANCHOR_T * I.N_ANCHORS) ** 0.4 + 290 * I.N_CRANES * I.CRANE_T ** (1 / 3)
                  + 460 * (HATCH_L * HATCH_B) ** 0.3 + 33 * I.RUDDER_L ** (2 / 3))
    if I.DECK_LABOUR_FIX:                                  # the correction: 0.2 x equipment counted in EUR
        G2_LABOUR = LABOUR_COST * deck_hours + 0.2 * G2_EQUIP
    else:                                                  # as printed in the cost model
        G2_LABOUR = LABOUR_COST * (deck_hours + 0.2 * G2_EQUIP)

    # ---- 3. propulsion
    if I.STROKES == 2:
        s3_engine = 4514 * N_CYL ** 0.75 * I.BORE ** 0.9 * I.N_ENGINES
    else:
        s3_engine = 67 * N_CYL ** 0.85 * I.BORE ** 2.2 / RPM ** 0.75 * I.N_ENGINES
    s3_coupling = 2748 * P_BHP / RPM
    s3_gear = 40413 * I.GEAR_T ** 0.5
    s3_shaft = 0.081 * (MCR_KW / RPM) ** (2 / 3) * I.SHAFT_LEN * 754
    s3_axle = 12.14 * P_BHP ** 0.85
    s3_brake = 20530
    if I.PITCH == "fixed":
        s3_propeller = 400 * P_BHP ** 0.7 * I.N_PROPELLERS
        K1, K2 = 240, 0.004
    else:
        s3_propeller = 582 * P_BHP ** 0.7 * I.N_PROPELLERS
        K1, K2 = 700, 0.44
    s3_fans = 12.12 * I.N_ER_FANS * I.ER_FAN_FLOW ** 0.5
    G3_EQUIP = s3_engine + s3_coupling + s3_gear + s3_shaft + s3_axle + s3_brake + s3_propeller + s3_fans
    prop_hours = 10 * P_BHP ** (2 / 3) * I.N_ENGINES + K1 + K2 * P_BHP * I.N_PROPELLERS + 420 + 0.47 * L * (B + D)
    G3_LABOUR = LABOUR_COST * prop_hours

    # ---- 4. auxiliary machinery and systems
    v = I.FO_VISCOSITY
    K3v = 1.65 if v < 500 else (2.2 if v < 1500 else (2.85 if v < 3500 else 4.0))
    K4v = 1.25 if v > 3500 else 1.0
    K5 = 1.0 if I.SELF_CLEANING else 0.55
    K1gt = 1 if GT < 150 else (2 if GT < 4000 else 3)
    K2gt = 0.0 if GT < 1000 else (2.5 if GT < 2000 else 4.0)
    K3gt = 0 if GT < 1000 else 1
    p_ratio = P_BHP / 2237
    s4_cooling = 55000 * p_ratio ** 0.65 + 52500 * p_ratio ** 0.65 + 35000 * p_ratio ** 0.5
    s4_steam = 11000 * I.STEAM_T_H ** 0.65
    s4_starting = 126 * I.N_COMPRESSORS * I.COMPRESSOR_FLOW
    s4_fuel_transfer = 71.13 * I.N_FUEL_PUMPS * I.FUEL_PUMP_FLOW + 3.4 * P_BHP
    s4_purifiers = (16165 * I.N_LO_PUR * I.LO_PUR_FLOW * K5 + 7679 * I.N_DO_PUR * I.DO_PUR_FLOW * K5
                    + 8406 * I.N_FO_PUR * I.FO_PUR_FLOW * K3v * K4v * K5)
    s4_static_purifiers = 1617 + 0.2 * P_BHP
    s4_bilge_separator = 252 * GT ** 0.5
    s4_pumps = (970 * K1gt * I.BILGE_PUMP_FLOW ** (1 / 3) + 1552 * K1gt * I.FIRE_PUMP_FLOW ** (1 / 3)
                + 1552 * K2gt * I.FIRE_PUMP_FLOW + 1778 * K3gt * I.BILGE_PUMP_FLOW)
    s4_firefighting = 13.58 * I.PROTECTED_VOLUME
    s4_piping = 73 * ER_LENGTH * ER_HEIGHT * B + 787 * L + 13 * P_BHP + 3 * HOLD_VOLUME + 10 * I.CABIN_AREA
    s4_ballast_treatment = 150000 + 100 * I.BALLAST_PUMP_FLOW
    P_thruster = 3.572 * 0.065 * I.LATERAL_AREA
    s4_bow_thruster = 1086 * P_thruster ** 0.82 * I.N_BOW_THRUSTERS
    s4_nox = 45 * P_BHP
    s4_scrubber = {"none": 0, "open": 150, "closed": 360, "hybrid": 250}[I.SCRUBBER] * P_BHP
    G4_EQUIP = (s4_cooling + s4_steam + s4_starting + s4_fuel_transfer + s4_purifiers + s4_static_purifiers
                + s4_bilge_separator + s4_pumps + s4_firefighting + s4_piping + s4_ballast_treatment
                + s4_bow_thruster + s4_nox + s4_scrubber)
    aux_hours = (5.5 * L + 11 * P_BHP ** 0.35 + (230 if I.STROKES == 2 else 2250) + 0.18 * P_BHP
                 + I.N_COMPRESSORS * (40 + 3.5 * I.COMPRESSOR_FLOW) + 0.27 * P_BHP
                 + (300 + 0.056 * P_BHP) * I.N_LO_PUR * I.N_DO_PUR * I.N_FO_PUR)
    G4_LABOUR = LABOUR_COST * aux_hours

    # ---- 5. electrical power
    s5_diesel_gen = (I.N_DG * (407 * I.DG_BORE ** 2.2 * I.DG_CYL ** 0.8 / I.DG_RPM
                               + 38797 * (I.DG_KW / I.DG_RPM) ** (2 / 3)) if I.N_DG > 0 else 0.0)
    s5_turbo_gen = I.N_TG * 300000 * (I.TG_KW / 50) ** 0.7
    x_clutch = (I.CLUTCH_G_KW / RPM) ** (2 / 3)
    s5_clutch_gen = I.N_CLUTCH_G * (38797 * x_clutch + 21338 * x_clutch)
    s5_shaft_gen = I.N_SHAFT_G * 38797 * (I.SHAFT_G_KW / RPM) ** (2 / 3)
    s5_installation = 776 * I.P_INSTALLED_KW ** 0.77
    G5_EQUIP = s5_diesel_gen + s5_turbo_gen + s5_clutch_gen + s5_shaft_gen + s5_installation
    gen_kw = I.N_DG * I.DG_KW + I.N_TG * I.TG_KW + I.N_CLUTCH_G * I.CLUTCH_G_KW + I.N_SHAFT_G * I.SHAFT_G_KW
    G5_LABOUR = LABOUR_COST * (4 * I.CABIN_AREA + 6 * gen_kw)

    # ---- 6. living spaces
    G6_EQUIP = (606 * I.CABIN_AREA + 485 * people + 2910 * I.COLD_STORE_M3 ** (2 / 3) + 388 * I.CREW
                + 97 * I.CABIN_AREA + 367 * people + 2 * I.CABIN_AREA + 4372 * people ** 0.48 + 36 * L ** 1.6)
    G6_LABOUR = LABOUR_COST * (18 * I.CABIN_AREA + 115 * I.CREW)

    # ---- 7. sanitary system
    G7_EQUIP = (2231 * I.N_FW_GEN * I.FW_GEN_T_DAY + 1067 * people ** 0.5
                + 4268 * people ** 0.4 + 18428 * people ** 0.2)
    G7_LABOUR = LABOUR_COST * (280 + 8 * I.N_FW_GEN * I.FW_GEN_T_DAY + 200 + 3.5 * people)

    # ---- 8. navigation and communication
    nav = {"low": 203561, "medium": 292291, "high": 381021}[I.NAV_LEVEL]
    internal_comm = 800 * I.PASSENGERS ** 0.85 + {"low": 20000, "medium": 40000, "high": 60000}[I.NAV_LEVEL]
    G8_EQUIP = nav + 0.08 * nav + internal_comm
    G8_LABOUR = 0.12 * nav

    # ---- 9. safety equipment
    b = I.BOATS
    G9_EQUIP = (1616 * b["ROWBOATS"][0] * b["ROWBOATS"][1] ** (2 / 3)
                + 3232 * b["OPEN_BOATS"][0] * b["OPEN_BOATS"][1] ** (2 / 3)
                + 3636 * b["SEMI_CLOSED"][0] * b["SEMI_CLOSED"][1] ** (2 / 3)
                + 4849 * b["CLOSED_BOATS"][0] * b["CLOSED_BOATS"][1] ** (2 / 3)
                + 7274 * b["FIRE_RES_BOATS"][0] * b["FIRE_RES_BOATS"][1] ** (2 / 3)
                + 1778 * b["LIFERAFTS"][0] * b["LIFERAFTS"][1] ** (1 / 3))
    boats = [b[k] for k in ("ROWBOATS", "OPEN_BOATS", "SEMI_CLOSED", "CLOSED_BOATS", "FIRE_RES_BOATS")]
    n_boats, max_people = sum(n for n, _ in boats), max(p for _, p in boats)
    G9_EQUIP = G9_EQUIP + 6465 * n_boats * max_people ** (2 / 3) + 4041 + 30 * people
    G9_LABOUR = LABOUR_COST * (300 + 1.5 * people)

    # ---- external items: cost = size x rate; a share is labour
    lng_m3 = ship["tank_m3"]                                # the tank of lng_tank.py
    external = [("LNG fuel system", lng_m3, I.RATE_LNG_M3, I.LAB_LNG),
                ("Dual-fuel engine extra", MCR_KW, I.RATE_DF_KW, I.LAB_DF),
                ("Cell guides", ship["hold"], I.RATE_CELL_TEU, I.LAB_CELL),
                ("Shore connection", 1.0, I.RATE_SHORE, I.LAB_SHORE)]
    GX_EQUIP = sum(size * rate * (1 - lab) for _, size, rate, lab in external)
    GX_LABOUR = sum(size * rate * lab for _, size, rate, lab in external)

    groups = [("1 Steel structure", G1_EQUIP, G1_LABOUR), ("2 Deck and cargo handling", G2_EQUIP, G2_LABOUR),
              ("3 Propulsion", G3_EQUIP, G3_LABOUR), ("4 Auxiliary machinery", G4_EQUIP, G4_LABOUR),
              ("5 Electrical power", G5_EQUIP, G5_LABOUR), ("6 Living spaces", G6_EQUIP, G6_LABOUR),
              ("7 Sanitary system", G7_EQUIP, G7_LABOUR), ("8 Navigation", G8_EQUIP, G8_LABOUR),
              ("9 Safety equipment", G9_EQUIP, G9_LABOUR)]
    direct = sum(e + lab for _, e, lab in groups)
    cost = direct + GX_EQUIP + GX_LABOUR
    price = cost * (1 + I.DESIGN_ENGINEERING + I.CLASS_CERTIFICATION + I.YARD_OVERHEADS + I.CONTINGENCY + I.PROFIT)
    return dict(groups=groups, external=external, direct=direct, GX=GX_EQUIP + GX_LABOUR, cost=cost, price=price,
                W=W, MCR=MCR_KW, N_CYL=N_CYL, lng_m3=lng_m3, labour_share=sum(lab for _, _, lab in groups) / direct)


# ==== 5. FINANCE (notebook H3: capital recovery, RFR, NPV; Buxton 1976) ===============================================
def finance(price, LWT, annual, teu_year, annual_ship, extra):
    """Year-by-year cash flows over the life: the price at year 0, (freight x TEU - annual cost - extra of that year)
    each year, the scrap value at the end. RFR = the level freight per TEU at which NPV = 0 (bisection); the capital
    recovery form, with the present value of the extra costs spread over the life, is printed as the check. NPV, IRR
    and payback at market freights around the RFR. annual_ship: the ship's own yearly costs, for RFR_ship. extra: the
    carbon costs of each year of the life (part 6), a list of LIFE values."""
    i, N = I.DISCOUNT, I.LIFE
    scrap = LWT * I.SCRAP_USD_LDT / I.FX

    def npv(f, r=i, cost=annual):
        return (-price + sum((f * teu_year - cost - extra[t - 1]) / (1 + r) ** t for t in range(1, N + 1))
                + scrap / (1 + r) ** N)

    def rfr_of(cost):                                      # the freight at which NPV = 0, by bisection
        lo, hi = 0.0, 10 * (cost + price) / teu_year
        for _ in range(100):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if npv(mid, i, cost) < 0 else (lo, mid)
        return (lo + hi) / 2

    rfr = rfr_of(annual)
    crf = i / (1 - (1 + i) ** -N)
    pv_extra = sum(x / (1 + i) ** t for t, x in enumerate(extra, start=1))
    rfr_crf = (annual + crf * (price - scrap / (1 + i) ** N + pv_extra)) / teu_year

    def irr(f):
        if npv(f, 0.0) <= 0:                               # the cash never pays the price back: no IRR above 0
            return None
        a, b = -0.99, 1.0
        for _ in range(100):
            m = (a + b) / 2
            a, b = (m, b) if npv(f, m) > 0 else (a, m)
        return (a + b) / 2

    def payback(f):                                        # years until the cash in, not discounted, pays the price
        paid = 0.0
        for t in range(1, N + 1):
            net = f * teu_year - annual - extra[t - 1]
            if net > 0 and paid + net >= price:
                return t - 1 + (price - paid) / net
            paid += net
        return None

    curve = [dict(k=k, freight=k * rfr, NPV=npv(k * rfr), IRR=irr(k * rfr), payback=payback(k * rfr))
             for k in I.FREIGHT_SCAN]
    loan = I.LOAN_SHARE * price
    return dict(scrap=scrap, crf=crf, capital_year=crf * (price - scrap / (1 + i) ** N), RFR=rfr, RFR_crf=rfr_crf,
                pv_extra=pv_extra, extra_year=crf * pv_extra,
                RFR_ship=rfr_of(annual_ship),
                curve=curve, loan=loan, equity=price - loan, debt_service_1=loan / I.LOAN_YEARS + loan * I.LOAN_RATE)


# ==== 6. CARBON: EU ETS AND FUELEU, YEAR BY YEAR ==================================================
# EU ETS: Directive 2003/87/EC as amended by (EU) 2023/959; ships of 5,000 GT and more; CO2, CH4 and N2O (from 2026)
# tank to wake; no allowances for voyages between the mainland and an outermost region until 2030 (Art. 12(3-b)).
# FuelEU Maritime: Regulation (EU) 2023/1805; the GHG intensity, well to wake, of the energy in scope (Art. 2(1))
# against the limit FE_REF less FE_CUT (Art. 4(2)); a deficit pays FE_PENALTY per t of VLSFO-equivalent (Annex IV B).
def ghg(fuel, gwp):
    """g of CO2-equivalent per g of fuel, tank to wake: the burnt share with its CO2, CH4 and N2O, and for LNG the
    slip, unburnt methane (C_SLIP % of the mass). gwp = (CH4, N2O): GWP_ETS or GWP_FUELEU."""
    co2, ch4, n2o = I.FUELS[fuel][:3]
    slip = I.C_SLIP / 100 if fuel == "LNG" else 0.0
    return (1 - slip) * (co2 + ch4 * gwp[0] + n2o * gwp[1]) + slip * gwp[0]


def fuel_by_place(voy, wk, ops=False):
    """The fuel of one round voyage by place, t: in each port the gensets' gas oil, manoeuvring and at berth
    (electric.py), and the shaft power for the bow thruster (LNG and pilot gas oil); on each leg the LNG and the rest
    of the gas oil, in proportion to its distance. ops=True: at berth in the OPS_PORTS the electricity comes from
    shore. Two lists of (LNG, gas oil): one per leg (the leg after each port), one per port."""
    el = voy["el"]
    ports = [(lm, man + pm + (0.0 if ops and shore else berth))
             for lm, pm, man, berth, shore in zip(el["lng_man"], el["pilot_man"], el["go_man"], el["go_berth"],
                                                  I.OPS_PORTS)]
    sea_go = voy["gas_oil"] - sum(el["go_man"]) - sum(el["pilot_man"]) - sum(el["go_berth"])
    sea_lng = voy["lng"] - sum(el["lng_man"])
    legs = [(sea_lng * d / sum(I.DIST), sea_go * d / sum(I.DIST)) for d in I.DIST]
    return legs, ports


def fe_limit(year):
    """FuelEU limit of the year, gCO2e/MJ: FE_REF less the cut in force (the last FE_CUT year not after it)."""
    cut = max([c for y, c in I.FE_CUT.items() if y <= year], default=0.0)
    return I.FE_REF * (1 - cut / 100)


def carbon(voy, wk, GT):
    """ETS allowances and FuelEU penalty of each year of the life, EUR (constant prices). Returns dict(years: one row a
    year, ets_t: t CO2e a year, legs, ports).
    From OPS_FROM the OPS_PORTS give the electricity at berth (FuelEU Art. 6): that gas oil is not
    burnt, the shore electricity is bought (PRICE_SHORE); the row "ops" is that cost less the fuel saved, EUR a year.
    The shore energy is left out of the FuelEU energy (ASSUMED, conservative: counted, at zero emissions, it would
    lower the intensity)."""
    Z, in_scope = voy["Z"], GT >= 5000

    def ets_and_places(ops):
        legs, ports = fuel_by_place(voy, wk, ops)
        ets_t = Z * I.ETS_SHARE * sum(l * ghg("LNG", I.GWP_ETS) + g * ghg("MGO", I.GWP_ETS) for l, g in legs + ports)
        places = ([(l, g, s, f) for (l, g), s, f in zip(legs, I.FE_LEG, I.FE_FREE_UNTIL_LEG)]
                  + [(l, g, s, f) for (l, g), s, f in zip(ports, I.FE_PORT, I.FE_FREE_UNTIL_PORT)])
        return ets_t, places, legs, ports

    without, with_ops = ets_and_places(False), ets_and_places(True)
    ets_t, _, legs, ports = without
    el = voy["el"]
    ops_cost = Z * sum((kwh * I.PRICE_SHORE - go * I.PRICE_MGO_USD / I.FX) if shore else 0.0
                       for kwh, go, shore in zip(el["berth_kwh"], el["go_berth"], I.OPS_PORTS))
    rows = []
    for year in range(I.DELIVERY_YEAR, I.DELIVERY_YEAR + I.LIFE):
        ops = year >= I.OPS_FROM
        ets_y, places = (with_ops if ops else without)[:2]
        E = G = 0.0                                        # MJ in scope and g CO2e of them, one round voyage
        for lng, go, share, free in places:
            s = share if year > free else 0.0
            for fuel, m in (("LNG", lng), ("MGO", go)):
                lcv, wtt = I.FUELS[fuel][3], I.FUELS[fuel][4]
                mj = s * m * 1e6 * lcv
                E, G = E + mj, G + mj * (wtt + ghg(fuel, I.GWP_FUELEU) / lcv)
        E, G = E * Z, G * Z
        ghgie, limit = G / E, fe_limit(year)
        cb = (limit - ghgie) * E                           # compliance balance, g CO2e: below 0 is a deficit
        fe = -cb / (ghgie * I.FE_MJ_T) * I.FE_PENALTY if in_scope and cb < 0 else 0.0
        ets = ets_y * I.EUA if in_scope and year > I.ETS_FREE_UNTIL else 0.0
        rows.append(dict(year=year, ets=ets, fe=fe, ghgie=ghgie, limit=limit, E=E, cb=cb,
                         ops=ops_cost if ops else 0.0))
    return dict(years=rows, ets_t=ets_t, ets_t_ops=with_ops[0], ops_cost=ops_cost, legs=legs, ports=ports,
                in_scope=in_scope)


def carbon_report(co2e):
    """The carbon lines of the report: the ETS and FuelEU of the first year and of each change of the rules."""
    M, rows = 1e6, co2e["years"]
    r0 = rows[0]
    print(f"CARBON       ETS: {co2e['ets_t']:,.0f} t CO2e a year (with the methane slip, {I.C_SLIP} %), nothing to pay "
          f"to {I.ETS_FREE_UNTIL}, then {co2e['ets_t'] * I.EUA / M:.2f} M EUR a year at {I.EUA} EUR/t")
    print(f"             FuelEU: {r0['E'] / 1e6:,.0f} TJ a year in scope at {r0['ghgie']:.2f} gCO2e/MJ (well to wake)")
    ports = [p for p, shore in zip(I.PORTS, I.OPS_PORTS) if shore]
    print(f"             shore power at berth from {I.OPS_FROM} ({', '.join(ports)}; FuelEU Art. 6): "
          f"{co2e['ops_cost'] / M:+.2f} M EUR a year (electricity at {I.PRICE_SHORE} EUR/kWh less the gas oil saved); "
          f"ETS then {co2e['ets_t_ops']:,.0f} t CO2e a year")
    shown = [r for k, r in enumerate(rows) if k == 0 or r["limit"] != rows[k - 1]["limit"]
             or r["ets"] != rows[k - 1]["ets"] or r["ops"] != rows[k - 1]["ops"]]
    for r in shown:
        print(f"             {r['year']}: limit {r['limit']:6.2f} gCO2e/MJ, penalty {r['fe'] / M:5.2f} M, "
              f"ETS {r['ets'] / M:5.2f} M, shore power {r['ops'] / M:+5.2f} M "
              f"-> {(r['fe'] + r['ets'] + r['ops']) / M:5.2f} M EUR a year")


# ==== RUN AND REPORT ================================================================================================
def run(ship, d_summer, wk=None):
    """All six parts for one closed ship; d_summer: its summer draught (compliance.summer_draught).
    Returns a dictionary."""
    wk = wk or speed_for_week()
    ton = tonnage(ship, d_summer)
    voy = voyage_year(ship, wk)
    bc = building_cost(ship, ton)
    co2e = carbon(voy, wk, ton["GT"])
    annual = voy["oc_year"] + voy["voyage_year"]
    fin = finance(bc["price"], ship["LWT"], annual, voy["teu_year"], voy["ship_year"],
                  [y["ets"] + y["fe"] + y["ops"] for y in co2e["years"]])
    return dict(wk=wk, ton=ton, voy=voy, bc=bc, fin=fin, annual=annual, carbon=co2e)


def report(ship, e):
    """The economics of one ship, printed in the order of the deliverables."""
    wk, ton, voy, bc, fin = e["wk"], e["ton"], e["voy"], e["bc"], e["fin"]
    M = 1e6
    print(f"SPEED THE WEEK NEEDS  {sum(I.DIST):,.0f} nm, {sum(wk['boxes']):,.0f} boxes moved, "
          f"{wk['Tp']:.1f} h in port, buffer {I.BUFFER:.0f} h -> V_OP = {wk['V_week']:.2f} kn, the operating speed; "
          f"contract speed V = {I.V:.2f} kn"
          + (": the ship keeps the week" if wk["keeps"] else ": THE SHIP CANNOT KEEP THE WEEK"))
    print(f"TONNAGE      V {ton['V']:,.0f} m3 (hull to deck {ton['V_UD']:,.0f}, erections {ton['V_E']:,.0f}), "
          f"cargo spaces {ton['Vc']:,.0f} m3 -> GT {ton['GT']:,.0f}, NT {ton['NT']:,.0f} (summer draught "
          f"{ton['d_summer']:.2f} m)")
    print(f"ROUND VOYAGE at {I.V_OP:.2f} kn: {voy['Tn']:.1f} h at sea + {wk['Tp']:.1f} h in port = {voy['Tv']:.1f} h, "
          f"{voy['spare']:.1f} h spare; LNG {voy['lng']:.0f} t, gas oil {voy['gas_oil']:.0f} t")
    print(f"             costs, EUR: fuel {voy['FC']:,.0f} + port {voy['PD']:,.0f} + pilots/tugs {voy['TP']:,.0f} "
          f"+ bunkering {voy['BK']:,.0f} + cargo handling {voy['CHC']:,.0f} + ship's time {voy['OC']:,.0f} = "
          f"{voy['C_RT']:,.0f} (carbon: by year)")
    print(f"ONE YEAR     {voy['Z']:.1f} round voyages, {voy['teu_year']:,.0f} TEU carried; "
          f"LNG {voy['lng_year']:,.0f} t, gas oil {voy['gas_oil_year']:,.0f} t; operating {voy['oc_year'] / M:.2f} "
          f"+ voyage {voy['voyage_year'] / M:.2f} = {e['annual'] / M:.2f} M EUR")
    print(f"BUILDING COST, EUR (nine groups; steel {bc['W']:,.0f} t of Stage 3; MCR {bc['MCR']:,.0f} kW, "
          f"{bc['N_CYL']} cylinders at {I.rpm:.0f} rpm)")
    for name, eq, lab in bc["groups"]:
        print(f"  {name:28s} equipment {eq / M:6.2f}  labour {lab / M:6.2f}  total {(eq + lab) / M:6.2f} M")
    ext = ", ".join(f"{n} {s * r / M:.2f}" for n, s, r, _ in bc["external"] if s * r)
    print(f"  direct {bc['direct'] / M:.2f} M (labour {bc['labour_share']:.0%}); "
          f"external items {bc['GX'] / M:.2f} M ({ext}; LNG tank {bc['lng_m3']:,.0f} m3); "
          f"cost {bc['cost'] / M:.2f} M; PRICE {bc['price'] / M:.2f} M EUR")
    carbon_report(e["carbon"])
    print(f"FINANCE      {I.DISCOUNT:.0%} over {I.LIFE} years, scrap {fin['scrap'] / M:.2f} M: "
          f"capital {fin['capital_year'] / M:.2f} M a year, carbon {fin['extra_year'] / M:.2f} M a year "
          f"(level, same present value) -> RFR {fin['RFR']:,.0f} EUR per TEU carried "
          f"(capital recovery form: {fin['RFR_crf']:,.0f})")
    print(f"             RFR_ship {fin['RFR_ship']:,.0f} EUR per TEU: the ship's own costs only (capital, operating "
          f"{voy['oc_year'] / M:.2f} M, fuel {voy['FC'] * voy['Z'] / M:.2f} M a year, carbon), "
          f"no port, pilots, cargo handling")
    print(f"             loan {fin['loan'] / M:.2f} M ({I.LOAN_SHARE:.0%}), equity {fin['equity'] / M:.2f} M, "
          f"debt service in year 1 {fin['debt_service_1'] / M:.2f} M")
    print("             market freight   EUR/TEU      NPV [M EUR]   IRR     payback [years]")
    for c in fin["curve"]:
        irr = f"{c['IRR']:6.1%}" if c["IRR"] is not None else "     -"
        pb = f"{c['payback']:5.1f}" if c["payback"] is not None else "    -"
        print(f"             {c['k']:4.1f} x RFR      {c['freight']:8,.0f}   {c['NPV'] / M:10.2f}   {irr}   {pb}")


if __name__ == "__main__":          # python economics.py : the share s_H of inputs.py, closed, then its economics
    from main import design
    r = design({"s_H": I.s_H})
    if r is None:
        print("This share does not close (Stages 1-3).")
    else:
        print(f"Ship of s_H {I.s_H}: {r['status']}" + (f" ({r['why']})" if r["why"] else ""))
        from compliance import summer_draught
        report(r["ship"], run(r["ship"], summer_draught(r)))
