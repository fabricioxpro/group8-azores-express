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


def figure_after(after_el, path, text, width_cm=15.5):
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


BATCHES = {"d1d3": batch_d1d3}

if __name__ == "__main__":
    for b in sys.argv[1:] or ["d1d3"]:
        print("batch", b)
        BATCHES[b]()
    left = [p.text[:60] for p in doc.paragraphs if re.match(r"\s*\[[^\]]{20,}\]", p.text)]
    doc.save(REPORT)
    print(f"saved; {len(left)} long gaps left")
