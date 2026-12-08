"""sp07_tanks.py : SP07.1 consumables and SP07.2 tank arrangement (Group 8, Azores Express)

G8 (7 Dec 2026). Run from this folder:  python sp07_tanks.py
Prints the consumables table (SP07.1) and the tank table (SP07.2); writes sp07_consumables.csv, sp07_tanks.csv and the
tank and capacity plan sp07_tank_plan.png next to itself.

THE SHIP is the D6 choice with the IS Code check (X_D6, decision i: sp07_d6_is.py), closed by the course program
(main.design). The consumables are the program's own
(deadweight.py on this ship): SP07 splits them per round voyage and between bunkerings and puts each in a tank.

THE TANKS are integrated from the hull of make_hull (sp07_hull.Hull: half-breadths up to the deck D), each as a region
x_a..x_f, z_a..z_b with its inner boundary:
    shell  a double-skin side tank of breadth w measured in from the shell (inner skin parallel to the shell), as the
           course Stage 4 (breadth min(w_DH, half-breadth)) and its capacity model (rows lost where the hull narrows)
    db     double bottom, each side from the centre girder (y = 0) to the shell
    centre a centreline tank of half-width c (bounded by the shell)
    peak   the whole section (fore and aft peaks)
For each tank: capacity V = moulded volume x net factor, centroid (LCG from the AP, TCG + to starboard, VCG above the
keel), and the free-surface inertia i_T = max over the filling heights of int w^3/12 dx (w = the breadth of the free
surface of one tank), FSM = rho x i_T (t m). Free surface per loading condition: IS Code 2008 Part B, section 3.3 (for
each type of consumable the pair or centre tank with the largest free-surface effect is taken slack; ballast tanks full
or empty): applied in sp07_conditions.py (stage 3).
The cargo-space ballast tanks are the course's (stage4.make_tanks: DB, LOW and HIGH pairs under and beside each hold,
same levels, net factor TANK_NET), integrated here with the real inner-hull plane instead of the course's 15-point mean.
"""
import csv
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "program"))
os.chdir(os.path.join(HERE, "..", "program"))

import numpy as np                                          # noqa: E402
import inputs as I                                          # noqa: E402
import stage4                                               # noqa: E402
from stage1 import L_AP, L_ER, L_FP                         # noqa: E402
from main import design                                     # noqa: E402
from sp07_hull import Hull                                  # noqa: E402

X_D6 = dict(s_H=0.5, add_row=0, add_tier=1, n_bunker=1, LCB=-2.0)   # D6 with h_DB = B/20 and the IS Code check (sp07_d6_is.py, decision i)
_trapz = getattr(np, "trapezoid", None) or np.trapz

# ---- SP07 inputs (G8, 7 Dec 2026). Tag: [GIVEN] brief / program, [RULE] with its source, [ASSUMED] ours -------------
NET_PEAK = 0.85        # [ASSUMED] peaks: stern tube and rudder trunk aft, bow thruster tunnel forward, framing
NET_ER = 0.95          # [ASSUMED] engine-room tanks: framing (structural tanks, close to the course TANK_NET)
Z_STEER = 8.7          # [ASSUMED] m, steering-gear flat = top of the aft peak tank (about 1.7 m above the design draught)
Z_FP_TOP = 7.0         # [ASSUMED] m, top of the fore peak tank (about the design draught); FW tanks above it
ER_WING = 3.0          # [ASSUMED] m, breadth of the engine-room wing tanks (MGO, HFO) from the shell
ER_WING_Z = (4.5, I.h_DB + 7.9)   # [ASSUMED] m, the ER wings from 4.5 m (the hull is a narrow skeg below) to 8.7 m
ER_CENTRE_C = 1.5      # [ASSUMED] m, half-width of the ER centre tanks (LO, sludge, bilge, sewage)
ER_FLOOR = 2.8         # [ASSUMED] m, top of the bilge and sewage tanks on the ER floor (tank top h_DB to 2.8 m)
RHO = dict(ballast=I.RHO_BW, HFO=I.RHO_HFO, MGO=I.RHO_GO, LO=I.RHO_LO, FW=I.RHO_FW, sludge=0.95, bilge=1.0,
           sewage=1.0, LNG=I.LNG_RHO)   # t/m3; sludge and bilge [ASSUMED]
# Sludge: MEPC.1/Circ.867 (MARPOL I Reg. 12, UI): V1 = K1 C D, K1 = 0.01 (HFO purified) / 0.005 (diesel oil),
# C = daily fuel oil consumption (t), D = days between ports where sludge goes ashore (30 if unknown).
K1_HFO, K1_MGO, D_SLUDGE = 0.01, 0.005, 7.0   # [RULE] / D: every round voyage calls Lisbon [ASSUMED]
SLUDGE_TANK = 4.0      # [ASSUMED] m3 provided (about 2 x V1; Circ.867 minimum 2 m3 with an incinerator, >= 4,000 GT)
SEWAGE_L_DAY = 70.0    # [ASSUMED] litres per person per day of black water (gravity system); MARPOL Annex IV
SEWAGE_DAYS = 3.0      # [ASSUMED] days held: the three port stays (48 h) plus the approaches; treatment plant at sea
BILGE_TANK = 10.0      # [ASSUMED] m3, bilge water holding tank (MEPC.1/Circ.642 IBTS; no figure for this size)


def setup():
    r = design(X_D6, verbose=False)
    return r["ship"], r["hull"], Hull(r["hull"])


# ==== 1. THE INTEGRATION OF ONE TANK ==================================================================================
def _b_grid(H, i0, i1, zs):
    """Half-breadths of the hull at stations i0..i1 (H.x) and heights zs: array (stations, len(zs))."""
    out = np.empty((i1 - i0, len(zs)))
    for k, z in enumerate(zs):
        j = int(np.clip(np.searchsorted(H.z, z) - 1, 0, len(H.z) - 2))
        t = (z - H.z[j]) / (H.z[j + 1] - H.z[j])
        out[:, k] = H.b[i0:i1, j] * (1 - t) + H.b[i0:i1, j + 1] * t
    return out


def region(H, xa, xf, za, zb, mode, w=0.0, c=0.0, nz=31):
    """Moulded volume and centroid of ONE tank. mode: 'shell' (breadth w in from the shell), 'db' (0..shell, one
    side), 'centre' (|y| <= c, both sides), 'peak' (the whole section). Side tanks are starboard (TCG > 0): the port one mirrors it.
    Returns dict(V, x, y, z, i_T) with i_T the largest free-surface inertia over the filling heights."""
    i0, i1 = np.searchsorted(H.x, xa), np.searchsorted(H.x, xf, side="right")
    xs = H.x[i0:i1]
    zs = np.linspace(za, zb, nz)
    b = _b_grid(H, i0, i1, zs)
    if mode == "shell":
        lo, hi = np.maximum(b - w, 0.0), b
    elif mode == "db":
        lo, hi = np.zeros_like(b), b
    elif mode == "centre":
        lo, hi = -np.minimum(b, c), np.minimum(b, c)
    elif mode == "peak":
        lo, hi = -b, b
    else:
        raise ValueError(mode)
    br = np.clip(hi - lo, 0.0, None)                        # breadth of the tank at (x, z)
    yc = np.where(br > 0, (hi + lo) / 2, 0.0)
    A = _trapz(br, zs, axis=1)                              # tank section areas
    V = _trapz(A, xs)
    if V <= 0:
        return dict(V=0.0, x=(xa + xf) / 2, y=0.0, z=(za + zb) / 2, i_T=0.0)
    i_z = _trapz(br ** 3 / 12, xs, axis=0)                  # free-surface inertia at each height
    return dict(V=V, x=_trapz(A * xs, xs) / V, y=_trapz(_trapz(br * yc, zs, axis=1), xs) / V,
                z=_trapz(_trapz(br * zs[None, :], zs, axis=1), xs) / V, i_T=float(i_z[1:-1].max()))


def sized(H, target, fixed, moving_to, za, zb, mode, **kw):
    """The tank from x = fixed towards x = moving_to whose moulded volume x net is the target (bisection).
    Returns (region dict, x_a, x_f)."""
    net = kw.pop("net", 1.0)
    lo, hi = 0.0, 1.0
    full = region(H, *sorted((fixed, moving_to)), za, zb, mode, **kw)
    if full["V"] * net < target:
        raise ValueError(f"not enough room for {target:.1f} m3 (only {full['V'] * net:.1f} m3)")
    for _ in range(40):
        m = (lo + hi) / 2
        xm = fixed + m * (moving_to - fixed)
        r = region(H, *sorted((fixed, xm)), za, zb, mode, **kw)
        lo, hi = (m, hi) if r["V"] * net < target else (lo, m)
    xm = fixed + hi * (moving_to - fixed)
    xa, xf = sorted((fixed, xm))
    return region(H, xa, xf, za, zb, mode, **kw), xa, xf


# ==== 2. SP07.1 THE CONSUMABLES =======================================================================================
def consumables(ship):
    """Per round voyage, between bunkerings (N round voyages) and on board, t; with their sources. The program's own
    deadweight items on this ship (deadweight.py), split by the fuel on board VOB = N + FUEL_RESERVE round voyages."""
    vob, N = ship["vob"], ship["n_bunker"]
    it = ship["stores_items"]
    sea_d = I.SEA_MARGIN * I.ROUND_NM / I.V_OP / 24                       # days at sea per round voyage
    heel = I.LNG_HEEL * ship["tank_m3"] * I.LNG_RHO                        # LNG heel always kept in the tank
    rows = []

    def add(name, per_voy, on_board, arrival, rho, src, fixed=False):
        rows.append(dict(item=name, per_voyage=per_voy, between_bunkerings=per_voy * N if not fixed else on_board,
                         reserve=on_board - per_voy * N if not fixed else 0.0, departure=on_board, arrival=arrival,
                         rho=rho, volume_needed=on_board / rho * (1 + I.TANK_ALLOW) if rho else 0.0, source=src))

    lng = ship["lng"]
    add("LNG (main engine gas mode + bow thruster)", lng / vob, lng, I.ARRIVAL * lng, I.LNG_RHO,
        f"deadweight.py: SFOC_LNG {I.SFOC_LNG} g/kWh x (P + PTO) x sea h; on board {vob} voyages "
        f"(N {N} + reserve {I.FUEL_RESERVE}); + heel {heel:.1f} t kept in the tank (LNG_HEEL {I.LNG_HEEL}) [GIVEN program]")
    go = ship["gas_oil"]
    add("MGO (pilot fuel + gensets)", go / vob, go, I.ARRIVAL * go, I.RHO_GO,
        f"deadweight.py: pilot {I.PILOT} g/kWh + gensets in port and manoeuvring; {vob} voyages [GIVEN program]")
    add("HFO back-up (ULSFO, diesel mode)", ship["hfo"], ship["hfo"], ship["hfo"], I.RHO_HFO,
        f"one round voyage in diesel mode, carried full, not burnt (Key decisions, Reserves) [ASSUMED]", fixed=True)
    lo = it["lubricants"]
    add("Lubricating oil", lo / vob, lo, I.ARRIVAL * lo, I.RHO_LO,
        f"LUB_SHARE {I.LUB_SHARE} of the fuel (Papanikolaou 2.15.7: 3-5 %) [ASSUMED program]")
    fw = it["fresh_water"]
    add("Fresh water", fw / vob, fw, I.ARRIVAL * fw, I.RHO_FW,
        f"{I.FW_T_DAY} t/person/day x {I.CREW} persons x {vob * I.ROUND_DAYS:.1f} days (Lecture 3.1) [GIVEN program]")
    pr = it["provisions"]
    add("Provisions", pr / vob, pr, I.ARRIVAL * pr, None,
        f"{I.PROV_T_DAY} t/person/day x {I.CREW} x {vob * I.ROUND_DAYS:.1f} days [GIVEN program]")
    add("Crew and effects", it["crew"], it["crew"], it["crew"], None,
        f"{I.CREW_T} t/person x {I.CREW} [GIVEN program]", fixed=True)
    # waste: empty at departure (landed at Lisbon), generated over one round voyage at arrival
    C_hfo = ship["hfo"] / sea_d                                             # t/day, diesel mode (worst case)
    C_mgo = go / vob / I.ROUND_DAYS
    v1 = max(K1_HFO * C_hfo, K1_MGO * C_mgo) * D_SLUDGE
    rows.append(dict(item="Sludge (oil residue)", per_voyage=v1 * RHO["sludge"], between_bunkerings=v1 * RHO["sludge"],
                     reserve=0.0, departure=0.0, arrival=v1 * RHO["sludge"], rho=RHO["sludge"], volume_needed=v1,
                     source=f"MEPC.1/Circ.867: V1 = K1 C D = {K1_HFO} x {C_hfo:.1f} t/d (diesel mode) x {D_SLUDGE:.0f} d"
                            f" = {v1:.2f} m3; tank {SLUDGE_TANK} m3 [RULE + ASSUMED]"))
    sew = I.CREW * SEWAGE_L_DAY / 1000 * SEWAGE_DAYS
    rows.append(dict(item="Sewage (black water)", per_voyage=sew, between_bunkerings=sew, reserve=0.0, departure=0.0,
                     arrival=sew, rho=RHO["sewage"], volume_needed=sew * 1.25,
                     source=f"{I.CREW} x {SEWAGE_L_DAY:.0f} L/day x {SEWAGE_DAYS:.0f} days held (port stays); "
                            f"treatment plant at sea (MARPOL IV Reg. 11) [ASSUMED]"))
    rows.append(dict(item="Bilge water", per_voyage=BILGE_TANK / 2, between_bunkerings=BILGE_TANK / 2, reserve=0.0,
                     departure=0.0, arrival=BILGE_TANK / 2, rho=RHO["bilge"], volume_needed=BILGE_TANK,
                     source="holding tank (MEPC.1/Circ.642 IBTS), half full at arrival [ASSUMED]"))
    return rows, dict(heel=heel, sea_days=sea_d, sludge_V1=v1)


# ==== 3. SP07.2 THE TANKS =============================================================================================
def tanks(ship, hull, H, need):
    """The tank list. need: {group: volume needed, m3} from consumables(). Returns a list of tank dicts
    (name, group, side, V capacity, rho, mass full, x, y, z, i_T, FSM, xa, xf, za, zb)."""
    L, B, D = ship["L"], ship["B"], ship["D"]
    x_er_a, x_er_f = L_AP(L), L_AP(L) + L_ER(L)                 # engine room 4.0 .. 21.6 m
    x_coll = L - L_FP(L)                                        # collision bulkhead (aft end of the fore peak)
    out = []

    def put(name, group, side, r, net, xa, xf, za, zb, mode, w=0.0, c=0.0):
        V = r["V"] * net
        rho = RHO[group]
        y = r["y"] if side != "P" else -r["y"]
        out.append(dict(name=name, group=group, side=side, V=V, rho=rho, mass=V * rho, x=r["x"], y=y, z=r["z"],
                        i_T=r["i_T"], FSM=rho * r["i_T"], xa=xa, xf=xf, za=za, zb=zb, mode=mode, w=w, c=c))

    # cargo space: the course pairs (stage4.make_tanks), same levels and order, integrated on the real hull
    x0 = L_AP(L) + L_ER(L)
    n_hold = ship["n_B"] // 2
    z_mid = (I.h_DB + D) / 2
    for course_t in stage4.make_tanks(ship, hull):
        kind, k = course_t["name"].split()
        k = n_hold - int(k)                                     # course numbering: hold 1 is the foremost
        xa, xf = x0 + I.bay * 2 * k, x0 + I.bay * 2 * (k + 1)
        za, zb = {"DB": (0.0, I.h_DB), "LOW": (I.h_DB, z_mid), "HIGH": (z_mid, D)}[kind]
        r = region(H, xa, xf, za, zb, "db" if kind == "DB" else "shell", w=I.w_DH)
        for s in "PS":
            put(f"{course_t['name']} {s}", "ballast", s, r, I.TANK_NET, xa, xf, za, zb,
                "db" if kind == "DB" else "shell", w=I.w_DH)
    # aft peak: above the propeller, up to the steering-gear flat; fore peak: up to Z_FP_TOP
    xa = float(H.x.min())
    put("AP", "ballast", "C", region(H, xa, x_er_a, 0.0, Z_STEER, "peak"), NET_PEAK, xa, x_er_a, 0.0, Z_STEER,
        "peak")
    xf = float(H.x.max())
    put("FP", "ballast", "C", region(H, x_coll, xf, 0.0, Z_FP_TOP, "peak"), NET_PEAK, x_coll, xf, 0.0, Z_FP_TOP,
        "peak")
    # fresh water: P/S above the fore peak, under the accommodation (forward bridge), sized from the collision bhd
    r, xa_, xf_ = sized(H, need["FW"] / 2, x_coll, xf, Z_FP_TOP, D, "db", net=NET_ER)
    for s in "PS":
        put(f"FW {s}", "FW", s, r, NET_ER, xa_, xf_, Z_FP_TOP, D, "db")
    # engine-room wings, from the forward ER bulkhead aft: MGO, then HFO back-up (MARPOL I Reg. 12A does not apply:
    # aggregate oil fuel capacity < 600 m3)
    za, zb = ER_WING_Z
    x_next = x_er_f
    for group, label in (("MGO", "MGO"), ("HFO", "HFO back-up")):
        r, xa_, xf_ = sized(H, need[group] / 2, x_next, x_er_a, za, zb, "shell", w=ER_WING, net=NET_ER)
        for s in "PS":
            put(f"{label} {s}", group, s, r, NET_ER, xa_, xf_, za, zb, "shell", w=ER_WING)
        x_next = xa_
    # engine room, centre: LO and sludge in the double bottom from the forward ER bulkhead aft (the skeg holds only
    # about 25 m3 below the tank top); bilge and sewage on the ER floor aft of the main engine, from the aft ER bulkhead
    x_next = x_er_f
    for group, label in (("LO", "LO storage"), ("sludge", "Sludge")):
        r, xa_, xf_ = sized(H, need[group], x_next, x_er_a, 0.0, I.h_DB, "centre", c=ER_CENTRE_C, net=NET_ER)
        put(label, group, "C", r, NET_ER, xa_, xf_, 0.0, I.h_DB, "centre", c=ER_CENTRE_C)
        x_next = xa_
    x_next = x_er_a + 2.0
    for group, label in (("bilge", "Bilge water"), ("sewage", "Sewage holding")):
        r, xa_, xf_ = sized(H, need[group], x_next, x_er_f, I.h_DB, ER_FLOOR, "centre", c=ER_CENTRE_C, net=NET_ER)
        put(label, group, "C", r, NET_ER, xa_, xf_, I.h_DB, ER_FLOOR, "centre", c=ER_CENTRE_C)
        x_next = xf_
    # the LNG tank on deck (Type C, horizontal cylinder athwartships, lng_tank.py): free surface of a cylinder of length
    # tank_len across the ship and diameter tank_D: largest at half filling, chord = D, i_T = D x len^3 / 12
    xs = stage4.positions(ship, hull)["tank"]
    out.append(dict(name="LNG Type C", group="LNG", side="C", V=ship["tank_m3"] * I.LNG_FILL, rho=I.LNG_RHO,
                    mass=ship["tank_m3"] * I.LNG_FILL * I.LNG_RHO, x=xs, y=0.0, z=ship["tank_z"],
                    i_T=ship["tank_D"] * ship["tank_len"] ** 3 / 12,
                    FSM=I.LNG_RHO * ship["tank_D"] * ship["tank_len"] ** 3 / 12,
                    xa=xs - ship["tank_D"] / 2, xf=xs + ship["tank_D"] / 2,
                    za=ship["tank_z"] - ship["tank_D"] / 2, zb=ship["tank_z"] + ship["tank_D"] / 2, mode="LNG",
                    w=0.0, c=0.0))
    return out


# ==== 4. OUTPUT =======================================================================================================
def _extent(H, t, ys=None, z=None, nz=40):
    """Where tank t is: a mask on (x, z) for the profile (ys None) or on (x, y) at the height z for the plan."""
    i0 = np.searchsorted(H.x, t["xa"]); i1 = max(np.searchsorted(H.x, t["xf"], side="right"), i0 + 2)
    xs = H.x[i0:i1]
    zs = np.linspace(t["za"], t["zb"], nz) if ys is None else np.array([z])
    b = _b_grid(H, i0, i1, zs)
    lo = {"shell": np.maximum(b - t["w"], 0.0), "db": np.zeros_like(b), "centre": -np.minimum(b, t["c"]),
          "peak": -b}[t["mode"]]
    hi = {"shell": b, "db": b, "centre": np.minimum(b, t["c"]), "peak": b}[t["mode"]]
    if ys is None:
        return xs, zs, (hi - lo > 0.02)
    yy = ys[None, :]
    sgn = -1 if t["side"] == "P" else 1
    if t["mode"] in ("shell", "db"):
        m = (sgn * yy >= lo[:, :1]) & (sgn * yy <= hi[:, :1]) & (hi[:, :1] - lo[:, :1] > 0.02)
    else:
        m = (yy >= lo[:, :1]) & (yy <= hi[:, :1]) & (hi[:, :1] - lo[:, :1] > 0.02)
    return xs, ys, m


def plan_png(ship, H, tk, path):
    """Tank and capacity plan (STU-SP07.2): profile of the starboard and centre tanks, and a plan with the port half at
    the double-bottom level (z 0.4 m) and the starboard half at z 7.5 m; each tank drawn where it really is."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch, Rectangle
    col = dict(ballast="#8fbcdb", HFO="#6e2c00", MGO="#e67e22", LO="#f1c40f", FW="#27ae60", sludge="#566573",
               bilge="#aab7b8", sewage="#8e44ad", LNG="#e74c3c")
    L, B, D = ship["L"], ship["B"], ship["D"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(17, 8.6), constrained_layout=True,
                                 gridspec_kw=dict(height_ratios=[1.05, 1]))
    # ---- profile
    wet = H.b > 0.02
    zlow = np.array([H.z[np.argmax(w)] if w.any() else np.nan for w in wet])
    a1.fill_between(H.x, zlow, D, color="#f4f6f7", zorder=0)
    a1.plot(H.x, zlow, "k-", lw=0.9); a1.plot(H.x, np.where(np.isnan(zlow), np.nan, D), "k-", lw=0.9)
    a1.axhline(ship["T"], color="b", ls=":", lw=0.8)
    a1.text(H.x.max() + 0.5, ship["T"], f"T {ship['T']:.2f}", va="center", fontsize=7, color="b")
    for t in tk:
        if t["side"] == "P":
            continue
        if t["mode"] == "LNG":
            a1.add_patch(Rectangle((t["xa"], t["za"]), t["xf"] - t["xa"], t["zb"] - t["za"], fc=col["LNG"],
                                   ec="k", lw=0.5))
        else:
            xs, zs, m = _extent(H, t)
            a1.contourf(xs, zs, m.T.astype(float), levels=[0.5, 1.5], colors=[col[t["group"]]])
            a1.contour(xs, zs, m.T.astype(float), levels=[0.5], colors="k", linewidths=0.35)
        lab = t["name"].replace(" S", "")
        if t["group"] == "ballast" and lab.split()[0] in ("DB", "LOW", "HIGH") and int(lab.split()[1]) % 2 == 0:
            continue
        small = t["xf"] - t["xa"] < 8
        a1.text(t["x"], t["z"], lab, ha="center", va="center", fontsize=5.5, rotation=90 if small else 0)
    for xb, name in ((L_AP(L), "AP bhd"), (L_AP(L) + L_ER(L), "ER fwd bhd"), (L - L_FP(L), "collision bhd")):
        a1.axvline(xb, color="k", lw=1.1)
        a1.text(xb, ship["tank_z"] + ship["tank_D"] / 2 + 0.6, name, ha="center", fontsize=6.5)
    a1.set_xlim(H.x.min() - 2, H.x.max() + 3); a1.set_ylim(-0.5, ship["tank_z"] + ship["tank_D"] / 2 + 2)
    a1.set_aspect("equal")
    a1.set_title(f"Group 8 Azores Express: tank and capacity plan (STU-SP07.2).  Profile: starboard and centre tanks. "
                 f"L {L:.1f} m, B {B:.2f} m, D {D:.2f} m", fontsize=10)
    a1.set_xlabel("x from the AP, m"); a1.set_ylabel("z above the keel, m")
    # ---- plan
    ys = np.linspace(-B / 2 - 0.2, B / 2 + 0.2, 241)
    for zz, half in ((0.4, "P"), (7.5, "S")):
        j = int(np.searchsorted(H.z, zz))
        sgn = -1 if half == "P" else 1
        a2.plot(H.x, sgn * H.b[:, j], "k-", lw=0.9)
    a2.plot(H.x, H.b[:, -1], "k--", lw=0.5); a2.plot(H.x, -H.b[:, -1], "k--", lw=0.5)
    for t in tk:
        if t["mode"] == "LNG":
            a2.add_patch(Rectangle((t["xa"], -ship["tank_len"] / 2), t["xf"] - t["xa"], ship["tank_len"],
                                   fc="none", ec=col["LNG"], lw=1.2, ls="--"))
            a2.text(t["x"], -ship["tank_len"] / 2 - 0.9, "LNG tank on deck", ha="center", fontsize=6,
                    color=col["LNG"])
            continue
        for zz, half in ((0.4, "P"), (7.5, "S")):
            if not t["za"] <= zz <= t["zb"] or (t["side"] not in ("C", half)):
                continue
            xs, yv, m = _extent(H, t, ys=ys, z=zz)
            m = m & ((yv[None, :] <= 0) if half == "P" else (yv[None, :] >= 0))
            if not m.any():
                continue
            a2.contourf(xs, yv, m.T.astype(float), levels=[0.5, 1.5], colors=[col[t["group"]]])
            a2.contour(xs, yv, m.T.astype(float), levels=[0.5], colors="k", linewidths=0.35)
    for xb in (L_AP(L), L_AP(L) + L_ER(L), L - L_FP(L)):
        a2.axvline(xb, color="k", lw=1.1)
    a2.axhline(0, color="k", lw=0.5, ls="-.")
    a2.text(H.x.min(), -B / 2 - 2.2, "port half: section at z 0.4 m (double bottom, ER centre tanks, bulb)", fontsize=7)
    a2.text(H.x.min(), B / 2 + 1.0, "starboard half: section at z 7.5 m (HIGH wings, ER wings MGO / HFO, aft peak, FW)",
            fontsize=7)
    a2.set_xlim(H.x.min() - 2, H.x.max() + 3); a2.set_ylim(-B / 2 - 3, B / 2 + 2.5); a2.set_aspect("equal")
    a2.set_xlabel("x from the AP, m"); a2.set_ylabel("y, m (+ starboard)")
    a2.legend(handles=[Patch(fc=c, ec="k", label=g) for g, c in col.items()], ncol=9, fontsize=7,
              loc="upper center", bbox_to_anchor=(0.5, -0.17))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    ship, hull, H = setup()
    rows, extra = consumables(ship)
    need = {"MGO": rows[1]["volume_needed"], "HFO": rows[2]["volume_needed"], "LO": rows[3]["volume_needed"],
            "FW": rows[4]["volume_needed"], "sludge": SLUDGE_TANK, "sewage": rows[8]["volume_needed"],
            "bilge": BILGE_TANK}
    tk = tanks(ship, hull, H, need)

    print("STU-SP07.1 CONSUMABLES (t), Group 8 D6 ship; N = %d round voyages between LNG bunkerings, "
          "fuel on board %.1f voyages, %.2f days at sea per voyage" % (ship["n_bunker"], ship["vob"], extra["sea_days"]))
    print(f"  {'item':<42} {'/voyage':>8} {'N voy.':>8} {'reserve':>8} {'depart.':>8} {'arrival':>8} {'m3 need':>8}")
    for r in rows:
        print(f"  {r['item']:<42} {r['per_voyage']:8.1f} {r['between_bunkerings']:8.1f} {r['reserve']:8.1f} "
              f"{r['departure']:8.1f} {r['arrival']:8.1f} {r['volume_needed']:8.1f}")
    print("  sources: " + "\n           ".join(f"{r['item']}: {r['source']}" for r in rows))

    print("\nSTU-SP07.2 TANKS (capacity at the net factor; x from the AP, y + starboard, z above the keel)")
    print(f"  {'tank':<16} {'group':<8} {'V m3':>7} {'mass t':>7} {'LCG':>7} {'TCG':>6} {'VCG':>6} {'i_T m4':>8} "
          f"{'FSM tm':>8}   extent x / z")
    for t in tk:
        print(f"  {t['name']:<16} {t['group']:<8} {t['V']:7.1f} {t['mass']:7.1f} {t['x']:7.2f} {t['y']:6.2f} "
              f"{t['z']:6.2f} {t['i_T']:8.1f} {t['FSM']:8.1f}   {t['xa']:.1f}-{t['xf']:.1f} / {t['za']:.1f}-{t['zb']:.1f}")
    tot = {}
    for t in tk:
        g = tot.setdefault(t["group"], [0.0, 0.0])
        g[0] += t["V"]; g[1] += t["mass"]
    print("  totals: " + ";  ".join(f"{g} {v[0]:.0f} m3 / {v[1]:.0f} t" for g, v in tot.items()))
    course = sum(t["mass"] for t in stage4.make_tanks(ship, hull))
    cargo_bal = sum(t["mass"] for t in tk if t["group"] == "ballast" and t["name"][:2] in ("DB", "LO", "HI"))
    print(f"  check: cargo-space ballast {cargo_bal:.0f} t here vs {course:.0f} t course Stage 4 "
          f"({100 * (cargo_bal / course - 1):+.1f} %: integrated on the hull vs the course's 15-point mean breadth)")
    for g, need_v in need.items():
        have = tot[g][0]
        print(f"  check: {g:<7} capacity {have:7.1f} m3 vs needed {need_v:7.1f} m3  {'OK' if have >= need_v - 0.05 else 'SHORT'}")

    with open(os.path.join(HERE, "sp07_consumables.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    with open(os.path.join(HERE, "sp07_tanks.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(tk[0].keys())); w.writeheader(); w.writerows(tk)
    plan_png(ship, H, tk, os.path.join(HERE, "sp07_tank_plan.png"))
    print("\nwrote sp07_consumables.csv, sp07_tanks.csv, sp07_tank_plan.png")
    return ship, hull, H, rows, tk


if __name__ == "__main__":
    main()
