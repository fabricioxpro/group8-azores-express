"""a6: the figures of the corrections guide (midship sections, GZ curves, flow of the choice, validation errors).
Writes out/fig_section.png, out/fig_gz.png, out/fig_flow.png, out/fig_validation.png (about 3 min)."""
import json, math, os
import numpy as np
import _setup as S
import sp07_conditions as C, sp07_gz as GZ

g = {}
for tag, x, solas in (("old", S.OLD_X, False), ("new", S.NEW_X, True)):
    S.set_double_bottom(solas); C.IS_BALLAST = solas
    r = S.quiet(S.design, x); ship, hull = r["ship"], r["hull"]
    H, tk, rows, T_max = S.quiet(S.build_conditions, ship, hull)
    conds, plan = S.quiet(C.build, ship, hull, H, tk, rows)
    c = conds[1]; a = GZ.assess(ship, hull, H, c, deck_cargo=True)
    g[tag] = dict(phi=[float(v) for v in a["cv"]["phi"]], gz=[float(v) for v in a["cv"]["gz"]], phi_deck=float(a["cv"]["phi_deck"]),
                  GM=float(c["GM"]), T=float(c["T_mid"]), D=ship["D"], hDB=S.I.h_DB, nT=ship["n_T"], nTD=ship["n_TD"], nR=ship["n_R"])
json.dump(g, open(os.path.join(S.OUT, "gz.json"), "w"))
os.chdir(S.OUT)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, FancyArrowPatch

plt.rcParams.update({"font.size": 10, "font.family": "DejaVu Sans"})


# ---------- 1. midship sections ----------
hc, gap, bc, gbf, wdh, hco, tcov = 2.896, 0.013, 2.438, 0.08, 2.1, 1.6, 0.6
B = 27.082
fig, axs = plt.subplots(1, 2, figsize=(10, 5.4), sharey=True)
for ax, tag, title in ((axs[0], "old", "Old design"), (axs[1], "new", "Corrected design")):
    s = g[tag]; D, T, hdb, nT, nTD, nR = s["D"], s["T"], s["hDB"], s["nT"], s["nTD"], s["nR"]
    # hull
    r = 1.6
    xs = [-B/2, -B/2, -B/2 + r, B/2 - r, B/2, B/2]
    ax.plot([-B/2, -B/2], [r, D], "k", lw=1.5); ax.plot([B/2, B/2], [r, D], "k", lw=1.5)
    t = np.linspace(math.pi, 1.5 * math.pi, 20)
    ax.plot(-B/2 + r + r*np.cos(t), r + r*np.sin(t), "k", lw=1.5)
    t2 = np.linspace(1.5 * math.pi, 2 * math.pi, 20)
    ax.plot(B/2 - r + r*np.cos(t2), r + r*np.sin(t2), "k", lw=1.5)
    ax.plot([-B/2 + r, B/2 - r], [0, 0], "k", lw=1.5)
    ax.plot([-B/2, -B/2 + 2.5], [D, D], "k", lw=1.5); ax.plot([B/2 - 2.5, B/2], [D, D], "k", lw=1.5)
    # double bottom and double hull
    ax.plot([-B/2 + wdh, B/2 - wdh], [hdb, hdb], color="tab:red", lw=2)
    ax.annotate(f"double bottom {hdb:.2f} m", xy=(-6, hdb), xytext=(-B/2 - 6, -3.2), fontsize=9, color="tab:red", arrowprops=dict(arrowstyle="-", color="tab:red", lw=0.8))
    ax.plot([-B/2 + wdh] * 2, [hdb, D], "k", lw=0.8); ax.plot([B/2 - wdh] * 2, [hdb, D], "k", lw=0.8)
    # coamings
    ax.plot([-B/2 + 2.5] * 2, [D, D + hco], "k", lw=1); ax.plot([B/2 - 2.5] * 2, [D, D + hco], "k", lw=1)
    # hold containers
    w = nR * bc + (nR - 1) * gbf
    for i in range(nR):
        for k in range(nT):
            ax.add_patch(Rectangle((-w/2 + i*(bc + gbf), hdb + k*(hc + gap)), bc, hc, fc="#c9d6e8", ec="#4a6a94", lw=0.6))
    # deck containers
    nd = nR + 2; wd = nd * bc + (nd - 1) * gbf; z0 = D + hco + tcov
    ax.add_patch(Rectangle((-B/2 + 2.3, D + hco), B - 4.6, tcov, fc="0.6", ec="k", lw=0.6))
    for i in range(nd):
        for k in range(nTD):
            ax.add_patch(Rectangle((-wd/2 + i*(bc + gbf), z0 + k*(hc + gap)), bc, hc, fc="#f2d7b6", ec="#a0703a", lw=0.6))
    # waterline
    ax.plot([-B/2 - 2, B/2 + 2], [T, T], color="tab:blue", lw=1.5)
    ax.text(B/2 + 2.2, T, f"T {T:.2f} m", va="center", fontsize=9, color="tab:blue")
    ax.annotate("", xy=(B/2 + 1.2, D), xytext=(B/2 + 1.2, T), arrowprops=dict(arrowstyle="<->", lw=1))
    ax.text(B/2 + 1.6, (D + T)/2, f"freeboard\n{D - T:.2f} m", va="center", fontsize=9)
    ax.text(-B/2 - 0.6, D + 1.0, f"D {D:.2f} m", ha="right", va="bottom", fontsize=9)
    # heeled waterline touching the deck edge
    ph = math.radians(s["phi_deck"])
    xx = np.array([-B/2 + 1.5, B/2 + 1]); ax.plot(xx, T + np.tan(ph) * xx, ls="--", color="tab:blue", lw=1)
    ax.text(B/2 + 7.5, -3.2, f"heeled waterline:\ndeck edge under at {s['phi_deck']:.0f} deg", fontsize=9, color="tab:blue", ha="right", va="center")
    ax.set_title(f"{title}: {nT} tiers in the hold, {nTD} on deck", fontsize=11)
    ax.set_aspect("equal"); ax.set_xlim(-B/2 - 7, B/2 + 8); ax.set_ylim(-5, 29)
    ax.set_xlabel("y [m]"); ax.grid(alpha=0.2)
axs[0].set_ylabel("z [m]")
fig.tight_layout(); fig.savefig("fig_section.png", dpi=170); plt.close(fig)

# ---------- 2. GZ curves ----------
fig, ax = plt.subplots(figsize=(8, 4.6))
for tag, lab, col in (("old", "Old design", "tab:red"), ("new", "Corrected design", "tab:blue")):
    s = g[tag]; phi, gz = np.array(s["phi"]), np.array(s["gz"])
    ax.plot(phi, gz, color=col, lw=2, label=f"{lab} (GM {s['GM']:.2f} m)")
    ax.plot(s["phi_deck"], np.interp(s["phi_deck"], phi, gz), "o", color=col, ms=6)
    ax.annotate(f"deck edge {s['phi_deck']:.0f} deg", (s["phi_deck"], np.interp(s["phi_deck"], phi, gz)), textcoords="offset points", xytext=(8, 8) if tag == "new" else (-105, 8), fontsize=9, color=col)
ax.axhline(0, color="k", lw=0.8)
ax.plot([30, 70], [0.20, 0.20], "k--", lw=1); ax.text(42, 0.22, "IS Code: GZ at least 0.20 m from 30 deg", fontsize=9)
ax.axvline(25, color="0.5", ls=":", lw=1); ax.text(25.5, -0.45, "max GZ must be at 25 deg or more", fontsize=8, color="0.3")
ax.set_xlabel("heel angle [deg]"); ax.set_ylabel("GZ [m]"); ax.set_xlim(0, 70); ax.set_ylim(-0.5, 0.6)
ax.set_title("Righting lever, homogeneous loading 1,300 TEU x 10 t, departure"); ax.grid(alpha=0.3); ax.legend(loc="upper left")
fig.tight_layout(); fig.savefig("fig_gz.png", dpi=170); plt.close(fig)

# ---------- 3. flow of the choice ----------
fig, ax = plt.subplots(figsize=(8.5, 7.2)); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 12)
boxes = [
 (11.0, "640 candidate ships\n(hold share, extra row, extra tier, LCB, bunkering interval)", "#eeeeee"),
 (9.3, "Close each ship with the double bottom at B/20 (1.35 m)\nand keep the 104 that meet all course constraints", "#eeeeee"),
 (7.6, "Sort them by MCR, the least power first", "#eeeeee"),
 (5.9, "IS Code 2.2 and 2.3 check in 4 loaded conditions\nadd double-bottom ballast pair by pair if needed", "#dbe7f5"),
 (4.2, "13 ships with D 11.88 m fail even with 5,300-6,000 t\nfirst ship that passes: D 14.79 m, MCR 9,690 kW", "#dbe7f5"),
 (2.5, "Same tie rule as before: within 0.5 % of that MCR,\nmost TEU, then least freight rate", "#eeeeee"),
 (0.8, "Chosen: s_H 0.50, add_row 0, add_tier 1, n_bunker 1, LCB -2 %", "#d5ecd4")]
for y, txt, fc in boxes:
    ax.add_patch(FancyBboxPatch((0.6, y - 0.6), 8.8, 1.2, boxstyle="round,pad=0.05", fc=fc, ec="0.3"))
    ax.text(5, y, txt, ha="center", va="center", fontsize=10)
for (y1, *_), (y2, *_) in zip(boxes[:-1], boxes[1:]):
    ax.add_patch(FancyArrowPatch((5, y1 - 0.65), (5, y2 + 0.65), arrowstyle="-|>", mutation_scale=14, color="0.3"))
ax.text(9.6, 5.9, "new\nstep", fontsize=9, color="tab:blue", va="center")
fig.tight_layout(); fig.savefig("fig_flow.png", dpi=170); plt.close(fig)

# ---------- 4. validation errors ----------
rows = [("Length L_BP", 26.9, 18.0), ("Breadth B", 16.7, 1.4), ("Depth D", -6.5, 8.6), ("Design draught T", -19.7, -17.7),
        ("Light ship", 52.9, -13.9), ("MCR at 18 kn", -11.1, 7.3), ("Newbuilding price", 85.0, 4.2)]
fig, ax = plt.subplots(figsize=(8, 4.4))
ax.axvspan(-15, 15, color="0.92")
for i, (q, b, a) in enumerate(rows[::-1]):
    ax.plot([b, a], [i, i], color="0.6", lw=1.5)
    ax.plot(b, i, "o", color="0.55", ms=7); ax.plot(a, i, "o", color="tab:blue", ms=8)
    ax.text(a, i + 0.25, f"{a:+.1f}", ha="center", fontsize=9, color="tab:blue")
    ax.text(b, i - 0.42, f"{b:+.1f}", ha="center", fontsize=8, color="0.4")
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows[::-1]])
ax.axvline(0, color="k", lw=0.8); ax.set_xlabel("error against the reference ships [%]")
ax.set_xlim(-30, 92); ax.set_ylim(-0.8, len(rows) - 0.3)
ax.plot([], [], "o", color="0.55", label="first validation"); ax.plot([], [], "o", color="tab:blue", label="after the corrections")
ax.legend(loc="upper right", fontsize=9); ax.grid(axis="x", alpha=0.3)
ax.set_title("Errors before and after the corrections (grey band: 15 %)")
fig.tight_layout(); fig.savefig("fig_validation.png", dpi=170); plt.close(fig)
print("ok")
