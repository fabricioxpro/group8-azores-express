"""sp07_check_hull.py : checks of sp07_hull.py against the course program (Group 8, STU-SP07, stage 1).
Run from this folder:  python sp07_check_hull.py      (prints the checks and PASS / FAIL for each)

1. Upright, even keel: V, LCB, KB, BM, AWP, LCF, BM_L against make_hull.hydrostatics at T and at the ballast draught.
2. The heeled integration at 0.01 deg against the upright one (same waterline): V, LCB, KB equal.
3. Small angles: GZ / sin(phi) -> GM = KM - KG (KM of the same waterline) at 1 deg; the wall-sided formula of the course
   (stage4.gz_wall) up to 10 deg.
4. Equilibrium: the departure condition of the course Stage 4 (W, LCG): T_A, T_F against stage4.trim (course: even-keel
   hydrostatics + MCT; ours: free trim, exact). Expected close, not equal.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "program"))
os.chdir(os.path.join(HERE, "..", "program"))

import numpy as np                                     # noqa: E402
import stage4                                          # noqa: E402
from main import design                                # noqa: E402
from make_hull import hydrostatics                     # noqa: E402
from sp07_hull import Hull, RHO_DISP                   # noqa: E402

X_D6 = dict(s_H=0.5, add_row=0, add_tier=1, n_bunker=1, LCB=-2.0)   # D6 with h_DB = B/20 and the IS Code check (sp07_d6_is.py, decision i)
fails = []


def check(name, ours, ref, tol, unit=""):
    ok = abs(ours - ref) <= tol
    print(f"  {name:<34} ours {ours:12.4f}  course {ref:12.4f}  diff {ours - ref:+10.4f} {unit:<4} "
          f"(tol {tol}) {'PASS' if ok else 'FAIL'}")
    if not ok:
        fails.append(name)


r = design(X_D6, verbose=False)
ship, hull, s4 = r["ship"], r["hull"], r["s4"]
H = Hull(hull)
L = ship["L"]
print(f"Ship: L {L:.2f}  B {ship['B']:.3f}  D {ship['D']:.3f}  T {ship['T']:.3f} m;  hull stations {len(H.x)}, "
      f"waterlines to the deck {len(H.z)}")

print("\n1. Upright, even keel, against make_hull.hydrostatics")
for T_ask in (ship["T"], 5.69, 9.0):
    # make_hull.hydrostatics keeps the waterlines z <= T only (its line 98): between two waterlines it stops at the
    # lower one. So it is compared at that grid waterline; at T itself ours is larger by AWP x the gap (printed).
    T = hull["z"][hull["z"] <= T_ask + 1e-9].max()
    ref = hydrostatics(hull["x"], hull["y"], hull["z"], L, hull["B"], T)
    u = H.upright(T, T)
    ua = H.upright(T_ask, T_ask)
    print(f" T = {T_ask:.2f} m -> grid waterline {T:.4f} m (course V at {T_ask:.2f} m short by "
          f"{ua['V'] - ref['V']:.1f} m3 = AWP x gap {ua['AWP'] * (T_ask - T):.1f} m3: its truncation, not ours)")
    check("V [m3]", u["V"], ref["V"], 0.003 * ref["V"])
    check("LCB [m from AP]", u["LCB"], L / 2 + ref["LCB"] * L / 100, 0.10, "m")
    check("KB [m]", u["KB"], ref["KB"], 0.02, "m")
    check("BM [m]", u["BM"], ref["BM"], 0.05, "m")
    check("AWP [m2]", u["AWP"], ref["AWP"], 0.005 * ref["AWP"])
    check("LCF [m from AP]", u["LCF"], L / 2 + ref["LCF"] * L / 100, 0.15, "m")
    check("BM_L [m]", u["BML"], ref["BML"], 0.01 * ref["BML"], "m")

print("\n2. Heeled integration at 0.01 deg against upright (same waterline T)")
T = ship["T"]
u, h = H.upright(T, T), H.heeled(0.01, T * np.cos(np.radians(0.01)), T * np.cos(np.radians(0.01)))
check("V [m3]", h["V"], u["V"], 0.002 * u["V"])
check("LCB [m]", h["LCB"], u["LCB"], 0.05, "m")
check("KB [m]", h["KB"], u["KB"], 0.02, "m")

print("\n3. Small angles, departure condition of the course Stage 4 (W, KG, LCG)")
dep = s4["dep0"]
eq = H.float_at(dep["Delta"], dep["LCG"])
GM = eq["KM"] - dep["KG"]
gz = H.gz_curve(dep["Delta"], dep["LCG"], dep["KG"], [0, 1, 2, 5, 10], start=eq)
check("GZ(1 deg)/sin(1 deg) = GM [m]", gz[1]["GZ"] / np.sin(np.radians(1)), GM, 0.03, "m")
wall = stage4.gz_wall(ship, hull, dict(dep, GM=GM), angles=[1, 2, 5, 10])
for (a, gw), g in zip(wall["gz"], gz[1:]):
    check(f"GZ({a} deg) vs wall-sided [m]", g["GZ"], gw, 0.02 + 0.004 * a, "m")
print(f"  (KM ours at the trimmed waterline {eq['KM']:.3f} m; course Stage 4 KM {dep['KM']:.3f} m at even keel "
      f"T {dep['T']:.2f}; deck-edge angle {wall['phi_deck']:.1f} deg)")

print("\n4. Equilibrium trim: course Stage 4 conditions, W and LCG")
for name in ("dep0", "arr0", "bal_dep", "bal_arr"):
    c = s4[name]
    eq = H.float_at(c["Delta"], c["LCG"])
    tc = stage4.trim(ship, hull, c)
    print(f"  {name:<8} W {c['Delta']:7.0f} t  LCG {c['LCG']:6.2f} m | ours T_A {eq['T_A']:5.2f} T_F {eq['T_F']:5.2f} "
          f"trim {eq['trim']:+5.2f} T_mid {eq['T_mid']:5.2f} | course T_A {tc['T_A']:5.2f} T_F {tc['T_F']:5.2f} "
          f"trim {tc['trim']:+5.2f}")
    check(f"{name}: trim [m]", eq["trim"], tc["trim"], 0.15 + 0.1 * abs(tc["trim"]), "m")
    check(f"{name}: Delta at equilibrium [t]", eq["Delta"], c["Delta"], 1.0, "t")

print("\nRESULT:", "ALL PASS" if not fails else f"{len(fails)} FAIL: " + "; ".join(fails))
