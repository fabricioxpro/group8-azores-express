"""compliance.py : the rules a closed ship must meet, and how far it is from each

    from compliance import run
    c = run(r, econ)     # r = main.design(x): the ship, its hull and freeboard; econ = economics.run(...): fuel, MCR

Five parts (STU-D7), each with the rule it comes from:
    1. summer()         the summer draught and its deadweight, the DWT of the EEDI and the CII     MEPC.364(79) 2.2.3
                        summer_draught(r): the deepest draught the ship reaches
    2. eedi()           attained and required EEDI and the margin (STU-D7.1)      Reg. 24, MEPC.364(79), notebook H4
    3. cii()            attained CII and its rating, year by year (STU-D7.1)      Reg. 28, MEPC.338(76), .353(78),
                                                                                  .354(78), .400(83)
    4. eca()            the North-East Atlantic ECA: NOx Tier III, 0.10 % sulphur (STU-D7.5)    MEPC.407(84)
    5. port_draughts()  the draught arriving at and leaving every port, even keel (STU-D7.3)
The ship is judged, not changed, and no candidate is rejected here: EEDI and CII are margins. The ETS and FuelEU
costs are part 6 of economics.py (STU-D4.2). V_ref of the EEDI comes from Holtrop-Mennen on the hull at the
capacity draught (power.py); the engine MCR is the Stage 3 service power / ENGINE_LOAD.
"""
import inputs as I
from make_hull import hydrostatics
from stage4 import at_draught
from economics import fuel_by_place
import power


# ==== 1. THE SUMMER DRAUGHT AND ITS DEADWEIGHT =======================================================================
def summer_draught(r):
    """The summer draught of the closed candidate r = main.design(x): the deepest draught the ship reaches, its final
    draught with the ballast of Stage 4, never deeper than the load line allows (T_max of freeboard.py). The load line
    alone would allow more, but a ship is built (its scantlings) and assigned for the draught it needs; T_max would
    credit deep hulls with deadweight they never carry. Used for the net tonnage, the EEDI and the CII."""
    return min(r["ship"]["T"], r["fb"]["T_max"])


def summer(ship, hull, T_s):
    """Displacement and deadweight at the summer draught T_s: 1.030 x the hull's volume, as Stage 3 and
    stage4.at_draught count it. DWT = displacement - light ship (the ballast of Stage 4 is part of it)."""
    h = hydrostatics(hull["x"], hull["y"], hull["z"], hull["L"], hull["B"], T_s)
    Delta = 1.030 * h["V"]
    return dict(T=T_s, Delta=Delta, DWT=Delta - ship["LWT"])


# ==== 2. EEDI (MARPOL Annex VI Reg. 24; 2022 Guidelines, MEPC.364(79); the functions of notebook H4) ================
def reduction_phase3(dwt):
    """Phase 3 reduction factor x of a container ship (Reg. 24, Table 1); None below 10,000 DWT (no requirement)."""
    for lim, x in ((200000, 0.50), (120000, 0.45), (80000, 0.40), (40000, 0.35), (15000, 0.30)):
        if dwt >= lim:
            return x
    if dwt >= 10000:
        return 0.15 + 0.15 * (dwt - 10000) / 5000
    return None


def eedi(ship, hull, sm, econ):
    """Attained EEDI = (P_ME (CF SFC of gas + pilot) + P_AE CF SFC of the generators) / (Capacity x V_ref), g CO2 per
    t nm. Gas is the primary fuel when f_DFgas >= 0.5 (para 2.2.1): here the energy of the LNG on board against all
    the fuel on board (the power correction of 2.2.1 only raises it). V_ref: the calm-water speed at which the brake
    power is P_ME, at the capacity condition (light ship + 70 % DWT): Holtrop-Mennen on the hull at that draught.
    The shaft generator, option 1 of 2.2.5.2: P_PTO = 75 % of its rated output, at most P_AE / 0.75;
    P_ME = 0.75 (MCR - P_PTO), and V_ref is taken at that power."""
    MCR = econ["bc"]["MCR"]
    P_AE = 0.025 * MCR + 250 if MCR >= 10000 else 0.05 * MCR
    P_PTO = min(0.75 * I.N_SHAFT_G * I.SHAFT_G_KW, P_AE / 0.75) if I.EEDI_PTO else 0.0
    P_ME = 0.75 * (MCR - P_PTO)
    cf = {f: v[0] for f, v in I.FUELS.items()}
    e_gas = ship["lng"] * I.FUELS["LNG"][3]
    f_gas = e_gas / (e_gas + ship["gas_oil"] * I.FUELS["MGO"][3])
    if f_gas >= 0.5:                                       # gas primary: gas and pilot fuel for the main engine
        me = P_ME * (cf["LNG"] * I.SFOC_LNG + cf["MGO"] * I.PILOT)
    else:                                                  # liquid primary: the main engine on gas oil (ASSUMED SFC)
        me = P_ME * cf["MGO"] * I.SFC_AE
    ae = P_AE * cf["MGO"] * I.SFC_AE
    capacity = I.EEDI_CAPACITY * sm["DWT"]
    T_cap = at_draught(hull, ship["LWT"] + capacity)[0]
    f = power.form(hull, T_cap)
    V_ref = power.speed_at(ship["L"], ship["B"], T_cap, f["CB"], f, P_ME)
    attained = (me + ae) / (capacity * V_ref)
    x = reduction_phase3(sm["DWT"])
    a, c = I.EEDI_REF
    required = (1 - x) * a * sm["DWT"] ** -c if x is not None else None
    margin = (required - attained) / required if required else None
    return dict(MCR=MCR, P_ME=P_ME, P_AE=P_AE, P_PTO=P_PTO, f_gas=f_gas, capacity=capacity, T_cap=T_cap, V_ref=V_ref,
                attained=attained,
                x=x, required=required, margin=margin, ok=margin is None or margin >= 0)


# ==== 3. CII (Reg. 28; MEPC.352(78) G1, .353(78) G2, .354(78) G4, .338(76) and .400(83) G3) =========================
def cii_z(year):
    """Reduction factor Z of the year, % below the 2019 line: the adopted values, then the trend (ASSUMED)."""
    if year in I.CII_Z:
        return I.CII_Z[year], True
    last = max(I.CII_Z)
    return I.CII_Z[last] + I.CII_Z_STEP * (year - last), False


def rating(ratio):
    """A to E from attained / required against the boundaries exp(d1..d4)."""
    for letter, bound in zip("ABCD", I.CII_BANDS):
        if ratio < bound:
            return letter
    return "E"


def cii(sm, econ):
    """Attained CII = CO2 a year / (DWT x nm a year), g CO2 per t nm: the fuel of the voyage model times its CF (CO2
    only: the CII counts no methane); the required line falls each year with Z. From OPS_FROM the
    gas oil at berth in the OPS_PORTS is not burnt (shore power), so the attained CII drops from that year."""
    voy = econ["voy"]
    co2 = (voy["lng_year"] * I.FUELS["LNG"][0] + voy["gas_oil_year"] * I.FUELS["MGO"][0]) * 1e6
    saved = sum(go for go, shore in zip(voy["el"]["go_berth"], I.OPS_PORTS) if shore) * voy["Z"]   # t a year
    co2_ops = co2 - saved * I.FUELS["MGO"][0] * 1e6
    nm = sum(I.DIST) * voy["Z"]
    attained = co2 / (sm["DWT"] * nm)
    a, c = I.CII_REF
    ref = a * sm["DWT"] ** -c
    g5, g5_ops = reefer_co2(voy)                            # G8 (STU-D7.1): g CO2 a year of the reefers' fuel
    years = []
    for year in range(I.DELIVERY_YEAR, I.DELIVERY_YEAR + I.LIFE):
        z, adopted = cii_z(year)
        req = (1 - z / 100) * ref
        ops = year >= I.OPS_FROM
        f_g5 = max(0.0, 0.75 - 0.03 * (year - I.CII_G5_YEAR0)) if I.CII_G5_REEFER else 0.0   # G8: G5 factor
        att = ((co2_ops if ops else co2) - f_g5 * (g5_ops if ops else g5)) / (sm["DWT"] * nm)
        years.append(dict(year=year, Z=z, adopted=adopted, required=req, ratio=att / req,
                          rating=rating(att / req), attained=att, f_g5=f_g5))
    return dict(co2_t=co2 / 1e6, nm=nm, attained=attained, ref=ref, years=years, g5_co2_t=g5 / 1e6)


def reefer_co2(voy):
    """G8 (STU-D7.1, 6 Dec 2026). CO2 of the fuel for the reefers' electricity in one year, g, before the G5 factor:
    MEPC.355(78) Appendix 1 Part A without monitoring, CII_REEFER_KW x 24 h x reefer-days at sea and in port. The
    fuel is that of the plant supplying the electricity (G5: the SFOC of the engines that supply it): at sea the
    shaft generator's share PTO / load at sea is main-engine LNG at SFOC_LNG / ETA_PTO, the rest gas oil in the
    gensets at SFC_AE; in port the gensets. Returns (without, with shore power at the OPS_PORTS)."""
    el, Z = voy["el"], voy["Z"]
    kw = I.CII_REEFER_KW * I.N_REEFERS
    f_pto = el["pto"] / el["load"]["sea"] if el["load"]["sea"] else 0.0
    e_sea = kw * el["hours"]["sea"]                                                   # kWh a round voyage
    sea = e_sea * (f_pto * I.SFOC_LNG / I.ETA_PTO * I.FUELS["LNG"][0]
                   + (1 - f_pto) * I.SFC_AE * I.FUELS["MGO"][0])                      # g CO2
    port = [kw * (h + I.T_MAN) * I.SFC_AE * I.FUELS["MGO"][0] for h in el["hours"]["berth"]]
    shore = [p * (1.0 - I.T_MAN / (h + I.T_MAN)) if s else 0.0                        # at berth from the shore
             for p, h, s in zip(port, el["hours"]["berth"], I.OPS_PORTS)]
    return (sea + sum(port)) * Z, (sea + sum(port) - sum(shore)) * Z


# ==== 4. THE NORTH-EAST ATLANTIC ECA (MEPC.407(84)) ==================================================================
def eca(econ):
    """NOx Tier III applies to ships contracted from ECA_TIER3_CONTRACT when they sail in the ECA; 0.10 % sulphur from
    ECA_SOX_YEAR. The fuel burnt inside the ECA: each leg's fuel in proportion to its miles inside."""
    legs, _ = fuel_by_place(econ["voy"], econ["wk"])
    inside = [(l * nm / d, g * nm / d) for (l, g), nm, d in zip(legs, I.ECA_NM, I.DIST)]
    tier3 = I.CONTRACT_YEAR >= I.ECA_TIER3_CONTRACT
    return dict(nm=sum(I.ECA_NM), lng=sum(l for l, _ in inside), gas_oil=sum(g for _, g in inside),
                tier3=tier3, nox_ok=(not tier3) or I.TIER3_GAS_MODE, sox_ok=I.MGO_S <= 0.10)


# ==== 5. THE DRAUGHT AT EVERY PORT, EVEN KEEL (STU-D7.3) =============================================================
def port_draughts(ship, hull, econ):
    """Arriving at and leaving every port with the cargo on board (T_PER_TEU_VOY per loaded TEU), the fuel left since
    the tanks were filled at BUNKER_PORT, the stores and the ballast of Stage 4. Draught from the hull (at_draught)."""
    wk = econ["wk"]
    legs, ports = fuel_by_place(econ["voy"], wk)
    n, fixed = len(I.PORTS), ship["LWT"] + ship["stores"] + ship["ballast"]      # the stores items
    fixed += ship.get("hfo", 0.0)                          # G8: the HFO back-up, carried full on every leg

    def draught(teu, fuel):
        return at_draught(hull, fixed + teu * I.T_PER_TEU_VOY + fuel)[0]

    arr, dep, fuel = {}, {}, ship["lng"] + ship["gas_oil"]    # the tanks full, leaving the bunker port
    for k in range(n):
        p = (I.BUNKER_PORT + k) % n
        if k > 0:
            fuel -= sum(ports[p])                          # the stay at p, after arriving
        dep[p] = draught(wk["on_board"][p], fuel)
        fuel -= sum(legs[p])                               # the leg after p, to the next port
        arr[(p + 1) % n] = draught(wk["on_board"][p], fuel)
    return [dict(port=I.PORTS[p], arr=arr[p], dep=dep[p], limit=I.PORT_T_MAX[p],
                 ok=max(arr[p], dep[p]) <= I.PORT_T_MAX[p]) for p in range(n)]


# ==== RUN AND REPORT ================================================================================================
def run(r, econ):
    """All five parts for one closed candidate r = main.design(x), with its economics econ. Returns one dictionary."""
    ship, hull = r["ship"], r["hull"]
    sm = dict(summer(ship, hull, econ["ton"]["d_summer"]), T_max=r["fb"]["T_max"])   # the draught of economics' NT
    return dict(summer=sm, eedi=eedi(ship, hull, sm, econ), cii=cii(sm, econ), eca=eca(econ),
                ports=port_draughts(ship, hull, econ))


def cii_span(years):
    """The CII ratings as periods: 'B 2029-2030, C 2031-2034, ...'; * marks years after the adopted factors."""
    out, start = [], 0
    for k in range(1, len(years) + 1):
        if k == len(years) or years[k]["rating"] != years[start]["rating"]:
            y0, y1 = years[start]["year"], years[k - 1]["year"]
            star = "" if years[k - 1]["adopted"] else "*"
            out.append(f"{years[start]['rating']} {y0}" + (f"-{y1}" if y1 > y0 else "") + star)
            start = k
    return ", ".join(out)


def report(c):
    """The compliance sheet of one ship (STU-D7), in the order of the deliverables."""
    sm, e, ci, ec = c["summer"], c["eedi"], c["cii"], c["eca"]
    print(f"SUMMER DRAUGHT  {sm['T']:.2f} m, the deepest the ship reaches (the load line allows {sm['T_max']:.2f} m): "
          f"displacement {sm['Delta']:,.0f} t, DWT {sm['DWT']:,.0f} t (the DWT of the EEDI and the CII)")
    req = (f"required {e['required']:.2f} (phase 3, x = {e['x']:.1%}) -> margin {e['margin']:+.1%}"
           if e["required"] else "no requirement below 10,000 DWT")
    print(f"EEDI  D7.1  attained {e['attained']:.2f} g CO2/t nm, {req}")
    print(f"            MCR {e['MCR']:,.0f} kW, P_PTO {e['P_PTO']:,.0f} kW, P_ME {e['P_ME']:,.0f} kW, "
          f"P_AE {e['P_AE']:,.0f} kW; gas primary (f_DFgas {e['f_gas']:.2f} >= 0.5); "
          f"Capacity {e['capacity']:,.0f} t at T {e['T_cap']:.2f} m; "
          f"V_ref {e['V_ref']:.2f} kn (Holtrop-Mennen, calm water)")
    print(f"CII   D7.1  attained {ci['attained']:.2f} g CO2/t nm ({ci['co2_t']:,.0f} t CO2, "
          f"{ci['nm']:,.0f} nm a year); line {ci['ref']:.2f}; rating {cii_span(ci['years'])}  "
          f"(* after 2030: Z by the trend, not yet set by IMO)")
    if I.CII_G5_REEFER:                                    # G8 (STU-D7.1): the reefer correction, G5
        y0 = ci["years"][0]
        print(f"            G8: G5 reefer correction (MEPC.355(78) 4.3.1): reefers' fuel {ci['g5_co2_t']:,.0f} t CO2 a "
              f"year x (0.75 - 0.03 y) taken off; {y0['year']}: factor {y0['f_g5']:.2f}, attained {y0['attained']:.2f}"
              f" against {ci['attained']:.2f} uncorrected; the factor reaches 0 in {I.CII_G5_YEAR0 + 25}")
    print(f"ECA   D7.5  North-East Atlantic ECA, {ec['nm']:.0f} nm a round voyage (LNG {ec['lng']:.0f} t, gas oil "
          f"{ec['gas_oil']:.1f} t inside): NOx Tier III " + ("required (contract " + str(I.CONTRACT_YEAR) + "), "
          + ("met in gas mode" if ec["nox_ok"] else "NOT met") if ec["tier3"] else "not required")
          + f"; sulphur {I.MGO_S:.2f} % gas oil and LNG from {I.ECA_SOX_YEAR}: " + ("OK" if ec["sox_ok"] else "NOT OK"))
    print("PORTS D7.3  draught, even keel [m]:  " + ";  ".join(
        f"{p['port']} arr {p['arr']:.2f} dep {p['dep']:.2f} / {p['limit']:.1f}" + ("" if p["ok"] else " TOO DEEP")
        for p in c["ports"]))


if __name__ == "__main__":          # python compliance.py : the share s_H of inputs.py, closed, then its compliance
    import economics
    from main import design
    r = design({"s_H": I.s_H})
    if r is None or r["fb"] is None:
        print("This share does not close or is rejected (Stages 1-4).")
    else:
        print(f"Ship of s_H {I.s_H}: {r['status']}")
        report(run(r, economics.run(r["ship"], summer_draught(r))))
