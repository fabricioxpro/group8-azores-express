"""
STU-D1.1 / gf2 - Great-circle (haversine) baseline distances for the Azores Express routes.
Group 8, PNSO 2026. Colab-friendly: no packages beyond the standard library.

Method: haversine formula on a sphere of radius R = 3440.065 nm (mean Earth radius 6371.0 km / 1.852).
    d = 2 R asin( sqrt( sin^2(dphi/2) + cos(phi1) cos(phi2) sin^2(dlambda/2) ) )
Limitations: shortest path on a sphere, measured berth to berth in a straight line. Ignores port
approaches, headlands, traffic separation schemes and weather routeing, so it is a LOWER BOUND
for the sailed distance. A routing factor (gf2, next step) converts it to a sailed distance.
"""
from math import radians, sin, cos, asin, sqrt

R_NM = 6371.0 / 1.852  # mean Earth radius in nautical miles (~3440.1 nm)

# Port coordinates (decimal degrees, N positive, E positive). Tag: To be checked.
PORTS = {
    "Lisbon (Alcantara terminal)":   (38.7036,  -9.1706),   # approx. terminal position, map reading
    "Ponta Delgada (commercial quay)": (37.7370, -25.6604), # Seabay port database PTPDL
    "Praia da Vitoria (port)":       (38.7114, -27.0522),   # Azores Cruise: 38 42'41"N, 27 03'08"W
    "Leixoes (container terminal)":  (41.1833,  -8.7033),   # approx. terminal position, map reading
}

def haversine_nm(p1, p2):
    (lat1, lon1), (lat2, lon2) = p1, p2
    phi1, phi2 = radians(lat1), radians(lat2)
    dphi, dlam = radians(lat2 - lat1), radians(lon2 - lon1)
    a = sin(dphi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(dlam / 2) ** 2
    return 2 * R_NM * asin(sqrt(a))

ROUTES = {
    "Main route (R5)": ["Lisbon (Alcantara terminal)", "Ponta Delgada (commercial quay)",
                        "Praia da Vitoria (port)", "Lisbon (Alcantara terminal)"],
    "Alternative route (R6)": ["Leixoes (container terminal)", "Praia da Vitoria (port)",
                               "Ponta Delgada (commercial quay)", "Leixoes (container terminal)"],
}

WEEK_H = 168.0
SPEEDS_KN = [18.0, 18.5, 19.0]

# ---------------------------------------------------------------------------
# Step 2 (gf2): routed estimate = great-circle legs between waypoints that a ship
# must actually pass: river/harbour approaches and the ends of islands lying across
# the great-circle line. Waypoints are approximate chart readings (To be checked).
# ---------------------------------------------------------------------------
WP = {
    "Lisbon berth":          (38.7036,  -9.1706),
    "Tagus, off Belem":      (38.6900,  -9.2100),
    "Tagus bar (Bugio)":     (38.6550,  -9.3000),
    "Tagus fairway":         (38.6200,  -9.4000),
    "SE of Sao Miguel":      (37.7000, -25.1500),  # clears the east end of Sao Miguel
    "PDL pilot station":     (37.7230, -25.6400),  # 1 nm at 135 deg from breakwater head (Edital 813/2017)
    "PDL berth":             (37.7370, -25.6604),
    "W of Sao Miguel":       (37.8300, -25.9000),  # rounds Ponta da Ferraria
    "Praia approach":        (38.7100, -27.0200),  # bay entrance, east of the port
    "Praia berth":           (38.7114, -27.0522),
}

ROUTED_LEGS = {
    "Lisbon -> Ponta Delgada": ["Lisbon berth", "Tagus, off Belem", "Tagus bar (Bugio)", "Tagus fairway",
                                "SE of Sao Miguel", "PDL pilot station", "PDL berth"],
    "Ponta Delgada -> Praia da Vitoria": ["PDL berth", "PDL pilot station", "W of Sao Miguel",
                                          "Praia approach", "Praia berth"],
    "Praia da Vitoria -> Lisbon": ["Praia berth", "Praia approach", "Tagus fairway", "Tagus bar (Bugio)",
                                   "Tagus, off Belem", "Lisbon berth"],
}

def path_nm(names):
    return sum(haversine_nm(WP[a], WP[b]) for a, b in zip(names[:-1], names[1:]))

if __name__ == "__main__":
    for name, ports in ROUTES.items():
        print(f"\n{name}")
        total = 0.0
        for a, b in zip(ports[:-1], ports[1:]):
            d = haversine_nm(PORTS[a], PORTS[b])
            total += d
            print(f"  {a:33s} -> {b:33s} {d:7.1f} nm")
        print(f"  {'Round voyage':71s} {total:7.1f} nm")
        for v in SPEEDS_KN:
            t_sea = total / v
            print(f"    at {v:4.1f} kn: sea time {t_sea:5.1f} h, left for ports {WEEK_H - t_sea:5.1f} h")

    print("\nMain route, routed estimate (waypoints)")
    gc_tot = rt_tot = 0.0
    for leg, names in ROUTED_LEGS.items():
        gc = haversine_nm(WP[names[0]], WP[names[-1]])
        rt = path_nm(names)
        gc_tot += gc; rt_tot += rt
        print(f"  {leg:36s} great-circle {gc:6.1f} nm  routed {rt:6.1f} nm  factor {rt/gc:5.3f}")
    print(f"  {'Round voyage':36s} great-circle {gc_tot:6.1f} nm  routed {rt_tot:6.1f} nm  factor {rt_tot/gc_tot:5.3f}")
    for v in SPEEDS_KN:
        t_sea = rt_tot / v
        print(f"    at {v:4.1f} kn: sea time {t_sea:5.1f} h, left for ports {WEEK_H - t_sea:5.1f} h")
