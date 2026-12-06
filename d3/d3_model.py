"""d3_model.py : STU-D3 Ship Model of the Azores Express (Group 8, PNSO 2026), Round 1 of the D3 loop.

    python d3_model.py            runs Round 1 on the Rev 0 inputs and prints the Rev 1 values
    In Colab: upload d3_model.py, make_hull.py and KCS_offsets.csv (course Project Skeleton), then  !python d3_model.py
    or  import d3_model as m;  r = m.run_round(m.REV0)

SEQUENCE (Papanikolaou 2026, Table 1.9, volume carrier; L, B, D, C_B came from D2 = steps 1-4)
    D3.1  form_coefficients()   hull from the KCS parent (course make_hull.py: Lackenby + stretch) -> C_B, C_M, C_P, C_WP,
                                C_VP, KB, BM, LCB; empirical cross-checks                                     (step 9)
    D3.3  propulsion()          Holtrop & Mennen 1982 resistance 10-21 kn, w, t, eta_R, eta_H, P_B, MCR with margins,
                                B-series propeller + Keller, engine in its layout field, electric load balance,
                                fuel per round voyage by the fuel blend (LNG, pilot MGO, HFO reserve)
    D3.4  arrangement()         subdivision, LNG chain (net -> loading limit -> Type C tank -> gross space), TEU count in
                                the real hull (course Stage 2 method) with the forward deckhouse and the LNG hold,
                                TEU lost, side thruster, capacities of holds and tanks
    D3.2  weights()             light ship by groups with centres (Watson steel, K_OT L B outfit, machinery, LNG system,
                                superstructure, reserve), deadweight built up from the brief, displacement equation
                                -> design draught T_d (step 8); summer draught T_s -> summer DWT (EEDI)  (steps 5-8)
    D3.1  tonnage()             ITC 69 GT and NT from the enclosed volumes of D3.4
    run_round()                 one round: B (D3.3) -> C (D3.4) -> A (D3.2) and returns the next revision's inputs

CONVENTION: every design value is in the INPUTS dictionary with its tag (Given / Assumed / To be checked) and source.
The functions only hold the coefficients of the published methods (Holtrop & Mennen, Watson, Kupras, ITC 69 ...);
change an input and the outputs follow (scope-sheet requirement for D3).
Units: m, t, kW, kn, h, MJ unless stated.  x from the AP (positive forward), z from the baseline.
AI use: written with the help of Claude (Anthropic), declared in the AI use log of the project doc.
"""
import copy
import math
import numpy as np
from make_hull import make_hull, hull_y, hydrostatics, _trapz

KN = 0.514444          # m/s per knot
G = 9.81               # m/s2

# ======================================================================================================================
# INPUTS, Rev 0 (frozen 3 Dec 2026, D3 tab of the project doc) + Round 1 choices (decisions of 3 Dec 2026)
# ======================================================================================================================
REV0 = dict(
    rev=0,
    # ---- main particulars (D2.2 first estimate; D3 tab Rev 0) ----
    Lpp=149.0,            # m, Assumed (0.955 LOA)
    LOA=156.0,            # m, Assumed
    B=26.3,               # m, Assumed (9 rows in hold, 10 on deck: checked in D3.4)
    D=14.0,               # m, Assumed (5 tiers in hold: checked in D3.4)
    T_d=9.2,              # m, design draught of this round (Rev 0 start value; Round 1 makes the hull here)
    T_s=9.2,              # m, summer (scantling) draught, Assumed; <= T_max
    T_max=10.0,           # m, Given: Praia da Vitoria (D1.1)
    CB=0.658,             # Assumed, block coefficient at the design draught (Table 1.9 step 2, kept for the round)
    LCB=-1.0,             # % Lpp from midship (+ fwd), Assumed (course skeleton value, KCS parent -0.7)
    Delta=24300.0,        # t, Rev 0
    rho=1.025,            # t/m3 sea water
    K_shell=1.007,        # shell and appendages on moulded volume, container ships (Reading 3.1 sec. 8, B 282)
    # ---- operation (D1.1, D1.3, Key decisions) ----
    V=18.5,               # kn, service speed, Assumed (18-19 kn Given)
    legs_nm=[778.9, 87.9, 836.5],   # great-circle legs Lisbon-PD, PD-PV, PV-Lisbon (D1.1)
    routing=1.02,         # Assumed (Key decisions) -> 1,737 nm
    week_h=168.0,         # h, one round voyage a week (Given)
    t_man_h=2.0,          # h of manoeuvring per call, Assumed
    P_man_frac=0.15,      # ME load when manoeuvring, fraction of MCR, Assumed
    SEC_man_factor=1.10,  # SEC penalty at low load, Assumed
    port_share=[0.50, 0.30, 0.20],  # port time split Lisbon, PD, PV, Assumed (D4.1 refines)
    cargo_work_share=0.80,          # share of port time with cargo work, Assumed
    N_TEU=1300,           # Given
    t_per_TEU=10.0,       # t, Given (homogeneous design loading)
    reefers=300,          # plugs, Assumed (Key decisions)
    P_reefer=4.5,         # kW per plug in use, Assumed (all plugs in use)
    crew=21,              # persons on board for weights and consumables (berths), Assumed (Key decisions)
    # ---- margins and efficiencies (Key decisions) ----
    SM=0.15, CSR=0.90, LRM=0.05,
    eta0=0.60,            # Assumed per scope sheet; checked with the B-series
    eta_S=0.99,           # shaft line, Assumed
    # ---- hull data for Holtrop & Mennen not given by the hull generator ----
    C_stern=10.0,         # U-shaped sections (H&M 1982), Assumed (conservative)
    k2_app=1.5,           # 1 + k2, rudder behind skeg, Assumed
    S_boss=10.0,          # m2, wetted area of stern boss/skeg extras, Assumed
    nu=1.1883e-6,         # m2/s sea water at 15 C (ITTC)
    speeds=[10, 11, 12, 13, 14, 15, 16, 17, 18, 18.5, 19, 20, 21],
    # ---- propeller ----
    D_prop=6.2,           # m, Assumed (about 0.67 T_s; tip clearance to be checked in SP02)
    Z=4,                  # blades, Assumed
    keller_k=0.2,         # Keller constant, single screw
    p_atm=101325.0, p_vap=1700.0,   # Pa
    shaft_depth_frac=0.55,          # shaft centre at T - 0.55 D_prop, Assumed
    PD_range=[0.6, 1.3],            # pitch ratios searched (B-series valid 0.5-1.4)
    # ---- main engines (maker data, WinGD 2024-2026 data sheets; To be checked against the GTD tool) ----
    engines=[
        dict(name="X52DF-S2.0", R1=1500, R2=1250, R3=1005, R4=830, n_max=120, n_min=80, cyl=[5, 6, 7, 8],
             mass={}, length={}),
        dict(name="X62DF-S2.0", R1=2110, R2=1755, R3=1600, R4=1335, n_max=108, n_min=82, cyl=[5, 6, 7],
             mass={5: 280, 6: 325, 7: 370}, length={5: 6.26, 6: 7.26, 7: 8.26}),
    ],
    fluids_ME=0.05,       # liquids in the engine, fraction of dry mass, Assumed
    SEC_ME_gas=7.33,      # MJ/kWh: WinGD BSEC 6.982 MJ/kWh at R1 + 5 % tolerance
    pilot_ME=1.0,         # g/kWh MGO pilot, WinGD X62DF-S2.0 BSPC at R1 (decision 1, 3 Dec 2026)
    SFOC_ME_diesel=187.0, # g/kWh HFO, WinGD BSFC 178.3 at R1 + 5 %, for the back-up reserve
    SEC_DG_gas=8.1,       # MJ/kWh gensets in gas mode, Assumed (4-stroke DF, To be checked)
    pilot_DG_share=0.01,  # share of genset energy from pilot MGO, Assumed
    SFOC_DG_diesel=200.0, # g/kWh gensets in diesel mode, Assumed
    eta_alt=0.95,         # alternator, Assumed
    LHV_LNG=49.0, LHV_MGO=42.7,     # MJ/kg (Rev 0)
    rho_LNG=0.45, rho_HFO=0.96, rho_MGO=0.85, rho_LO=0.92, rho_FW=1.0,   # t/m3
    # ---- electric load balance (first estimate; SP02.7 refines PTO/PTI) ----
    conditions=["Sea", "Manoeuvring", "Port, cargo", "Port, idle"],
    consumers=[           # name, number, kW each, load factors per condition (Assumed, typical values)
        ["ME auxiliaries", 1, 300, [0.70, 0.75, 0.10, 0.10]],
        ["ER ventilation fans", 4, 30, [0.80, 0.80, 0.50, 0.50]],
        ["Fuel gas supply", 1, 90, [0.70, 0.70, 0.30, 0.30]],
        ["Separators", 3, 12, [0.70, 0.70, 0.40, 0.40]],
        ["Air compressors", 2, 40, [0.10, 0.50, 0.10, 0.10]],
        ["Steering gear", 2, 37, [0.25, 0.60, 0.00, 0.00]],
        ["Bow thruster", 1, "P_BT", [0.00, 0.50, 0.00, 0.00]],
        ["Mooring winches", 4, 50, [0.00, 0.60, 0.05, 0.00]],
        ["Ballast pumps", 2, 75, [0.05, 0.10, 0.60, 0.10]],
        ["Fire, bilge and GS pumps", 2, 40, [0.20, 0.30, 0.30, 0.20]],
        ["Hold ventilation", 4, 15, [0.70, 0.70, 0.70, 0.70]],
        ["HVAC", 1, 110, [0.70, 0.70, 0.70, 0.70]],
        ["Galley and laundry", 1, 50, [0.40, 0.40, 0.40, 0.40]],
        ["Lighting", 1, 60, [0.50, 0.70, 0.90, 0.60]],
        ["Navigation and comms", 1, 15, [0.90, 1.00, 0.50, 0.50]],
        ["FW generator, sewage, misc.", 1, 40, [0.50, 0.50, 0.40, 0.40]],
    ],
    gensets=[1123.0, 1498.0, 1685.0],   # kWe options (Wartsila 6L/8L/9L20DF, To be checked)
    n_gensets=3, genset_max_load=0.85,
    P_BT_start=900.0,     # kW, bow thruster used in the load balance of this round (previous revision)
    P_PTI_speed=8.0,      # kn, get-home speed on the PTI (Given 7-8 kn)
    eta_PTI=0.97 * 0.96 * 0.98,     # converter, motor, gear, Assumed
    # ---- side thruster (wind on the side area) ----
    V_wind=25.0, Cy_wind=0.9, rho_air=1.225, BT_share=0.5, BT_thrust_per_kW=0.13,
    # ---- emissions (stated here for D7.1; FuelEU Annex II default slips) ----
    CF_LNG=2.750, CF_MGO=3.206, CF_HFO=3.114, slip_ME=0.017, slip_DG=0.031, GWP_CH4=28.0,
    # ---- LNG storage (D1.4 + decisions of 3 Dec 2026) ----
    N_bunk=2,             # round voyages between bunkerings, Assumed (D6 tests 1-4)
    r_LNG=0.10,           # reserve on the LNG, Assumed (Key decisions)
    LL=0.95,              # loading limit (IGF 6.8: FL 98 % x rho_R/rho_L), Assumed
    heel=0.03,            # unpumpable heel, fraction of tank volume, Assumed
    tank_type="IMO Type C, single horizontal cylinder with 2:1 elliptical heads, below deck",
    side_clear_frac=0.2,  # IGF 5.3.3: tank at least B/5 (or 11.5 m) from the side shell
    bottom_clear_frac=1 / 15,       # IGF 5.3.3: at least B/15 (or 2 m) from the bottom
    top_clear=0.6,        # m, tank top to deck, Assumed
    D_tank_max=11.5,      # m, Assumed upper bound (transport, saddles)
    tank_end_clear=1.0,   # m, clear space fore and aft of the tank in its hold, Assumed
    TCS_bays_on_deck=1,   # deck bays lost over the LNG hold: tank connection space, vent mast, bunkering, Assumed
    m_tank_per_m3=0.35,   # t per m3 of tank volume, Type C incl. insulation and saddles, Assumed (To be checked)
    m_LNG_equipment=60.0, # t, fuel gas supply system, TCS, piping, Assumed (To be checked)
    # ---- subdivision and container geometry (course skeleton, Design Manual, SOLAS) ----
    L_AP=5.0,             # m, aft peak bulkhead from the AP, Assumed
    ER_extra=10.0,        # m, engine room length = engine length + this, Assumed
    coll_frac=0.06,       # collision bulkhead at 0.06 L from the FP (SOLAS II-1/12: 0.05-0.08 L)
    bays_per_WT=4,        # 20 ft bays between watertight bulkheads (two 40 ft bays), Assumed
    w_DH=1.7,             # m, double side, Assumed (9 rows fit in B 26.3 m)
    h_DB=1.4,             # m, double bottom in Round 1 (Rev 2 on: None = SOLAS II-1/9 rule B/20 (>= 0.76 m), rounded up to 0.05 m
    h_CO=1.6, c_HC=0.49, t_cover=0.6,   # m, coaming, margin under the cover, hatch cover (course skeleton)
    g_BC=0.15, g_BF=0.08, # m, cell guide gaps (Design Manual Table 2.9.2)
    b_c=2.438, h_c=2.591, gap=0.013,    # m, 8'6" container (nominal TEU counted on standard height)
    bay=6.55,             # m, length of one 20 ft bay (course skeleton)
    deck_pitch=2.464,     # m, container pitch on deck (course skeleton)
    n_TD=5,               # tiers on deck, Assumed (stability checked in SP07)
    deck_bays_over_ER=2,  # deck bays over the engine room, casing at the stern (course skeleton n_l = 2), Assumed
    cont_cg_frac=0.45,    # container centre of gravity at 45 % of its height (course reading)
    # ---- forward superstructure and forecastle ----
    DH_l=13.1, DH_b_frac=0.90, DH_layers=5, DH_h_layer=2.8,   # deckhouse over the two forward deck bays, Assumed
    fc_l=12.0, fc_h=2.6,  # forecastle, Assumed
    casing_l=8.0, casing_b=8.0, casing_h=6.0,   # engine casing above deck aft, Assumed
    # ---- weights (Reading 3.1; Papanikolaou 2026 sec. 2.15) ----
    K_watson=0.036,       # container ships, Table 2.24 (EN 6,000-13,000)
    K_OT=0.36,            # t/m2, container ships (Reading 3.1 sec. 4; course skeleton)
    Km_rest=0.69,         # Watson machinery remainder, cargo/container ships
    r_reserve=0.02,       # light-ship reserve, Assumed (Reading 3.1 sec. 1.2)
    LCG_OT_frac=0.50,     # outfit LCG as a fraction of Lpp from the AP, Assumed
    KG_frac_DS=dict(steel=0.59, outfit=0.955, mach=0.41),   # KG / DS, container ships, Table 2.19 mid-band (B 207)
    # ---- deadweight build-up (Reserves, Key decisions; Reading 3.1 sec. 7) ----
    HFO_voyages=1.0,      # one round voyage in diesel mode on board (Key decisions)
    MGO_margin=0.10,
    LO_t=20.0,            # t, lubricating oil on board (Reading 3.1 sec. 7.2: 15-20 t low-speed), Assumed
    FW_t_pp_day=0.20, prov_t_pp_day=0.010, crew_t_pp=0.135,   # t (Reading 3.1 sec. 7.3)
    stores_voyages=2.0, stores_margin=0.25,                     # 2 voyages + 25 % (Key decisions)
    spares_frac=0.03,     # spares, fraction of machinery weight (Reading 3.1 sec. 7.2)
    ballast_mode=0.0,     # Round 1: no ballast. "auto": least double-bottom ballast that gives GM0 >= GM_target; or a number of tonnes
    GM_target=0.50,       # m, GM0 before free surface in the design departure, Assumed (IS Code min 0.15 m + margin
                          #    for free surface and deck-stack wind; SP07 checks the full criteria)
    # tank centres for the deadweight items (fractions; SP07 places the tanks), Assumed
    x_HFO_frac=0.30, z_HFO=0.7, x_MGO_frac=0.12, z_MGO=3.0, x_FW_frac=0.05, z_FW=6.0,
    # ---- Stage 4 stability (course Project Skeleton Stages 1-4, 4 Dec 2026; used when stability="stage4") ----
    stability="rev1",     # "rev1": Rounds 1-4 method (spread stowage, departure only, DB ballast to GM_target);
                          # "stage4": course Stage 4 (bottom-up stowage, departure + arrival, DB/LOW/HIGH tank pairs)
    GM_MIN=0.30,          # m, departure and arrival (Papanikolaou 2026 sec. 2.18.7; IS Code 2008 minimum 0.15 m)
    GM_HIGH=0.60,         # m, upper end of Table 2.39 for container ships: above it a stiff ship (note only)
    ARRIVAL=0.10,         # share of the consumables left at arrival
    arrival_items=("LNG", "MGO", "Fresh water", "Provisions"),   # consumed during the voyages; HFO back-up stays
    FS_L=10.0, RHO_GO=0.85,   # one slack fuel tank each side at arrival (course skeleton): length m, density t/m3
    TANK_NET=0.97,        # share of a ballast tank's moulded volume that holds water (course skeleton)
    RHO_BW=1.025,         # t/m3, ballast water
    t_per_TEU_check=14.0, # t, homogeneous capacity check (stability presentation: "a 14 t sensitivity")
    # ---- freeboard (ICLL 1966/88, type B; course freeboard.py, Papanikolaou 2026 sec. 2.19) ----
    FB_TYPE="B", FB_LF=1.022, FB_C4=0.40, FB_TDECK=0.015, FB_E=0.07, FB_FC_H=2.6, FB_C_WF=0.78,
    # ---- loop control ----
    tol_T=0.02,
)

# Wageningen B-series K_T and K_Q polynomials (Oosterveld & van Oossanen 1975), Rn = 2e6:
# (C, s: J, t: P/D, u: AE/A0, v: Z), from the course file sources/wageningen_b_series/WageningData.txt (MIT, Fossen MSS)
KT_COEF = [
    (+0.00880496, 0, 0, 0, 0),
    (-0.204554, 1, 0, 0, 0),
    (+0.166351, 0, 1, 0, 0),
    (+0.158114, 0, 2, 0, 0),
    (-0.147581, 2, 0, 1, 0),
    (-0.481497, 1, 1, 1, 0),
    (+0.415437, 0, 2, 1, 0),
    (+0.0144043, 0, 0, 0, 1),
    (-0.0530054, 2, 0, 0, 1),
    (+0.0143481, 0, 1, 0, 1),
    (+0.0606826, 1, 1, 0, 1),
    (-0.0125894, 0, 0, 1, 1),
    (+0.0109689, 1, 0, 1, 1),
    (-0.133698, 0, 3, 0, 0),
    (+0.00638407, 0, 6, 0, 0),
    (-0.00132718, 2, 6, 0, 0),
    (+0.168496, 3, 0, 1, 0),
    (-0.0507214, 0, 0, 2, 0),
    (+0.0854559, 2, 0, 2, 0),
    (-0.0504475, 3, 0, 2, 0),
    (+0.010465, 1, 6, 2, 0),
    (-0.00648272, 2, 6, 2, 0),
    (-0.00841728, 0, 3, 0, 1),
    (+0.0168424, 1, 3, 0, 1),
    (-0.00102296, 3, 3, 0, 1),
    (-0.0317791, 0, 3, 1, 1),
    (+0.018604, 1, 0, 2, 1),
    (-0.00410798, 0, 2, 2, 1),
    (-0.000606848, 0, 0, 0, 2),
    (-0.0049819, 1, 0, 0, 2),
    (+0.0025983, 2, 0, 0, 2),
    (-0.000560528, 3, 0, 0, 2),
    (-0.00163652, 1, 2, 0, 2),
    (-0.000328787, 1, 6, 0, 2),
    (+0.000116502, 2, 6, 0, 2),
    (+0.000690904, 0, 0, 1, 2),
    (+0.00421749, 0, 3, 1, 2),
    (+5.65229e-05, 3, 6, 1, 2),
    (-0.00146564, 0, 3, 2, 2),
]

KQ_COEF = [
    (+0.00379368, 0, 0, 0, 0),
    (+0.00886523, 2, 0, 0, 0),
    (-0.032241, 1, 1, 0, 0),
    (+0.00344778, 0, 2, 0, 0),
    (-0.0408811, 0, 1, 1, 0),
    (-0.108009, 1, 1, 1, 0),
    (-0.0885381, 2, 1, 1, 0),
    (+0.188561, 0, 2, 1, 0),
    (-0.00370871, 1, 0, 0, 1),
    (+0.00513696, 0, 1, 0, 1),
    (+0.0209449, 1, 1, 0, 1),
    (+0.00474319, 2, 1, 0, 1),
    (-0.00723408, 2, 0, 1, 1),
    (+0.00438388, 1, 1, 1, 1),
    (-0.0269403, 0, 2, 1, 1),
    (+0.0558082, 3, 0, 1, 0),
    (+0.0161886, 0, 3, 1, 0),
    (+0.00318086, 1, 3, 1, 0),
    (+0.015896, 0, 0, 2, 0),
    (+0.0471729, 1, 0, 2, 0),
    (+0.0196283, 3, 0, 2, 0),
    (-0.0502782, 0, 1, 2, 0),
    (-0.030055, 3, 1, 2, 0),
    (+0.0417122, 2, 2, 2, 0),
    (-0.0397722, 0, 3, 2, 0),
    (-0.00350024, 0, 6, 2, 0),
    (-0.0106854, 3, 0, 0, 1),
    (+0.00110903, 3, 3, 0, 1),
    (-0.000313912, 0, 6, 0, 1),
    (+0.0035985, 3, 0, 1, 1),
    (-0.00142121, 0, 6, 1, 1),
    (-0.00383637, 1, 0, 2, 1),
    (+0.0126803, 0, 2, 2, 1),
    (-0.00318278, 2, 3, 2, 1),
    (+0.00334268, 0, 6, 2, 1),
    (-0.00183491, 1, 1, 0, 2),
    (+0.000112451, 3, 2, 0, 2),
    (-2.97228e-05, 3, 6, 0, 2),
    (+0.000269551, 1, 0, 1, 2),
    (+0.00083265, 2, 0, 1, 2),
    (+0.00155334, 0, 2, 1, 2),
    (+0.000302683, 0, 6, 1, 2),
    (-0.0001843, 0, 0, 2, 2),
    (-0.000425399, 0, 3, 2, 2),
    (+8.69243e-05, 3, 3, 2, 2),
    (-0.0004659, 0, 6, 2, 2),
    (+5.54194e-05, 1, 6, 2, 2),
]


# ======================================================================================================================
# helpers
# ======================================================================================================================
def _sea_hours(inp):
    return sum(inp["legs_nm"]) * inp["routing"] / inp["V"]


def _volume(hull, x1, x2, z1, z2, y_off=0.0, y_max=None, nx=120, nz=40):
    """Volume [m3] inside the hull between x1-x2 and z1-z2, inboard of a side offset y_off (both sides)."""
    if x2 <= x1 or z2 <= z1:
        return 0.0
    xs = np.linspace(x1, x2, nx)
    zs = np.linspace(z1, z2, nz)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    y = hull_y(hull, X, Z)
    if y_max is not None:
        y = np.minimum(y, y_max)
    w = 2 * np.clip(y - y_off, 0, None)
    return float(_trapz(_trapz(w, zs, axis=1), xs))


def _centroid_x(hull, x1, x2, z1, z2, nx=120, nz=40):
    xs = np.linspace(x1, x2, nx)
    zs = np.linspace(z1, z2, nz)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    a = _trapz(2 * hull_y(hull, X, Z), zs, axis=1)
    return float(_trapz(a * xs, xs) / _trapz(a, xs))


# ======================================================================================================================
# STU-D3.1  form coefficients (Table 1.9 step 9)
# ======================================================================================================================
def form_coefficients(inp):
    """Hull from the KCS parent at C_B, LCB, L, B, T_d, D (course make_hull.py, Papanikolaou sec. 4.3: Lackenby + stretch).
    Returns its hydrostatics and the empirical cross-checks."""
    L, B, T, D, CB = inp["Lpp"], inp["B"], inp["T_d"], inp["D"], inp["CB"]
    hull = make_hull(CB, inp["LCB"], L, B, T, D, warn=False)
    h = hull["h"]
    Fn = inp["V"] * KN / math.sqrt(G * L)
    checks = dict(
        CB_Ayre=1.08 - 1.68 * Fn,                                   # Ayre, single screw (C = 1.08)
        CB_Jensen=-4.22 + 27.8 * math.sqrt(Fn) - 39.1 * Fn + 46.6 * Fn ** 3,   # Jensen, 0.15 < Fn < 0.32
        CM_Kerlen=1.006 - 0.0056 * CB ** -3.56,                     # Kerlen
        CM_HSVA=1 / (1 + (1 - CB) ** 3.5),
        CWP_U=(1 + 2 * CB) / 3,                                     # Schneekluth & Bertram, U sections
    )
    return dict(hull=hull, L=L, B=B, T=T, D=D, Fn=Fn, CB=h["CB"], CM=h["CM"], CP=h["CP"], CWP=h["CWP"],
                CVP=h["CB"] / h["CWP"], LCB=h["LCB"], LWL=h["LWL"], V=h["V"], KB=h["KB"], BM=h["BM"], KM=h["KM"],
                ABT=h["ABT"], hB=h["hB"], AT=float(h["A"][0]), warnings=hull["warnings"], checks=checks,
                Delta=inp["rho"] * inp["K_shell"] * h["V"])


def at_draught(form, inp, T):
    """Hydrostatics of the same hull floating at another draught T."""
    hl = form["hull"]
    h = hydrostatics(hl["x"], hl["y"], hl["z"], form["L"], form["B"], T)
    h["Delta"] = inp["rho"] * inp["K_shell"] * h["V"]
    return h


# ======================================================================================================================
# STU-D3.3  power and propulsion
# ======================================================================================================================
def holtrop_mennen(inp, form, V_kn, AE=0.55):
    """Holtrop & Mennen (1982) calm-water resistance and single-screw propulsion factors at V_kn.
    Same formulas as the course Holtrop_Mennen_Basic.py. Lengths on the waterline."""
    L, B, T, Vol = form["LWL"], form["B"], form["T"], form["V"]
    CM, CWP, LCB = form["CM"], form["CWP"], form["LCB"]
    ABT, hB, AT, Cst, Dp = form["ABT"], form["hB"], form["AT"], inp["C_stern"], inp["D_prop"]
    rho = inp["rho"] * 1000
    Vs = V_kn * KN
    Fn = Vs / math.sqrt(G * L)
    CB = Vol / (L * B * T)
    CP = CB / CM
    q = 0.5 * rho * Vs ** 2
    S = L * (2 * T + B) * math.sqrt(CM) * (0.453 + 0.4425 * CB - 0.2862 * CM - 0.003467 * B / T + 0.3696 * CWP) \
        + 2.38 * ABT / CB
    CF = 0.075 / (math.log10(Vs * L / inp["nu"]) - 2) ** 2
    LR = L * (1 - CP + 0.06 * CP * LCB / (4 * CP - 1))
    c12 = (T / L) ** 0.2228446 if T / L > 0.05 else 48.20 * (T / L - 0.02) ** 2.078 + 0.479948
    c13 = 1 + 0.003 * Cst
    k1 = c13 * (0.93 + c12 * (B / LR) ** 0.92497 * (0.95 - CP) ** -0.521448 * (1 - CP + 0.0225 * LCB) ** 0.6906)
    # appendages: rudder area by DNV (A_R = T L / 100 (1 + 25 (B/L)^2)), both sides wetted, plus boss
    A_R = T * form["L"] / 100 * (1 + 25 * (B / form["L"]) ** 2)
    S_app = 2 * A_R + inp["S_boss"]
    R_F = q * S * CF
    R_app = q * S_app * inp["k2_app"] * CF
    c7 = 0.229577 * (B / L) ** 0.33333 if B / L <= 0.11 else (B / L if B / L <= 0.25 else 0.5 - 0.0625 * L / B)
    iE = 1 + 89 * math.exp(-(L / B) ** 0.80856 * (1 - CWP) ** 0.30484 * (1 - CP - 0.0225 * LCB) ** 0.6367
                           * (LR / B) ** 0.34574 * (100 * Vol / L ** 3) ** 0.16302)
    c1 = 2223105 * c7 ** 3.78613 * (T / B) ** 1.07961 * (90 - iE) ** -1.37565
    c3 = 0.56 * ABT ** 1.5 / (B * T * (0.31 * math.sqrt(ABT) + T - hB)) if ABT > 0 else 0.0
    c2 = math.exp(-1.89 * math.sqrt(c3))
    c5 = 1 - 0.8 * AT / (B * T * CM)
    lam = 1.446 * CP - 0.03 * L / B if L / B < 12 else 1.446 * CP - 0.36
    c16 = 8.07981 * CP - 13.8673 * CP ** 2 + 6.984388 * CP ** 3 if CP < 0.8 else 1.73014 - 0.7067 * CP
    m1 = 0.0140407 * L / T - 1.75254 * Vol ** (1 / 3) / L - 4.79323 * B / L - c16
    LV = L ** 3 / Vol
    c15 = -1.69385 if LV < 512 else (-1.69385 + (L / Vol ** (1 / 3) - 8) / 2.36 if LV < 1727 else 0.0)
    m2 = c15 * CP ** 2 * math.exp(-0.1 / Fn ** 2)
    R_W = c1 * c2 * c5 * Vol * rho * G * math.exp(m1 * Fn ** -0.9 + m2 * math.cos(lam / Fn ** 2))
    if ABT > 0:
        pB = 0.56 * math.sqrt(ABT) / (T - 1.5 * hB)
        Fni = Vs / math.sqrt(G * (T - hB - 0.25 * math.sqrt(ABT)) + 0.15 * Vs ** 2)
        R_B = 0.11 * math.exp(-3 * pB ** -2) * Fni ** 3 * ABT ** 1.5 * rho * G / (1 + Fni ** 2)
    else:
        R_B = 0.0
    if AT > 0:
        FnT = Vs / math.sqrt(2 * G * AT / (B + B * CWP))
        c6 = 0.2 * (1 - 0.2 * FnT) if FnT < 5 else 0.0
    else:
        c6 = 0.0
    R_TR = q * AT * c6
    c4 = min(T / L, 0.04)
    CA = 0.006 * (L + 100) ** -0.16 - 0.00205 + 0.003 * math.sqrt(L / 7.5) * CB ** 4 * c2 * (0.04 - c4)
    R_A = q * S * CA
    R_T = R_F * k1 + R_app + R_W + R_B + R_TR + R_A
    # propulsion factors, single screw (H&M 1982)
    c8 = B * S / (L * Dp * T) if B / T < 5 else S * (7 * B / T - 25) / (L * Dp * (B / T - 3))
    c9 = c8 if c8 < 28 else 32 - 16 / (c8 - 24)
    c11 = T / Dp if T / Dp < 2 else 0.0833333 * (T / Dp) ** 3 + 1.33333
    CP1 = 1.45 * CP - 0.315 - 0.0225 * LCB
    CV = (k1 + (inp["k2_app"] - k1) * S_app / (S + S_app)) * CF + CA
    w = (c9 * CV * L / T * (0.0661875 + 1.21756 * c11 * CV / (1 - CP1))
         + 0.24558 * math.sqrt(B / (L * (1 - CP1))) - 0.09726 / (0.95 - CP) + 0.11434 / (0.95 - CB)
         + 0.75 * Cst * CV + 0.002 * Cst)
    c10 = B / L if L / B > 5.2 else 0.25 - 0.003328402 / (B / L - 0.134615385)
    t = 0.001979 * L / (B - B * CP1) + 1.0585 * c10 - 0.00524 - 0.1418 * Dp ** 2 / (B * T) + 0.0015 * Cst
    eta_R = 0.9922 - 0.05908 * AE + 0.07424 * (CP - 0.0225 * LCB)
    return dict(V=V_kn, Fn=Fn, CB_WL=CB, CP=CP, S=S, S_app=S_app, k1=k1, CF=CF, CA=CA,
                RF=R_F * k1 / 1e3, Rapp=R_app / 1e3, RW=R_W / 1e3, RB=R_B / 1e3, RTR=R_TR / 1e3, RA=R_A / 1e3,
                RT=R_T / 1e3, PE=R_T * Vs / 1e3, w=w, t=t, eta_R=eta_R, eta_H=(1 - t) / (1 - w))


def power_chain(inp, r):
    """P_B = P_E / (eta_H eta_0 eta_R eta_S); service power P_B (1 + SM); MCR = service / CSR."""
    eta_D = r["eta_H"] * inp["eta0"] * r["eta_R"]
    P_B = r["PE"] / (eta_D * inp["eta_S"])
    return dict(eta_D=eta_D, P_D=r["PE"] / eta_D, P_B=P_B, P_serv=P_B * (1 + inp["SM"]),
                MCR=P_B * (1 + inp["SM"]) / inp["CSR"])


def kt_kq(J, PD, AE, Z):
    KT = sum(c * J ** s * PD ** t * AE ** u * Z ** v for c, s, t, u, v in KT_COEF)
    KQ = sum(c * J ** s * PD ** t * AE ** u * Z ** v for c, s, t, u, v in KQ_COEF)
    return KT, KQ


def open_water_point(inp, PD, AE, thrust_kN, VA):
    """Working point of a B-series propeller of diameter D_prop that gives this thrust at this advance speed."""
    Dp, Z = inp["D_prop"], inp["Z"]
    c = thrust_kN * 1e3 / (inp["rho"] * 1e3 * VA ** 2 * Dp ** 2)       # K_T / J^2 needed
    J = np.linspace(0.15, 1.5, 2701)
    KT, KQ = kt_kq(J, PD, AE, Z)
    f = KT / J ** 2 - c
    idx = np.where(np.sign(f[:-1]) != np.sign(f[1:]))[0]
    if len(idx) == 0:
        return None
    i = idx[0]
    J0 = J[i] - f[i] * (J[i + 1] - J[i]) / (f[i + 1] - f[i])
    kt, kq = kt_kq(J0, PD, AE, Z)
    n = VA / (J0 * Dp)
    return dict(PD=PD, J=J0, KT=kt, KQ=kq, eta0=J0 * kt / (2 * math.pi * kq), n=n, rpm=n * 60,
                P_D=2 * math.pi * inp["rho"] * 1e3 * n ** 3 * Dp ** 5 * kq / 1e3)


def keller(inp, form, thrust_kN):
    """Keller: AE/A0 = (1.3 + 0.3 Z) T / ((p0 - pv) D^2) + k."""
    h = form["T"] - inp["shaft_depth_frac"] * inp["D_prop"]
    p0 = inp["p_atm"] + inp["rho"] * 1e3 * G * h
    return (1.3 + 0.3 * inp["Z"]) * thrust_kN * 1e3 / ((p0 - inp["p_vap"]) * inp["D_prop"] ** 2) + inp["keller_k"], h


def layout_limits(e, ncyl, n):
    """Upper (R3-R1) and lower (R4-R2) lines of the layout field at engine speed n [kW]."""
    f = (n - e["n_min"]) / (e["n_max"] - e["n_min"])
    return ncyl * (e["R3"] + (e["R1"] - e["R3"]) * f), ncyl * (e["R4"] + (e["R2"] - e["R4"]) * f)


def select_engine_and_propeller(inp, form, serv, MCR):
    """Optimum P/D at the service thrust; then the lightest engine whose layout field holds the SMCR point,
    raising P/D when the free optimum turns too fast. SMCR speed = service rpm (1/CSR)^(1/3) (1 + LRM)."""
    r = serv
    VA = inp["V"] * KN * (1 - r["w"])
    thrust = r["RT"] * (1 + inp["SM"]) / (1 - r["t"])
    AE_min, h_shaft = keller(inp, form, thrust)
    AE = math.ceil(AE_min * 100) / 100
    k_rpm = (1 / inp["CSR"]) ** (1 / 3) * (1 + inp["LRM"])
    PDs = np.round(np.arange(inp["PD_range"][0], inp["PD_range"][1] + 1e-9, 0.01), 2)
    pts = [p for p in (open_water_point(inp, PD, AE, thrust, VA) for PD in PDs) if p]
    best = max(pts, key=lambda p: p["eta0"])
    options = []
    for e in inp["engines"]:
        for ncyl in e["cyl"]:
            for p in sorted(pts, key=lambda p: -p["eta0"]):          # best efficiency first
                n_smcr = p["rpm"] * k_rpm
                if not e["n_min"] <= n_smcr <= e["n_max"]:
                    continue
                pmax, pmin = layout_limits(e, ncyl, n_smcr)
                if pmin <= MCR <= pmax:
                    options.append(dict(engine=e["name"], cyl=ncyl, prop=p, n_SMCR=n_smcr, P_max=pmax, P_min=pmin,
                                        load=MCR / pmax, mass=e["mass"].get(ncyl), length=e["length"].get(ncyl)))
                    break
    if not options:
        raise ValueError(f"no engine of the list holds MCR {MCR:.0f} kW: add a larger engine to the inputs")
    chosen = min(options, key=lambda o: (o["mass"] if o["mass"] else 1e9, -o["prop"]["eta0"]))
    return dict(AE_min=AE_min, AE=AE, h_shaft=h_shaft, thrust=thrust, VA=VA, best=best, chosen=chosen,
                options=options, tip_speed=math.pi * chosen["prop"]["n"] * inp["D_prop"])


def electric_load(inp, P_BT):
    loads = [0.0] * len(inp["conditions"])
    for name, n, kw, lf in inp["consumers"]:
        kw = P_BT if kw == "P_BT" else kw
        for c in range(len(loads)):
            loads[c] += n * kw * lf[c]
    reef = inp["reefers"] * inp["P_reefer"]
    total = [x + reef for x in loads]
    # gensets: n identical sets; the sea load on n-1 sets and the largest load on n sets, both <= max load
    gen = None
    for g in sorted(inp["gensets"]):
        if total[0] <= (inp["n_gensets"] - 1) * g * inp["genset_max_load"] and \
           max(total) <= inp["n_gensets"] * g * inp["genset_max_load"]:
            gen = g
            break
    running = [math.ceil(x / (gen * inp["genset_max_load"])) for x in total] if gen else None
    return dict(ship=loads, reefers=reef, total=total, genset=gen, running=running)


def fuel_round_voyage(inp, P_serv, MCR, el):
    """Energy and fuel per round voyage, gas mode at sea and in port (fuel blend, decision of 3 Dec 2026).
    LNG = (E SEC - pilot energy) / LHV_LNG. HFO is not burned in service (back-up only)."""
    t_sea = [d * inp["routing"] / inp["V"] for d in inp["legs_nm"]]
    n_calls = len(inp["legs_nm"])
    t_port = inp["week_h"] - sum(t_sea) - n_calls * inp["t_man_h"]
    E_ME = E_DG = lng = pilot = lng_ME = 0.0
    rows = []

    def stage(name, h, P_ME, P_el, sec_factor=1.0):
        nonlocal E_ME, E_DG, lng, pilot, lng_ME
        e_me = P_ME * h
        e_dg = P_el / inp["eta_alt"] * h
        pil = e_me * inp["pilot_ME"] / 1e6 + e_dg * inp["SEC_DG_gas"] * inp["pilot_DG_share"] / inp["LHV_MGO"] / 1e3
        gas_me = (e_me * inp["SEC_ME_gas"] * sec_factor - e_me * inp["pilot_ME"] / 1e3 * inp["LHV_MGO"]) \
            / inp["LHV_LNG"] / 1e3
        gas = gas_me + e_dg * inp["SEC_DG_gas"] * (1 - inp["pilot_DG_share"]) / inp["LHV_LNG"] / 1e3
        lng_ME += gas_me
        rows.append((name, h, e_me / 1e3, e_dg / 1e3, gas, pil))
        E_ME += e_me; E_DG += e_dg; lng += gas; pilot += pil

    for i in range(n_calls):
        tp = t_port * inp["port_share"][i]
        stage(f"port {i + 1} manoeuvring", inp["t_man_h"], inp["P_man_frac"] * MCR, el["total"][1],
              inp["SEC_man_factor"])
        stage(f"port {i + 1} cargo work", tp * inp["cargo_work_share"], 0.0, el["total"][2])
        stage(f"port {i + 1} idle", tp * (1 - inp["cargo_work_share"]), 0.0, el["total"][3])
        stage(f"leg {i + 1} at sea", t_sea[i], P_serv, el["total"][0])
    # HFO reserve: one round voyage in diesel mode (back-up)
    HFO_voy = (E_ME * inp["SFOC_ME_diesel"] + E_DG * inp["SFOC_DG_diesel"]) / 1e6
    gas_share = 1 - pilot * inp["LHV_MGO"] / (lng * inp["LHV_LNG"] + pilot * inp["LHV_MGO"])
    CO2 = lng * inp["CF_LNG"] + pilot * inp["CF_MGO"]
    slip = (inp["slip_ME"] * lng_ME + inp["slip_DG"] * (lng - lng_ME))
    return dict(t_sea=sum(t_sea), t_port=t_port, rows=rows, E_ME=E_ME, E_DG=E_DG, LNG=lng, pilot=pilot,
                HFO_reserve=HFO_voy * inp["HFO_voyages"], gas_share=gas_share, CO2=CO2,
                CO2e=CO2 + slip * inp["GWP_CH4"], LNG_m3=lng / inp["rho_LNG"], LNG_ME=lng_ME, LNG_DG=lng - lng_ME)


def propulsion(inp, form):
    """STU-D3.3: resistance curve, power at the service speed, propeller and engine, electric load, fuel."""
    serv = holtrop_mennen(inp, form, inp["V"])
    pc = power_chain(inp, serv)
    sel = select_engine_and_propeller(inp, form, serv, pc["MCR"])
    # second pass with the blade area of Keller in eta_R
    serv = holtrop_mennen(inp, form, inp["V"], AE=sel["AE"])
    pc = power_chain(inp, serv)
    sel = select_engine_and_propeller(inp, form, serv, pc["MCR"])
    curve = []
    for V in inp["speeds"]:
        r = holtrop_mennen(inp, form, V, AE=sel["AE"])
        curve.append({**r, **power_chain(inp, r)})
    Vs = [c["V"] for c in curve]
    PBs = [c["P_B"] for c in curve]
    V_top = float(np.interp(pc["MCR"], PBs, Vs)) if PBs[-1] >= pc["MCR"] else None
    el = electric_load(inp, inp["P_BT_start"])
    P_PTI = holtrop_mennen(inp, form, inp["P_PTI_speed"])["PE"] / (power_chain(inp, holtrop_mennen(
        inp, form, inp["P_PTI_speed"]))["eta_D"]) * (1 + inp["SM"]) / inp["eta_PTI"]
    fuel = fuel_round_voyage(inp, pc["P_serv"], pc["MCR"], el)
    # Admiralty constant of the result, for D5 against the reference ships
    C_adm = form["Delta"] ** (2 / 3) * inp["V"] ** 3 / pc["MCR"]
    m_exp = math.log(curve[-1]["P_B"] / curve[-3]["P_B"]) / math.log(curve[-1]["V"] / curve[-3]["V"])
    return dict(curve=curve, serv=serv, **pc, sel=sel, V_top=V_top, el=el, P_PTI=P_PTI, fuel=fuel,
                C_adm=C_adm, m_exp=m_exp)


# ======================================================================================================================
# STU-D3.4  subdivision, LNG storage, TEU count, capacities
# ======================================================================================================================
def lng_chain(inp, m_LNG_voyage):
    """net volume -> loading limit and heel -> Type C tank volume and size -> length of its hold."""
    B, D = inp["B"], inp["D"]
    m_net = inp["N_bunk"] * m_LNG_voyage * (1 + inp["r_LNG"])
    V_net = m_net / inp["rho_LNG"]
    V_tank = V_net / (inp["LL"] - inp["heel"])
    side = min(inp["side_clear_frac"] * B, 11.5)
    bottom = min(inp["bottom_clear_frac"] * B, 2.0)
    D_t = min(B - 2 * side, D - bottom - inp["top_clear"], inp["D_tank_max"])
    A = math.pi * D_t ** 2 / 4
    V_heads = math.pi * D_t ** 3 / 12                 # two 2:1 elliptical heads
    L_cyl = max(0.0, (V_tank - V_heads) / A)
    L_t = L_cyl + D_t / 2
    L_space = L_t + 2 * inp["tank_end_clear"]
    n_bays = math.ceil(L_space / inp["bay"])
    return dict(m_net=m_net, V_net=V_net, V_tank=V_tank, D_t=D_t, L_cyl=L_cyl, L_t=L_t, L_space=L_space,
                n_bays=n_bays, L_hold=n_bays * inp["bay"], z_tank=bottom + D_t / 2, side_clear=side,
                bottom_clear=bottom, mass_tank=inp["m_tank_per_m3"] * V_tank)


def _rows_in_hold(inp, hull, xs, z0, z1, n_R):
    y = min(min(float(hull_y(hull, x, z0)), float(hull_y(hull, x, z1))) for x in xs)
    room = 2 * (y - inp["w_DH"]) - 2 * inp["g_BC"]
    r = max(0, math.floor((room + inp["g_BF"]) / (inp["b_c"] + inp["g_BF"]) + 0.01))
    r = min(r, n_R)
    return max(0, n_R - 2 * math.ceil((n_R - r) / 2))             # rows leave in symmetric pairs


def _rows_on_deck(inp, hull, x):
    return math.floor((2 * (float(hull_y(hull, x, hull["D"])) + 0.15) + (inp["deck_pitch"] - inp["b_c"]))
                      / inp["deck_pitch"] + 0.01)


def _count(inp, hull, x_cargo0, n_B, n_deck_over_ER, n_deck_over_LNG, x_deck0, n_R, n_T):
    """Containers cell by cell in the hull (course Stage 2 method). Holds: n_B bays from x_cargo0, two bays per
    hold, rows that fit across at each tier. Deck: bays over the ER and the LNG hold and the cargo holds, minus the
    forward deckhouse; the TCS bay over the LNG hold carries nothing. Returns hold, deck, deck lost, cells."""
    D = inp["D"]
    tier = inp["h_c"] + inp["gap"]
    hold, cells_h = 0, []
    for k in range(0, n_B, 2):
        kk = min(2, n_B - k)
        xa, xf = x_cargo0 + inp["bay"] * k + 0.3, x_cargo0 + inp["bay"] * (k + kk) - 0.3
        xs = [xa + (xf - xa) * q / 4 for q in range(5)]
        for t in range(n_T):
            z0 = inp["h_DB"] + t * tier
            r = _rows_in_hold(inp, hull, xs, z0, min(z0 + inp["h_c"], D), n_R)
            hold += kk * r
            cells_h.append(((xa + xf) / 2, z0 + inp["cont_cg_frac"] * inp["h_c"], kk * r))
    n_DH_bays = math.ceil(inp["DH_l"] / inp["bay"])
    z_deck0 = D + inp["h_CO"] + inp["t_cover"]
    n_deck = n_deck_over_ER + n_deck_over_LNG + n_B
    tcs = set(range(n_deck_over_ER, n_deck_over_ER + (inp["TCS_bays_on_deck"] if n_deck_over_LNG else 0)))
    deck, lost, cells_d, x_last = 0, 0, [], x_deck0
    for k in range(n_deck - n_DH_bays):                     # bays aft of the forward deckhouse
        x0 = x_deck0 + k * inp["bay"]
        r = min(_rows_on_deck(inp, hull, x0 + 0.3), _rows_on_deck(inp, hull, x0 + inp["bay"] - 0.3))
        if k in tcs:
            lost += r * inp["n_TD"]
            continue
        deck += r * inp["n_TD"]
        x_last = x0 + inp["bay"]
        for t in range(inp["n_TD"]):
            cells_d.append((x0 + inp["bay"] / 2, z_deck0 + t * tier + inp["cont_cg_frac"] * inp["h_c"], r))
    return hold, deck, lost, cells_h, cells_d, n_deck - n_DH_bays


def arrangement(inp, form, prop):
    """STU-D3.4. Aft to fwd: aft peak | engine room | LNG hold | cargo holds | collision bulkhead | fore peak.
    Forward deckhouse over the forward deck bays. TEU counted cell by cell in the hull (course Stage 2 method).
    TEU lost = capacity of the same hull without the LNG hold minus capacity with it."""
    hull, L, B, D = form["hull"], inp["Lpp"], inp["B"], inp["D"]
    eng = prop["sel"]["chosen"]
    L_ER = eng["length"] + inp["ER_extra"]
    lng = lng_chain(inp, prop["fuel"]["LNG"])
    x_ER = (inp["L_AP"], inp["L_AP"] + L_ER)
    x_LNG = (x_ER[1], x_ER[1] + lng["L_space"])
    x_coll = L * (1 - inp["coll_frac"])
    tier = inp["h_c"] + inp["gap"]
    n_R = math.floor((B - 2 * inp["w_DH"] - 2 * inp["g_BC"] + inp["g_BF"]) / (inp["b_c"] + inp["g_BF"]) + 0.01)
    n_T = math.floor((D + inp["h_CO"] - inp["h_DB"] - inp["c_HC"]) / tier + 0.01)   # 0.01: rounding tolerance
    n_RD = _rows_on_deck(inp, hull, L / 2)
    n_deck_LNG = math.floor(lng["L_space"] / inp["bay"])           # deck bays that fit over the LNG hold
    n_B = math.floor((x_coll - x_LNG[1]) / inp["bay"])
    x_cargo = (x_LNG[1], x_LNG[1] + n_B * inp["bay"])
    x_deck0 = x_ER[1] - inp["deck_bays_over_ER"] * inp["bay"]
    hold, deck, lost_deck, cells_h, cells_d, n_deck = _count(inp, hull, x_cargo[0], n_B, inp["deck_bays_over_ER"],
                                                             n_deck_LNG, x_deck0, n_R, n_T)
    # the same hull without LNG storage: holds start at the engine-room bulkhead
    n_B0 = math.floor((x_coll - x_ER[1]) / inp["bay"])
    hold0, deck0, _, _, _, _ = _count(inp, hull, x_ER[1], n_B0, inp["deck_bays_over_ER"], 0, x_deck0, n_R, n_T)
    x_DH = (x_deck0 + n_deck * inp["bay"], x_deck0 + n_deck * inp["bay"] + inp["DH_l"])
    TEU = hold + deck
    n_comp = math.ceil(n_B / inp["bays_per_WT"])
    bulkheads = 4 + (n_comp - 1)   # aft peak, ER fwd, LNG hold fwd, collision; + between cargo holds
    V_holds = _volume(hull, *x_cargo, inp["h_DB"], D, y_off=inp["w_DH"])
    V_hatch = inp["bay"] * n_B * (n_R * inp["b_c"] + (n_R - 1) * inp["g_BF"] + 2 * inp["g_BC"]) * inp["h_CO"]
    V_DB = _volume(hull, x_ER[0], x_coll, 0.0, inp["h_DB"])
    V_wings = _volume(hull, *x_cargo, inp["h_DB"], D) - V_holds
    V_FP = _volume(hull, x_coll, max(hull["x"]), 0.0, D)
    V_AP = _volume(hull, min(hull["x"]), x_ER[0], 0.0, D)
    V_ER = _volume(hull, *x_ER, inp["h_DB"], D)
    V_LNG_gross = _volume(hull, *x_LNG, inp["h_DB"], D)
    V_hull = _volume(hull, min(hull["x"]), max(hull["x"]), 0.0, D, nx=200)
    T = form["T"]
    deck_len = n_deck * inp["bay"]
    A_L = (D - T) * L + deck_len * (inp["h_CO"] + inp["t_cover"] + inp["n_TD"] * tier) \
        + inp["DH_l"] * inp["DH_layers"] * inp["DH_h_layer"]
    F_w = 0.5 * inp["rho_air"] * inp["Cy_wind"] * A_L * (inp["V_wind"] * KN) ** 2 / 1e3
    P_BT = F_w * inp["BT_share"] / inp["BT_thrust_per_kW"]
    return dict(L_ER=L_ER, x_ER=x_ER, x_LNG=x_LNG, x_cargo=x_cargo, x_coll=x_coll, x_DH=x_DH, lng=lng,
                n_B=n_B, n_R=n_R, n_T=n_T, n_RD=n_RD, n_TD=inp["n_TD"], hold=hold, deck=deck, TEU=TEU,
                k_U=hold / (n_B * n_R * n_T), TEU_noLNG=hold0 + deck0, TEU_lost=hold0 + deck0 - TEU,
                lost_hold=hold0 - hold, lost_deck=deck0 - deck, cells_h=cells_h, cells_d=cells_d,
                n_comp=n_comp, bulkheads=bulkheads, V_holds=V_holds, V_hatch=V_hatch, V_DB=V_DB, V_wings=V_wings,
                V_FP=V_FP, V_AP=V_AP, V_ER=V_ER, V_LNG_gross=V_LNG_gross, vol_eff_LNG=lng["V_tank"] / V_LNG_gross,
                V_hull=V_hull, A_L=A_L, F_wind=F_w, P_BT=P_BT, deck_len=deck_len, n_deck=n_deck)


# ======================================================================================================================
# STU-D3.2  weights, centres and the displacement equation (Table 1.9 steps 5-8)
# ======================================================================================================================
# ======================================================================================================================
# STU-D3.2 / Stage 4: stability of the closed ship (course Project Skeleton, stage4.py and freeboard.py, 4 Dec 2026)
# ======================================================================================================================
def stow_bottom_up(cells, n_boxes):
    """Containers tier by tier from the bottom up (hold tiers first, they are lowest). cells: (x, z, slots).
    Returns (placed, x_G, z_G)."""
    left, placed, mx, mz = n_boxes, 0, 0.0, 0.0
    for x, z, n in sorted(cells, key=lambda c: (round(c[1], 3), c[0])):
        k = min(n, left)
        placed, mx, mz, left = placed + k, mx + k * x, mz + k * z, left - k
        if left <= 0:
            break
    return placed, (mx / placed if placed else 0.0), (mz / placed if placed else 0.0)


def make_ballast_tanks(inp, form, arr):
    """Ballast tank pairs made from the hull, as the course stage4.make_tanks: beside and under each hold (2 bays)
    DB (keel to tank top, hull half-breadth), LOW (tank top to half-way to D, w_DH wide) and HIGH (half-way to D).
    Breadth = mean of 5 stations x 3 heights; mass = 2 sides x l x b x h x TANK_NET x RHO_BW; centre at mid-height.
    Filling order: all DB, then LOW, then HIGH; at each level from the middle hold outwards."""
    hull, D, bay = form["hull"], inp["D"], inp["bay"]
    x0, n_B = arr["x_cargo"][0], arr["n_B"]
    holds = [(x0 + bay * k, x0 + bay * min(k + 2, n_B)) for k in range(0, n_B, 2)]
    x_mid = (arr["x_cargo"][0] + arr["x_cargo"][1]) / 2
    order = sorted(range(len(holds)), key=lambda i: abs((holds[i][0] + holds[i][1]) / 2 - x_mid))
    z_mid = (inp["h_DB"] + D) / 2
    tanks = []
    for kind, (z0, z1) in (("DB", (0.0, inp["h_DB"])), ("LOW", (inp["h_DB"], z_mid)), ("HIGH", (z_mid, D))):
        for i in order:
            xa, xf = holds[i]
            pts = [(xa + (xf - xa) * p / 4, z0 + (z1 - z0) * q / 2) for p in range(5) for q in range(3)]
            ys = [float(hull_y(hull, x, z)) for x, z in pts]
            b = sum(ys) / 15 if kind == "DB" else sum(min(inp["w_DH"], y) for y in ys) / 15
            tanks.append(dict(name=f"{kind} {len(holds) - i}", mass=2 * (xf - xa) * b * (z1 - z0) * inp["TANK_NET"]
                              * inp["RHO_BW"], x=(xa + xf) / 2, z=(z0 + z1) / 2))
    return tanks


def load_condition(inp, form, fixed, cons, cargo, share, tanks):
    """One loading condition (course stage4.condition): fixed weights + consumables x share + cargo + full tanks.
    Draught by parallel sinkage from the hull's draught; KM of the hull at that draught; free surface of one slack
    fuel tank each side at arrival. Returns Delta, T, KM, KG, FS, GM, LCG."""
    rows = list(fixed) + [(n, w * share, x, z) for n, w, x, z in cons] + [cargo] + \
        [(t["name"], t["mass"], t["x"], t["z"]) for t in tanks]
    Delta = sum(r[1] for r in rows)
    KG = sum(r[1] * r[3] for r in rows) / Delta
    LCG = sum(r[1] * r[2] for r in rows) / Delta
    T = form["T"] + (Delta - form["Delta"]) / (inp["rho"] * inp["K_shell"] * form["CWP"] * inp["Lpp"] * inp["B"])
    KM = at_draught(form, inp, min(max(T, 1.0), inp["D"] - 0.01))["KM"]
    b = inp["B"] / 2 - inp["w_DH"]
    FS = 2 * inp["RHO_GO"] * inp["FS_L"] * b ** 3 / 12 / Delta if share < 1.0 else 0.0
    return dict(Delta=Delta, T=T, KM=KM, KG=KG, FS=FS, GM=KM - KG - FS, LCG=LCG, rows=rows)


def ballast_for(inp, form, fixed, cons, cargo, tanks):
    """Fill the tank pairs one at a time in their order until GM >= GM_MIN at departure AND arrival."""
    for n in range(len(tanks) + 1):
        dep = load_condition(inp, form, fixed, cons, cargo, 1.0, tanks[:n])
        arr = load_condition(inp, form, fixed, cons, cargo, inp["ARRIVAL"], tanks[:n])
        if min(dep["GM"], arr["GM"]) >= inp["GM_MIN"]:
            return n, dep, arr
    return None, dep, arr


def freeboard_icll(inp, T, C_B):
    """Summer freeboard of a type B ship (ICLL 1966/88, Annex I), the estimate of the course freeboard.py."""
    TL = [24, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 140, 150, 160, 170, 180, 190, 200, 210, 220, 230,
          240, 250, 260, 270, 280, 290, 300, 310, 320, 330, 340, 350, 360, 365]
    TB = [200, 250, 334, 443, 573, 721, 887, 1075, 1271, 1479, 1690, 1901, 2109, 2315, 2520, 2716, 2915, 3098, 3264,
          3430, 3586, 3735, 3880, 4018, 4152, 4276, 4397, 4513, 4630, 4736, 4844, 4955, 5055, 5160, 5260, 5303]
    D = inp["D"]
    L = inp["FB_LF"] * inp["Lpp"]
    E = inp["FB_E"] * L
    d1 = 0.85 * D
    C_B1 = C_B + inp["FB_C4"] * (d1 - T) / T * (1 - C_B)
    F0 = float(np.interp(min(L, 365), TL, TB))
    dF_cb = F0 * (C_B1 + 0.68) / 1.36 - F0 if C_B1 > 0.68 else 0.0
    R = L / 0.48 if L < 120 else 250.0
    dF_depth = (D - L / 15) * R if D > L / 15 else 0.0
    full = float(np.interp(L, [24, 85, 122], [350, 860, 1070]))
    pct = float(np.interp(min(E / L, 1.0), [i / 10 for i in range(11)], [0, 5, 10, 15, 23.5, 32, 46, 63, 75.3, 87.7, 100]))
    dF_ss = -full * pct / 100
    k = L / 3 + 10
    deficiency = ((25 + 3 * 11.1 + 3 * 2.8) * k / 8 + (3 * 5.6 + 3 * 22.2 + 50) * k / 8) / 2
    dF_sheer = deficiency * (0.75 - E / (2 * L))
    F_S = max(50.0, F0 + dF_cb + dF_depth + dF_ss + dF_sheer)
    x = L / 100
    F_b = (6075 * x - 1875 * x ** 2 + 200 * x ** 3) * (2.08 + 0.609 * C_B1 - 1.603 * inp["FB_C_WF"] - 0.0129 * L / d1)
    bow = (D + inp["FB_TDECK"] - T + inp["FB_FC_H"]) * 1000
    T_max = D + inp["FB_TDECK"] - F_S / 1000
    return dict(F_S=F_S, T_max=T_max, F_b=F_b, bow=bow, ok=T <= T_max and bow >= F_b)


def _watson_steel(inp, CB_s, T_s, with_DH=True):
    L, B, D = inp["Lpp"], inp["B"], inp["D"]
    EN = L * (B + T_s) + 0.85 * L * (D - T_s) + 0.85 * inp["fc_l"] * inp["fc_h"]
    if with_DH:
        EN += 0.75 * (inp["DH_l"] * inp["DH_layers"] * inp["DH_h_layer"] + inp["casing_l"] * inp["casing_h"])
    CBp = CB_s + (1 - CB_s) * (0.8 * D - T_s) / (3 * T_s)
    return inp["K_watson"] * EN ** 1.36 * (1 + 0.5 * (CBp - 0.70)), EN, CBp


def weights(inp, form, prop, arr):
    L, B, D, rho, K = inp["Lpp"], inp["B"], inp["D"], inp["rho"], inp["K_shell"]
    hs = at_draught(form, inp, inp["T_s"])
    # ---- light ship groups -------------------------------------------------------------------------------------
    W_ST, EN, CBp = _watson_steel(inp, hs["CB"], inp["T_s"])
    W_ST_noDH, _, _ = _watson_steel(inp, hs["CB"], inp["T_s"], with_DH=False)
    W_DH = W_ST - W_ST_noDH                                      # superstructure share of the Watson steel
    W_hull = W_ST_noDH
    W_ST_chapman = 0.0209 * L ** 1.759 * B ** 0.712 * D ** 0.374  # Chapman (second route, Reading 3.1)
    W_OT = inp["K_OT"] * L * B
    eng, MCR = prop["sel"]["chosen"], prop["MCR"]
    W_ME = eng["mass"] * (1 + inp["fluids_ME"])
    W_Mrest = inp["Km_rest"] * MCR ** 0.70
    W_M = W_ME + W_Mrest
    W_M_watson = 12 * (MCR / eng["n_SMCR"]) ** 0.84 + W_Mrest     # Watson, for comparison
    lng = arr["lng"]
    W_LNG = lng["mass_tank"] + inp["m_LNG_equipment"]
    # centres
    DS = D + inp["DH_l"] * inp["DH_layers"] * inp["DH_h_layer"] / L        # side depth raised by the deckhouse (B 207)
    KG_hull = inp["KG_frac_DS"]["steel"] * DS                                                         # Table 2.19
    KG_hull_kupras = 0.01 * D * (46.6 + 0.135 * (0.81 - hs["CB"]) * (L / D) ** 2) + 0.008 * D * (L / B - 6.5)
    LCG_hull = _centroid_x(form["hull"], min(form["hull"]["x"]), max(form["hull"]["x"]), 0.0, D)
    KG_DH = D + 0.45 * inp["DH_layers"] * inp["DH_h_layer"]
    LCG_DH = sum(arr["x_DH"]) / 2
    KG_OT = inp["KG_frac_DS"]["outfit"] * DS                                                          # Table 2.19
    LCG_OT = inp["LCG_OT_frac"] * L
    KG_M = inp["KG_frac_DS"]["mach"] * DS                                                             # Table 2.19
    KG_checks = dict(hull_Kupras=KG_hull_kupras, outfit_Kupras=D + 1.25 + 0.01 * (L - 125),
                     mach_WG=inp["h_DB"] + 0.35 * (D - inp["h_DB"]))
    LCG_M = sum(arr["x_ER"]) / 2
    KG_LNG, LCG_LNG = lng["z_tank"], sum(arr["x_LNG"]) / 2
    groups = [("Hull steel (Watson, incl. forecastle)", W_hull, LCG_hull, KG_hull),
              ("Superstructure: forward deckhouse + casing (Watson share)", W_DH, LCG_DH, KG_DH),
              ("Outfit (K_OT L B)", W_OT, LCG_OT, KG_OT),
              (f"Machinery: {eng['cyl']}{eng['engine']} + remainder (Watson)", W_M, LCG_M, KG_M),
              ("LNG system: Type C tank + FGSS, TCS", W_LNG, LCG_LNG, KG_LNG)]
    Wg = sum(g[1] for g in groups)
    LCGg = sum(g[1] * g[2] for g in groups) / Wg
    KGg = sum(g[1] * g[3] for g in groups) / Wg
    groups.append(("Reserve", inp["r_reserve"] * Wg, LCGg, 1.2 * KGg))
    LS = sum(g[1] for g in groups)
    LCG_LS = sum(g[1] * g[2] for g in groups) / LS
    KG_LS = sum(g[1] * g[3] for g in groups) / LS
    # ---- deadweight, design departure (homogeneous 10 t/TEU, LNG full after bunkering) -------------------------
    fuel, days = prop["fuel"], inp["week_h"] / 24
    cap = arr["TEU"]
    cells = arr["cells_h"] + arr["cells_d"]
    ncell = sum(c[2] for c in cells)
    x_c = sum(c[0] * c[2] for c in cells) / ncell
    z_c = sum(c[1] * c[2] for c in cells) / ncell
    W_cargo = inp["N_TEU"] * inp["t_per_TEU"]
    persons_days = inp["crew"] * days * inp["stores_voyages"] * (1 + inp["stores_margin"])
    MGO = inp["N_bunk"] * fuel["pilot"] * (1 + inp["MGO_margin"])
    dwt = [("Cargo, 1,300 TEU x 10 t (homogeneous)", W_cargo, x_c, z_c),
           (f"LNG, {inp['N_bunk']} round voyages + {inp['r_LNG']:.0%}", lng["m_net"], LCG_LNG, lng["z_tank"]),
           ("MGO pilot fuel", MGO, inp["x_MGO_frac"] * L, inp["z_MGO"]),
           ("HFO back-up, one round voyage in diesel mode", fuel["HFO_reserve"], inp["x_HFO_frac"] * L, inp["z_HFO"]),
           ("Lubricating oil", inp["LO_t"], LCG_M, inp["h_DB"]),
           ("Fresh water", inp["FW_t_pp_day"] * persons_days, inp["x_FW_frac"] * L, inp["z_FW"]),
           ("Provisions and stores", inp["prov_t_pp_day"] * persons_days, LCG_DH, KG_DH),
           ("Crew and effects", inp["crew_t_pp"] * inp["crew"], LCG_DH, KG_DH),
           ("Spares", inp["spares_frac"] * W_M, LCG_M, KG_M),
           ]
    s4 = None
    if inp["stability"] == "stage4":
        # ---- course Stage 4: bottom-up stowage, departure + arrival, tank pairs; ballast is deadweight ----------
        placed, x_c, z_c = stow_bottom_up(cells, inp["N_TEU"])
        cargo = ("Cargo, 1,300 TEU x 10 t, bottom-up", inp["N_TEU"] * inp["t_per_TEU"], x_c, z_c)
        dwt[0] = cargo
        cons = [d for d in dwt[1:] if d[0].startswith(inp["arrival_items"])]
        fixed = groups + [d for d in dwt[1:] if not d[0].startswith(inp["arrival_items"])]
        tanks = make_ballast_tanks(inp, form, arr)
        dep0 = load_condition(inp, form, fixed, cons, cargo, 1.0, [])
        arr0 = load_condition(inp, form, fixed, cons, cargo, inp["ARRIVAL"], [])
        n_t, dep, arrv = ballast_for(inp, form, fixed, cons, cargo, tanks)
        used = tanks[:n_t] if n_t is not None else tanks
        W_b = sum(t["mass"] for t in used)
        x_b = sum(t["mass"] * t["x"] for t in used) / W_b if W_b else sum(arr["x_cargo"]) / 2
        z_b = sum(t["mass"] * t["z"] for t in used) / W_b if W_b else inp["h_DB"] / 2
        dwt.append(("Ballast, tank pairs (GM >= %.2f m dep. and arr.)" % inp["GM_MIN"], W_b, x_b, z_b))
        Delta = LS + sum(d[1] for d in dwt)
        T_d = Delta / (rho * K * L * B * inp["CB"])                     # Table 1.9 step 8
        hd = at_draught(form, inp, min(T_d, D - 0.01))
        KG, GM0, LCG = dep["KG"], dep["GM"], dep["LCG"]
        # homogeneous capacity at t_per_TEU_check (and at 10 t): most TEU with GM >= GM_MIN and T <= T_s
        def capacity(tpt):
            for n in range(arr_cap := sum(c[2] for c in cells), 0, -10):
                p, xx, zz = stow_bottom_up(cells, n)
                cg = ("cargo", p * tpt, xx, zz)
                k, d_, a_ = ballast_for(inp, form, fixed, cons, cg, tanks)
                if k is not None and d_["T"] <= inp["T_s"]:
                    return dict(TEU=p, T=d_["T"], ballast=sum(t["mass"] for t in tanks[:k]), GM_dep=d_["GM"],
                                GM_arr=a_["GM"])
            return dict(TEU=0)
        s4 = dict(dep0=dep0, arr0=arr0, dep=dep, arr=arrv, n_tanks=n_t, tanks=tanks, fits=n_t is not None,
                  tank_cap=sum(t["mass"] for t in tanks), cap10=capacity(inp["t_per_TEU"]),
                  cap14=capacity(inp["t_per_TEU_check"]), fb=freeboard_icll(inp, inp["T_s"], hs["CB"]),
                  fb_d=freeboard_icll(inp, T_d, inp["CB"]), z_spread=sum(c[1] * c[2] for c in cells) / ncell)
        cap_b = s4["tank_cap"]
    else:
        # ---- displacement equation with the design-departure ballast (Table 1.9 steps 7-8) -------------------------
        # ballast in the double bottom under the cargo holds, raised until GM0 >= GM_target (or fixed tonnes)
        x_b, z_b = sum(arr["x_cargo"]) / 2, inp["h_DB"] / 2
        cap_b = arr["V_DB"] * rho
        M_x = sum(d[1] * d[2] for d in groups + dwt)
        M_z = sum(d[1] * d[3] for d in groups + dwt)
        W0 = LS + sum(d[1] for d in dwt)
        W_b = 0.0 if inp["ballast_mode"] == "auto" else float(inp["ballast_mode"])
        for _ in range(30):
            Delta = W0 + W_b
            T_d = Delta / (rho * K * L * B * inp["CB"])
            hd = at_draught(form, inp, min(T_d, D - 0.01))
            KG = (M_z + W_b * z_b) / Delta
            GM0 = hd["KM"] - KG
            if inp["ballast_mode"] != "auto" or GM0 >= inp["GM_target"] - 1e-3:
                break
            W_b += (inp["GM_target"] - GM0) * Delta / max(KG - z_b, 1.0)
        dwt.append(("Ballast, double bottom (GM0 >= %.2f m)" % inp["GM_target"], W_b, x_b, z_b))
    DWT = sum(d[1] for d in dwt)
    if s4 is None:
        LCG = (M_x + W_b * x_b) / Delta
    # ---- summer draught of the same hull: summer deadweight (EEDI, DWT per TEU) --------------------------------
    DWT_s = hs["Delta"] - LS
    # ---- light-ship yardsticks ---------------------------------------------------------------------------------
    LBH = L * B * D
    yard = dict(A36=0.973087 * DWT_s ** 0.91242,                                     # Papanikolaou Fig. A.36
                SZ42=0.106819 * DWT_s + 0.0585666 * LBH + 78.816 * inp["V"],          # Szelangiewicz eq. 42
                SZ26=4.0726 * inp["N_TEU"] + 1150.9,                                    # eq. 26
                SZ27=0.1022 * LBH + 1216.9,                                             # eq. 27
                z44=4.18089 + 0.0000242958 * LBH + 0.253695 * inp["V"],                 # eq. 44, KG of light ship
                x43=0.197216 * L ** 1.15 - 0.0000244495 * MCR ** 1.3 + 0.0000866675 * DWT_s ** 1.1)   # eq. 43
    return dict(groups=groups, LS=LS, LCG_LS=LCG_LS, KG_LS=KG_LS, KG_LS_DS=KG_LS / DS, EN=EN, CBp=CBp,
                W_ST=W_ST, W_ST_chapman=W_ST_chapman, W_M_watson=W_M_watson, dwt=dwt, DWT=DWT, Delta=Delta,
                T_d=T_d, DWT_s=DWT_s, Delta_s=hs["Delta"], CB_s=hs["CB"], yard=yard, LCG=LCG, KG=KG,
                KM_d=hd["KM"], GM0=GM0, xB_d=(hd["LCB"] / 100 + 0.5) * L, cargo_xz=(x_c, z_c),
                W_ballast=W_b, ballast_cap=cap_b, s4=s4,
                TEU_cap=cap, KG_checks=KG_checks, LS_noLNG=LS - W_LNG * (1 + inp["r_reserve"]))


# ======================================================================================================================
# STU-D3.1  tonnage (ITC 69), after the arrangement
# ======================================================================================================================
def tonnage(inp, arr):
    V_DH = inp["DH_l"] * inp["DH_b_frac"] * inp["B"] * inp["DH_layers"] * inp["DH_h_layer"]
    V_fc = inp["fc_l"] * inp["B"] * inp["fc_h"]
    V_cas = inp["casing_l"] * inp["casing_b"] * inp["casing_h"]
    V = arr["V_hull"] + arr["V_hatch"] + V_DH + V_fc + V_cas
    Vc = arr["V_holds"] + arr["V_hatch"]
    k = lambda v: 0.2 + 0.02 * math.log10(v)
    GT = k(V) * V
    f = min((4 * inp["T_s"] / (3 * inp["D"])) ** 2, 1.0)
    NT = max(max(k(Vc) * Vc * f, 0.25 * GT), 0.30 * GT)
    return dict(V=V, Vc=Vc, GT=GT, NT=NT, V_DH=V_DH, V_fc=V_fc, V_cas=V_cas)


# ======================================================================================================================
# one round of the D3 loop
# ======================================================================================================================
def run_round(inp):
    inp = copy.deepcopy(inp)
    if inp.get("h_DB_rule", inp["h_DB"] is None):
        inp["h_DB_rule"] = True
        inp["h_DB"] = math.ceil(max(inp["B"] / 20, 0.76) / 0.05 - 1e-9) * 0.05   # SOLAS II-1/9
    form = form_coefficients(inp)
    prop = propulsion(inp, form)
    arr = arrangement(inp, form, prop)
    wts = weights(inp, form, prop, arr)
    ton = tonnage(inp, arr)
    nxt = copy.deepcopy(inp)
    nxt.update(rev=inp["rev"] + 1, T_d=round(wts["T_d"], 2), Delta=round(wts["Delta"]), P_BT_start=round(arr["P_BT"], -1))
    rev = dict(rev=inp["rev"] + 1, T_d=wts["T_d"], Delta=wts["Delta"], MCR=prop["MCR"], LNG=prop["fuel"]["LNG"],
               V_LNG_gross=arr["V_LNG_gross"], V_tank=arr["lng"]["V_tank"], TEU=arr["TEU"], LS=wts["LS"],
               DWT=wts["DWT"], DWT_s=wts["DWT_s"], GT=ton["GT"])
    checks = {"T_d <= T_max": wts["T_d"] <= inp["T_max"], "T_s <= T_max": inp["T_s"] <= inp["T_max"],
              "TEU >= N_TEU": arr["TEU"] >= inp["N_TEU"],
              "EEDI band 15,000-40,000 t (summer DWT)": 15000 <= wts["DWT_s"] <= 40000,
              "light ship without LNG system within +-10 % of A.36": abs(wts["LS_noLNG"] / wts["yard"]["A36"] - 1) <= 0.10,
              ("GM0 >= GM_target in the design departure (before free surface)" if inp["stability"] != "stage4" else
               "GM >= GM_MIN at departure and arrival (Stage 4)"): (wts["GM0"] >= inp["GM_target"] - 1e-3) if
              inp["stability"] != "stage4" else wts["s4"]["fits"],
              "ballast within the tank capacity": wts["W_ballast"] <= wts["ballast_cap"],
              "L/B within the hull-generator and H&M cargo-ship ranges (5.5 / 5.3)": inp["Lpp"] / inp["B"] >= 5.5}
    if wts["s4"]:
        fb = wts["s4"]["fb"]
        checks["summer draught within the ICLL freeboard (T_s <= T_max_FB) and bow height"] = fb["ok"]
        checks["TEU at 10 t >= N_TEU with GM and T_s (Stage 4)"] = wts["s4"]["cap10"].get("TEU", 0) >= inp["N_TEU"]
    return dict(inp=inp, form=form, prop=prop, arr=arr, wts=wts, ton=ton, rev=rev, next=nxt, checks=checks)


def iterate(inp, max_rounds=8):
    """Rounds until the design draught moves less than tol_T (indicative: Round 2 onwards)."""
    out = []
    for _ in range(max_rounds):
        r = run_round(inp)
        out.append(r)
        if abs(r["rev"]["T_d"] - inp["T_d"]) < inp["tol_T"]:
            break
        inp = r["next"]
    return out


# ======================================================================================================================
# report
# ======================================================================================================================
def report(r):
    inp, f, p, a, w, t = r["inp"], r["form"], r["prop"], r["arr"], r["wts"], r["ton"]
    L = "-" * 100
    print(f"ROUND {inp['rev'] + 1}: Rev {inp['rev']} inputs -> Rev {inp['rev'] + 1}")
    print(L, "\nSTU-D3.1 FORM COEFFICIENTS (hull from the KCS parent at T_d = %.2f m)" % f["T"])
    print(f"  Fn {f['Fn']:.3f} (Lpp)  C_B {f['CB']:.4f}  C_M {f['CM']:.4f}  C_P {f['CP']:.4f}  C_WP {f['CWP']:.4f}  "
          f"C_VP {f['CVP']:.4f}  LCB {f['LCB']:+.2f} %  LWL {f['LWL']:.1f} m")
    print(f"  V {f['V']:,.0f} m3, Delta {f['Delta']:,.0f} t, KB {f['KB']:.2f}, BM {f['BM']:.2f}, KM {f['KM']:.2f} m; "
          f"bulb A_BT {f['ABT']:.1f} m2 at h_B {f['hB']:.2f} m; transom {f['AT']:.1f} m2")
    c = f["checks"]
    print(f"  checks: C_B Ayre {c['CB_Ayre']:.3f}, Jensen {c['CB_Jensen']:.3f};  C_M Kerlen {c['CM_Kerlen']:.3f}, "
          f"HSVA {c['CM_HSVA']:.3f};  C_WP (1+2C_B)/3 {c['CWP_U']:.3f};  hull warnings {f['warnings'] or 'none'}")
    print(f"  ITC 69: V {t['V']:,.0f} m3, Vc {t['Vc']:,.0f} m3 -> GT {t['GT']:,.0f}, NT {t['NT']:,.0f}")
    print(L, "\nSTU-D3.3 POWER AND PROPULSION")
    print("   V    Fn     RT kN   PE kW    w      t    eta_R  eta_H  PB kW   PB(1+SM) kW")
    for x in p["curve"]:
        print(f"  {x['V']:4.1f} {x['Fn']:.3f} {x['RT']:8.1f} {x['PE']:7.0f} {x['w']:6.3f} {x['t']:6.3f} {x['eta_R']:6.3f}"
              f" {x['eta_H']:6.3f} {x['P_B']:7.0f} {x['P_serv']:9.0f}")
    s = p["serv"]
    print(f"  service {inp['V']} kn: RT {s['RT']:.1f} kN = RF(1+k1) {s['RF']:.1f} + RW {s['RW']:.1f} + RA {s['RA']:.1f}"
          f" + Rapp {s['Rapp']:.1f} + RB {s['RB']:.1f} + RTR {s['RTR']:.1f}; 1+k1 {s['k1']:.3f}, S {s['S']:.0f} m2")
    print(f"  w {s['w']:.3f}, t {s['t']:.3f}, eta_R {s['eta_R']:.3f}, eta_H {s['eta_H']:.3f}, eta_D {p['eta_D']:.3f};  "
          f"PE {s['PE']:.0f}, PB {p['P_B']:.0f}, service {p['P_serv']:.0f}, MCR {p['MCR']:.0f} kW")
    print(f"  top speed (design draught, calm, 100 % MCR) {p['V_top']:.2f} kn;  Admiralty C of the result "
          f"{p['C_adm']:.0f};  power exponent 19-21 kn {p['m_exp']:.1f}")
    sel, ch = p["sel"], p["sel"]["chosen"]
    pr = ch["prop"]
    print(f"  propeller: Keller A_E/A_0 >= {sel['AE_min']:.3f} -> {sel['AE']:.2f}; free optimum P/D {sel['best']['PD']:.2f},"
          f" eta0 {sel['best']['eta0']:.3f} at {sel['best']['rpm']:.1f} rpm")
    print(f"  engine {ch['cyl']}{ch['engine']}: SMCR {p['MCR']:.0f} kW at {ch['n_SMCR']:.1f} rpm = {ch['load']:.1%} of the"
          f" field top ({ch['P_max']:.0f} kW), dry {ch['mass']} t, length {ch['length']} m")
    print(f"  propeller B{inp['Z']}-{round(sel['AE'] * 100)}, D {inp['D_prop']} m, P/D {pr['PD']:.2f}, J {pr['J']:.3f}, "
          f"eta0 {pr['eta0']:.3f}, {pr['rpm']:.1f} rpm, tip {sel['tip_speed']:.1f} m/s")
    el = p["el"]
    print("  electric load (kW): " + ", ".join(f"{n} {x:.0f}" for n, x in zip(inp["conditions"], el["total"]))
          + f"  (reefers {el['reefers']:.0f}); gensets {inp['n_gensets']} x {el['genset']:.0f} kWe, running {el['running']};"
          f" PTI at {inp['P_PTI_speed']} kn {p['P_PTI']:.0f} kW")
    fu = p["fuel"]
    print(f"  round voyage: sea {fu['t_sea']:.1f} h, port {fu['t_port']:.1f} h; E_ME {fu['E_ME'] / 1e3:.0f} MWh, "
          f"E_DG {fu['E_DG'] / 1e3:.0f} MWh -> LNG {fu['LNG']:.1f} t ({fu['LNG_m3']:.0f} m3), pilot MGO {fu['pilot']:.2f} t,"
          f" gas share {fu['gas_share']:.2%}; HFO back-up reserve {fu['HFO_reserve']:.0f} t; CO2 {fu['CO2']:.0f} t, "
          f"CO2e {fu['CO2e']:.0f} t")
    print(L, "\nSTU-D3.4 SUBDIVISION, LNG, TEU")
    lg = a["lng"]
    print(f"  aft peak 0-{a['x_ER'][0]:.1f} | ER {a['x_ER'][0]:.1f}-{a['x_ER'][1]:.1f} ({a['L_ER']:.1f} m) | LNG hold "
          f"{a['x_LNG'][0]:.1f}-{a['x_LNG'][1]:.1f} | cargo {a['x_cargo'][0]:.1f}-{a['x_cargo'][1]:.1f} ({a['n_B']} bays) | "
          f"collision bhd {a['x_coll']:.1f} | deckhouse {a['x_DH'][0]:.1f}-{a['x_DH'][1]:.1f};  {a['bulkheads']} WT bulkheads")
    print(f"  LNG: {lg['m_net']:.0f} t net -> {lg['V_net']:.0f} m3 net -> / ({inp['LL']} - {inp['heel']}) -> tank "
          f"{lg['V_tank']:.0f} m3: D {lg['D_t']:.2f} m x L {lg['L_t']:.1f} m (side clear {lg['side_clear']:.2f} m) -> hold "
          f"{lg['L_space']:.1f} m long, gross {a['V_LNG_gross']:.0f} m3, vol. eff. {a['vol_eff_LNG']:.2f}")
    print(f"  grid: {a['n_R']} rows x {a['n_T']} tiers in the hold, {a['n_RD']} rows x {a['n_TD']} tiers on deck")
    print(f"  TEU: hold {a['hold']} (k_U {a['k_U']:.2f}) + deck {a['deck']} = {a['TEU']} (target {inp['N_TEU']});  "
          f"without LNG {a['TEU_noLNG']} -> TEU lost to LNG {a['TEU_lost']} (hold {a['lost_hold']}, deck {a['lost_deck']})")
    print(f"  capacities m3: holds {a['V_holds']:,.0f} + hatchways {a['V_hatch']:,.0f}; double bottom {a['V_DB']:,.0f}, "
          f"wings {a['V_wings']:,.0f}, fore peak {a['V_FP']:,.0f}, aft peak {a['V_AP']:,.0f}, ER {a['V_ER']:,.0f}")
    print(f"  side thruster: A_L {a['A_L']:.0f} m2, wind {a['F_wind']:.0f} kN -> {a['P_BT']:.0f} kW")
    print(L, "\nSTU-D3.2 WEIGHTS AND BALANCE")
    print(f"  {'group':58s} {'W t':>7s} {'LCG m':>7s} {'KG m':>6s}")
    for g in w["groups"]:
        print(f"  {g[0]:58s} {g[1]:7.0f} {g[2]:7.1f} {g[3]:6.2f}")
    print(f"  {'LIGHT SHIP':58s} {w['LS']:7.0f} {w['LCG_LS']:7.1f} {w['KG_LS']:6.2f}  (KG/DS {w['KG_LS_DS']:.2f})")
    y = w["yard"]
    print(f"  yardsticks: A.36 {y['A36']:.0f}, Szelangiewicz eq.42 {y['SZ42']:.0f}, eq.26 {y['SZ26']:.0f}, eq.27 "
          f"{y['SZ27']:.0f} t; KG eq.44 {y['z44']:.2f} m, x_G eq.43 {y['x43']:.1f} m;  steel Watson {w['W_ST']:.0f} "
          f"(EN {w['EN']:.0f}) vs Chapman {w['W_ST_chapman']:.0f} t; machinery Watson {w['W_M_watson']:.0f} t")
    for d in w["dwt"]:
        print(f"  {d[0]:58s} {d[1]:7.0f} {d[2]:7.1f} {d[3]:6.2f}")
    print(f"  {'DEADWEIGHT, design departure':58s} {w['DWT']:7.0f}")
    print(f"  Delta = LS + DWT = {w['Delta']:,.0f} t -> T_d = Delta / (rho K L B C_B) = {w['T_d']:.2f} m;  "
          f"summer T_s {inp['T_s']} m: Delta_s {w['Delta_s']:,.0f} t, DWT_s {w['DWT_s']:,.0f} t "
          f"({w['DWT_s'] / inp['N_TEU']:.1f} t/TEU)")
    print(f"  design departure: LCG {w['LCG']:.1f} m (LCB at T_d {w['xB_d']:.1f} m), KG {w['KG']:.2f} m, KM {w['KM_d']:.2f} m"
          f" -> GM0 {w['GM0']:.2f} m (no free surface; SP07)")
    s4 = w.get("s4")
    if s4:
        print(L, "\nSTAGE 4 STABILITY AND FREEBOARD (course skeleton conventions)")
        print(f"  cargo bottom-up: KG {w['cargo_xz'][1]:.2f} m (spread over all slots {s4['z_spread']:.2f} m)")
        for nm, c in (("departure, no ballast", s4["dep0"]), ("arrival, no ballast", s4["arr0"]),
                      ("departure, design", s4["dep"]), ("arrival, design", s4["arr"])):
            print(f"  {nm:24s} Delta {c['Delta']:8,.0f} t  T {c['T']:5.2f}  KM {c['KM']:5.2f}  KG {c['KG']:5.2f}  "
                  f"FS {c['FS']:4.2f}  GM {c['GM']:5.2f} m  LCG {c['LCG']:5.1f} m")
        print(f"  tank pairs used {s4['n_tanks']} of {len(s4['tanks'])} (capacity {s4['tank_cap']:,.0f} t): "
              + ", ".join(f"{t['name']} {t['mass']:.0f}" for t in s4["tanks"][:max(s4['n_tanks'] or 0, 0)]))
        gm = min(s4["dep"]["GM"], s4["arr"]["GM"])
        print(f"  GM_MIN {inp['GM_MIN']} m: {'OK' if s4['fits'] else 'NOT REACHED'};"
              + (f" note: departure GM {s4['dep']['GM']:.2f} m > GM_HIGH {inp['GM_HIGH']} m (stiff ship)"
                 if s4["dep"]["GM"] > inp["GM_HIGH"] else ""))
        for k in ("fb", "fb_d"):
            fb = s4[k]
            print(f"  freeboard ({'summer T_s' if k == 'fb' else 'design T_d'}): F_S {fb['F_S']:.0f} mm -> T_max "
                  f"{fb['T_max']:.2f} m; bow {fb['bow']:.0f} mm vs F_b {fb['F_b']:.0f} mm -> {'OK' if fb['ok'] else 'FAIL'}")
        for t, c in ((inp["t_per_TEU"], s4["cap10"]), (inp["t_per_TEU_check"], s4["cap14"])):
            print(f"  homogeneous capacity at {t:.0f} t/TEU (GM >= GM_MIN dep./arr., T <= T_s {inp['T_s']} m): "
                  f"{c.get('TEU', 0)} TEU" + (f", T {c['T']:.2f} m, ballast {c['ballast']:.0f} t, GM {c['GM_dep']:.2f}/"
                                             f"{c['GM_arr']:.2f} m" if c.get("TEU") else ""))
    print(L, "\nREV %d:" % r["rev"]["rev"], ", ".join(f"{k} {v:,.2f}" if isinstance(v, float) else f"{k} {v}"
                                                   for k, v in r["rev"].items() if k != "rev"))
    for k, v in r["checks"].items():
        print(f"  {'OK  ' if v else 'FAIL'} {k}")


# decisions applied after Round 1 (3 Dec 2026): beam 28.8 m (10 rows in the hold), 5 deck tiers, ballast for GM0
REV2_CHANGES = dict(B=28.8, n_TD=5, ballast_mode="auto", h_DB=None)
# decisions of 4 Dec 2026 (course Stage 4 release): stability by the course conventions from Rev 5 on
REV5_CHANGES = dict(stability="stage4")


def design_loop(verbose=True):
    """Round 1 on Rev 0, then the Rev 2 changes and rounds until T_d settles. Returns the list of rounds."""
    r1 = run_round(REV0)
    inp = copy.deepcopy(r1["next"])
    inp.update(REV2_CHANGES)
    rounds = [r1] + iterate(inp)
    inp5 = copy.deepcopy(rounds[-1]["next"])
    inp5.update(REV5_CHANGES)
    rounds += iterate(inp5)
    if verbose:
        report(r1)
        print("\nREVISIONS")
        for r in rounds:
            v, w, a = r["rev"], r["wts"], r["arr"]
            ch = r["prop"]["sel"]["chosen"]
            print(f"  Rev {v['rev']}: B {r['inp']['B']} m, T_d {v['T_d']:.2f} m, Delta {v['Delta']:,.0f} t, MCR "
                  f"{v['MCR']:,.0f} kW ({ch['cyl']}{ch['engine']}), LNG {v['LNG']:.1f} t, tank {v['V_tank']:,.0f} m3, "
                  f"gross {v['V_LNG_gross']:,.0f} m3, TEU {v['TEU']}, LS {v['LS']:,.0f} t, ballast {w['W_ballast']:,.0f} t,"
                  f" GM0 {w['GM0']:.2f} m")
        print()
        report(rounds[-1])
    return rounds


def beam_or_ballast(beams=(26.3, 28.8)):
    """Same Stage 4 method for each beam (from the Rev 1 inputs + Rev 2 and Rev 5 changes): slots, GM without and
    with ballast, homogeneous capacity at 10 and 14 t. Prints the comparison of STU-D3.2."""
    r1 = run_round(REV0)
    for B in beams:
        inp = copy.deepcopy(r1["next"])
        inp.update(REV2_CHANGES)
        inp.update(REV5_CHANGES)
        inp["B"] = B
        r = iterate(inp)[-1]
        w, a, s4 = r["wts"], r["arr"], r["wts"]["s4"]
        print(f"B {B} m: slots {a['TEU']} (hold {a['hold']}, deck {a['deck']}), T_d {w['T_d']:.2f} m, MCR "
              f"{r['prop']['MCR']:,.0f} kW, LS {w['LS']:,.0f} t; GM no ballast {s4['dep0']['GM']:.2f} / "
              f"{s4['arr0']['GM']:.2f} m; tanks {s4['tank_cap']:,.0f} t, fits {s4['fits']}, ballast {w['W_ballast']:,.0f}"
              f" t -> GM {s4['dep']['GM']:.2f} / {s4['arr']['GM']:.2f} m; TEU at 10 t {s4['cap10'].get('TEU', 0)}, "
              f"at 14 t {s4['cap14'].get('TEU', 0)}")


def response_table(base):
    """Scope requirement: outputs respond to input changes. One input changed at a time from base, one round each."""
    cases = [("None", {}), ("4 tiers on deck", dict(n_TD=4)), ("B 26.3 m (9 rows in the hold)", dict(B=26.3)),
             ("D 16.0 m (6 tiers in the hold)", dict(D=16.0)), ("N = 1", dict(N_bunk=1)), ("N = 3", dict(N_bunk=3)),
             ("V = 18.0 kn", dict(V=18.0)), ("V = 19.0 kn", dict(V=19.0)), ("12 t per TEU", dict(t_per_TEU=12.0)),
             ("eta0 = 0.567 (B-series)", dict(eta0=0.567))]
    print(f"  {'change':32s} {'TEU':>5s} {'T_d':>5s} {'GM dep/arr':>11s} {'ball.':>6s} {'MCR MW':>11s} {'LS':>6s} "
          f"{'LNG':>4s} {'lost':>4s} {'@14t':>5s}")
    for name, ch in cases:
        inp = copy.deepcopy(base)
        inp.update(ch)
        r = run_round(inp)
        w, a, p, s4 = r["wts"], r["arr"], r["prop"], r["wts"]["s4"]
        print(f"  {name:32s} {a['TEU']:5d} {w['T_d']:5.2f} {s4['dep']['GM']:5.2f}/{s4['arr']['GM']:5.2f} "
              f"{w['W_ballast']:6.0f} {p['MCR'] / 1e3:6.2f} ({p['sel']['chosen']['cyl']} cyl) {w['LS']:6.0f} "
              f"{p['fuel']['LNG']:4.0f} {a['TEU_lost']:4d} {s4['cap14'].get('TEU', 0):5d}")


if __name__ == "__main__":
    final = design_loop()[-1]
    print("\nRESPONSE TO INPUT CHANGES (one round each from the inputs of the last revision)")
    response_table(final["inp"])
    print("\nBEAM OR BALLAST (Stage 4 method)")
    beam_or_ballast()
