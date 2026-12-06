"""electric.py : the electric load of each condition, who supplies it, and the fuel it costs

T. Santos, L. Batista · Ship and Ocean Systems Design 2026 · project skeleton, Baseline A defaults

    from electric import electric
    el = electric(MCR, L, T)      # MCR, kW; L and T of the ship, m. A dictionary: loads, supply, hours, fuel by place

STU-D3.3 (electric power per condition, side thruster, fuel blend):
    1. THE LOAD     kW of each condition = sum of installed kW x load factor (Klein Woud and Stapersma 2002, 3.5),
                    conditions of Papanikolaou (2026) 2.15: at sea, manoeuvring, in port. The table is CONSUMERS in
                    inputs.py. Three rows are worked out here:
                      main-engine auxiliaries   ME_AUX x MCR
                      bow thruster              P0 = Y0 / C0, Y0 = F L T (Papanikolaou 2026, 5.4, after Brix 1993)
                      ballast pumps             N x rho g H Q / eta (Q = BALLAST_PUMP_FLOW of the building cost block)
                      reefers                   N_REEFERS x KW_REEFER (an average draw: its load factor is 1)
    2. THE SUPPLY   at sea the shaft generator (PTO) carries up to PTO_MAX of its rating, the gensets the rest;
                    manoeuvring, the PTO feeds the bow thruster (controllable-pitch propeller at constant rpm)
                    and the gensets the rest; in port the gensets. Enough gensets run to stay
                    at or below DG_MAX_LOAD; with one genset out, the others must carry the largest load (reported).
    3. THE FUEL     one round voyage: the PTO's shaft power is main-engine power (LNG and pilot gas oil: at sea in
                    deadweight.py; manoeuvring here, by port, at SFOC_LNG and PILOT); the gensets
                    burn gas oil at SFC_AE: at sea, manoeuvring (T_MAN per call) and at berth (the rest of each call;
                    the week's BUFFER at Lisbon, ASSUMED). By place, for the carbon of economics.py.
Two checks are printed: the ship's own load at sea (no reefers) against the EEDI's P_AE (MEPC.364(79) 2.2.5.6), and each
total against the course voyage model (Voyage_Model_General.py: sea 450, manoeuvring 1,100, berth 600 kW).
"""
from math import ceil
import inputs as I

VOYAGE_MODEL_KW = {"sea": 450.0, "manoeuvring": 1100.0, "port": 600.0}   # the course voyage model, for the check
CONDITIONS = ("sea", "manoeuvring", "port")


def consumers(MCR, L, T):
    """The rows of CONSUMERS with their installed kW worked out: list of (name, kW, {condition: load factor})."""
    rule = {"ME": I.ME_AUX * MCR,
            "thruster": I.F_THRUSTER * L * T / I.C0_THRUSTER,
            "ballast": I.N_BALLAST_PUMPS * 1.025 * 9.81 * I.BALLAST_HEAD * I.BALLAST_PUMP_FLOW / 3600 / I.PUMP_ETA,
            "reefers": I.N_REEFERS * I.KW_REEFER}
    return [(name, rule[kw] if isinstance(kw, str) else kw, dict(zip(CONDITIONS, lf)))
            for name, kw, *lf in I.CONSUMERS]


def p_ae_eedi(MCR):
    """The EEDI's auxiliary power, MEPC.364(79) 2.2.5.6: 0.025 MCR + 250 kW from 10,000 kW of MCR, 0.05 MCR below."""
    return 0.025 * MCR + 250 if MCR >= 10000 else 0.05 * MCR


def electric(MCR, L, T):
    """The three steps above for a ship of MCR kW, L and T m, at the operating speed and port times of inputs.py.
    Returns dict(rows, load, own_sea, P_AE, pto, pto_shaft, gen, running, one_out, pto_man, lng_man, pilot_man, hours,
    go_sea, go_man, go_berth, berth_kwh, go_gen): kW, h and t of fuel for ONE round voyage."""
    rows = consumers(MCR, L, T)
    load = {c: sum(kw * lf[c] for _, kw, lf in rows) for c in CONDITIONS}
    reefers = I.N_REEFERS * I.KW_REEFER
    pto_max = I.PTO_MAX * I.N_SHAFT_G * I.SHAFT_G_KW
    pto = min(load["sea"], pto_max)
    thruster = [n for n, kw, *_ in I.CONSUMERS if kw == "thruster"]          # the PTO feeds the
    pto_man = min(sum(kw * lf["manoeuvring"] for n, kw, lf in rows if n in thruster), pto_max)   # bow thruster
    if I.PITCH == "fixed":            # G8 (STU-D3.3, 6 Dec 2026): a fixed-pitch propeller on direct drive slows, stops
        pto_man = 0.0                 # and reverses with the engine when manoeuvring: no PTO; the gensets carry all
    gen = {"sea": load["sea"] - pto, "manoeuvring": load["manoeuvring"] - pto_man, "port": load["port"]}
    running = {c: ceil(kw / (I.DG_MAX_LOAD * I.DG_KW) - 1e-9) for c, kw in gen.items()}
    one_out = (I.N_DG - 1) * I.DG_KW >= max(gen.values())
    sea_h = I.SEA_MARGIN * I.ROUND_NM / I.V_OP
    berth_h = [t - I.T_MAN + (I.BUFFER if k == 0 else 0.0) for k, t in enumerate(I.T_PORT)]
    g = I.SFC_AE / 1e6                                   # t of gas oil per kWh
    go_man = [g * gen["manoeuvring"] * I.T_MAN for _ in I.T_PORT]
    go_berth = [g * gen["port"] * h for h in berth_h]
    go_sea = g * gen["sea"] * sea_h
    man_shaft_kwh = pto_man / I.ETA_PTO * I.T_MAN                           # main engine, each call
    return dict(rows=rows, load=load, own_sea=load["sea"] - reefers, P_AE=p_ae_eedi(MCR), pto=pto,
                pto_shaft=pto / I.ETA_PTO, gen=gen, running=running, one_out=one_out, pto_man=pto_man,
                lng_man=[I.SFOC_LNG * man_shaft_kwh / 1e6 for _ in I.T_PORT],
                pilot_man=[I.PILOT * man_shaft_kwh / 1e6 for _ in I.T_PORT],
                hours=dict(sea=sea_h, man=I.T_MAN * len(I.T_PORT), berth=berth_h),
                go_sea=go_sea, go_man=go_man, go_berth=go_berth, berth_kwh=[gen["port"] * h for h in berth_h],
                go_gen=go_sea + sum(go_man) + sum(go_berth))


def report(el, MCR, P_op):
    """The load table, the supply and the two checks."""
    print("ELECTRIC (STU-D3.3)  load = installed kW x load factor (Klein Woud and Stapersma 2002, 3.5)")
    print(f"         {'consumer group':<38} {'kW':>6} " + " ".join(f"{c:>12}" for c in CONDITIONS))
    for name, kw, lf in el["rows"]:
        print(f"         {name:<38} {kw:6.0f} " + " ".join(f"{kw * lf[c]:12.0f}" for c in CONDITIONS))
    print(f"         {'total':<38} {'':>6} " + " ".join(f"{el['load'][c]:12.0f}" for c in CONDITIONS)
          + "   (course voyage model: " + " / ".join(f"{VOYAGE_MODEL_KW[c]:.0f}" for c in CONDITIONS) + ")")
    print(f"         own load at sea, no reefers, {el['own_sea']:.0f} kW against the EEDI's P_AE {el['P_AE']:.0f} kW")
    print(f"         supply: at sea the shaft generator {el['pto']:.0f} kW (shaft {el['pto_shaft']:.0f} kW; "
          f"main engine {P_op + el['pto_shaft']:,.0f} kW = {(P_op + el['pto_shaft']) / MCR:.0%} MCR) "
          f"+ gensets {el['gen']['sea']:.0f} kW; manoeuvring, the shaft generator {el['pto_man']:.0f} kW "
          f"to the bow thruster + gensets {el['gen']['manoeuvring']:.0f} kW; "
          f"gensets running (of {I.N_DG} x {I.DG_KW:.0f} kW) sea/manoeuvring/port "
          + "/".join(str(el["running"][c]) for c in CONDITIONS) + "; with one out: "
          + ("enough" if el["one_out"] else "NOT ENOUGH for the largest load"))
    print(f"         gensets' gas oil, one round voyage: sea {el['go_sea']:.1f} t ({el['hours']['sea']:.0f} h), "
          f"manoeuvring {sum(el['go_man']):.1f} t ({el['hours']['man']:.1f} h), berth {sum(el['go_berth']):.1f} t "
          f"({sum(el['hours']['berth']):.1f} h) = {el['go_gen']:.1f} t")


if __name__ == "__main__":          # python electric.py : the load of a ship of the voyage model's power
    MCR = I.P_START / I.ENGINE_LOAD
    el = electric(MCR, 167.7, 7.3)
    report(el, MCR, I.P_START)
