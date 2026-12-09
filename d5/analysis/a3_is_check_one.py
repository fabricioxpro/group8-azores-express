"""a3: one ship, IS Code 2.2 + 2.3 in every SP07 condition, then the exact ballast search (pair by pair) for HOM and LT.

    python a3_is_check_one.py 0.5,0,1,1,-2            corrected ship (h_DB = B/20)
    python a3_is_check_one.py 0.322,1,0,2,-4 --old    first D6 ship (h_DB 0.8 m): fails even at T_max
"""
import sys
import _setup as S
import sp07_conditions as C, sp07_gz as GZ

x = S.parse_x(sys.argv[1]) if len(sys.argv) > 1 else S.NEW_X
S.set_double_bottom("--old" not in sys.argv)
C.IS_BALLAST = False                      # show the conditions with the GM 0.30 m ballast only, then search
d = S.quiet(S.design, x); ship, hull = d["ship"], d["hull"]
H, tk, rows, T_max = S.quiet(S.build_conditions, ship, hull)
print(f"x {x}: L {ship['L']:.1f} B {ship['B']:.2f} D {ship['D']:.2f} T {float(ship['T']):.2f} m, tiers {ship['n_T']} + {ship['n_TD']}, "
      f"h_DB {S.I.h_DB:.2f} m, T_max {T_max:.2f} m")
conds, plan = S.quiet(C.build, ship, hull, H, tk, rows)
for c in conds[1:]:
    GZ.print_one(c, GZ.assess(ship, hull, H, c, deck_cargo=True))
print("\nBALLAST SEARCH (full double-bottom pairs from midship, then LOW wing pairs, up to T_max)")
for mode in ("hom", "light"):
    cargo = C.containers(ship, hull, mode)[0]
    start = S.quiet(C.loaded_ballast, ship, hull, H, tk, rows, cargo)
    names, cs, asx, log = GZ.ballast_for_is(ship, hull, H, tk, rows, cargo, start, T_max)
    for p, Wb, cc, aa in log:
        print(f"  {mode:5s} +{str(p):8s} {Wb:6.0f} t  T_mid {max(q['T_mid'] for q in cc):.2f} m  GM {min(q['GM'] for q in cc):.2f} m  pass {[a['ok'] for a in aa]}")
    print(f"  {mode}: {'PASS with ' + str(round(log[-1][1])) + ' t' if names else 'NO PASS up to T_max'}")
