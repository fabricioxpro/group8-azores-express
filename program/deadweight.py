"""deadweight.py : the DEADWEIGHT of Baseline A, built up from the brief (it is not given by the owner).

    from deadweight import deadweight
    dw = deadweight(P, dims=(MCR, L, T))   # P: service power at the operating speed V_OP, kW (Stage 3): the fuel
                            # is burnt at the speed of the week; MCR, L, T for the electric load.
                            # A dictionary: cargo, fuel, ..., DWT, el

    DWT = cargo + LNG + gas oil + stores
        cargo    = N_TEU x t_per_TEU                         every slot full at the design weight per TEU
        LNG      = SFOC x (P + PTO) x (sea hours) x voyages   main engine in gas mode, with the shaft generator's
                                                              shaft power at sea (electric.py)
        gas oil  = pilot fuel + gensets                       the gensets' gas oil of electric.py at sea, manoeuvring
                                                              and at berth
        stores   = crew, provisions, fresh water, lubricants  the rates of Lecture 3.1
The fuel depends on the power, and the power on the displacement: main.py calls this after every Stage 3 and repeats
the round until the deadweight settles. The Manual's 596 TEU feeder had its DWT fixed by its brief; Baseline A has not.
"""
import inputs as I
from electric import electric


def deadweight(P, verbose=False, dims=None):
    """dims = (MCR, L, T) of the ship for its electric load; None: the first round's guess, MCR from
    P_START, L and T of Stage 1."""
    if dims is None:
        import stage1
        s1 = stage1.run(verbose=False)
        dims = (I.P_START / I.ENGINE_LOAD, stage1.length(s1["n_B"]), s1["T0"])
    el = electric(*dims)                                          # loads, supply, gensets' gas oil
    sea_h = I.SEA_MARGIN * I.ROUND_NM / I.V_OP                    # h at sea in one round voyage
    cargo = I.N_TEU * I.t_per_TEU
    P_ME = P + el["pto_shaft"]                                    # + the shaft generator at sea
    # + the shaft power for the bow thruster when manoeuvring (lng_man, pilot_man)
    lng = (I.SFOC_LNG * P_ME * sea_h / 1e6 + sum(el["lng_man"])) * I.VOYAGES_ON_BOARD
    gas_oil = (I.PILOT * P_ME * sea_h / 1e6 + sum(el["pilot_man"]) + el["go_gen"]) * I.VOYAGES_ON_BOARD
    hfo = I.SFOC_HFO * P_ME * sea_h / 1e6 * I.HFO_BACKUP_VOYAGES   # G8: HFO back-up, main engine in diesel mode
    # the stores are items, at the rates of Lecture 3.1, over the days of fuel on board
    days = I.VOYAGES_ON_BOARD * I.ROUND_DAYS
    items = dict(crew=I.CREW * I.CREW_T, provisions=I.CREW * I.PROV_T_DAY * days,
                 fresh_water=I.CREW * I.FW_T_DAY * days, lubricants=I.LUB_SHARE * (lng + gas_oil))
    stores = sum(items.values())
    DWT = cargo + lng + gas_oil + stores + hfo                    # G8: + the HFO back-up, carried full
    if verbose:
        print(f"DEADWEIGHT {DWT:.0f} t = cargo {cargo:.0f} ({I.N_TEU} TEU x {I.t_per_TEU:.0f} t) + LNG {lng:.0f}"
              f" + gas oil {gas_oil:.0f} + stores {stores:.0f} (" + ", ".join(f"{k.replace('_', ' ')} {v:.1f}"
              for k, v in items.items()) + f") + HFO back-up {hfo:.0f}  (power {P:.0f} kW, {sea_h:.0f} h at sea per voyage,"
              f" {I.VOYAGES_ON_BOARD} voyages on board)")
    return dict(cargo=cargo, lng=lng, gas_oil=gas_oil, stores=stores, DWT=DWT, items=items, el=el, hfo=hfo)


def volumes(gas_oil, items, hfo=0.0):
    """STU-D3.4: the tank volumes the liquids at departure need, m3 = t / density x (1 + allowance):
    98 % filling and about 2 % for structure (TANK_ALLOW, ASSUMED). The LNG tank is sized by lng_tank.py."""
    k = 1 + I.TANK_ALLOW
    return {"gas oil": gas_oil / I.RHO_GO * k, "fresh water": items["fresh_water"] / I.RHO_FW * k,
            "lubricating oil": items["lubricants"] / I.RHO_LO * k,
            "HFO back-up": hfo / I.RHO_HFO * k}                                        # G8


if __name__ == "__main__":          # python deadweight.py : the deadweight at the starting power
    deadweight(I.P_START, verbose=True)
