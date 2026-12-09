"""report.py : Baseline A written once: results/ and the frozen baseline_A.json

T. Santos, L. Batista · Ship and Ocean Systems Design 2026 · project skeleton, Baseline A defaults

    python report.py          D6 (optimize.py, about 15 min), then Baseline A closed again and written out

WHAT IT WRITES
    results/D1_design_basis.csv     every input of inputs.py, its value, its tag (Given or chosen, Assumed, Rule,
                                    To be checked) and the comment that gives its source
    results/D3_ship_model.csv       dimensions, form coefficients, tonnage, capacities, the LNG chain
    results/D3_weights.csv          each weight item with its weight, KG and LCG, at departure and at arrival
    results/D3_power.csv            resistance, propulsive factors, the power chain, speeds; the electric load per
                                    condition and the fuel blend
    results/D3_speed_power.csv      the speed-power curve: P_E, P_B calm water, P_B with the sea margin
    results/D4_voyage.csv           per call and per leg: hours, fuel by type, dues; totals a round voyage and a year
    results/D4_finance.csv          building cost by group, the yearly carbon and shore power, RFR, NPV curve
    results/D5_validation.csv       each quantity against the Appendix A.3 fits (references.py)
    results/D6_candidates.csv       every candidate of the grid with its margins and objectives
    results/D6_pareto.csv           the three Pareto fronts;  results/D6_tornado.csv  the sensitivity
    results/D7_compliance.csv       one row per rule: value, limit, margin, pass
    results/D8_hydrostatics.csv     the hull against the design values (review.py);  D8_capacity.csv the container
                                    slots tier by tier;  D8_offsets.csv the hull offsets (make_hull.export_offsets)
    results/D10_datasheet.csv       one value per line
    results/fig_*.png               Pareto front, tornado, GZ to 10 deg, electric load, trim, speed-power curve
                                    (matplotlib)
    baseline_A.json                 everything computed, frozen, with its SHA-256: baseline.py reads it
    results/Baseline_A_draft_report.docx   the draft report in Word, by report_doc.py from the files above
Nothing here changes a number: it runs optimize.py, main.design, main.evaluate and review.run and writes what they give.
"""
import csv
import datetime
import hashlib
import json
import os
import re
import sys
import inputs as I
import main
import optimize
import power
import review
import stage4
from economics import fuel_by_place
from make_hull import export_offsets

VERSION = "5.1"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")
JSON_FILE = os.path.join(HERE, I.SHIP_JSON)            # G8: baseline_A.json again since change 20 (copy in I.SHIP_COPY)


# ==== HELPERS =========================================================================================================
def plain(v):
    """A value JSON can hold: numpy numbers to float or bool, tuples to lists, dictionaries kept, anything else
    (functions, arrays of the hull) left out as None."""
    if isinstance(v, dict):
        return {str(k): plain(w) for k, w in v.items() if not callable(w)}
    if isinstance(v, (list, tuple)):
        return [plain(w) for w in v]
    if isinstance(v, (bool, int, float, str)) or v is None:
        return v
    if hasattr(v, "item") and getattr(v, "ndim", 1) == 0:          # numpy scalar
        return v.item()
    return None


def write(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            w.writerow([round(v, 6) if isinstance(v, float) else v for v in (plain(x) for x in r)])


def checksum(content):
    """SHA-256 of the content written canonically (keys sorted, no spaces): baseline.py computes the same."""
    return hashlib.sha256(json.dumps(content, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


# ==== D1: THE INPUTS =================================================================================================
def design_basis():
    """Every top-level assignment of inputs.py, its value now, a tag from its comment and the comment itself."""
    rows, path = [], os.path.join(HERE, "inputs.py")
    lines = open(path, encoding="utf-8").read().splitlines()
    for k, line in enumerate(lines):
        m = re.match(r"^([A-Za-z_][A-Za-z_0-9]*(?:\s*,\s*[A-Za-z_][A-Za-z_0-9]*)*)\s*=[^=]", line)
        if not m:
            continue
        comment = line.split("#", 1)[1].strip() if "#" in line else ""
        for nxt in lines[k + 1:]:                       # the comment goes on in the indented lines
            if not re.match(r"^\s+#", nxt):             # under it, so that no tag there is missed
                break
            comment += " " + nxt.split("#", 1)[1].strip()
        up = comment.upper()
        tag = ("To be checked" if any(k in up for k in ("PLACEHOLDER", "TO CONFIRM", "TO CHECK", "CHECK MAKER"))
               else "Assumed" if "ASSUMED" in up else "Rule" if "[RULE]" in up else "Given or chosen")
        for name in (n.strip() for n in m.group(1).split(",")):
            rows.append((name, repr(plain(getattr(I, name, None))), tag, comment))
    return rows


# ==== THE RESULTS ====================================================================================================
def ship_model(r, ev, rv):
    s, h, t = r["ship"], r["hull"]["h"], ev["econ"]["ton"]
    return [("L_BP", s["L"], "m"), ("B", s["B"], "m"), ("D", s["D"], "m"), ("T", s["T"], "m"),
            ("C_B", h["CB"], "-"), ("C_P", h["CP"], "-"), ("C_M", h["CM"], "-"), ("C_WP", h["CWP"], "-"),
            ("C_VP", h["CVP"], "-"), ("LCB", h["LCB"], "% L"), ("displacement", s["Delta"], "t"),
            ("GT", t["GT"], "-"), ("NT", t["NT"], "-"), ("bays", s["n_B"], "-"), ("rows in the hold", s["n_R"], "-"),
            ("tiers in the hold", s["n_T"], "-"), ("tiers on deck", s["n_TD"], "-"),
            ("TEU in the hold", s["hold"], "TEU"), ("TEU on deck", s["deck"], "TEU"),
            ("TEU capacity", s["hold"] + s["deck"], "TEU"),
            ("LNG on board", s["lng"], "t"), ("LNG tank", s["tank_m3"], "m3"), ("LNG tank empty", s["tank"], "t"),
            ("deck bays under the tank", s["tank_bays"], "-"), ("TEU lost to the tank", s["teu_lost"], "TEU"),
            ("bunkering every", s["n_bunker"], "round voyages")] + [
            (f"tank volume: {k}", v, "m3") for k, v in rv["tanks"].items()]


def weights(r):
    rows = []
    for name, k in (("departure", "dep"), ("arrival", "arr")):
        c = r["s4"][k]
        rows += [(name, n, w, z, x) for n, w, z, x in c["rows"]]
        rows.append((name, "TOTAL", c["Delta"], c["KG"], c["LCG"]))
    return rows


def power_rows(r, ev):
    s, p, el = r["ship"], r["ship"]["prop"], r["ship"]["el"]
    trial, top = power.speeds(s, r["hull"])
    v = ev["econ"]["voy"]
    rows = [("contract speed V", I.V, "kn"), ("Froude number", p["Fn"], "-"), ("RT", p["RT"], "kN"),
            ("friction x (1+k1)", p["RF_k1"], "kN"), ("wave", p["RW"], "kN"), ("PE", p["PE"], "kW"),
            ("w", p["w"], "-"), ("t", p["t"], "-"), ("eta_H", p["etaH"], "-"), ("eta_R", p["etaR"], "-"),
            ("eta_0", I.ETA0, "-"), ("eta_D", p["etaD"], "-"), ("propeller D", p["Dp"], "m"), ("AE/A0", p["AE"], "-"),
            ("PB calm", p["PB"], "kW"), ("service power (sea margin)", s["P"], "kW"),
            ("MCR", s["P"] / I.ENGINE_LOAD, "kW"), ("Admiralty power, check", s["P_adm"], "kW"),
            ("trial speed", trial, "kn"), ("top speed", top, "kn"), ("operating speed V_OP", I.V_OP, "kn"),
            ("power at V_OP", s["P_op"], "kW")]
    rows += [(f"electric load: {c}", el["load"][c], "kW") for c in ("sea", "manoeuvring", "port")]
    rows += [("shaft generator at sea", el["pto"], "kW"), ("shaft generator to the bow thruster", el["pto_man"], "kW"),
             ("gensets at sea", el["gen"]["sea"], "kW"), ("gensets manoeuvring", el["gen"]["manoeuvring"], "kW"),
             ("gensets in port", el["gen"]["port"], "kW"), ("gensets: one out is enough", el["one_out"], "-"),
             ("LNG a year", v["lng_year"], "t"), ("gas oil a year", v["gas_oil_year"], "t"),
             ("LNG share of the fuel energy",
              v["lng_year"] * I.FUELS["LNG"][3] / (v["lng_year"] * I.FUELS["LNG"][3]
                                                  + v["gas_oil_year"] * I.FUELS["MGO"][3]), "-")]
    rows += [(f"consumer: {n}", kw, "kW installed") for n, kw, _ in el["rows"]]
    return rows


def voyage(ev):
    e = ev["econ"]
    voy, wk = e["voy"], e["wk"]
    legs, ports = fuel_by_place(voy, wk)
    rows = []
    for k, port in enumerate(I.PORTS):
        rows.append(("call", port, wk["t_port"][k], ports[k][0], ports[k][1], I.PD_CALL[k] + I.TP_CALL[k], ""))
        nxt = I.PORTS[(k + 1) % len(I.PORTS)]
        rows.append(("leg", f"{port} - {nxt}", I.SEA_MARGIN * I.DIST[k] / I.V_OP, legs[k][0], legs[k][1], 0.0,
                     I.DIST[k]))
    rows.append(("round voyage", "total", voy["Tv"], voy["lng"], voy["gas_oil"], voy["C_RT"], sum(I.DIST)))
    rows.append(("year", f"{voy['Z']:.1f} round voyages", voy["Tv"] * voy["Z"], voy["lng_year"], voy["gas_oil_year"],
                 ev["econ"]["annual"], sum(I.DIST) * voy["Z"]))
    return rows


def finance(ev):
    e = ev["econ"]
    bc, fin, co2 = e["bc"], e["fin"], e["carbon"]
    rows = [("building cost", n, eq, lab, eq + lab) for n, eq, lab in bc["groups"]]
    rows += [("external item", n, s * rt * (1 - lb), s * rt * lb, s * rt) for n, s, rt, lb in bc["external"]]
    rows += [("price", "", "", "", bc["price"])]
    rows += [("year", y["year"], y["ets"], y["fe"], y["ops"]) for y in co2["years"]]
    rows += [("result", k, fin[k], "", "") for k in ("RFR", "RFR_ship", "capital_year", "extra_year", "loan", "equity")]
    rows += [("NPV curve", c["k"], c["freight"], c["NPV"], c["IRR"] if c["IRR"] is not None else "")
             for c in fin["curve"]]
    return rows


def compliance_rows(r, ev):
    c, s4, fb = ev["comp"], r["s4"], r["fb"]
    ee = c["eedi"]
    rows = [("EEDI", "MARPOL Annex VI Reg. 24; MEPC.364(79)", ee["attained"], ee["required"], ee["margin"], ee["ok"])]
    for y in c["cii"]["years"]:
        if y["year"] in (2029, 2030, 2035, 2040, 2045, 2050):
            rows.append((f"CII {y['year']} rating {y['rating']}", "Reg. 28; MEPC.338(76), .353(78), .354(78), .400(83)",
                         y["attained"], y["required"], 1 - y["ratio"], y["rating"] in "ABC"))
    eca = c["eca"]
    rows += [("ECA NOx Tier III", "MEPC.407(84)", "gas mode", "Tier III", "", eca["nox_ok"]),
             ("ECA sulphur 0.10 %", "MEPC.407(84)", I.MGO_S, 0.10, 0.10 - I.MGO_S, eca["sox_ok"])]
    for pt in c["ports"]:
        rows.append((f"port draught {pt['port']}", "port limit (inputs.py)", max(pt["arr"], pt["dep"]), pt["limit"],
                     pt["limit"] - max(pt["arr"], pt["dep"]), pt["ok"]))
    for name, k in (("departure", "dep"), ("arrival", "arr")):
        rows.append((f"GM {name}", "GM_MIN (Papanikolaou 2.18.7)", s4[k]["GM"], I.GM_MIN, s4[k]["GM"] - I.GM_MIN,
                     s4[k]["GM"] >= I.GM_MIN))
    rows.append(("freeboard: draught", "ICLL (freeboard.py)", r["ship"]["T"], fb["T_max"], fb["T_max"] - r["ship"]["T"],
                 fb["ok"]))
    return rows


def capacity(r):
    s4 = r["s4"]
    return ([("hold", k + 1, n, z, x) for k, (n, z, x) in enumerate(s4["hold_t"])]
            + [("deck", k + 1, n, z, x) for k, (n, z, x) in enumerate(s4["deck_t"])])


def datasheet(r, ev, best):
    s, e, c = r["ship"], ev["econ"], ev["comp"]
    trial, top = power.speeds(s, r["hull"])
    tr = stage4.trim(s, r["hull"], r["s4"]["dep"])
    return [("design variables x", json.dumps(best["x"]), ""), ("L_BP", s["L"], "m"), ("B", s["B"], "m"),
            ("D", s["D"], "m"), ("T design", s["T"], "m"), ("summer draught", c["summer"]["T"], "m"),
            ("C_B", s["C_B"], "-"), ("LCB", s["LCB"], "% L"), ("displacement", s["Delta"], "t"),
            ("light ship", s["LWT"], "t"), ("deadweight (design)", s["DWT"], "t"),
            ("summer DWT", c["summer"]["DWT"], "t"),
            ("TEU capacity", s["hold"] + s["deck"], "TEU"), ("GT", e["ton"]["GT"], "-"), ("NT", e["ton"]["NT"], "-"),
            ("MCR", s["P"] / I.ENGINE_LOAD, "kW"), ("contract speed", I.V, "kn"), ("trial speed", trial, "kn"),
            ("top speed", top, "kn"), ("operating speed", I.V_OP, "kn"), ("LNG tank", s["tank_m3"], "m3"),
            ("electric load sea / manoeuvring / port", " / ".join(f"{s['el']['load'][k]:.0f}" for k in
                                                                 ("sea", "manoeuvring", "port")), "kW"),
            ("GM departure", r["s4"]["dep"]["GM"], "m"), ("trim departure (+ by the stern)", tr["trim"], "m"),
            ("price", e["bc"]["price"], "EUR"), ("RFR", e["fin"]["RFR"], "EUR/TEU"),
            ("RFR_ship", e["fin"]["RFR_ship"], "EUR/TEU"), ("EEDI attained", c["eedi"]["attained"], "g CO2/t nm"),
            ("EEDI required", c["eedi"]["required"], "g CO2/t nm"), ("EEDI margin", c["eedi"]["margin"], "-"),
            ("CII rating 2029", c["cii"]["years"][0]["rating"], "-")]


# ==== THE FIGURES (matplotlib) ==================================================================================
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
C1, C2, C3 = "#257de0", "#f47230", "#00b894"          # categorical slots 1-3 (dataviz reference palette, validated)


def _pyplot():
    """matplotlib, off screen, in the style of every figure of results/."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                         "ytick.color": INK2, "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID,
                         "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False})
    return plt


def figures(rows, best, torn, r, rv, sp):
    plt = _pyplot()
    feas = [q for q in rows if q["feasible"]]
    front = optimize.pareto(feas, lambda q: q["MCR"], lambda q: q["RFR"])
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.scatter([q["MCR"] for q in feas], [q["RFR"] for q in feas], s=14, color="#b9b9b9", label="feasible candidates")
    ax.plot([q["MCR"] for q in front], [q["RFR"] for q in front], "-o", color=C1, lw=1.5, ms=5, label="Pareto front")
    ax.scatter([best["MCR"]], [best["RFR"]], s=60, color=C2, zorder=5, edgecolor="white", linewidth=1.5,
               label="Baseline A")
    ax.annotate("Baseline A", (best["MCR"], best["RFR"]), xytext=(8, 8), textcoords="offset points", color=INK)
    ax.set_xlabel("MCR at the contract speed [kW]")
    ax.set_ylabel("RFR [EUR per TEU carried]")
    ax.set_title("D6: installed power against required freight rate", color=INK, loc="left")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_D6_pareto.png"), dpi=150)
    plt.close(fig)

    ok = [t for t in torn if t[2] and t[3]]
    ok.sort(key=lambda t: max(abs(t[2][0] - best["RFR"]), abs(t[3][0] - best["RFR"])))
    fig, ax = plt.subplots(figsize=(6.4, 0.32 * len(ok) + 1.2))
    for k, (nm, _, lo, hi) in enumerate(ok):
        ax.barh(k, lo[0] - best["RFR"], left=best["RFR"], color=C1, height=0.6,
                label="input lower" if k == 0 else None)
        ax.barh(k, hi[0] - best["RFR"], left=best["RFR"], color=C2, height=0.6,
                label="input higher" if k == 0 else None)
    ax.set_yticks(range(len(ok)), [t[0] for t in ok])
    ax.axvline(best["RFR"], color=INK2, lw=0.8)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("RFR [EUR per TEU carried]")
    ax.set_title(f"D6: RFR with each input -/+{I.TORNADO:.0%} (Baseline A {best['RFR']:.0f})", color=INK, loc="left")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_D6_tornado.png"), dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    for (name, g), col in zip(rv["gz"].items(), (C1, C2)):
        a, v = zip(*g["gz"])
        ax.plot(a, v, color=col, lw=2, label=name)
    ax.set_xlabel("heel [deg]")
    ax.set_ylabel("GZ [m]")
    ax.set_title("D7.2: GZ to 10 deg, wall-sided", color=INK, loc="left")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_D7_gz.png"), dpi=150)
    plt.close(fig)

    el = r["ship"]["el"]
    fig, axs = plt.subplots(1, 3, figsize=(9.6, 3.8), sharey=True)
    names = [n for n, _, _ in el["rows"]]
    for ax, cond in zip(axs, ("sea", "manoeuvring", "port")):
        ax.barh(range(len(names)), [kw * lf[cond] for _, kw, lf in el["rows"]], color=C1, height=0.6)
        ax.set_title(f"{cond}: {el['load'][cond]:,.0f} kW", color=INK, loc="left")
        ax.grid(axis="y", visible=False)
        ax.set_xlabel("kW")
    axs[0].set_yticks(range(len(names)), names)
    axs[0].invert_yaxis()
    fig.suptitle("D3.3: electric load by consumer group", color=INK, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_D3_electric.png"), dpi=150)
    plt.close(fig)

    tr = rv["weights"]["trim"]
    fig, ax = plt.subplots(figsize=(5.6, 3.2))
    ax.bar(range(len(tr)), [t["trim"] for t in tr.values()], color=C1, width=0.6)
    ax.set_xticks(range(len(tr)), [n.replace(" ", "\n", 1) for n in tr])
    ax.axhline(0, color=INK2, lw=0.8)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("trim [m], + by the stern")
    ax.set_title("D3.2: trim of each loading condition", color=INK, loc="left")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_D3_trim.png"), dpi=150)
    plt.close(fig)
    speed_power_figure(r, sp)


def speed_power_figure(r, sp):
    """the speed-power curve, the MCR and the service rating, the four speeds marked."""
    plt = _pyplot()
    s = r["ship"]
    MCR = s["P"] / I.ENGINE_LOAD
    trial, top = power.speeds(s, r["hull"])
    V = [c["V"] for c in sp]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(V, [c["PB"] for c in sp], color=C1, lw=2, label="$P_B$, calm water (trial)")
    ax.plot(V, [c["P"] for c in sp], color=C2, lw=2, label=f"$P_B$ + {I.SEA_POWER:.0%} sea margin (service)")
    for P, txt in ((MCR, f"MCR {MCR:,.0f} kW"), (s["P"], f"{I.ENGINE_LOAD:.0%} MCR {s['P']:,.0f} kW")):
        ax.axhline(P, color=INK2, lw=0.8, ls="--")
        ax.annotate(txt, (V[0], P), xytext=(2, 3), textcoords="offset points", color=INK2)
    left, right = ((-8, 6), "right"), ((8, -14), "left")          # label above-left, or below-right of its point
    marks = ((I.V_OP, s["P_op"], C2, f"operating {I.V_OP:.2f} kn", left), (I.V, s["P"], C2, f"contract {I.V:.1f} kn",
             left), (trial, s["P"], C1, f"trial {trial:.2f} kn", right), (top, MCR, C1, f"top {top:.2f} kn", right))
    for v, P, col, txt, (off, ha) in marks:
        ax.scatter([v], [P], s=40, color=col, zorder=5, edgecolor="white", linewidth=1.5)
        ax.annotate(txt, (v, P), xytext=off, textcoords="offset points", ha=ha, color=INK)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:,.0f}"))
    ax.set_xlabel("speed [kn]")
    ax.set_ylabel("brake power [kW]")
    ax.set_title(f"D3.3: speed and power at the design draught, T {s['T']:.2f} m", color=INK, loc="left")
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 0.93))
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_D3_speed_power.png"), dpi=150)
    plt.close(fig)


# ==== RUN ============================================================================================================
def main_run():
    os.makedirs(OUT, exist_ok=True)
    basis = design_basis()                              # the inputs as inputs.py gives them, before any run moves
    snapshot = {k: plain(v) for k, v in vars(I).items() if not k.startswith("_") and plain(v) is not None}   # them
    rows = optimize.sweep()
    light, best = optimize.choose(rows)
    eps = optimize.epsilon(rows)
    torn = optimize.tornado(best["x"])
    optimize.report(rows, light, best, eps, torn)
    r = main.design(best["x"])
    if getattr(I, "H_DB_SOLAS", False):                 # G8 (change 21, 9 Dec 2026): inputs.py keeps the course's
        h_db = round(min(2.0, max(0.76, r["ship"]["B"] / 20)), 3)   # 0.8 m, which Stage 1 replaces by the rule;
        snapshot["h_DB"] = h_db                         # the chosen ship's value goes into the JSON and the table
        basis = [(n, repr(h_db), "Rule", "double bottom h_DB = B/20, 0.76-2.0 m (SOLAS II-1/9.2), set in Stage 1 "
                  "(H_DB_SOLAS); the 0.8 m in inputs.py is the course value, not used") if n == "h_DB" else (n, v, t, c)
                 for n, v, t, c in basis]
    ev = main.evaluate(r)
    rv = review.run(r, ev)

    write("D1_design_basis.csv", ["input", "value", "tag", "comment and source"], basis)
    write("D3_ship_model.csv", ["quantity", "value", "unit"], ship_model(r, ev, rv))
    write("D3_weights.csv", ["condition", "item", "W [t]", "KG [m]", "LCG [m from AP]"], weights(r))
    write("D3_power.csv", ["quantity", "value", "unit"], power_rows(r, ev))
    sp = power.curve(r["ship"], r["hull"])              # the speed-power curve
    write("D3_speed_power.csv", ["V [kn]", "Fn", "PE [kW]", "PB calm [kW]", "PB with sea margin [kW]"],
          [(c["V"], c["Fn"], c["PE"], c["PB"], c["P"]) for c in sp])
    write("D4_voyage.csv", ["kind", "where", "hours", "LNG [t]", "gas oil [t]", "dues or cost [EUR]", "nm"], voyage(ev))
    write("D4_finance.csv", ["kind", "item", "a", "b", "c"], finance(ev))
    write("D5_validation.csv", ["figure", "quantity", "Baseline A", "fit", "difference %"], rv["references"][0])
    names = ["stability", "capacity", "EEDI", "CII", "HM range", "ports", "week"]
    write("D6_candidates.csv", ["s_H", "add_row", "add_tier", "n_bunker", "LCB", "status", "feasible", "failed", "MCR",
                                "RFR", "RFR_ship", "price", "TEU", "TEU_lost", "trim"] + [f"margin {k}" for k in names],
          [(q["x"]["s_H"], q["x"]["add_row"], q["x"]["add_tier"], q["x"]["n_bunker"], q["x"]["LCB"], q["status"],
            q["feasible"], " ".join(q["failed"]), q.get("MCR"), q.get("RFR"), q.get("RFR_ship"), q.get("price"),
            q.get("TEU"), q.get("TEU_lost"), q.get("trim")) + tuple(q["margins"].get(k) for k in names) for q in rows])
    feas = [q for q in rows if q["feasible"]]
    fronts = [("MCR-RFR", lambda q: q["MCR"], lambda q: q["RFR"]),
              ("TEU lost-bunkering calls", lambda q: q["TEU_lost"], lambda q: q["calls"]),
              ("EEDI-price", lambda q: q["EEDI"], lambda q: q["price"])]
    write("D6_pareto.csv", ["front", "x", "f", "g"],
          [(t, optimize.name(q["x"]), f(q), g(q)) for t, f, g in fronts for q in optimize.pareto(feas, f, g)])
    none = (None, None, None)                           # a side the closing rejected
    write("D6_tornado.csv", ["input", "base", "RFR -", "RFR +", "MCR -", "MCR +", "EEDI margin -", "EEDI margin +"],
          [(n, b, (lo or none)[0], (hi or none)[0], (lo or none)[1], (hi or none)[1], (lo or none)[2], (hi or none)[2])
           for n, b, lo, hi in torn])
    write("D7_compliance.csv", ["rule", "source", "value", "limit", "margin", "pass"], compliance_rows(r, ev))
    hr, more = rv["hull"]
    write("D8_hydrostatics.csv", ["quantity", "design", "from", "hull"], list(hr) + [(k, "", "hull", v) for k, v in
                                                                                   more.items()])
    write("D8_capacity.csv", ["where", "tier", "slots", "z [m]", "x [m from AP]"], capacity(r))
    export_offsets(r["hull"], os.path.join(OUT, "D8_offsets.csv"))
    write("D10_datasheet.csv", ["quantity", "value", "unit"], datasheet(r, ev, best))
    figures(rows, best, torn, r, rv, sp)

    content = dict(version=VERSION, date=datetime.date.today().isoformat(), python=sys.version.split()[0],
                   x=best["x"], inputs=snapshot,
                   ship=plain({k: v for k, v in r["ship"].items() if k != "prop"}), prop=plain(r["ship"]["prop"]),
                   stage4=plain({k: r["s4"][k] for k in ("dep", "arr", "bal_dep", "bal_arr", "ballast", "n_tanks",
                                                         "hold_t", "deck_t")}),
                   freeboard=plain(r["fb"]), status=r["status"], economics=plain(ev["econ"]),
                   compliance=plain(ev["comp"]), reviews=plain(rv), speed_power=plain(sp),
                   d6=dict(candidates=len(rows), feasible=len(feas), least_mcr_x=light["x"],
                           epsilon=[(e_, q["x"] if q else None) for e_, q in eps]),
                   datasheet=plain(datasheet(r, ev, best)))
    content = plain(content)
    with open(JSON_FILE, "w") as f:
        json.dump(dict(sha256=checksum(content), content=content), f, indent=1, sort_keys=True)
    if getattr(I, "SHIP_COPY", None):                   # G8 (change 20): the same file for our own modules
        import shutil
        shutil.copyfile(JSON_FILE, os.path.join(HERE, I.SHIP_COPY))
    print(f"WRITTEN  {len(os.listdir(OUT))} files in results/ and {I.SHIP_JSON} "
          f"(SHA-256 {checksum(content)[:16]}...)")
    try:                                                # the draft report, from what was written
        import report_doc
    except ImportError:
        print("NOT WRITTEN  the draft report needs python-docx: pip install python-docx, then python report_doc.py")
    else:
        print(f"WRITTEN  results/{os.path.basename(report_doc.write())}, the draft report (Word)")


if __name__ == "__main__":
    main_run()
