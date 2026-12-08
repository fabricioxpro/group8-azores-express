"""sp07_conditions.py : SP07.3 loading conditions and SP07.4 ballast plan (Group 8, Azores Express)

G8 (7 Dec 2026). Run from this folder:  python sp07_conditions.py
Prints each loading condition (weights, equilibrium draughts and trim, KM, KG, free-surface correction, GM) and the
ballast plan; writes sp07_conditions.csv and sp07_conditions_output.txt is the printout (saved by hand or by the runner).

THE CONDITIONS (scope sheet SP07.3; Key decisions 7 Dec 2026)
    LS          lightship: the course groups (stage4.light_ship_kg: steel, outfit, machinery, deckhouse, LNG tank, reserve)
    HOM-D/A     homogeneous cargo, 1,300 TEU x 10 t (N_H in the hold, N_D on deck, stowed bottom-up as Stage 4),
                departure 100 % / arrival 10 % consumables
    LT-D/A      light containers, full deck stacks: every slot (hold + deck) at 13,000 t / slots (decision b; 8.07 t/TEU on the first
                D6 ship, 9.28 t/TEU on the ship of decision i)
    BAL-D/A     no containers, the ballast plan of SP07.4
Consumables are in their SP07 tanks (sp07_tanks.py), at the tank centroid also when slack (conservative for KG). The waste
tanks (sludge, sewage, bilge) are empty at departure and hold one voyage's production at arrival. The LNG heel (5 % of the
tank) is always on board.

FREE SURFACE (IS Code 2008 Part B, section 3.3): for each type of consumable liquid the tank or transverse pair with the
largest free-surface moment is taken slack, in every condition that carries it; the LNG tank always; ballast tanks are
full or empty (none slack) except the heeling pair when used. FSC = sum FSM / Delta; GM = KM - KG - FSC.

EQUILIBRIUM: free trim on the hull (sp07_hull.Hull.float_at): Delta = W, LCB = LCG. KM at that trimmed waterline.

BALLAST PLAN (SP07.4), criteria:
    T_A >= 6.5 m at the AP: propeller tips (5.90 m above the keel) immersed by about 0.1 D (decision a)
    guidance for a seagoing ballast condition, MARPOL Annex I Reg. 18.2 (mandatory for oil tankers with segregated
    ballast only; used here as the usual design guidance): T_mid >= 2.0 + 0.02 L, trim by the stern <= 0.015 L
    GM >= 0.15 m (IS Code Part A 2.2.4); every tank full or empty
    No full/empty plan meets T_A >= 6.5 m and the T_mid guidance together (SP07 stage 3, 7 Dec 2026). Decision (g):
    the aft peak and every pair full except the hold 1 wings (LOW 1, HIGH 1) and the fore peak: T_A and trim are met,
    T_mid is about 0.2 m short of the (tanker) guidance and the forward draught is about 0.023 L.
    Loaded conditions whose GM is below 0.30 m (the course GM_MIN, our D6 criterion) get double-bottom pairs from
    midship outwards, full, until GM >= 0.30 m at departure and arrival (the light-container condition needs them).
    bridge visibility, SOLAS V/22.1.1: with the bridge forward there is no deck cargo forward of it: met by arrangement
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "program"))
os.chdir(os.path.join(HERE, "..", "program"))

import numpy as np                                          # noqa: E402
import inputs as I                                          # noqa: E402
import stage4                                               # noqa: E402
from stage1 import L_AP, L_ER                               # noqa: E402
import sp07_tanks as TK                                     # noqa: E402

T_A_MIN = 6.5                 # m, decision (a) 7 Dec 2026
GM0_MIN = 0.15                # m, IS Code 2008 Part A 2.2.4


def tip_top(ship):
    """Top of the propeller tips above the keel, m: shaft at SHAFT_H x D, plus D / 2; D = DP_T x the design draught."""
    return (I.SHAFT_H + 0.5) * I.DP_T * ship["T"]


def guidance(L):
    """MARPOL Annex I Reg. 18.2 numbers used as guidance: (T_mid min, trim max), m."""
    return 2.0 + 0.02 * L, 0.015 * L


# ==== THE WEIGHT ITEMS ================================================================================================
def lightship(ship, hull):
    xs = stage4.positions(ship, hull)
    rows, _ = stage4.light_ship_kg(ship, xs)
    return [dict(name=n, W=w, x=x, y=0.0, z=z, FSM=0.0, kind="lightship") for n, w, z, x in rows]


def containers(ship, hull, mode):
    """Container items: 'hom' = N_H + N_D TEU at t_per_TEU, bottom-up as Stage 4; 'light' = every slot at
    13,000 t / slots. Returns (items, n_TEU, t_per_TEU)."""
    hold_t, deck_t = stage4.tiers(hull, ship["n_B"], ship["n_R"], ship["n_T"], ship["n_TD"], ship["tank_bays"])
    if mode == "hom":
        n_D, n_H = ship["N_D"], ship["N_H"]
        extra = max(0, n_D - sum(t[0] for t in deck_t))
        tpt = I.t_per_TEU
    else:
        n_H, n_D = sum(t[0] for t in hold_t), sum(t[0] for t in deck_t)
        extra = 0
        tpt = I.N_TEU * I.t_per_TEU / (n_H + n_D)
    pH, zH, xH = stage4.fill(hold_t, n_H + extra)
    pD, zD, xD = stage4.fill(deck_t, n_D)
    return ([dict(name="containers in the hold", W=pH * tpt, x=xH, y=0.0, z=zH, FSM=0.0, kind="cargo"),
             dict(name="containers on deck", W=pD * tpt, x=xD, y=0.0, z=zD, FSM=0.0, kind="cargo")], pH + pD, tpt)


def consumable_items(ship, hull, tk, rows, share):
    """Liquids in their tanks at `share` of the departure quantity (HFO back-up always full; waste empty at departure,
    one voyage's production at arrival), stores at the deckhouse; FSM of the largest tank / pair of each type."""
    q = {r["item"]: r for r in rows}
    arr = share < 1.0
    amount = dict(MGO=q["MGO (pilot fuel + gensets)"]["departure"] * share,
                  HFO=q["HFO back-up (ULSFO, diesel mode)"]["departure"],
                  LO=q["Lubricating oil"]["departure"] * share,
                  FW=q["Fresh water"]["departure"] * share,
                  sludge=q["Sludge (oil residue)"]["arrival"] if arr else 0.0,
                  sewage=q["Sewage (black water)"]["arrival"] if arr else 0.0,
                  bilge=q["Bilge water"]["arrival"] if arr else 0.0)
    items = []
    for g, m in amount.items():
        ts = [t for t in tk if t["group"] == g]
        cap = sum(t["mass"] for t in ts)
        if m > cap + 1e-6:
            raise ValueError(f"{g}: {m:.1f} t does not fit in {cap:.1f} t of tanks")
        for t in ts:                                           # spread in proportion to capacity
            items.append(dict(name=f"{g} in {t['name']}", W=m * t["mass"] / cap, x=t["x"], y=t["y"], z=t["z"],
                              FSM=0.0, kind="consumable"))
        if m > 0:                                              # IS Code Part B 3.3: the largest pair / centre tank slack
            pairs = {}
            for t in ts:
                pairs.setdefault(t["name"].rsplit(" ", 1)[0] if t["side"] in "PS" else t["name"], []).append(t)
            fsm = max(sum(t["FSM"] for t in p) for p in pairs.values())
            items.append(dict(name=f"{g}: free surface (largest pair)", W=0.0, x=0.0, y=0.0, z=0.0, FSM=fsm,
                              kind="fs"))
    lng_t = next(t for t in tk if t["group"] == "LNG")
    heel = I.LNG_HEEL * ship["tank_m3"] * I.LNG_RHO
    items.append(dict(name="LNG (incl. heel)", W=q["LNG (main engine gas mode + bow thruster)"]["departure"] * share
                      + heel, x=lng_t["x"], y=0.0, z=lng_t["z"], FSM=lng_t["FSM"], kind="consumable"))
    xs = stage4.positions(ship, hull)
    dh = next(r for r in lightship(ship, hull) if r["name"] == "deckhouse")
    st = q["Provisions"]["departure"] * share + q["Crew and effects"]["departure"]
    items.append(dict(name="provisions, crew and effects", W=st, x=xs["deckhouse"], y=0.0, z=dh["z"], FSM=0.0,
                      kind="consumable"))
    return items


def ballast_items(tk, names, partial=None):
    """Full ballast tanks by name (no free surface); partial = {name: share} for slack tanks (with their FSM)."""
    out = []
    for t in tk:
        if t["group"] != "ballast":
            continue
        if t["name"] in names:
            out.append(dict(name=f"ballast {t['name']}", W=t["mass"], x=t["x"], y=t["y"], z=t["z"], FSM=0.0,
                            kind="ballast"))
        elif partial and t["name"] in partial:
            out.append(dict(name=f"ballast {t['name']} ({100 * partial[t['name']]:.0f} %)", W=t["mass"] *
                            partial[t["name"]], x=t["x"], y=t["y"], z=t["z"], FSM=t["FSM"], kind="ballast"))
    return out


# ==== ONE CONDITION ===================================================================================================
def solve(name, items, H, L, guess=None):
    W = sum(i["W"] for i in items)
    LCG = sum(i["W"] * i["x"] for i in items) / W
    KG = sum(i["W"] * i["z"] for i in items) / W
    TCG = sum(i["W"] * i["y"] for i in items) / W
    FSM = sum(i["FSM"] for i in items)
    eq = H.float_at(W, LCG, guess=guess)
    FSC = FSM / W
    GM = eq["KM"] - KG - FSC
    heel = np.degrees(np.arctan(TCG / GM)) if GM > 0 else float("nan")
    return dict(name=name, items=items, W=W, LCG=LCG, KG=KG, TCG=TCG, FSM=FSM, FSC=FSC, KM=eq["KM"], GM_solid=eq["KM"] - KG,
                GM=GM, T_A=eq["T_A"], T_F=eq["T_F"], T_mid=eq["T_mid"], trim=eq["trim"], LCB=eq["LCB"],
                MCT=H.upright(eq["T_A"], eq["T_F"], KG=KG)["MCT"], heel=heel, eq=eq)


# ==== SP07.4 THE BALLAST PLAN =========================================================================================
BALLAST_EMPTY = ("HIGH 1", "FP")   # decision (g) 7 Dec 2026, revised (i) 8 Dec 2026: AP + every pair except HIGH 1 (LOW 1 filled: trim <= 0.015 L on the deeper ship)
IS_BALLAST = True     # decision (i), 8 Dec 2026: loaded conditions take the ballast that IS Code 2.2 and 2.3 need
GM_LOADED = I.GM_MIN                        # m, 0.30: the course / D6 criterion for the loaded conditions


def pair_names(tk):
    pairs = {}
    for t in tk:
        if t["group"] == "ballast" and t["side"] in "PS":
            pairs.setdefault(t["name"].rsplit(" ", 1)[0], []).append(t["name"])
    return pairs


def ballast_plan(ship, hull, H, tk, rows):
    """The seagoing ballast condition (decision g): the aft peak and every pair full except BALLAST_EMPTY (the fore
    peak and the hold 1 wings, to trim by the stern). Returns (names, departure, arrival, checks)."""
    L = ship["L"]
    Tmin, trim_max = guidance(L)
    names = [t["name"] for t in tk if t["group"] == "ballast"
             and t["name"] not in BALLAST_EMPTY and t["name"].rsplit(" ", 1)[0] not in BALLAST_EMPTY]
    out = []
    for tag, share in (("BAL-D", 1.0), ("BAL-A", I.ARRIVAL)):
        c = solve(tag, lightship(ship, hull) + consumable_items(ship, hull, tk, rows, share) + ballast_items(tk, names),
                  H, L)
        c["checks"] = {f"T_A >= {T_A_MIN} m (decision a)": c["T_A"] >= T_A_MIN,
                       f"trim <= 0.015 L = {trim_max:.2f} m (guidance)": c["trim"] <= trim_max,
                       f"T_mid >= 2.0 + 0.02 L = {Tmin:.2f} m (guidance, tankers)": c["T_mid"] >= Tmin,
                       f"GM >= {GM0_MIN} m (IS Code A 2.2.4)": c["GM"] >= GM0_MIN}
        out.append(c)
    return names, out[0], out[1]


def loaded_ballast(ship, hull, H, tk, rows, cargo):
    """Ballast for a loaded condition whose GM is below GM_LOADED at departure or arrival: double-bottom pairs, from
    midship outwards (lowest and least trim), always full, until GM >= GM_LOADED in both. Returns the tank names."""
    L = ship["L"]
    pairs = pair_names(tk)
    db = sorted([p for p in pairs if p.startswith("DB")],
                key=lambda p: abs(next(t["x"] for t in tk if t["name"] == pairs[p][0]) - L / 2))
    names = []
    for p in [None] + db:
        if p:
            names = names + pairs[p]
        gm = [solve("", lightship(ship, hull) + cargo + consumable_items(ship, hull, tk, rows, s)
                    + ballast_items(tk, names), H, L)["GM"] for s in (1.0, I.ARRIVAL)]
        if min(gm) >= GM_LOADED:
            return names
    raise RuntimeError("the double bottom cannot bring GM to GM_LOADED")


def heeling_check(c, tk, pair="LOW 7"):
    """Heel in port (SP07.4): the heel one heeling pair can correct by moving its water across (half of one side's
    mass, at the distance between the two tanks' centres), at the condition's GM: tan(phi) = w d / (Delta GM)."""
    P = next(t for t in tk if t["name"] == f"{pair} P")
    S = next(t for t in tk if t["name"] == f"{pair} S")
    w = P["mass"] / 2
    mom = w * (S["y"] - P["y"])
    return dict(pair=pair, moment=mom, heel=np.degrees(np.arctan(mom / (c["W"] * c["GM"]))) if c["GM"] > 0 else None,
                FSM_slack=P["FSM"] + S["FSM"])


# ==== ALL OF IT =======================================================================================================
def build(ship, hull, H, tk, rows):
    L = ship["L"]
    ls = lightship(ship, hull)
    hom, n_hom, t_hom = containers(ship, hull, "hom")
    lt, n_lt, t_lt = containers(ship, hull, "light")
    plan, bd, ba = ballast_plan(ship, hull, H, tk, rows)
    conds = [solve("LS lightship", ls, H, L)]
    for tag, cargo, lab in (("HOM", hom, f"homogeneous {n_hom} TEU x {t_hom:.2f} t"),
                            ("LT", lt, f"light containers, full stacks: {n_lt} TEU x {t_lt:.2f} t")):
        bal = loaded_ballast(ship, hull, H, tk, rows, cargo)
        if IS_BALLAST:                              # decision (i): more ballast until IS Code 2.2 and 2.3 pass
            import sp07_gz as GZ
            from freeboard import freeboard
            T_max = freeboard(ship["L"], ship["B"], ship["D"], ship["T"], ship["C_B"], hull["h"]["CWP"])["T_max"]
            more = GZ.ballast_for_is(ship, hull, H, tk, rows, cargo, bal, T_max)[0]
            bal = more if more is not None else bal
        for s, share, w in (("D", 1.0, "dep. 100 %"), ("A", I.ARRIVAL, f"arr. {100 * I.ARRIVAL:.0f} %")):
            c = solve(f"{tag}-{s} {lab}, {w}", ls + cargo + consumable_items(ship, hull, tk, rows, share)
                      + ballast_items(tk, bal), H, L)
            c["ballast_names"] = bal
            conds.append(c)
    bd["name"] = "BAL-D ballast, dep. 100 %"; ba["name"] = f"BAL-A ballast, arr. {100 * I.ARRIVAL:.0f} %"
    bd["ballast_names"] = ba["ballast_names"] = plan
    conds += [bd, ba]
    return conds, plan


def report(ship, conds, plan, tk):
    L = ship["L"]
    Tmin, trim_max = guidance(L)
    TIP_TOP = tip_top(ship)
    print(f"STU-SP07.3 LOADING CONDITIONS, Group 8 D6 ship (L {L:.1f} m, design T {ship['T']:.2f} m); free trim, "
          f"KM at the trimmed waterline, FSC per IS Code 2008 Part B 3.3")
    print(f"  {'condition':<56} {'Delta':>7} {'T_A':>5} {'T_F':>5} {'T_mid':>5} {'trim':>6} {'KM':>6} {'KG':>6} "
          f"{'FSC':>5} {'GM':>6}")
    for c in conds:
        print(f"  {c['name']:<56} {c['W']:7.0f} {c['T_A']:5.2f} {c['T_F']:5.2f} {c['T_mid']:5.2f} {c['trim']:+6.2f} "
              f"{c['KM']:6.2f} {c['KG']:6.2f} {c['FSC']:5.2f} {c['GM']:6.2f}")
    print(f"  (trim + by the stern; GM corrected for free surface; T_A, T_F at the perpendiculars)")
    for c in conds[1:]:
        print(f"\n  {c['name']}: weights")
        groups = {}
        for i in c["items"]:
            k = i["kind"] if i["kind"] in ("lightship", "consumable", "ballast") else i["name"]
            g = groups.setdefault(k, [0.0, 0.0, 0.0, 0.0])
            g[0] += i["W"]; g[1] += i["W"] * i["x"]; g[2] += i["W"] * i["z"]; g[3] += i["FSM"]
        for k, (w, mx, mz, f) in groups.items():
            if w > 0:
                print(f"     {k:<44} {w:8.1f} t  LCG {mx / w:7.2f}  VCG {mz / w:6.2f}" + (f"  FSM {f:7.0f} t m" if f else ""))
            elif f:
                print(f"     {k:<44} {'':>8}    {'':>12}  {'':>10}  FSM {f:7.0f} t m")
    print(f"\nSTU-SP07.4 BALLAST PLAN: criteria T_A >= {T_A_MIN} m (propeller tip top {TIP_TOP:.2f} m above the keel), "
          f"guidance (MARPOL I 18.2, tankers) T_mid >= {Tmin:.2f} m and trim <= {trim_max:.2f} m, GM >= {GM0_MIN} m")
    W = sum(t["mass"] for t in tk if t["name"] in plan)
    cap = sum(t["mass"] for t in tk if t["group"] == "ballast")
    print(f"  seagoing ballast (decision g): {len(plan)} tanks full, {W:.0f} t of {cap:.0f} t capacity; empty: "
          + ", ".join(BALLAST_EMPTY))
    for c in conds[-2:]:
        print(f"   {c['name']:<26} T_A {c['T_A']:.2f} (tips immersed {c['T_A'] - TIP_TOP:+.2f} m = "
              f"{(c['T_A'] - TIP_TOP) / (I.DP_T * ship['T']):.2f} D)  T_F {c['T_F']:.2f} (T_F/L {c['T_F'] / L:.3f})  "
              f"T_mid {c['T_mid']:.2f}  trim {c['trim']:+.2f}  GM {c['GM']:.2f}")
        print("     " + ";  ".join(f"{k}: {'OK' if v else 'NOT MET'}" for k, v in c["checks"].items()))
    for c in conds[1:5]:
        if c["ballast_names"]:
            Wb = sum(t["mass"] for t in tk if t["name"] in c["ballast_names"])
            print(f"  {c['name'][:5]} GM >= {GM_LOADED:.2f} m needs {Wb:.0f} t in "
                  + ", ".join(sorted({n.rsplit(' ', 1)[0] for n in c['ballast_names']})) + " (double bottom, full)")
    print(f"  bridge visibility (SOLAS V/22.1.1): bridge forward, no deck cargo forward of it in any condition: met by "
          f"the arrangement (D8 draws the sight line)")
    print("\n  heel in port (heeling pair LOW 7 P/S, half its water moved across):")
    for c in conds[1:]:
        h = heeling_check(c, tk)
        print(f"   {c['name'][:30]:<30} corrects up to {h['heel']:.1f} deg ({h['moment']:.0f} t m); slack-pair FSM "
              f"{h['FSM_slack']:.0f} t m = {h['FSM_slack'] / c['W']:.3f} m of GM")


def main():
    ship, hull, H = TK.setup()
    rows, _ = TK.consumables(ship)
    need = {"MGO": rows[1]["volume_needed"], "HFO": rows[2]["volume_needed"], "LO": rows[3]["volume_needed"],
            "FW": rows[4]["volume_needed"], "sludge": TK.SLUDGE_TANK, "sewage": rows[8]["volume_needed"],
            "bilge": TK.BILGE_TANK}
    tk = TK.tanks(ship, hull, H, need)
    conds, plan = build(ship, hull, H, tk, rows)
    report(ship, conds, plan, tk)
    with open(os.path.join(HERE, "sp07_conditions.csv"), "w", newline="") as f:
        keys = ["name", "W", "LCG", "KG", "TCG", "FSM", "FSC", "KM", "GM_solid", "GM", "T_A", "T_F", "T_mid", "trim",
                "LCB", "MCT"]
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore"); w.writeheader(); w.writerows(conds)
    return ship, hull, H, tk, rows, conds, plan


if __name__ == "__main__":
    main()
