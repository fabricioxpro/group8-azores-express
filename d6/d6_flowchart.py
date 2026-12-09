"""d6_flowchart.py : STU-D6.2 code flowcharts in ISO 5807 symbols, Group 8 (Azores Express), PNSO 2026.

    cd d6 && python d6_flowchart.py        (needs Graphviz `dot` on the path; Colab: !apt-get install graphviz)

Writes, for each chart, a .dot source and .pdf, .svg and .png drawings:
    d6_chart1_optimizer   optimize.py: the D6 sweep over 640 candidates, the constraints, the choice, the trade-offs
    d6_chart2_design      main.design(x): how one candidate ship is closed (Stages 1-4, ballast, freeboard)

ISO 5807 symbols used (program flowchart):
    terminator          rounded rectangle        start and end
    process             rectangle                a calculation in one place
    predefined process  rectangle, double sides  a function defined elsewhere (its file and function are named)
    decision            diamond                  one question, the exits labelled
    data                parallelogram            input or output files
    connector           circle                   the link between the two charts (A)
Loops are drawn as a decision with a flow line back (ISO 5807 allows this in place of the loop-limit symbols).
Every box names the file and function it stands for, as in program/ (course program v5.1 + GROUP8_CHANGES.txt).
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "Helvetica"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Chart:
    def __init__(self, name, title):
        self.name, self.lines = name, []
        self.lines += [
            f'digraph "{name}" {{',
            f'  graph [fontname="{FONT}", fontsize=13, labelloc=t, label="{title}", nodesep=0.35, ranksep=0.32,'
            f' size="7.6,10.9", ratio=compress, margin=0.2];',
            f'  node [fontname="{FONT}", fontsize=10, penwidth=1.2, margin="0.12,0.06"];',
            f'  edge [fontname="{FONT}", fontsize=9, arrowsize=0.7, penwidth=1.1];',
        ]

    def node(self, nid, kind, text):
        t = esc(text).replace("\\n", "<BR/>")
        if kind == "terminator":
            self.lines.append(f'  {nid} [shape=box, style=rounded, label=<{t}>];')
        elif kind == "process":
            self.lines.append(f'  {nid} [shape=box, label=<{t}>];')
        elif kind == "decision":
            self.lines.append(f'  {nid} [shape=diamond, label=<{t}>, margin="0.02,0.02"];')
        elif kind == "data":
            self.lines.append(f'  {nid} [shape=parallelogram, label=<{t}>];')
        elif kind == "connector":
            self.lines.append(f'  {nid} [shape=circle, width=0.35, fixedsize=true, label=<{t}>];')
        elif kind == "predefined":                      # rectangle with a double line on each side (ISO 5807)
            self.lines.append(
                f'  {nid} [shape=plain, label=<<TABLE BORDER="1" CELLBORDER="1" CELLSPACING="0" CELLPADDING="5">'
                f'<TR><TD WIDTH="5"></TD><TD>{t}</TD><TD WIDTH="5"></TD></TR></TABLE>>];')
        else:
            raise ValueError(kind)

    def edge(self, a, b, label="", **kw):
        attrs = [f'xlabel=" {label} "'] if label else []
        attrs += [f"{k}={v}" for k, v in kw.items()]
        self.lines.append(f'  {a} -> {b}' + (f' [{", ".join(attrs)}]' if attrs else "") + ";")

    def same_rank(self, *ids):
        self.lines.append("  {rank=same; " + "; ".join(ids) + ";}")

    def write(self):
        src = os.path.join(HERE, self.name + ".dot")
        open(src, "w").write("\n".join(self.lines + ["}"]) + "\n")
        for fmt in ("pdf", "svg", "png"):
            extra = ["-Gdpi=200"] if fmt == "png" else []
            subprocess.run(["dot", f"-T{fmt}", *extra, src, "-o", os.path.join(HERE, f"{self.name}.{fmt}")],
                           check=True)
        print("wrote", self.name, "(.dot .pdf .svg .png)")


# ==== CHART 1: optimize.py (the D6 choice) ==========================================================================
c = Chart("d6_chart1_optimizer",
          "STU-D6.2 Chart 1 of 2: the D6 optimisation, program/optimize.py (ISO 5807 program flowchart)")
c.node("s", "terminator", "START\\npython optimize.py  (about 13 min)")
c.node("in", "data", "inputs.py: brief, choices, rules, costs\\n(Group 8 changes: GROUP8_CHANGES.txt)")
c.node("wk", "predefined", "economics.speed_for_week()\\nport times and operating speed V_OP of the week")
c.node("grid", "process", "grid(): 640 candidates x = {s_H, add_row, add_tier, n_bunker, LCB}\\n"
                          "10 shares x 4 versions x 4 bunkering intervals x 4 LCB")
c.node("next", "process", "take the next candidate x")
c.node("des", "predefined", "main.design(x): close the ship\\nStages 1-4, ballast, freeboard  (Chart 2)")
c.node("A", "connector", "A")
c.node("ok", "decision", "closed and\\nnot REJECTED?")
c.node("ev", "predefined", "main.evaluate(r)\\neconomics.run: tonnage, voyage, cost, carbon, RFR\\n"
                           "compliance.run: EEDI, CII, ECA, port draughts")
c.node("jd", "process", "judge(): a margin per constraint (feasible when all >= 0)\\n"
                        "stability (GM >= 0.30 m) | capacity >= 1,300 TEU | EEDI | CII 2029 <= C |\\n"
                        "Holtrop-Mennen range | port draughts | the week (V_OP <= V)")
c.node("inf", "process", "mark infeasible\\n(not closed or REJECTED)")
c.node("row", "process", "row(): store x, objectives (MCR, RFR, TEU, EEDI, price) and margins")
c.node("more", "decision", "more\\ncandidates?")
c.node("any", "decision", "any\\nfeasible?")
c.node("none", "terminator", "END: no feasible ship\\n(printed with the failing constraints)")
c.node("isx", "decision", "D6_IS_X among\\nthe feasible?")
c.node("ispk", "process", "take x* = D6_IS_X: the least-MCR feasible ship that passes\\nIS Code 2008 Part A 2.2 + 2.3 (G8, 9 Dec 2026)")
c.node("isd", "data", "sp07/sp07_d6_is.py (run apart, about 45 min): SP07 large-angle\\ncheck on the feasible ships in MCR order -> D6_IS_X in inputs.py")
c.node("ch", "process", "choose(): least MCR among the feasible;\\nties within 0.5 % (TIE_MCR) -> most TEU, then least RFR;\\n"
                        "for that hull, the bunkering interval with the least RFR")
c.node("par", "process", "pareto(): MCR vs RFR, TEU lost vs bunkering calls, EEDI vs price\\n"
                         "epsilon(): least MCR with the EEDI margin >= each EPS_EEDI")
c.node("tor", "predefined", "tornado(x*): each TORNADO_INPUT at -/+ 10 %,\\ndesign(x*) and evaluate() again")
c.node("rep", "process", "report(): tables of the sweep, the choice, the trade-offs, the sensitivity")
c.node("out", "data", "printout outputs/program/optimize_NN.txt\\n(report.py writes results/, baseline_A.json\\nand its copy group8_ship.json)")
c.node("e", "terminator", "END")
c.edge("s", "in"); c.edge("in", "wk"); c.edge("wk", "grid"); c.edge("grid", "next"); c.edge("next", "des")
c.edge("des", "A", style="dashed", arrowhead="none"); c.same_rank("des", "A")
c.edge("des", "ok")
c.edge("ok", "ev", "yes"); c.edge("ok", "inf", "no")
c.edge("ev", "jd"); c.edge("jd", "row"); c.edge("inf", "row")
c.edge("row", "more")
c.edge("more", "next", "yes", constraint="false")
c.edge("more", "any", "no")
c.edge("any", "none", "no"); c.edge("any", "isx", "yes")
c.edge("isx", "ispk", "yes"); c.edge("isx", "ch", "no"); c.edge("isd", "isx", style="dashed")
c.edge("ispk", "par")
c.edge("ch", "par"); c.edge("par", "tor"); c.edge("tor", "rep"); c.edge("rep", "out"); c.edge("out", "e")
c.write()

# ==== CHART 2: main.design(x) (one candidate) =======================================================================
c = Chart("d6_chart2_design",
          "STU-D6.2 Chart 2 of 2: closing one candidate, program/main.py design(x) (ISO 5807 program flowchart)")
c.node("A", "connector", "A")
c.node("s", "terminator", "START design(x)")
c.node("set", "process", "set x on inputs: add_row, add_tier, LCB, N_BUNKER\\n(put back when design() returns)")
c.node("s1", "predefined", "stage1.run(): N_H = s_H x 1,300 and N_D; rows n_R -> B; tiers n_T -> D;\\n"
                           "double bottom h_DB = B/20, 0.76-2.0 m (SOLAS II-1/9.2, H_DB_SOLAS);\\n"
                           "bays n_B from k_U = 0.5 C_B + 0.4; first draught T0")
c.node("init", "process", "round 1: C_B = C_B_assumed 0.68, T = T0, power P = P_START, ballast w = 0")
c.node("dw", "predefined", "deadweight(P): cargo 13,000 t + LNG, gas oil, HFO back-up, stores (+ w)\\n"
                           "lng_tank.tank(): Type C tank on deck, size and bays it takes")
c.node("hull", "predefined", "make_hull(C_B, LCB, L, B, T, D): KCS parent, Lackenby\\nL = length(n_B)")
c.node("s2", "predefined", "stage2.count(): containers in the real hull, hold and deck")
c.node("short", "decision", "hold >=\\nN_H?")
c.node("bays", "process", "n_B = n_B + 2 (the hull is made again)")
c.node("s3", "predefined", "stage3.close(): draught T where weight = buoyancy;\\n"
                           "Holtrop-Mennen power, weights, C_B (Katsoulis), light ship")
c.node("mv", "decision", "C_B, T or DWT\\nmoved beyond\\nthe tolerances?")
c.node("upd", "process", "next round: hull at the closed C_B and T,\\nfuel at the new operating power")
c.node("rl", "decision", "rounds left\\n(< MAX_ROUNDS)?")
c.node("nc", "terminator", "RETURN None: not closed\\n(also when make_hull cannot make the hull)")
c.node("s4", "predefined", "stage4.check(): GM at departure and arrival\\nwith free surface; ballast pairs needed")
c.node("gm", "decision", "GM >= GM_MIN\\nwith no\\nballast?")
c.node("fit", "decision", "do the tank\\npairs give\\nGM_MIN?")
c.node("rt", "process", "status REJECTED (tanks)")
c.node("bal", "process", "ballast w into the deadweight; close the ship again\\n(the rounds above, close_share(s_H, w));"
                         " not closed -> REJECTED (hull)")
c.node("s4b", "predefined", "stage4.check() on the new ship")
c.node("set2", "decision", "ballast moved\\n< TOL_BALLAST?")
c.node("stb", "process", "status STABLE")
c.node("bld", "process", "status BALLASTED")
c.node("fb", "predefined", "freeboard(): ICLL 66 type B, deepest draught and bow height")
c.node("fok", "decision", "freeboard\\nOK?")
c.node("rf", "process", "status REJECTED (freeboard)")
c.node("e", "terminator", "RETURN r: ship, hull, Stage 4, status\\n(to evaluate() in Chart 1)")
c.edge("A", "s", style="dashed", arrowhead="none"); c.same_rank("A", "s")
c.edge("s", "set"); c.edge("set", "s1"); c.edge("s1", "init"); c.edge("init", "dw"); c.edge("dw", "hull")
c.edge("hull", "s2"); c.edge("s2", "short")
c.edge("short", "bays", "no"); c.edge("bays", "hull", constraint="false")
c.edge("short", "s3", "yes")
c.edge("s3", "mv")
c.edge("mv", "rl", "yes"); c.edge("rl", "upd", "yes"); c.edge("upd", "dw", constraint="false")
c.edge("rl", "nc", "no")
c.edge("mv", "s4", "no")
c.edge("s4", "gm")
c.edge("gm", "stb", "yes"); c.edge("gm", "fit", "no")
c.edge("fit", "rt", "no"); c.edge("fit", "bal", "yes")
c.edge("bal", "s4b"); c.edge("s4b", "set2")
c.edge("set2", "bal", "no", constraint="false"); c.edge("set2", "bld", "yes")
c.edge("stb", "fb"); c.edge("bld", "fb")
c.edge("fb", "fok")
c.edge("fok", "e", "yes"); c.edge("fok", "rf", "no")
c.edge("rf", "e"); c.edge("rt", "e")
c.write()
