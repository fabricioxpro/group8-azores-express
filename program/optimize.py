"""optimize.py : the choice of Baseline A (STU-D6.1)

    python optimize.py        the sweep, the constraints, the choice, the trade-offs, the sensitivity (a few minutes)
    from optimize import sweep, choose
    rows = sweep()            # every candidate of the grid, closed and judged: a list of dictionaries
    best = choose(rows)       # the Baseline A candidate

The method: a full sweep of the discrete grid, a feasibility filter, a ranking.
    GRID         x = {s_H, add_row, add_tier, n_bunker, LCB}: the 40 candidates of main.py x N_BUNKER_RANGE x LCB_RANGE

    CLOSE        main.design(x), then main.evaluate(r): the ship, its economics and its compliance
    CONSTRAINTS  each with its margin (feasible when every margin >= 0):
                   stability and freeboard   Stage 4 accepts it (STABLE, BALLASTED); margin: (GM - GM_MIN) / GM_MIN
                   capacity                  hold + deck counted after the LNG tank >= N_TEU (the brief)
                   EEDI                      attained <= required (MARPOL Annex VI Reg. 24)
                   CII                       rating in DELIVERY_YEAR no worse than CII_WORST_2029 (an owner's target)
                   Holtrop-Mennen range      Fn, C_P, L/B, B/T inside HM_RANGE (the method's data)
                   port draughts             every arrival and departure under the port's limit
                   the week                  V_OP <= V: the ship keeps the schedule (the same for every candidate)
    CHOICE       the least MCR (the installed power at the contract speed V) among the feasible ships (the scope:
                 "minimum power"), ties within TIE_MCR to the most TEU; then, for that hull
                 (s_H, add_row, add_tier, LCB), the bunkering interval with the
                 least RFR (the trade-off of STU-D6.1: a bigger tank costs deck slots, fewer calls save their fee)
    TRADE-OFFS   Pareto fronts on the sweep: MCR against RFR; TEU lost against bunkering calls a year; attained EEDI
                 against the price. Epsilon-constraint: the least MCR with the EEDI margin >= each EPS_EEDI
    SENSITIVITY  +/- TORNADO on each of TORNADO_INPUTS, the chosen x closed again: RFR, MCR and EEDI margin
Nothing here changes a stage: it only calls design(x) and evaluate(r) and reads what they return.
"""
import time
import inputs as I
from main import design, evaluate, shares
import economics
import stage4                                               # the trim

RATINGS = "ABCDE"


# ==== THE SWEEP ======================================================================================================
def grid():
    """Every candidate x of the grid, in a fixed order."""
    return [dict(s_H=s, add_row=ar, add_tier=at, n_bunker=nb, LCB=lcb)                 # + LCB
            for lcb in I.LCB_RANGE for nb in I.N_BUNKER_RANGE for ar, at in I.COMBOS for s in shares()]


def judge(r, ev):
    """The constraints of one closed candidate, each as a margin (>= 0 is met). Returns (margins, failed)."""
    ship, s4 = r["ship"], r["s4"]
    if r["status"] in ("STABLE", "BALLASTED"):             # the GM left over the minimum, departure or arrival
        m = {"stability": (min(s4["dep"]["GM"], s4["arr"]["GM"]) - I.GM_MIN) / I.GM_MIN}
    else:
        m = {"stability": -1.0}
    if ev is None:                                          # rejected by Stage 4: not evaluated
        return m, ["stability"]
    c, p = ev["comp"], ship["prop"]
    m["capacity"] = (ship["hold"] + ship["deck"]) / I.N_TEU - 1
    m["EEDI"] = c["eedi"]["margin"] if c["eedi"]["margin"] is not None else 0.0
    m["CII"] = float(RATINGS.index(I.CII_WORST_2029) - RATINGS.index(c["cii"]["years"][0]["rating"]))
    hm = {"Fn": p["Fn"], "C_P": p["CP"], "L/B": ship["L"] / ship["B"], "B/T": ship["B"] / ship["T"]}
    m["HM range"] = min(min(v - lo, hi - v) / (hi - lo) for k, v in hm.items() for lo, hi in [I.HM_RANGE[k]])
    m["ports"] = min(min(pt["limit"] - pt["arr"], pt["limit"] - pt["dep"]) / pt["limit"] for pt in c["ports"])
    m["week"] = (I.V - I.V_OP) / I.V
    if I.D2_BOUNDS:                                         # G8 (STU-D6.1): LOA, B, D inside the D2 bands
        from d2_bounds import margin
        m["D2 bounds"] = margin(ship)
    return m, [k for k, v in m.items() if v < 0]


def row(x, r, ev):
    """One line of the sweep: x, the objectives, the margins, the result."""
    out = dict(x=x, status="NOT CLOSED" if r is None else r["status"])
    if r is None:
        out.update(margins={}, failed=["closing"], feasible=False)
        return out
    margins, failed = judge(r, ev)
    out.update(margins=margins, failed=failed, feasible=not failed, ship=r["ship"])
    if ev is not None:
        e, c = ev["econ"], ev["comp"]
        out.update(MCR=e["bc"]["MCR"], P=r["ship"]["P"], P_op=r["ship"]["P_op"], RFR=e["fin"]["RFR"],
                   RFR_ship=e["fin"]["RFR_ship"], price=e["bc"]["price"], GT=e["ton"]["GT"],
                   TEU=r["ship"]["hold"] + r["ship"]["deck"], TEU_lost=r["ship"]["teu_lost"],
                   tank=r["ship"]["tank_m3"], calls=e["voy"]["bunker_calls"], EEDI=c["eedi"]["attained"],
                   EEDI_req=c["eedi"]["required"], CII=c["cii"]["years"][0]["rating"], r=r, ev=ev,
                   trim=stage4.trim(r["ship"], r["hull"], r["s4"]["dep"])["trim"])
    return out


def sweep(verbose=True):
    """Close and judge every candidate of the grid. Returns the rows, in the order of grid()."""
    wk = economics.speed_for_week()
    rows, t0 = [], time.time()
    xs = grid()
    for k, x in enumerate(xs, start=1):
        r = design(x)
        ev = evaluate(r, wk) if r is not None and r["status"] != "REJECTED" else None
        rows.append(row(x, r, ev))
        if verbose and k % 80 == 0:
            print(f"  {k} of {len(xs)} candidates closed ({time.time() - t0:.0f} s)")
    return rows


# ==== THE CHOICE ====================================================================================================
def hull_of(x):                                  # the hull of a candidate, whatever its bunkering interval
    return (x["s_H"], x["add_row"], x["add_tier"], x.get("LCB"))


def choose(rows):
    """The least MCR among the feasible; candidates within TIE_MCR of it are tied, and the one with the most TEU (then
    the least RFR) is taken (ties of a fraction of a kW are numerical noise, often the same hull with more deck
    tiers); then, for that hull, the bunkering interval with the least RFR."""
    feasible = [q for q in rows if q["feasible"]]
    if not feasible:
        return None, None
    pick = [q for q in feasible if q["x"] == getattr(I, "D6_IS_X", None)]   # G8 (8 Dec 2026, decision i): the
    if pick:                                        # choice of ../sp07/sp07_d6_is.py, this rule + the IS Code check
        same_hull = [q for q in feasible if hull_of(q["x"]) == hull_of(pick[0]["x"])]
        return least_mcr(same_hull), pick[0]
    lightest = least_mcr(feasible)
    same_hull = [q for q in feasible if hull_of(q["x"]) == hull_of(lightest["x"])]
    return lightest, min(same_hull, key=lambda q: q["RFR"])


def least_mcr(cands):
    """The least MCR of the candidates, ties within TIE_MCR to the most TEU, then the least RFR. choose() and
    epsilon() both use this rule."""
    least = min(q["MCR"] for q in cands)
    tied = [q for q in cands if q["MCR"] <= least * (1 + I.TIE_MCR)]
    return max(tied, key=lambda q: (q["TEU"], -q["RFR"]))


def pareto(rows, f, g):
    """The non-dominated rows for two objectives to minimise, f and g (functions of a row), sorted by f."""
    front = [q for q in rows if not any(f(o) <= f(q) and g(o) <= g(q) and (f(o) < f(q) or g(o) < g(q)) for o in rows)]
    seen, out = set(), []
    for q in sorted(front, key=f):
        key = (round(f(q), 6), round(g(q), 6))
        if key not in seen:                                 # equal ships appear once
            seen.add(key)
            out.append(q)
    return out


def epsilon(rows):
    """The price of the EEDI limit: the least MCR, and its RFR, with the EEDI margin >= each EPS_EEDI."""
    out = []
    for eps in I.EPS_EEDI:
        ok = [q for q in rows if q["feasible"] and q["margins"]["EEDI"] >= eps]
        out.append((eps, least_mcr(ok) if ok else None))                 # the tie rule
    return out


# ==== THE SENSITIVITY ===============================================================================================
def tornado(x):
    """Each input of TORNADO_INPUTS at -TORNADO and +TORNADO, the chosen x closed and judged again; the others as in
    inputs.py. Returns [(input, base value, (RFR, MCR, EEDI margin) at -, at +)]."""
    def run():
        I.operating_speed()                                # the port inputs move V_OP
        r = design(x)
        if r is None or r["status"] == "REJECTED":
            return None
        ev = evaluate(r)
        return ev["econ"]["fin"]["RFR"], ev["econ"]["bc"]["MCR"], ev["comp"]["eedi"]["margin"]
    out = []
    for name in I.TORNADO_INPUTS:
        base = getattr(I, name)
        ends = []
        step = I.TORNADO_STEP.get(name, I.TORNADO)                         # ENGINE_LOAD +/-5 %
        for s in (-1, 1):
            setattr(I, name, base * (1 + s * step))
            try:
                ends.append(run())
            finally:
                setattr(I, name, base)
        out.append((name, base, ends[0], ends[1]))
    I.operating_speed()
    return out


# ==== THE REPORT ====================================================================================================
def name(x):
    return f"{x['add_row']}{x['add_tier']} {x['s_H']:.3f} n{x['n_bunker']} {x['LCB']:+.0f}%"


def report(rows, light, best, eps, torn):
    M = 1e6
    print("D6. THE CHOICE OF BASELINE A")
    print(f"GRID {len(rows)} candidates: {I.N_SHARES} shares x {len(I.COMBOS)} versions x bunkering every "
          f"{', '.join(str(n) for n in I.N_BUNKER_RANGE)} round voyages "
          f"x LCB {', '.join(f'{v:+.0f}' for v in I.LCB_RANGE)} % L; "
          f"contract speed {I.V:.1f} kn, operating speed {I.V_OP:.2f} kn")
    names = ["closing", "stability", "capacity", "EEDI", "CII", "HM range", "ports", "week"]
    if I.D2_BOUNDS:                                         # G8: the D2 bands, printed with the run
        from d2_bounds import BOUNDS, LPP_LOA
        names.append("D2 bounds")
        print("G8 D2 BOUNDS (95 % prediction intervals of the D2 ships): " + ", ".join(
            f"{k} {lo:.1f}-{hi:.1f} m" for k, (lo, mid, hi) in BOUNDS.items()) + f"; LOA = L / {LPP_LOA}")
    print("FAILED, by constraint (a candidate can fail several): " + ", ".join(
        f"{k} {sum(1 for q in rows if k in q['failed'])}" for k in names))
    feas = [q for q in rows if q["feasible"]]
    print(f"FEASIBLE {len(feas)} of {len(rows)}")
    print("  x (r t s_H n LCB)       MCR    P_op    TEU  lost  tank m3  calls/yr  price M   RFR  RFR_ship"
          "   EEDI margin  CII  trim m")
    for q in sorted(feas, key=lambda q: q["MCR"])[:15]:
        print(f"  {name(q['x']):21s} {q['MCR']:7,.0f} {q['P_op']:7,.0f} {q['TEU']:6d} {q['TEU_lost']:5d} "
              f"{q['tank']:8.0f} {q['calls']:9.1f} {q['price'] / M:8.2f} {q['RFR']:5.0f} {q['RFR_ship']:9.0f} "
              f"{q['margins']['EEDI']:+10.1%}    {q['CII']}  {q['trim']:+6.2f}")
    if len(feas) > 15:
        print(f"  ... {len(feas) - 15} more, larger MCR")
    if best is None:
        print("NO FEASIBLE CANDIDATE: relax a constraint or widen the grid.")
        return
    least = min(q["MCR"] for q in feas)
    tied = [q for q in feas if q["MCR"] <= least * (1 + I.TIE_MCR)]
    print(f"LEAST MCR: {least:,.0f} kW; {len(tied)} candidate(s) within {I.TIE_MCR:.1%} of it (tied): "
          + ", ".join(f"{name(q['x'])} {q['TEU']} TEU" for q in sorted(tied, key=lambda q: -q["TEU"]))
          + f"; the most TEU: {name(light['x'])}")
    same = sorted([q for q in feas if hull_of(q["x"]) == hull_of(light["x"])], key=lambda q: q["x"]["n_bunker"])
    print("BUNKERING, that hull:  n  tank m3  TEU lost  calls/yr  MCR kW   RFR  (the least RFR is chosen)")
    for q in same:
        print(f"                      {q['x']['n_bunker']}  {q['tank']:7.0f}  {q['TEU_lost']:8d}  {q['calls']:8.1f}  "
              f"{q['MCR']:6,.0f}  {q['RFR']:4.0f}" + ("  <- BASELINE A" if q is best else ""))
    print(f"BASELINE A: x = {best['x']}: MCR {best['MCR']:,.0f} kW, RFR {best['RFR']:.0f} EUR/TEU, price "
          f"{best['price'] / M:.2f} M EUR, trim {best['trim']:+.2f} m (departure, + by the stern), "
          f"EEDI margin {best['margins']['EEDI']:+.1%}, CII {best['CII']} in "
          f"{I.DELIVERY_YEAR}; binding margins: " + ", ".join(
              f"{k} {v:+.1%}" for k, v in sorted(best["margins"].items(), key=lambda kv: kv[1])[:3]))
    fronts = [("MCR [kW] against RFR [EUR/TEU]",
               lambda q: q["MCR"], lambda q: q["RFR"], "{:,.0f}", "{:.0f}"),
              ("TEU lost against bunkering calls a year",
               lambda q: q["TEU_lost"], lambda q: q["calls"], "{:.0f}", "{:.1f}"),
              ("attained EEDI against price [M EUR]",
               lambda q: q["EEDI"], lambda q: q["price"] / M, "{:.2f}", "{:.2f}")]
    for title, f, g, ff, fg in fronts:
        front = pareto(feas, f, g)
        print(f"PARETO, {title}: {len(front)} ships: " + "; ".join(
            f"{name(q['x'])} ({ff.format(f(q))}, {fg.format(g(q))})" for q in front[:8])
            + (" ..." if len(front) > 8 else ""))
    print("EPSILON, the price of the EEDI limit:  EEDI margin >=   least MCR   its RFR   x")
    for e_, q in eps:
        print(f"                                       {e_:6.0%}      " + (
            f"{q['MCR']:7,.0f}    {q['RFR']:5.0f}   {name(q['x'])}" if q else "  none"))
    b = (best["RFR"], best["MCR"], best["margins"]["EEDI"])
    print(f"SENSITIVITY of Baseline A, each input -/+{I.TORNADO:.0%} (" + ", ".join(f"{k} -/+{v:.0%}" for k, v in
          I.TORNADO_STEP.items()) + f"; the ship closed again): RFR {b[0]:.0f}, MCR {b[1]:,.0f}, "
          f"EEDI margin {b[2]:+.1%}")
    print("  input              base        RFR -     RFR +    MCR -    MCR +   EEDI -   EEDI +")
    for nm, base, lo, hi in sorted(torn, key=lambda t: -max(abs((t[2] or b)[0] - b[0]), abs((t[3] or b)[0] - b[0]))):
        cell = lambda v, k, fmt: fmt.format(v[k]) if v else "rejected"
        print(f"  {nm:15s} {base:10.4g}   {cell(lo, 0, '{:7.0f}'):>7s}   {cell(hi, 0, '{:7.0f}'):>7s}  "
              f"{cell(lo, 1, '{:7,.0f}'):>7s}  {cell(hi, 1, '{:7,.0f}'):>7s}  {cell(lo, 2, '{:+6.1%}'):>7s}  "
              f"{cell(hi, 2, '{:+6.1%}'):>7s}")


if __name__ == "__main__":
    import sys
    if "--d2" in sys.argv:                                  # G8 (STU-D6.1): the run inside the D2 bounds
        I.D2_BOUNDS = True
    t0 = time.time()
    rows = sweep()
    light, best = choose(rows)
    torn = tornado(best["x"]) if best else []
    report(rows, light, best, epsilon(rows), torn)
    print(f"({time.time() - t0:.0f} s)")
