"""sp07_bwm.py : SP07.7 Ballast Water Management Convention, D-2: treatment system and ballast pump capacity (Group 8)

G8 (7 Dec 2026). Run from this folder:  python sp07_bwm.py

APPLICABILITY (Key decisions, decision e, 7 Dec 2026): a Portuguese-flag ship on Lisbon - Ponta Delgada - Praia da
Vitoria only is likely outside the BWM Convention (Art. 3.2(b)/(d): ships of a Party operating only in waters under
its jurisdiction, or in them and on the high seas, unless the Party decides otherwise; a flag dispensation letter).
A D-2 system is fitted anyway so that the ship can trade, dry-dock or be sold abroad: filter + UV (no active substances,
no hydrogen off-gas near the LNG hazardous zones). D-2 standard (Reg. D-2): < 10 viable organisms per m3 >= 50 um,
< 10 per mL 10-50 um; Vibrio cholerae < 1 cfu / 100 mL, E. coli < 250 cfu / 100 mL, intestinal Enterococci
< 100 cfu / 100 mL. A UV system treats at uptake and again at discharge: the BWMS is rated at the pump flow.

PUMP CAPACITY: the ballast that must move in one port stay, over the time the stay allows for it:
    service  the light-container condition needs 1,005 t in DB 4-8 (SP07.3); the largest service change is taking or
             discharging it in the shortest stay (Praia da Vitoria)
    design   the seagoing ballast (SP07.4, 7,522 t) discharged while loading at Lisbon after a repositioning voyage
    Q = V / (share of the stay x stay), V = t / RHO_BW. Share of the stay for ballasting: [ASSUMED] 0.6 (the rest is
    mooring, the first and last moves, and the stripping of the tanks). Two pumps (redundancy), each Q / 2, rounded up
    to 50 m3/h. The port stays are the program's (T_PORT, voyage model).
UV power: [ASSUMED] 0.10 kW per m3/h of rated flow (lamps + filter backflush; typical maker range 0.05-0.12): To be checked
against a maker's data sheet; it adds to the port electric load of D3.3 (gensets).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "program"))
os.chdir(os.path.join(HERE, "..", "program"))

import inputs as I                                          # noqa: E402
import sp07_tanks as TK                                     # noqa: E402
import sp07_conditions as C                                 # noqa: E402

SHARE = 0.6                  # [ASSUMED] share of the port stay available for ballasting
KW_PER_M3H = 0.10            # [ASSUMED] UV BWMS power per m3/h
N_PUMPS = 2


def main():
    ship, hull, H = TK.setup()
    rows, _ = TK.consumables(ship)
    need = {"MGO": rows[1]["volume_needed"], "HFO": rows[2]["volume_needed"], "LO": rows[3]["volume_needed"],
            "FW": rows[4]["volume_needed"], "sludge": TK.SLUDGE_TANK, "sewage": rows[8]["volume_needed"],
            "bilge": TK.BILGE_TANK}
    tk = TK.tanks(ship, hull, H, need)
    conds, plan = C.build(ship, hull, H, tk, rows)
    lt = next(c for c in conds if c["name"].startswith("LT-D"))
    W_service = sum(t["mass"] for t in tk if t["name"] in lt["ballast_names"])
    W_design = sum(t["mass"] for t in tk if t["name"] in plan)
    cap = sum(t["mass"] for t in tk if t["group"] == "ballast")
    ports = list(zip(I.PORTS, I.T_PORT))
    p_min = min(ports, key=lambda p: p[1])
    lis = ports[0]
    print("STU-SP07.7 BALLAST WATER: BWM Convention D-2, treatment system and pump capacity")
    print(f"  ballast tanks: {cap:,.0f} t ({cap / I.RHO_BW:,.0f} m3) in {sum(1 for t in tk if t['group'] == 'ballast')} "
          f"tanks; port stays (voyage model): " + ", ".join(f"{p} {h:.1f} h" for p, h in ports))
    cases = [("service: LT condition DB ballast, shortest stay", W_service, p_min),
             ("design: seagoing ballast out while loading at Lisbon", W_design, lis)]
    Qs = []
    for lab, W, (port, h) in cases:
        V = W / I.RHO_BW
        Q = V / (SHARE * h)
        Qs.append(Q)
        print(f"  {lab:<54} {W:6,.0f} t = {V:6,.0f} m3 in {SHARE:.0%} of {h:.1f} h ({port}) -> {Q:5.0f} m3/h")
    Q = max(Qs)
    per = 50 * math.ceil(Q / N_PUMPS / 50)
    print(f"  PUMPS: {N_PUMPS} x {per} m3/h (total {N_PUMPS * per} m3/h); one pump alone moves the service case in "
          f"{W_service / I.RHO_BW / per:.1f} h")
    print(f"  BWMS: filter + UV, rated {N_PUMPS * per} m3/h (treats at uptake and at discharge); power about "
          f"{KW_PER_M3H * N_PUMPS * per:.0f} kW (ASSUMED {KW_PER_M3H} kW per m3/h, to be checked with a maker) in port, "
          f"on the gensets (4 x 900 kW)")
    print(f"  full exchange of all {cap:,.0f} t with both pumps: {cap / I.RHO_BW / (N_PUMPS * per):.1f} h")
    print("  APPLICABILITY: likely outside the Convention (Art. 3.2(b)/(d), flag dispensation); D-2 system fitted for "
          "trade, dry-docking and resale abroad (decision e)")
    return dict(Q=Q, pump=per, W_service=W_service, W_design=W_design)


if __name__ == "__main__":
    main()
