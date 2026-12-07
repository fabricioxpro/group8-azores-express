"""main.py : the hold-capacity project, assembled, with STAGE 4 (stability). Run this file:   python main.py

T. Santos, L. Batista · Ship and Ocean Systems Design 2026 · project skeleton for all groups (Baseline A defaults)

PROJECT TREE (all files in ONE folder; README.txt says in which order to read them)
    hold_capacity/
        main.py            <- this file: the control loop that assembles the stages (run it)
        inputs.py          <- EVERY input, by stage: the only file you change for your ship
        stage1.py          STAGE 1  main dimensions from the number of containers      run(), length(n_B)
        stage2.py          STAGE 2  count the containers in the real hull              count(hull, n_B, ...)
        stage3.py          STAGE 3  close the ship by draught                          close(n_B, L, B, D, ...)
        stage4.py          STAGE 4  stability: GM at departure and arrival, ballast    check(ship, hull)
        freeboard.py       the freeboard of the closed ship (ICLL, type B)             freeboard(L, B, D, T, C_B)
        deadweight.py      DWT      cargo + fuel + stores (Baseline A gives no DWT)    deadweight(P)
        electric.py        the electric load, who supplies it, the fuel it costs       electric(MCR, L, T)
        power.py           POWER    Holtrop-Mennen on the hull, the propeller          service(...), curve(...)
        lng_tank.py        LNG      the type C fuel tank on deck                       tank(lng, B, D)
        make_hull.py       HULL     a KCS-like hull at C_B, LCB, L, B, T, D            make_hull(...), hull_y(...)
        KCS_offsets.csv    the parent hull read by make_hull.py
        economics.py       tonnage, voyage, building cost, carbon, RFR and NPV         run(ship)
        compliance.py      EEDI, CII, ECA, draught at every port of a ship             run(r, econ)
        optimize.py        the choice of Baseline A among 640 candidates (D6)          sweep(), choose(rows)
        review.py          the D-items that review Baseline A without changing it      run(r, ev)
        references.py      Baseline A against the regressions of Appendix A.3          compare(r, ev)
        report.py          Baseline A written once: results/ and baseline_A.json       (run it, about 16 min)
        report_doc.py      the draft report in Word, from results/                     write()
        baseline.py        how a specialization reads Baseline A                       load(), variant(...)
        baseline_A.json    Baseline A, frozen (written by report.py)
        README.txt         how to make this folder by hand, how to run it, what to read first
        CHANGELOG.txt      what changed in each release, and whether the results moved
        checks/            check_baseline.py: does main.py still give the reference run?

ONE CANDIDATE = ONE x
    x = {"s_H": 0.389, "add_row": 1, "add_tier": 0}: the design variables of one candidate ship.
    design(x) closes that ship (Stages 1-4, freeboard) and returns it. It sets the variables of x on the inputs module
    while the stages run, and puts the old values back after, so the stage files simply read I.s_H, I.add_row,
    I.add_tier. optimize.py adds more variables to x (n_bunker, LCB) without new loops.

THE CONTROL LOOP: 40 candidate ships
    FOR EVERY VERSION (add_row, add_tier) in COMBOS of inputs.py: (0,0), (0,1), (1,0), (1,1)
    FOR EVERY SHARE s_H, 10 of them from 0.30 to 0.50 (S_H_MIN, S_H_MAX, N_SHARES in inputs.py)
        design(x)    with x = {"s_H": s_H, "add_row": add_row, "add_tier": add_tier}
        STAGES 1-3   close_share(): Stage 1, then rounds of DWT and LNG TANK -> HULL -> STAGE 2 -> STAGE 3 until
                     NOT MOVED (the deadweight comes first, its LNG sizes the tank, the hull's form gives
                     Stage 3 its power)
        STAGE 4      GM at departure and arrival. Short of GM_MIN? the tank pairs of water ballast that give it
        BALLAST      BALLAST_MODE "add_to_dwt": the ballast is deadweight. Close the ship AGAIN (Stages 2-3 rounds)
                     with DWT = cargo + fuel + stores + ballast: new draught, displacement, C_B, power, light ship,
                     hull and tanks; check again; repeat until the ballast moves less than TOL_BALLAST
                     BALLAST_MODE "keep_draught": no new closing; the same weight of containers stays ashore
        FREEBOARD    at the draught the ship ends with
        STATUS       STABLE (no ballast) | BALLASTED (ballast settled, freeboard OK) |
                     REJECTED: "tanks" (all tank pairs are not enough), "freeboard" (too deep with the ballast),
                     "hull" (cannot close); a REJECTED candidate is reported WITHOUT ballast, with the two ways out:
                     containers ashore (keep_draught) or more rows (Stage 1, Munro-Smith)
    THE TABLES   Stages 1-3 (the ships without ballast, one line per candidate); Stage 4; the count of
                 candidates dropped, rejected and accepted; the least power among the ACCEPTED ships.
    EVALUATE     evaluate(r) judges each ACCEPTED ship: its economics (economics.py) and its compliance
                 (compliance.py)
    TABLE 3      the economics of the accepted ships (GT, price, yearly cost, carbon, RFR)
    TABLE 4      their compliance (EEDI, CII, deepest port draught), then the least-power accepted ship in detail.

CHECK (the defaults; about 1 min)
    Contract speed 18.0 kn (sizes the ship); operating speed 15.44 kn (the week: fuel, costs, carbon, CII). main.py runs
    LCB -1.0 % and a bunkering every round voyage; Baseline A is the D6 choice (report.py, baseline_A.json).
    Stages 1-3, least power: version (0,1), s_H = 0.300, 8,180 kW.
    40 candidates: 15 rejected in Stage 4 (tanks), 25 accepted; 19 of them meet the EEDI.
    LEAST POWER, ACCEPTED: version (1,0), s_H = 0.322, 8,587 kW at 18.0 kn (Admiralty 10,911), 5,055 kW at 15.44 kn,
    STABLE: 9 rows x 4 tiers + 5 on deck, D 11.33 m; MCR 9,541 kW; LNG tank 314 m3, 55 TEU lost; electric load
    1,105 / 1,831 / 920 kW at sea / manoeuvring / in port.
    TABLE 3, that ship: GT 13,141, NT 5,628, price 42.21 M EUR, yearly costs 35.85 M EUR, carbon and shore power
    3.24 M EUR a year, RFR 493 and RFR_ship 221 EUR/TEU.
    TABLE 4, that ship: summer DWT 13,185 t; EEDI 18.90 against 19.52 required (+3.2 %); CII C 2029, B 2030 (shore
    power), C 2031-2033, D 2034-2036, E from 2037; deepest port draught 6.95 m at Ponta Delgada (limit 10.0).
"""
import inputs as I
import stage1
import stage2
import stage3
import stage4
from deadweight import deadweight
from stage1 import length
from make_hull import make_hull
from freeboard import freeboard
import power
import lng_tank
from power import form
from lng_tank import tank
import economics
import compliance
import electric

LINE = "=" * 118
def say(text):                                      # the round-by-round lines: printed only if SHOW_ROUNDS is True
    if I.SHOW_ROUNDS:
        print(text)


# ==== STAGES 1-3: the loop of the skeleton, with an optional ballast in the deadweight ===============================
def close_share(s_H, ballast=0.0):
    # a function, so that Stage 4 can call it again with ballast
    """Stage 1, then the rounds DWT -> HULL -> STAGE 2 -> STAGE 3 until NOT MOVED, for one share, with `ballast` t of
    water ballast added to the deadweight (0 the first time). Returns (ship, hull, status)."""
    I.s_H = s_H                                     # Stage 1 reads I.s_H
    s1 = stage1.run(verbose=I.SHOW_ROUNDS)
    n_B, B, D = s1["n_B"], s1["B"], s1["D"]
    n_R, n_T, n_TD = s1["n_R"], s1["n_T"], s1["n_TD"]
    C_B_hull, T_hull = I.C_B_assumed, s1["T0"]      # round 1: the assumed C_B and the first draught
    P_dwt = I.P_START                               # round 1: the fuel of the deadweight at an assumed power
    MCR_dwt = I.P_START / I.ENGINE_LOAD             # round 1, the MCR of the electric load
    status = f"MAX_ROUNDS ({I.MAX_ROUNDS}) reached without NOT MOVED"
    try:
        for rnd in range(1, I.MAX_ROUNDS + 1):
            say(f"ROUND {rnd}: hull made at C_B {C_B_hull:.4f}, T {T_hull:.3f} m, LCB {I.LCB:+.1f} %"
                + (f", ballast {ballast:.0f} t in the deadweight" if ballast else ""))
            # ---- DEADWEIGHT: from the brief, the fuel at the power of the round before; + the ballast of Stage 4.
            # It comes before Stage 2: the LNG on board sizes the tank, which takes deck bays and is light ship
            dw = deadweight(P_dwt, verbose=I.SHOW_ROUNDS, dims=(MCR_dwt, length(n_B), T_hull))
            tk = tank(dw["lng"], B, D)
            # ---- HULL + STAGE 2: count; two bays more while the hold is short
            for attempt in range(10):
                L = length(n_B)
                hull = make_hull(C_B_hull, I.LCB, L, B, T_hull, D, warn=False)
                hold, deck = stage2.count(hull, n_B, n_R, n_T, n_TD, tk["bays"])
                say(f"STAGE 2  {n_B} bays, L {L:.1f} m: hold {hold} (target {s1['N_H']}), real k_U "
                    f"{hold / (n_B * n_R * n_T):.2f} (Stage 1 used {s1['k_U']:.2f}), deck {deck} (target {s1['N_D']})")
                for w_ in hull["warnings"]:
                    say("         hull warning: " + w_)
                if hold >= s1["N_H"]:
                    break
                n_B += 2
                say(f"         the hold is short: two bays more ({n_B}), the hull is made again at the new length")
            I.DWT = dw["DWT"] + ballast             # Stage 3 reads I.DWT; + the ballast of Stage 4 (0 at first)
            # ---- STAGE 3: close by draught
            s3 = stage3.close(n_B, L, B, D, verbose=I.SHOW_ROUNDS, form=form(hull),   # the hull's form for HM,
                              tank=tk["mass"])                                            # + the LNG tank
            dims = (s3["P"] / I.ENGINE_LOAD, L, s3["T"])        # for the electric load
            dwt_new = deadweight(s3["P_op"], dims=dims)["DWT"] + ballast   # the fuel at V_OP
            P_dwt, MCR_dwt = s3["P_op"], dims[0]                # the fuel at the operating speed
            # ---- CHECK: is the hull the hull of the closed ship?
            if (abs(s3["C_B"] - C_B_hull) > I.TOL_CB or abs(s3["T"] - T_hull) > I.TOL_T
                    or abs(dwt_new - I.DWT) > I.TOL_DWT):
                say(f"MOVED: C_B {C_B_hull:.4f} -> {s3['C_B']:.4f}, T {T_hull:.3f} -> {s3['T']:.3f} m, "
                    f"deadweight {I.DWT:.0f} -> {dwt_new:.0f} t. The next round makes the hull at the closed values.")
                C_B_hull, T_hull = s3["C_B"], s3["T"]
            else:
                status = "NOT MOVED" if s3["converged"] else "Stage 3 NOT CONVERGED"
                break
    except ValueError as e:                         # make_hull cannot make this hull
        status = f"DROPPED: {e}"
    # the closed ship is returned (with the hull made again at the closed C_B and T, for KM and the tanks);
    # the tables are printed below, in __main__
    if status != "NOT MOVED":
        return None, None, status
    dw = deadweight(s3["P_op"], dims=(s3["P"] / I.ENGINE_LOAD, L, s3["T"]))
    hull = make_hull(s3["C_B"], I.LCB, L, B, s3["T"], D, warn=False)   # the hull of the closed ship: KM and tanks
    ship = dict(s_H=s_H, n_B=n_B, n_R=n_R, n_T=n_T, n_TD=n_TD, N_H=s1["N_H"], N_D=s1["N_D"], hold=hold, deck=deck,
                L=L, B=B, D=D, rounds=rnd, ballast=ballast, DWT=dw["DWT"] + ballast,
                out=[k for k, (v, lo, hi) in s1["ratios"].items() if not lo <= v <= hi],
                **{k: s3[k] for k in ("T", "C_B", "Delta", "LWT", "P", "steel", "deckhouse", "outfit", "machinery",
                                      "reserve", "P_adm", "prop", "P_op")},
                **{k: dw[k] for k in ("cargo", "lng", "gas_oil", "stores", "hfo")})      # G8: + hfo
    tk = tank(dw["lng"], B, D)                      # the LNG tank of the closed ship, and the TEU
    ship.update(n_bunker=I.N_BUNKER, vob=I.VOYAGES_ON_BOARD)        # the fuel endurance it is built for
    ship.update(el=dw["el"], LCB=I.LCB)                              # electric load; the hull's LCB
    ship.update(tank=s3["tank"], tank_z=tk["z"], tank_m3=tk["volume"], tank_D=tk["diameter"],   # the deck bays under
                tank_len=tk["length"], tank_bays=tk["bays"], stores_items=dw["items"],           # it would carry
                teu_lost=sum(stage2.deck_bay(hull, k, n_TD) for k in range(tk["bays"])))
    return ship, hull, status


# ==== STAGE 4: stability, the ballast loop back to Stage 3, the freeboard ===========================================
def design(x, verbose=False):
    # x holds the design variables of one candidate; s_H must be there, the others take the values of
    # inputs.py when x leaves them out
    """Closes the candidate x: Stages 1-3, then Stage 4, the ballast loop and the freeboard.
    Returns dict(x, ship0, hull0, ship, s4, first, status, why, fb, fall), or None if Stages 1-3 cannot close it."""
    saved = {k: getattr(I, k) for k in ("add_row", "add_tier", "N_BUNKER", "VOYAGES_ON_BOARD", "LCB")}
    for k in ("add_row", "add_tier", "LCB"):                              # + LCB, a design variable
        setattr(I, k, x.get(k, saved[k]))
    I.N_BUNKER = x.get("n_bunker", saved["N_BUNKER"])                     # a design variable
    I.VOYAGES_ON_BOARD = I.N_BUNKER + I.FUEL_RESERVE
    try:
        r = _design(x["s_H"], verbose)
    finally:
        for k, v in saved.items():
            setattr(I, k, v)
    if r is not None:
        r["x"] = dict(x)
    return r


def _design(s_H, verbose=False):
    # design(x) sets the variables of x, then calls this
    """Stages 1-3 for one share, then Stage 4. Returns dict(ship0, ship, s4, first, status, why, fb, fall) or None."""
    ship0, hull0, st = close_share(s_H)
    if ship0 is None:
        print(f"  {st}: do not use this share.")
        return None
    first = s4 = stage4.check(ship0, hull0, verbose)
    ship, hull, why = ship0, hull0, ""
    if first["ok"]:
        status = "STABLE"
    elif not first["fits"]:
        status, why = "REJECTED", "tanks"
    elif I.BALLAST_MODE == "keep_draught":
        status = "KEEP_DRAUGHT"
    else:                                           # add_to_dwt: the ballast goes into the deadweight, close again
        status, why = "REJECTED", "hull"            # unless the loop settles
        for k in range(1, I.MAX_BALLAST_ROUNDS + 1):
            w = s4["ballast"]
            if verbose:
                print(f"STAGE 4 -> STAGE 3  round {k}: {w:.0f} t of ballast in the deadweight, close the ship again")
            shipk, hullk, st = close_share(s_H, w)
            if shipk is None:
                break                               # REJECTED (hull)
            ship, hull = shipk, hullk
            s4 = stage4.check(ship, hull, verbose)
            if not s4["fits"]:
                why = "tanks"
                break
            if abs(s4["ballast"] - w) < I.TOL_BALLAST:
                status, why = "BALLASTED", ""
                break
    fb = None
    if status != "REJECTED":                        # the freeboard, at the draught the ship ends with
        fb = freeboard(ship["L"], ship["B"], ship["D"], ship["T"], ship["C_B"])
        if verbose:
            print(f"FREEBOARD  T {ship['T']:.2f} m, deepest allowed {fb['T_max']:.2f} m; bow height {fb['bow']:.0f} / "
                  f"{fb['F_b']:.0f} mm: " + ("OK" if fb["ok"] else "NOT ENOUGH"))
        if not fb["ok"]:
            status, why = "REJECTED", "freeboard"
            fb["T_fail"], fb["ballast_fail"] = ship["T"], ship["ballast"]   # kept for the report
    fall = None
    if status in ("REJECTED", "KEEP_DRAUGHT"):     # no ballast in the deadweight: the ship of round 0, ways out
        if status == "REJECTED":
            ship, hull, s4 = ship0, hull0, first
        fall = stage4.keep_draught(ship0, hull0, first)
        fall["rows_more"] = stage4.rows_for(ship0, first["dB_share"])
        if verbose and status == "REJECTED":
            print(f"REJECTED ({why}): the share stays as the ship without ballast. Ways out: "
                  + (f"{fall['boxes_off']} containers ashore and {fall['n_keep']} tank pair(s)"
                     if fall["n_keep"] is not None else "containers ashore: impossible")
                  + f"; or {fall['rows_more']} row(s) more (Stage 1)")
    return dict(ship0=ship0, hull0=hull0, ship=ship, s4=s4, first=first, status=status, why=why, fb=fb, fall=fall,
                hull=hull)                          # the hull of the ship it ends with


def shares():
    """The N_SHARES shares in the hold, evenly spaced from S_H_MIN to S_H_MAX; optimize.py uses the
    same list."""
    return [round(I.S_H_MIN + (I.S_H_MAX - I.S_H_MIN) * k / (I.N_SHARES - 1), 3) for k in range(I.N_SHARES)]


# ==== EVALUATE: judge a closed ship: economics and compliance ============================
def evaluate(r, wk=None):
    """Judges the closed candidate r = design(x): it does not change the ship. Returns dict(econ, comp): the
    dictionaries of economics.run (tonnage, voyage, building cost, carbon, finance) and compliance.run (EEDI, CII, ECA,
    port draughts). wk: the port times and speed of the week, computed once."""
    econ = economics.run(r["ship"], compliance.summer_draught(r), wk)   # NT at the summer draught
    return dict(econ=econ, comp=compliance.run(r, econ))


if __name__ == "__main__":
    # the shares s_H times the four (add_row, add_tier) combinations of COMBOS in inputs.py: 4 x 10 = 40 candidate
    # ships. stage1.py reads I.add_row and I.add_tier, set here as I.s_H is.
    SHARES = shares()
    res, seen = [], {}
    for add_row, add_tier in I.COMBOS:
        print(LINE)
        print(f"VERSION add_row {add_row}, add_tier {add_tier}: {len(SHARES)} shares in the hold")
        for s_H in SHARES:
            x = dict(s_H=s_H, add_row=add_row, add_tier=add_tier)              # one candidate
            r = design(x, verbose=I.SHOW_ROUNDS)
            q = dict(s_H=s_H, ar=add_row, at=add_tier, r=r, same="")
            if r is None:
                res.append(q)
                continue
            s, f = r["ship0"], r["first"]
            q["gm0"] = min(f["dep0"]["GM"], f["arr0"]["GM"])
            q["warn"] = len(r["hull0"]["warnings"]) + len(s["out"])
            key = (s["n_B"], s["n_R"], s["n_T"], s["n_TD"], s["N_H"], s["N_D"], round(r["ship"]["T"], 2))
            q["same"] = seen.get(key, "")           # a candidate that gives a ship already found
            seen.setdefault(key, f"{add_row}{add_tier}/{s_H:.3f}")
            t = r["ship"]
            print(f"  s_H {s_H:.3f}: {s['n_B']} bays, {s['n_R']} rows x {s['n_T']} tiers + {s['n_TD']} on deck, "
                  f"B {s['B']:.2f}, D {s['D']:.2f}, T {s['T']:.2f} m, {s['P']:.0f} kW; "
                  f"GM without ballast {q['gm0']:.2f} m -> {r['status']}" + (f" ({r['why']})" if r["why"] else "")
                  + (f", ballast {t['ballast']:.0f} t, T {t['T']:.2f} m, {t['P']:.0f} kW"
                     if r["status"] == "BALLASTED" else "")
                  + (f"   [same ship as {q['same']}]" if q["same"] else ""))
            res.append(q)

    # ==== TABLE 1: Stages 1-3, the ships without ballast ========================================================
    print(LINE)
    print("STAGES 1-3: THE CANDIDATES COMPARED (design objective of Baseline A: minimum propulsion power)")
    print("  r t  s_H   bays rows tiers deck  hold  deck      L      B      D      T    C_B   displ."
          "   light    DWT   power  rnd warn")
    for q in res:
        head = f"  {q['ar']} {q['at']}  {q['s_H']:.3f}"
        if q["r"] is None:
            print(head + "  dropped (Stages 1-3 do not close)")
            continue
        s = q["r"]["ship0"]
        print(head + f" {s['n_B']:4d} {s['n_R']:4d} {s['n_T']:5d} {s['n_TD']:4d} {s['hold']:5d} {s['deck']:5d} "
              f"{s['L']:6.1f} {s['B']:6.2f} {s['D']:6.2f} {s['T']:6.2f} {s['C_B']:6.3f} {s['Delta']:8.0f} "
              f"{s['LWT']:7.0f} {s['DWT']:6.0f} {s['P']:7.0f} {s['rounds']:4d} {q['warn']:4d}")
    closed = [q for q in res if q["r"]]
    if closed:
        b = min(closed, key=lambda q: q["r"]["ship0"]["P"])
        print(f"LEAST POWER (Stages 1-3): version {b['ar']}{b['at']}, s_H = {b['s_H']:.3f}, "
              f"{b['r']['ship0']['P']:.0f} kW: is it stable? See Stage 4.")

    # ==== TABLE 2: Stage 4 ==========================================================================================
    print(LINE)
    print(f"STAGE 4: STABILITY AND FREEBOARD (GM_MIN {I.GM_MIN:.2f} m, ballast mode {I.BALLAST_MODE})")
    print("  r t  s_H   rows tiers    B      D  GM0[m]  ballast      T  T_max   power  GM[m]  GMb[m]  Tb[m]  status")
    # GMb, Tb: the two BALLAST conditions (no containers, all tanks full), the lower GM and the departure draught:
    # information only, they never reject a ship
    ok = []
    for q in closed:
        r = q["r"]
        s, s4 = r["ship"], r["s4"]
        gm = min(s4["dep"]["GM"], s4["arr"]["GM"]) if r["status"] != "REJECTED" else q["gm0"]
        if r["status"] == "KEEP_DRAUGHT" and r["fall"]["n_keep"] is not None:
            gm = min(r["fall"]["dep_keep"]["GM"], r["fall"]["arr_keep"]["GM"])
        tmax = f"{r['fb']['T_max']:6.2f}" if r["fb"] and r["status"] != "REJECTED" else "     -"
        print(f"  {q['ar']} {q['at']}  {q['s_H']:.3f} {s['n_R']:4d} {s['n_T']:2d}+{s['n_TD']:<2d} "
              f"{s['B']:6.2f} {s['D']:6.2f} {q['gm0']:7.2f} {s['ballast']:8.0f} {s['T']:6.2f} {tmax} "
              f"{s['P']:7.0f} {gm:6.2f} "
              f"{min(s4['bal_dep']['GM'], s4['bal_arr']['GM']):7.2f} {s4['bal_dep']['T']:6.2f}  {r['status']}"
              + (f" ({r['why']})" if r["why"] else "") + (f"  = {q['same']}" if q["same"] else ""))
        if r["status"] == "KEEP_DRAUGHT":
            fa = r["fall"]
            print(f"           -> {fa['boxes_off']} TEU ashore, {fa['ballast_keep']:.0f} t of ballast in their place")
        if r["why"] == "freeboard" and not q["same"]:
            fb = r["fb"]
            print(f"           -> with {fb['ballast_fail']:.0f} t of ballast: T {fb['T_fail']:.2f} m against T_max "
                  f"{fb['T_max']:.2f} m, bow {fb['bow']:.0f} / {fb['F_b']:.0f} mm")
        if r["status"] == "REJECTED" and not q["same"]:
            fa = r["fall"]
            print("           -> ways out: " + (f"{fa['boxes_off']} TEU ashore" if fa["n_keep"] is not None
                                                 else "containers ashore impossible")
                  + f"; or Stage 1 with {fa['rows_more']} row(s) more")
        if r["status"] in ("STABLE", "BALLASTED", "KEEP_DRAUGHT"):
            ok.append(q)

    # ==== THE COUNT AND THE CHOICE ==================================================================================
    n_drop = sum(1 for q in res if q["r"] is None)
    n_rej = sum(1 for q in closed if q["r"]["status"] == "REJECTED")
    distinct = [q for q in ok if not q["same"]]
    print(LINE)
    print(f"CANDIDATES {len(res)}: dropped in Stages 1-3 {n_drop}; rejected in Stage 4 {n_rej}; "
          f"accepted {len(ok)} ({len(distinct)} different ships; '= ...' marks a candidate that repeats a ship)")
    if ok:
        b = min(ok, key=lambda q: q["r"]["ship"]["P"])
        print(f"LEAST POWER, ACCEPTED: version {b['ar']}{b['at']}, s_H = {b['s_H']:.3f}, {b['r']['ship']['P']:.0f} kW, "
              f"{b['r']['status']}, ballast {b['r']['ship']['ballast']:.0f} t, T {b['r']['ship']['T']:.2f} m")
        nb = [q for q in ok if q["r"]["status"] == "STABLE"]
        if nb:
            b = min(nb, key=lambda q: q["r"]["ship"]["P"])
            print(f"LEAST POWER, NO BALLAST: version {b['ar']}{b['at']}, s_H = {b['s_H']:.3f}, "
                  f"{b['r']['ship']['P']:.0f} kW")
    else:
        print("No candidate is accepted: change the beam (rows) or the tiers on deck (Stage 1).")

    # ==== TABLE 3: the economics of the accepted ships =============================================
    if ok:
        wk = economics.speed_for_week()
        for q in ok:
            q["ev"] = evaluate(q["r"], wk)
        print(LINE)
        print(f"ECONOMICS OF THE ACCEPTED SHIPS (EUR; {I.DISCOUNT:.0%} over {I.LIFE} years; the same service for all: "
              f"{sum(I.LOAD)} TEU loaded per round voyage, at most {max(wk['on_board'])} on board)")
        print("  r t  s_H    TEU      GT      NT  price[M]  capital[M/yr]  costs[M/yr]  carbon[M/yr]  LNG[t/yr]  RFR  "
              "RFR_ship  status")
        print("  (TEU: the ship's capacity; carbon: ETS + FuelEU + shore power, level over the life; RFR, RFR_ship: "
              "EUR per TEU carried, all the costs / the ship's own costs)")
        for q in ok:
            s, e = q["r"]["ship"], q["ev"]["econ"]
            print(f"  {q['ar']} {q['at']}  {q['s_H']:.3f} {s['hold'] + s['deck']:5d} {e['ton']['GT']:7.0f} "
                  f"{e['ton']['NT']:7.0f} "
                  f"{e['bc']['price'] / 1e6:9.2f} {e['fin']['capital_year'] / 1e6:14.2f} {e['annual'] / 1e6:12.2f} "
                  f"{e['fin']['extra_year'] / 1e6:13.2f} "
                  f"{e['voy']['lng_year']:10.0f} {e['fin']['RFR']:4.0f} {e['fin']['RFR_ship']:9.0f}  {q['r']['status']}"
                  + (f"  = {q['same']}" if q["same"] else ""))
        b = min(ok, key=lambda q: q["ev"]["econ"]["fin"]["RFR"])
        print(f"LEAST RFR, ACCEPTED: version {b['ar']}{b['at']}, s_H = {b['s_H']:.3f}, RFR "
              f"{b['ev']['econ']['fin']['RFR']:.0f} (RFR_ship {b['ev']['econ']['fin']['RFR_ship']:.0f}) EUR/TEU, price "
              f"{b['ev']['econ']['bc']['price'] / 1e6:.2f} M EUR (information: the objective of Baseline A "
              "is still the least power)")

        # ==== TABLE 4: the compliance of the accepted ships ========================================
        print(LINE)
        print(f"COMPLIANCE OF THE ACCEPTED SHIPS (judged, none rejected; contract {I.CONTRACT_YEAR}, in service "
              f"{I.DELIVERY_YEAR}-{I.DELIVERY_YEAR + I.LIFE - 1})")
        print("  r t  s_H   T_s[m]  DWT_s[t]  EEDI  req.  margin   CII  rating " + " ".join(
            str(y) for y in (I.DELIVERY_YEAR, 2030, 2035, 2040)) + "   deepest port T[m]  status")
        for q in ok:
            c = q["ev"]["comp"]
            e, ci = c["eedi"], c["cii"]
            rate = {y["year"]: y["rating"] for y in ci["years"]}
            deep = max(c["ports"], key=lambda p: max(p["arr"], p["dep"]) - p["limit"])
            print(f"  {q['ar']} {q['at']}  {q['s_H']:.3f} {c['summer']['T']:7.2f} {c['summer']['DWT']:9.0f} "
                  f"{e['attained']:5.2f} {e['required']:5.2f} {e['margin']:+6.1%} {ci['attained']:6.2f}  "
                  + "    ".join(rate.get(y, "-") for y in (I.DELIVERY_YEAR, 2030, 2035, 2040))
                  + f"      {max(deep['arr'], deep['dep']):5.2f} / {deep['limit']:4.1f} {deep['port'][:13]:13s}"
                  + f"  {q['r']['status']}" + (f"  = {q['same']}" if q["same"] else ""))
        n_eedi = sum(1 for q in ok if not q["ev"]["comp"]["eedi"]["ok"])
        n_port = sum(1 for q in ok if not all(p["ok"] for p in q["ev"]["comp"]["ports"]))
        print(f"EEDI above the required line: {n_eedi} of {len(ok)}; a port draught too deep: {n_port} of {len(ok)}")

        b = min(ok, key=lambda q: q["r"]["ship"]["P"])
        print(LINE)
        print(f"THE LEAST-POWER ACCEPTED SHIP: version {b['ar']}{b['at']}, s_H = {b['s_H']:.3f}")
        power.report(b["r"]["ship"], b["r"]["hull"])
        lng_tank.report(b["r"]["ship"])
        electric.report(b["r"]["ship"]["el"], b["r"]["ship"]["P"] / I.ENGINE_LOAD, b["r"]["ship"]["P_op"])
        economics.report(b["r"]["ship"], b["ev"]["econ"])
        compliance.report(b["ev"]["comp"])
