"""fill_gaps.py : fills the bracketed gaps of report/Group8_Report.docx with the group's text, tables and figures.

G8 (10 Dec 2026). Run from the repository root:   python report/fill_gaps.py [batch ...]
Batches: d1d3, d4d7, d8d9, summary. Each gap is found by the start of its bracketed text and replaced in place; a gap
already filled is skipped, so the script can be run again. Numbers come from the repo outputs (D2 data, d2_regressions.py,
d8/d8_layout.json, the SP07/SP02 results) or from the report's own tables, quoted. Keep a backup before running
(report/backup/Group8_Report_before_gapfill_2026-12-10.docx).
"""
import copy
import csv
import json
import os
import re
import subprocess
import sys

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
REPORT = os.path.join(ROOT, "report", "Group8_Report.docx")
doc = docx.Document(REPORT)
TBL_PR = copy.deepcopy(doc.tables[5]._tbl.tblPr)        # the report's own table look (main dimensions table)


# ==== helpers =========================================================================================================
def new_par(after_el, text="", style="Normal"):
    p = OxmlElement("w:p")
    after_el.addnext(p)
    par = docx.text.paragraph.Paragraph(p, doc._body)
    par.style = style
    if text:
        par.add_run(text)
    return par


def caption_par(after_el, kind, text):
    p = new_par(after_el, style="Caption")
    p.paragraph_format.keep_with_next = True
    p.add_run(kind + " ").bold = True
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), f" SEQ {kind} \\* ARABIC ")
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "0"
    r.append(t)
    fld.append(r)
    p._p.append(fld)
    p.add_run(". " + text)
    return p


def table_after(after_el, rows, widths_cm, right=None, size=8):
    right = set(range(1, len(rows[0]))) if right is None else set(right)
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t._tbl.remove(t._tbl.tblPr)
    t._tbl.insert(0, copy.deepcopy(TBL_PR))
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.width = Cm(widths_cm[j])
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            if j in right and i > 0:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            r = p.add_run(str(val))
            r.font.size = Pt(size)
            if i == 0:
                r.bold = True
    after_el.addnext(t._tbl)
    return t._tbl


def figure_after(after_el, path, text, width_cm=15.5, max_h_cm=21.0):
    from PIL import Image
    w, h = Image.open(path).size
    width_cm = min(width_cm, max_h_cm * w / h)      # keep tall charts on one page with their caption
    p = new_par(after_el)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    return caption_par(p._p, "Figure", text)


def find_gap(prefix):
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    return None


def fill(prefix, paras, build=None):
    """Replace the gap paragraph starting with `prefix` by paragraphs (list of str); build(last_el) adds tables or
    figures after them and returns the new last element."""
    p = find_gap(prefix)
    if p is None:
        print(f"  (already filled or not found) {prefix[:50]}")
        return
    ppr = p._p.pPr
    if ppr is not None:
        for tag in ("w:shd", "w:jc", "w:pBdr"):
            for el in ppr.findall(qn(tag)):
                ppr.remove(el)
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    p.add_run(paras[0])
    last = p._p
    for text in paras[1:]:
        last = new_par(last, text)._p
    if build:
        build(last)
    print(f"  filled {prefix[:50]}")


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


# ==== batch 1: D1 to D3 ===============================================================================================
def batch_d1d3():
    fill("[Requirements and port limits", [
        "The owner's requirements are those of the brief (0.2 Owner's Requirements, p. 4, and the 0.5 Scope Sheet): a "
        "gearless container ship with the superstructure forward and the engine room aft, 1,300 TEU at 10 t each, "
        "dual-fuel on LNG with a single shaft, 18-19 kn, one round voyage a week Lisbon - Ponta Delgada - Praia da "
        "Vitória - Lisbon, a get-home speed of 7-8 kn through a PTI, Bureau Veritas class and the Portuguese flag. The "
        "brief leaves the port restrictions to the group.",
        "Port limits and their sources. Lisbon, Alcântara container terminal (Yilport Liscont): berth 1 of 400 m, "
        "14.5 m draught; not limiting. Ponta Delgada, commercial quay berth -12 m (Portos dos Açores; Edital 813/2017): "
        "565 m of quay, maximum draught 10.5 m. Praia da Vitória, berth -12 m (Portos dos Açores; Edital 244/2016): "
        "350 m of quay, maximum draught 10.0 m, length 270 m. Praia da Vitória binds: the design draught must stay "
        "at or below 10.0 m (Key decisions). The depths refer to chart datum, so the limits hold at every tide "
        "(Assumed). At both Azores ports a ship over 150-160 m long counts as of restricted manoeuvrability, which "
        "sets the pilotage and tugs of D4.1. The gearless ship relies on the terminals' shore cranes; their outreach "
        "over 11 rows (27.1 m) is To be checked with the terminals.",
        "Distances: great-circle legs of 778.9, 87.9 and 836.5 nm (d1/d1_route_distances.py), 1,703.3 nm per round "
        "voyage; a waypoint route gives 1,710.7 nm. The program uses 780 + 92 + 837 = 1,709 nm (course voyage model)."])
    fill("[Discussion: the speed margins", [
        "The contract speed of 18.0 kn is reached in service (fouled hull, 10 % sea margin) at 90 % MCR; on trial the "
        "ship makes 18.53 kn (+3 %) and 19.13 kn at the MCR. The contract margin of Papanikolaou (2026, 1.3.5) - no "
        "penalty within about 2 % of the contracted speed - is therefore kept with 0.5 kn to spare. The SP02 "
        "propeller and engine give 18.72 kn on trial and 18.05 kn in service at the CSR (D9 SP02).",
        "The week needs only 15.44 kn: the engine runs at 53 % MCR for propulsion, 72 % with the shaft generator. A "
        "low-pressure two-stroke dual-fuel engine usually has its lowest SFOC and methane slip at high load; both rise "
        "as the load falls (Otto-cycle combustion). The "
        "shaft generator keeps the engine near 72 % at sea, which is why the electric load is taken from the shaft "
        "(Key decision 6). The program takes the SFOC and the slip as constants (D7.1): the part-load penalty is a "
        "known limitation."])
    fill("[Discussion: the bunkering interval", [
        "D6 searched the interval from 1 to 4 round voyages. For the chosen hull, bunkering every voyage gives the "
        "least required freight rate: the tank of 377 m³ takes one deck bay (33 TEU), while every extra voyage between "
        "bunkerings would enlarge the tank (N = 2: about 1.8 times, some 670 m³ and 145 t more of empty tank) and take "
        "more deck slots. The cost is 50.7 "
        "bunkering calls a year at 15,000 € each (Assumed) and a dependence on LNG at Lisbon every week.",
        "LNG supply in mainland Portugal: Leixões has a permanent truck-to-ship supply (since September 2025) and Sines "
        "has ship-to-ship bunkering (first to a container ship in July 2025); at Lisbon no supply is reported (To be "
        "checked with the port authority, APL). Until Lisbon has a supply, the weekly bunkering needs trucks at the "
        "berth or a bunker vessel from Sines. The ULSFO back-up of one round voyage (Key decision 9) covers a missed "
        "bunkering."])

    # ---- D2: reference ships table
    with open(os.path.join(ROOT, "d2", "d2_reference_ships.csv"), newline="", encoding="utf-8") as f:
        ships = list(csv.DictReader(f))

    def fmt(v, d=0):
        x = num(v)
        return "-" if x is None else f"{x:,.{d}f}"

    def build_ref(last):
        rows = [["Id", "Ship", "Year", "TEU", "LBP m", "B m", "D m", "T m", "DWT t", "LS t", "MCR kW", "V kn", "Fuel"]]
        for s in ships:
            rows.append([s["id"], s["ship"].split(" (")[0], s["year"], fmt(s["TEU"]), fmt(s["Lpp"], 1), fmt(s["B"], 1),
                         fmt(s["D"], 1), fmt(s["T"], 1), fmt(s["DWT"]), fmt(s["LS"]), fmt(s["P_kW"]), fmt(s["V_kn"], 1),
                         s["fuel"].split(" (")[0]])
        cap = caption_par(last, "Table", "The reference ships (900-1,800 TEU, gearless)")
        tb = table_after(cap._p, rows, [0.9, 3.2, 0.9, 0.9, 1.0, 0.8, 0.8, 0.8, 1.1, 1.0, 1.1, 0.8, 2.4], right=range(2, 12),
                         size=7)
        new_par(tb, "Source: d2/d2_reference_ships.csv (each value with its source: RINA Significant Ships 2018-2019, "
                    "class records, owners' and yards' pages; displacement is not published for most ships, so it is "
                    "not listed). '-': not found.").runs[0].font.size = Pt(8)

    fill("[Reference ships: a table", [
        f"The group collected {len(ships)} gearless container ships of 1,000-1,809 TEU built 2015-2026, among them one "
        "LNG and two methanol dual-fuel ships (R01 Containerships Nord; R07 Eco Maestro, R15 NCL Vestland). Ships without a "
        "verifiable source were dropped (R06, R09); TEU figures of R13 and R14 are nominal (To be checked). Eight ships "
        "are older than five years (2015-2020), kept for want of recent data in the 1,400-1,800 TEU range (a weak "
        "point, D5)."], build=build_ref)

    # ---- D2.2: the group's own regressions
    out = subprocess.run([sys.executable, "d2_regressions.py"], cwd=os.path.join(ROOT, "d2"), capture_output=True,
                         text=True, timeout=300).stdout
    regs = re.findall(r"^\s*(.+?) vs (DWT|TEU)\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\S+)\s+yes\s+(\S+)\s+(\S+)\s+(\S+)$",
                      out, re.M)
    kal = dict(re.findall(r"^\s+(Lpp|B|D|T|LS|CB|GT|V)\s+=\s+(\S+)$", out, re.M))

    def build_reg(last):
        rows = [["Fit y = a x^b", "n", "a", "b", "R²", "data range", "estimate", "95 % prediction interval"]]
        for y, x, n, a, b, r2, rng, est, pi, unit in regs:
            def nf(v):
                v = float(v)
                return f"{v:,.0f}" if v >= 1000 else f"{v:.3g}"
            lo, hi = re.match(r"([\d.e+]+)-([\d.e+]+)", pi).groups()
            rows.append([f"{y} vs {x}", n, a, b, r2, rng.replace("-", "\u2013"),
                         f"{nf(est)} {unit if unit != '-' else ''}".strip(), f"{nf(lo)}\u2013{nf(hi)}"])
        cap = caption_par(last, "Table", "The group's own regressions, read at DWT 17,333 t (13,000 t / 0.75) and "
                                         "1,300 TEU")
        tb = table_after(cap._p, rows, [3.0, 0.7, 1.1, 1.1, 0.9, 2.4, 2.2, 3.4], right=range(1, 5), size=7)
        s = new_par(tb, "Source: d2/d2_regressions.py (log-log least squares; prediction interval of a new ship).")
        s.runs[0].font.size = Pt(8)
        figure_after(s._p, os.path.join(ROOT, "d2", "d2_regressions.png"), "The group's regressions on its reference "
                                                                            "ships")

    fill("[Regressions: the group's own fits", [
        "The group fitted power laws y = a x^b to its own ships (Table below) and read them at the brief's first "
        f"deadweight (13,000 t of cargo / 0.75 = 17,333 t) and at 1,300 TEU. Beside them, Appendix A.3 (Kalokairinos) "
        f"at the same deadweight gives LBP {kal.get('Lpp', '?')} m, B {kal.get('B', '?')} m, D {kal.get('D', '?')} m, "
        f"T {kal.get('T', '?')} m, light ship {kal.get('LS', '?')} t and C_B {kal.get('CB', '?')}: within the "
        "group's 95 % bands for L, D and T, with a narrower beam (24.9 against 26.4 m). The depth fit is weak (R² 0.34): the depth of a feeder follows its hold tiers, not its "
        "deadweight. A D6 run bounded by these bands found no feasible ship (program/d2_bounds.py), so "
        "the chosen ship lies outside them in length and draught (D5)."], build=build_reg)

    fill("[Discussion: the main ratios", [
        "Against the reference ships (L/B on LOA 5.4-6.5, B/T 2.3-3.4, B/D 1.7-2.3, design draughts 8.1-10.5 m) the "
        "Azores Express is long, slender and of light draught: L/B 6.68, B/T 3.91, B/D 1.83, T 6.93 m. Two choices set "
        "these ratios. The objective of least propulsion power (R14) favours length: at 18 kn the Froude number "
        "falls to 0.218, where the wave resistance is small. The IS Code check added to D6 (Key decision 3) favours "
        "depth: the fifth hold tier lowers the cargo's centre of gravity and moves the deck edge to 31-36°. The ship is "
        "volume-limited (9.5 t of deadweight per TEU), so the draught that falls out of the displacement equation, "
        "6.93 m, stays far below the 10.0 m limit of Praia da Vitória: the port limit does not bind (its freeboard "
        "draught is 10.43 m). C_B 0.627 and C_P 0.636 are those of a fast feeder (KCS parent, Lackenby shift)."])
    fill("[To complete: the balance in trim", [
        "The weight balance closes in displacement but not in trim: at departure the centre of gravity lies 5.08 m aft "
        "of the centre of buoyancy (engine room and LNG tank aft, LCB at -2 % L), and the ship floats 2.58 m by the "
        "stern (T_A 8.06 m, T_F 5.48 m). The trim is accepted, not closed with ballast in D3, for three reasons. The "
        "port draught is checked at the deepest point: T_A 8.06 m is under the 10.0 m limit at every port. The SP07 "
        "loading conditions, with the 1,200-1,590 t of double-bottom ballast that the GM needs, trim 1.8-2.0 m by "
        "the stern and T_A stays at or below 8.16 m. Taking that ballast from the forward double-bottom tanks and the "
        "fore peak instead would bring the trim to about 0.8 m (D9 SP07, hand estimate, To be checked), within the "
        "0.5 % L the course assumes. A next iteration would move the LCB aft or the LNG tank forward."])
    fill("[Discussion: the shape of the curve", [
        "The calm-water power grows about as V^3 up to 16 kn and faster above: the wave-making resistance is 3 % of "
        "the total at 14 kn, 13 % at 18 kn and 17 % at 20 kn, and between 19 and 20 kn it grows by a third (R_W "
        "94 to 127 kN). The ship is designed just below the steep part (Fn 0.218 at 18 kn). The four speeds are 0.53 kn "
        "apart from contract to trial (the 10 % sea margin and the 90 % CSR) and 0.6 kn from trial to top speed "
        "(the last 10 % of the MCR), while the operating speed of 15.44 kn lies 2.6 kn below the contract speed: "
        "the week has a large margin, used to cut the fuel and the carbon (D4, D7)."])
    fill("[To complete: the bow thruster", [
        "Bow thruster: Papanikolaou (2026) Fig. 5.46 (rating of jet thrusters, after MTI 1987) places a ship of "
        "L_pp 180.8 m on the boundary between 'container ships up to medium size' (L_pp 50-180 m, F about "
        "0.105-0.165 kN/m²) and 'large container ships' (180-285 m, F about 0.065-0.11 kN/m²). The program's "
        "F = 0.10 kN/m² lies in the upper part of the large-ship band, just under the medium-ship band, and gives a "
        "rate of turn of about 0.4-0.5 °/s at this length; it is kept. Y0 = F L T = 0.10 x 180.8 x "
        "6.93 = 125 kN, and with 0.15 kN/kW the thruster needs 836 kW (one tunnel thruster, D 1.5 m). The program's "
        "propeller is a 4-blade B-series of D 5.55 m with A_E/A_0 = 0.612 from Keller's criterion; the SP02 package's "
        "propeller (D 5.54 m, P/D 1.15) needs 0.70 against its Keller minimum 0.68, so the cavitation margin is small "
        "but positive (D9 SP02).",
        "The load factors of the consumer groups are Assumed (Klein Woud and Stapersma 2002, typical values): the "
        "reefers at 1.0 in every condition (300 plugs x 4.4 kW) dominate, 74 % of the sea load; the others matter "
        "only manoeuvring, where the bow thruster adds 669 kW. A change of 0.2 in any factor other than the reefers' and the thruster's "
        "moves the sea load by under 50 kW, within the shaft generator's margin."])
    A = json.load(open(os.path.join(ROOT, "d8", "d8_layout.json")))
    wt = [b["x"] for b in A["bulkheads"] if b["kind"] == "WT"]
    fill("[To complete: the subdivision", [
        f"Watertight bulkheads (x from the AP): aft peak {wt[0]:.1f} m, engine room forward {wt[1]:.1f} m, the hold "
        f"bulkheads at {', '.join(f'{x:.1f}' for x in wt[2:-2])} m (one every 26.2 m, with support bulkheads between), "
        f"the forward hold end {wt[-2]:.1f} m and the collision bulkhead {wt[-1]:.1f} m (D8: SOLAS II-1/12 asks "
        "170.1-175.6 m; the program's L_FP puts it at 165.7 m, a weak point). Double bottom h_DB = B/20 = 1.35 m "
        "(SOLAS II-1/9) and double side 2.10 m along the holds.",
        "Tanks (D9 SP07 and DWG-SP07.1): water ballast 11,119 m³ in 33 pairs of double-bottom, lower-wing and "
        "upper-wing tanks beside the holds, the aft peak (214 m³), the deep tank and the fore peak; MGO (34 m³) and "
        "HFO back-up (157 m³) in the engine-room wings; lubricating oil, sludge, bilge and sewage on the engine-room "
        "floor; fresh water (33 m³) forward under the deckhouse; the LNG type C tank (377 m³) on deck over the "
        "engine room, its ends B/5 from the side (IGF 5.3.3.1)."])


# ==== batch 2: D4 to D7 ===============================================================================================
def batch_d4d7():
    fill("[Discussion: the time margin of the week", [
        "The round voyage takes 162.0 h: 6 h, or 3.6 % of the week, are left for weather beyond the 3 % already on the "
        "distance, a late berth or a slow crane. Half a day lost in port can be recovered at about 16.3 kn; a whole day "
        "would need about 18.4 kn, above the contract speed, so the week cannot absorb it. Of the 117.5 t of LNG a round "
        "voyage, 45.6 % is burnt on Lisbon - Ponta Delgada, 48.9 % on Praia da Vitória - Lisbon and 5.4 % on the short "
        "inter-island leg; in port the gensets burn 18 t of gas oil (the shore power from 2030 removes the Lisbon "
        "share). The voyage costs of 735 k€ a round voyage (fuel, port dues and cargo handling) come to about 427 € "
        "per TEU carried, 83 % of the 515 €/TEU RFR."])
    fill("[To complete: the second regulatory scenario", [
        "Stricter scenario (Assumed): the EU ETS price doubles to 181 €/t and the LNG price rises by 50 % (a carbon "
        "and gas market under tighter climate rules), with the FuelEU steps as in force. From the sensitivity of D6 "
        "(each input ±10 %, RFR moves linearly over this range): EUA ±10 % moves the RFR by ±1.8 €/TEU and the LNG "
        "price by ±10.2 €/TEU, so the scenario raises the RFR by about 18 + 51 = 69 €/TEU, to about 584 €/TEU "
        "(+13 %). A linear extrapolation from ±10 % to +100 % is a first estimate, To be checked by a run of the "
        "finance model.",
        "What drives the RFR: the voyage costs (port dues and cargo handling, 53 % of the RFR: the ship's own costs "
        "are 243 of the 515 €/TEU), then the fuel. Of the inputs, the specific gas consumption SFOC_LNG (501-530 "
        "€/TEU for ±10 %), the open-water efficiency η0 (505-530), the LNG price (505-525) and the crane rate "
        "(509-524) move it most; the steel price and labour cost move it by under 2 €/TEU."])
    fill("[To complete: kU calibrated on the reference ships", [
        "k_U = hold TEU / (n_B n_R n_T). On our ship 678 / (22 x 9 x 5) = 0.685, while eq. (8) of the course, "
        "k_U = 0.5 C_B + 0.4, gives 0.713 at our C_B 0.627 (0.740 at the assumed 0.68). The D2 ships do not publish "
        "their bay, row and tier counts, so the comparison uses k_U* = hold TEU x 48.4 m³ per slot / hold box "
        "(L_cargo (B - 2 w_DH)(D - h_DB)): four D2 ships with a published hold capacity give 0.680-0.808 (mean 0.742); "
        "ours is 0.711 (-4 %). The calibrated k_U is 0.685 (range 0.68-0.81). In Stage 1 it gives 22 bays at once "
        "(eq. (8): 20 bays, then two added by Stage 2), so the closed ship is the same: a k_U that is too high only "
        "costs extra rounds. Source: d5/d5_validation.py, d5/d5_output.txt."])
    fill("[Discussion: why the least power", [
        "The objective is the owner's (R14): the least propulsion power that keeps one round voyage a week. The least "
        "power also gives the least EEDI and the least fuel for a given hull, while the least RFR depends on prices "
        "that will change in 25 years (fuel, carbon, port dues). The two objectives nearly agree: the chosen hull has "
        "the least MCR among the candidates that pass the IS Code and an RFR within 0.5 % of that of the least-MCR candidate "
        "before the IS check (512.9 €/TEU, 11.88 m deep, which fails the IS Code).",
        "Of the inputs, the open-water efficiency η0 moves the MCR most (8,794-10,924 kW for ±10 %), then the "
        "cargo weight per TEU (9,332-10,414 kW); fuel consumption, LNG price and crane rate move the RFR most. The "
        "choice is robust to the prices, which change the RFR but not the MCR. It is sensitive to η0: SP02 found "
        "0.577 for the propeller that fits the stern, against 0.589 here, and needs an engine of 10,450 kW (D9 SP02). "
        "The EEDI margin is the binding constraint of the power: a margin of 4 % or more would cost about 7 % more MCR "
        "than ours (Table above)."])

    def build_flow(last):
        f1 = figure_after(last, os.path.join(ROOT, "d6", "d6_chart1_optimizer.png"),
                          "Flowchart 1 (ISO 5807): the optimisation, with the IS Code step", width_cm=15.0)
        figure_after(f1._p, os.path.join(ROOT, "d6", "d6_chart2_design.png"),
                     "Flowchart 2 (ISO 5807): the design of one candidate, Stages 1 to 4, with the h_DB rule",
                     width_cm=15.0)

    fill("[Insert the flowchart of the program", [
        "The program is drawn in two flowcharts with the symbols of ISO 5807 (ISO 1985): terminator, process, "
        "decision, data (input and output) and predefined process for each Stage. Chart 1 is the optimisation of "
        "optimize.py: the 640 combinations of the design variables, each closed by the design of chart 2, judged "
        "against the constraints, sorted by MCR and checked against IS Code Part A (sp07_d6_is.py) until one passes. "
        "Chart 2 is main.design for one candidate: Stage 1 (the container stowage and the main dimensions, with "
        "h_DB = B/20), Stage 2 (the hull and the count), Stage 3 (weights, deadweight loop and draught) and Stage 4 "
        "(the loading conditions), repeated until the dimensions settle, then the evaluation (voyage, finance, "
        "compliance). Source: d6/d6_flowchart.py (Graphviz)."], build=build_flow)
    fill("[To complete: the consumption and methane slip", [
        "The program takes the SFOC (147 g/kWh in gas mode) and the methane slip (1.7 %) as constants. A low-pressure "
        "dual-fuel two-stroke has its best SFOC and lowest slip near its design load and both rise as the load falls: "
        "at 53 % MCR (propulsion alone) the slip would be higher than at 72 % (with the shaft generator). The shaft "
        "generator therefore helps the CII as well as the fuel. The load curves of the WinGD X62DF-S2.0 are To be "
        "checked in its project guide; until then the attained CII is optimistic by the part-load penalty.",
        "Rating C needs attained / required <= 1.07 (the d3 boundary for container ships). The ship is C to 2032; it "
        "needs 1.8 % less carbon intensity in 2033, 10 % in 2035 and 30 % in 2040. Measures, in order of cost: shore "
        "power in port (already from 2030), a lower operating speed where the week allows (the margin is only 6 h), "
        "hull and propeller cleaning and an energy-saving device (a few per cent), and then a fuel of lower carbon "
        "factor such as bio-LNG or e-LNG blended into the LNG, once the IMO counts it in the CII (To be checked). "
        "Without them the rating falls to D in 2033 and E in 2036: a known weak point."])
    fill("[The ballast plan, the tank plan and the bilge", [
        "The ballast plan of each condition, the tank and capacity plan (DWG-SP07.1), the still-water strength and the "
        "ballast pumps and treatment system are in the D9 SP07 report."])
    fill("[Discussion: the margins with the trim of D3.2", [
        "The table is at even keel. With the trim, the deepest point is the stern: at the design departure T_A is "
        "8.06 m (trim 2.58 m), and in the SP07 loaded conditions with their ballast at most 8.16 m. The margin to the "
        "binding limit of 10.0 m at Praia da Vitória is then 1.84 m; at Ponta Delgada (10.5 m) 2.34 m and at Lisbon "
        "(14.5 m) 6.3 m. The limits are those of D1.1: Liscont berth 1 (Yilport) for Lisbon and the Portos dos Açores "
        "port notices (Edital 813/2017 and 244/2016) for the Azores, at chart datum."])
    fill("[Discussion: the corrections of the tabular freeboard", [
        "Freeboard length 184.8 m (1.022 L_PP, Assumed). Tabular freeboard of a type B ship F_0 = 3,002 mm; "
        "corrections: block coefficient at 0.85 D (C_B1 0.748 > 0.68) +151 mm, depth (D 14.79 m > L/15 = 12.32 m) "
        "+618 mm, the forecastle of 0.07 L -37 mm, standard sheer not provided +640 mm: summer freeboard 4,374 mm "
        "and the deepest allowed draught 10.43 m. The deep hull pays 618 mm for its depth, yet keeps 3.50 m of draught "
        "in reserve.",
        "The deck cargo does not enter the freeboard: the Load Line Convention fixes the freeboard by the hull, and the "
        "deck stacks are limited by stability (D7.2: 1,250 TEU without ballast) and by visibility (D8). It requires "
        "weathertight hatch covers on coamings of at least 600 mm in position 1 (ICLL Reg. 14-16); ours are 1.60 m."])
    fill("[Discussion: the operation in the area", [
        "Inside the North-East Atlantic ECA (from 2027) the main engine runs in gas mode, which meets NOx Tier III "
        "without after-treatment, and the gensets burn gas oil of 0.10 % sulphur. If the gas supply fails, the "
        "engine switches to diesel mode on the ULSFO back-up (0.10 % S): the sulphur limit is met, but a "
        "low-pressure dual-fuel engine in diesel mode meets only Tier II. A gas failure inside the area is then a "
        "NOx non-compliance to be reported to the flag and port states (To be checked whether an SCR for diesel mode "
        "is needed). Of each round voyage 400 nm lie in the area, about 23 % of the distance: the exposure is short."])
    fill("[The IGF Code (IMO 2015) applied", [
        "Tank: one IMO type C tank of 377 m³ on the open deck over the engine room, athwartships, its ends B/5 = "
        "5.42 m from the side: it meets the deterministic location of IGF 5.3.3.1 directly (the course layout, 1.0 m "
        "from the side, needed the probabilistic alternative 5.3.4). Distance to the shell 5.42 m >= 0.80 m "
        "(5.3.3.4), to the bottom 15.79 m >= 1.81 m (5.3.3.5); probabilistic check f_CN = 0.0003 < 0.04 (5.3.4). "
        "Source: program/d7_igf.py, outputs/program/d7_igf_17_deep_hull.txt.",
        "Tank connection space on top of the tank; bunkering stations port and starboard on the open deck beside the "
        "tank (4.5 x 3.0 m each); vent mast with its outlet 15.21 m above the deck (>= B/3 = 9.03 m, IGF 6.7.2.7), "
        "6.58 m above the tank connection space (>= 6 m) and 11.67 m from the engine-room air intakes (>= 10 m) (D8, "
        "DWG-D8.1 sheet 2). Machinery space: gas-safe concept with double-walled gas pipes to the engine (IGF 5.4, "
        "9.6; Assumed). The tank is filled to 95 % at most (IGF 6.8)."])


# ==== batch 3: D8 (12 Dec) ============================================================================================
def batch_d8():
    d8 = os.path.join(ROOT, "d8")
    lay = json.load(open(os.path.join(d8, "d8_layout.json")))
    mesh = json.load(open(os.path.join(d8, "3d", "d8_mesh_hydrostatics.json")))
    slots, holds = lay["slots"], lay["holds"]
    n_hold = sum(s["where"] == "hold" for s in slots)
    n_deck = sum(s["where"] == "deck" for s in slots)
    dd = 100 * (mesh["Delta"] / mesh["program"]["displacement [t]"] - 1)

    # --- STU-D8.1 ---
    fill("[Discussion: where the hull and the design values differ", [
        "Displacement, C_B and LCB agree to within 0.03 %: the hull is the KCS parent shifted by Lackenby to the C_B "
        "and LCB of the design, so these three match by construction. The differences are in the stability terms. "
        "The Stage 4 formulas give KB 3.76 m (Schneekluth) and BM 9.69 m (Normand), KM 13.45 m; the hull gives KB "
        "3.82 m (+1.6 %) and BM 10.02 m (+3.4 %), KM 13.84 m (+0.39 m). The formulas take the waterplane from C_B "
        "alone, while the KCS hull has a full waterplane (C_WP 0.816), which raises its inertia. Stage 4 computes the "
        "GM with the hull's KM (km_at), so the GM of 0.35 m at departure and 0.31 m at arrival rests on the hull, "
        "not on the formulas; with the formula KM the check would not pass (13.45 m against the 13.78 m needed for "
        "GM_min). The hull's KM lies only 0.06 m above the KM needed: the stability margin is small (weak point, "
        "D7.2).",
        f"The 3D model, closed at the design waterline (d8/3d/d8_mesh_hydrostatics.json), gives "
        f"{mesh['Delta']:,.0f} t ({dd:+.2f} %), and KB, BM, C_WP, LCF and TPC within 0.15 % of the program: the "
        "offsets, the lines plan and the 3D model describe the same hull (LINES plan, hydrostatics table)."])

    # --- STU-D8.2 ---
    def hold_no(x):
        for h in holds:
            if h["xa"] <= x < h["xf"]:
                return str(h["no"])
        return "E/R"

    def build_bays(last):
        hdr = ["Bay", "Hold", "x [m]", "02", "04", "06", "08", "10", "hold", "82", "84", "86", "deck"]
        rows = [hdr]
        for b in sorted({s["bay"] for s in slots}):
            ss = [s for s in slots if s["bay"] == b]
            cnt = lambda t: sum(s["tier"] == t for s in ss) or "-"
            nh = sum(s["where"] == "hold" for s in ss)
            nd = sum(s["where"] == "deck" for s in ss)
            rows.append([b, hold_no(ss[0]["x"]), f"{ss[0]['x']:.1f}"] + [cnt(t) for t in ("02", "04", "06", "08", "10")]
                        + [nh] + [cnt(t) for t in ("82", "84", "86")] + [nd])
        rows.append(["Total", "", "", "", "", "", "", "", n_hold, "", "", "", n_deck])
        cap = caption_par(last, "Table", "The bay plan: rows in each tier of each 20 ft bay (hold tiers 02-10, deck "
                                          "tiers 82-86), counted on the drawing")
        t = table_after(cap._p, rows, [1.1, 1.1, 1.3] + [0.9] * 5 + [1.1] + [0.9] * 3 + [1.1], size=7.5)
        new_par(t, "Source: d8/d8_layout.json (slots drawn on DWG-D8.1), d8/d8_checks.txt. Bay 45 lies on deck over "
                   "the engine room; the bay aft of it carries the LNG tank.")

    fill("[To complete: the bay plan, row by row", [
        "Bay plan (Table below, DWG-D8.1 sheet 1): 22 bays of 40 ft in the holds, each two 20 ft bays numbered 01 "
        "forward to 43 aft (odd numbers), and bay 45 on deck over the engine room; the LNG tank takes the deck bay "
        "aft of it (33 TEU). Rows: 00 on the centreline, starboard odd, port even. Tiers: 02-10 in the hold, 82-86 "
        "on deck. In the parallel body (bays 21-31) the hold takes 7-9-9-9-9 rows from the tank top up, 41-43 TEU a "
        "bay; forward the hold narrows with the hull to 1-3 rows in hold 1 (bays 01-03, 4 TEU a bay), and aft, "
        "towards the stern, hold 6 takes 26-33 TEU a bay. On deck 11 rows x 3 tiers stand on the hatch covers from "
        "bay 11 aft; forward of it the deck narrows to 6 rows at bay 01.",
        f"The slots counted on the drawing equal the program's count: {n_hold} in the hold and {n_deck} on deck, "
        f"{n_hold + n_deck:,} TEU (d8/d8_checks.txt)."], build_bays)

    # --- STU-D8.3 ---
    def build_ga(last):
        f = figure_after(last, os.path.join(d8, "GA_sheet1.png"),
                         "DWG-D8.1 General arrangement, sheet 1: profile and main deck 1:500, midship section "
                         "1:300, cargo configuration, main particulars (A3 original in d8/)", width_cm=15.0)
        f = figure_after(f._p, os.path.join(d8, "GA_sheet2.png"),
                         "DWG-D8.1 General arrangement, sheet 2: LNG storage aft and forward superstructure with "
                         "the bridge sight line 1:250, rule checks of the arrangement", width_cm=15.0)
        f = figure_after(f._p, os.path.join(d8, "LINES_plan.png"),
                         "Lines plan: sheer, half-breadth and body plans, hydrostatics check at the design draught",
                         width_cm=16.0)
        f = figure_after(f._p, os.path.join(d8, "3d", "view_iso_ghost.png"),
                         "3D model (d8/3d/azores_express.glb): containers in the holds and on deck, bulkheads, LNG "
                         "tank aft and deckhouse forward; hull shown transparent", width_cm=15.0)
        p = new_par(f._p,
                    "Findings of the arrangement (d8/d8_checks.txt). Collision bulkhead: SOLAS II-1/12 asks 170.08 "
                    "to 175.57 m from the AP (L_f 183.10 m, reference point P at 184.73 m with the bulb); the "
                    "program's fore peak (L_FP 15.1 m) puts it at 165.7 m, not OK. The GA places it at 171.0 m and "
                    "makes the 5.3 m behind it a deep ballast tank with fresh water above; hold 1 still ends at "
                    "165.7 m, so the capacity, weights and tanks of the program are unchanged. Next iteration: L_FP "
                    "about 9.8 m.")
        p = new_par(p._p,
                    "Deckhouse: on the forecastle at x 168.8-180.8 m, 5 tiers of 2.8 m, it follows the narrowing "
                    "forecastle (15.8 m wide aft, 6.1 m at the front): 132 m² a tier, against the 12 x 18 = 216 m² "
                    "of the program's tonnage block, so the GT is slightly high. Sight line ahead (SOLAS V/22.1.1): "
                    "the sea is hidden 108.7 m ahead of the bow at the design draught and 126.1 m in the ballast "
                    "departure (T_F 5.09 m), against 362 m; with the bridge forward no cargo stands ahead of the eye. "
                    "LNG storage: tank B/5 from the side and vent mast as in D7.6, all met.")
        new_par(p._p,
                "Propeller: D 5.55 m leaves about 0.55 m (0.10 D) to the hull above it, little for the KCS stern "
                "scaled to T 6.93 m (To be checked against class guidance on tip clearance); the 3D propeller uses "
                "the D6 data (P/D 1.12), not the SP02 package's (P/D 1.15). Not drawn: life-saving appliances, "
                "mooring and anchor gear, the gensets and the shaft generator (not asked for in DWG-D8.1).")

    fill("[Insert: the general arrangement", [
        "DWG-D8.1, the general arrangement, is drawn on two A3 sheets by d8/d8_ga.py from the program's ship: no "
        "dimension is typed by hand, and the DXF and PDF files are in d8/. Sheet 1 holds the profile and main deck "
        "(1:500), the midship section at bay 23 (1:300), the cargo configuration and the main particulars; sheet 2 "
        "the LNG storage aft (tank, tank connection space, bunkering stations P and S, vent mast) and the forward "
        "superstructure with the bridge sight line (1:250), with the rule checks. The lines plan (d8/d8_lines.py) "
        "gives the sheer, half-breadth and body plans and the hydrostatics check of D8.1.",
        "The 3D model (d8/d8_3d.py; d8/3d/azores_express.glb, offline viewer azores_express_3d.html) is built from "
        "the same offsets, with the containers in their 1,401 slots, the inner hull (w_DH 2.10 m, h_DB 1.35 m), the "
        "watertight and support bulkheads, the collision bulkhead, the hatch coamings and covers, the LNG tank with "
        "its tank connection space, and the deckhouse."], build_ga)


# ==== batch 4: summary (12 Dec) =======================================================================================
def batch_summary():
    fill("[Summary: the main findings and the design decisions", [
        "Approach and decisions. The design follows the volume-carrier sequence of Papanikolaou (2026) in the course "
        "program (v5.1), with the group's changes logged one by one (program/GROUP8_CHANGES.txt). D6 searched 640 "
        "combinations of the design variables for the least propulsion power that keeps the weekly round voyage, and "
        "added a check of IS Code 2008 Part A, which the least-power hull (D 11.88 m) fails. The chosen ship is the "
        "least-power candidate that passes it: a deep hull (D 14.79 m, five hold tiers, B/D 1.83) with the "
        "superstructure forward. A WinGD 5X62DF-S2.0 two-stroke dual-fuel engine drives a fixed-pitch propeller "
        "directly; a 2,000 kW shaft generator carries the 300 reefers at sea; one IMO type C tank of 377 m³ on deck "
        "over the engine room, its ends B/5 from the side, is bunkered at Lisbon every round voyage, with one round "
        "voyage of ULSFO as back-up. The design was frozen on 9 Dec; later findings are reported as limitations.",
        "Results. 1,401 TEU (678 in the hold, 723 on deck) on L 180.8 m, B 27.08 m, T 6.93 m, Δ 21,926 t. MCR "
        "9,690 kW gives 18.0 kn in service at 90 % MCR; the week needs 15.44 kn and leaves 6 h of margin. Price "
        "48.01 M€, RFR 515 €/TEU, of which 243 €/TEU are the ship's own costs and the rest port dues, cargo handling "
        "and fuel. EEDI 2.4 % under the requirement; CII C until 2032. The deepest draught, 8.16 m aft in the "
        "loaded conditions, stays 1.84 m under the 10.0 m limit of Praia da Vitória. The general arrangement, the lines plan and the 3D model are drawn from the "
        "program, and the slots drawn equal the program's count. The validation against real ships (D5) puts the "
        "power within about 11 % and shows the course light-ship formula about 11 % light.",
        "Specializations. SP02 matched propeller and engine with the course package: B-series, Z 4, D 5.54 m, engine "
        "rated 10,450 kW at 108 rpm. With the course's 5 % design margin this rating makes the EEDI fail by 2.7 %; "
        "the note gives the fixes. SP07 shows why the course's Baseline A (D 11.88 m) fails IS Code 2.2 and that the "
        "deep hull passes it in all six loading conditions, in the group's code and in the course's SP07 tool; with "
        "the ballast forward the loaded trim is 0.69-0.88 m.",
        "Weak points and next iteration. GM 0.35 m at departure and 0.31 m at arrival, near the 0.30 m limit, with "
        "1,200-1,590 t of double-bottom ballast in the loaded conditions; the EEDI with the SP02 rating; a "
        "light-running margin of 0.9 %; CII D from 2033; the collision bulkhead of the program at 165.7 m, outside "
        "SOLAS II-1/12 (drawn at 171.0 m); heel in port above 2° (anti-heeling tanks); a propeller tip clearance of "
        "0.10 D; and a ship outside the reference-ship envelope in length and draught. A next iteration would feed "
        "the SP02 engine rating back into D6, allow a larger propeller (D/T 0.80) or a derated six-cylinder engine, "
        "shorten the fore peak to about 9.8 m, and move the LCB aft or the LNG tank forward to cut the trim."])


BATCHES = {"d1d3": batch_d1d3, "d4d7": batch_d4d7, "d8": batch_d8, "summary": batch_summary}

if __name__ == "__main__":
    for b in sys.argv[1:] or ["d1d3"]:
        print("batch", b)
        BATCHES[b]()
    left = [p.text[:60] for p in doc.paragraphs if re.match(r"\s*\[[^\]]{20,}\]", p.text)]
    doc.save(REPORT)
    print(f"saved; {len(left)} long gaps left")
