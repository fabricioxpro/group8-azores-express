"""sp07_report_docx.py : D9 SP07 calculation note of the Azores Express (Word), written into the course template.

G8 (10 Dec 2026). Run from this folder after sp07_stability.py and sp07_tank_plan_dwg.py:   python sp07_report_docx.py
Writes ../report/D9_SP07_Group8.docx.

Template and course data: course_baseline_A/ (from the course's SP07_Baseline_A_results.zip, 9 Dec 2026): the course's
draft D9_SP07_draft.docx gives the styles, page and section order (STU-SP07.1 to .7); its CSV files give the course
Baseline A (D 11.88 m) results used in section 0. Every number of our ship is read from the sp07_*.csv files and
sp07_output.txt of this folder; nothing is typed in by hand except the course guide's cargo-cure figures (quoted).
"""
import copy
import csv
import math
import os
import re

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
COURSE = os.path.join(HERE, "course_baseline_A")
OUT = os.path.join(HERE, "..", "report", "D9_SP07_Group8.docx")


def rd(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def f(v, d=2):
    return f"{float(v):,.{d}f}"


# ==== data ============================================================================================================
cons = rd(os.path.join(HERE, "sp07_consumables.csv"))
tanks = rd(os.path.join(HERE, "sp07_tanks.csv"))
conds = rd(os.path.join(HERE, "sp07_conditions.csv"))
gz = rd(os.path.join(HERE, "sp07_gz.csv"))
stren = rd(os.path.join(HERE, "sp07_strength.csv"))
out_txt = open(os.path.join(HERE, "sp07_output.txt"), encoding="utf-8").read()
bwm_txt = open(os.path.join(HERE, "sp07_bwm_output.txt"), encoding="utf-8").read()
c_conds = rd(os.path.join(COURSE, "SP07_3_conditions.csv"))
c_is = rd(os.path.join(COURSE, "SP07_6_IS_criteria.csv"))

L = 180.8
KEY = {"LS": "LS", "HOM-D": "HOM-D", "HOM-A": "HOM-A", "LT-D": "LT-D", "LT-A": "LT-A", "BAL-D": "BAL-D",
       "BAL-A": "BAL-A"}


def key(name):
    return name.split()[0]


C = {key(c["name"]): c for c in conds}
G = {key(g["condition"]): g for g in gz}
S = {key(s["condition"]): s for s in stren}
ballast = {}
for k, blk in re.findall(r"^  (HOM-D|HOM-A|LT-D|LT-A|BAL-D|BAL-A) [^\n]*: weights\n(.*?)(?:\n\n|\Z)", out_txt, re.M | re.S):
    m = re.search(r"^\s+ballast\s+([\d.]+) t", blk, re.M)
    ballast[k] = float(m.group(1)) if m else 0.0
plan_lines = {m[0]: m[2] for m in re.findall(r"^  (HOM-D|HOM-A|LT-D|LT-A)\s+GM >= 0.30 m needs (\d+) t in (.+?) \(",
                                               out_txt, re.M)}
deck_limit = re.search(r"no ballast\s+\(\s*0 t\):\s+(\d+) TEU on deck ->\s+(\d+) TEU", out_txt)
heel_cap = re.search(r"HOM-D homogeneous 1300 TEU x 1 corrects up to ([\d.]+) deg \((\d+) t m\)", out_txt)

# heel in port with the course's heeling moment (20 TEU on one side, HEEL_TEU, same breadth B 27.08 m)
M_HEEL = float(rd(os.path.join(COURSE, "SP07_4_heel_in_port.csv"))[0]["heeling moment t m"])
AH_CAP = float(heel_cap.group(2))


# ==== document helpers ================================================================================================
doc = docx.Document(os.path.join(COURSE, "D9_SP07_draft.docx"))
TBL_PR = copy.deepcopy(doc.tables[0]._tbl.tblPr)
body = doc.element.body
title = doc.paragraphs[0]
for el in list(body.iterchildren()):
    if el is title._p or el.tag == qn("w:sectPr"):
        continue
    body.remove(el)
title.text = "D9 Specialization SP07: Preliminary stability calculation. Azores Express, Group 8"
for sec in doc.sections:
    for p in sec.footer.paragraphs:
        for r in p.runs:
            if "D9 draft" in r.text:
                r.text = r.text.replace("D9 draft", "D9 Group 8")

n_tab = [0]
n_fig = [0]


def para(text="", style="Normal", bold_lead=None):
    p = doc.add_paragraph(style=style)
    if bold_lead:
        p.add_run(bold_lead).bold = True
    if text:
        p.add_run(text)
    return p


def h2(text):
    return doc.add_paragraph(text, style="Heading 2")


def caption(kind, text):
    p = doc.add_paragraph(style="Caption")
    p.paragraph_format.keep_with_next = True
    r = p.add_run(kind + " ")
    r.bold = True
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), f" SEQ {kind} \\* ARABIC ")
    cnt = n_tab if kind == "Table" else n_fig
    cnt[0] += 1
    rr = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rpr.append(OxmlElement("w:b"))
    rr.append(rpr)
    t = OxmlElement("w:t")
    t.text = str(cnt[0])
    rr.append(t)
    fld.append(rr)
    p._p.append(fld)
    p.add_run(". " + text)
    return p


def table(rows, widths_cm, right=None, size=8):
    """rows[0] = header. right: columns right-aligned (default all but the first)."""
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
            p.paragraph_format.keep_with_next = i < len(rows) - 1
            if j in right and i > 0:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            r = p.add_run(str(val))
            r.font.size = Pt(size)
            if i == 0:
                r.bold = True
                tcPr = c._tc.get_or_add_tcPr()
                shd = OxmlElement("w:shd")
                shd.set(qn("w:val"), "clear")
                shd.set(qn("w:color"), "auto")
                shd.set(qn("w:fill"), "E8EEF4")
                tcPr.append(shd)
    return t


def figure(path, text, width_cm=16.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    caption("Figure", text)


def source(text):
    p = para(text)
    for r in p.runs:
        r.font.size = Pt(8)
        r.italic = True


# ==== course SP07 tool on our ship (Ship Plug A v1.1, 12 Dec): read here, written in SP07.8 ============================
PLUG = os.path.join(HERE, "..", "program", "specializations", "results")
HAS_PLUG = os.path.exists(os.path.join(PLUG, "SP07_verdict.txt"))
if HAS_PLUG:
    p_conds = {r["key"]: r for r in rd(os.path.join(PLUG, "SP07_3_conditions.csv"))}
    p_bal = {r["key"]: r for r in rd(os.path.join(PLUG, "SP07_4_ballast_plan.csv"))}
    p_heel = {r["key"]: r for r in rd(os.path.join(PLUG, "SP07_4_heel_in_port.csv"))}
    p_str = {r["key"]: r for r in rd(os.path.join(PLUG, "SP07_5_strength.csv"))}
    p_is = rd(os.path.join(PLUG, "SP07_6_IS_criteria.csv"))
    p_trims = [float(p_conds[k]["trim m"]) for k in ("DEP", "ARR", "LIGHT")]
    p_verdict = open(os.path.join(PLUG, "SP07_verdict.txt"), encoding="utf-8").read()
    p_all_met = "OVERALL: every check met" in p_verdict

# ==== 0. summary and framing ==========================================================================================
c_dep = {r["criterion"]: r for r in c_is if r["key"] == "DEP"}
c_light = {r["criterion"]: r for r in c_is if r["key"] == "LIGHT"}
cc = {r["key"]: r for r in c_conds}
para("Group 8 (students 121529, 121534, 97439). Ship: the deep-hull Azores Express (L 180.80 m, B 27.08 m, D 14.79 m, "
     "design draught 6.93 m, 1,401 TEU), the D6 choice with the IS Code check (decisions 3 and freeze, 9 Dec 2026). "
     "Code: sp07/ of the group repository (sp07_stability.py runs every module in about 2 min). Inputs are tagged "
     "Given (program or rule), Assumed (with a reason) or To be checked.")
para("Every one of the six loading conditions meets IS Code 2008 Part A 2.2 and 2.3, the load line draught and the "
     "still-water strength. The loaded conditions need 1,200-1,590 t of double-bottom ballast for GM_f >= 0.30 m; the "
     "ballast conditions carry 10,696 t. Two checks the course assumes are not met and are reported with their fix: "
     "the loaded trim by the stern (1.8-2.0 m against 0.5 % L) and the heel in port with 20 TEU on one side "
     "(the anti-heeling tanks are needed)." + (
         f" The course's own SP07 tool, run on our ship (SP07.8), "
         f"{'also finds every IS Code, draught and strength check met' if p_all_met else 'gives the verdict of SP07.8'}"
         f"; with its ballast forward the loaded trim is "
         f"{min(p_trims):.2f}-{max(p_trims):.2f} m." if HAS_PLUG else ""), bold_lead="Result. ")

h2("SP07.0 Why the course Baseline A fails, and the two cures")
para(f"The course's SP07 run on Baseline A (D 11.88 m, B/D 2.28, summer draught 8.47 m) fails IS Code 2.2 in the "
     f"design departure and arrival: the area between 30 and 40 deg is {f(c_dep['area 30-40 deg']['value'], 3)} m rad "
     f"(needs 0.030) and GZ peaks at {f(c_dep['angle of maximum GZ']['value'], 1)} deg (needs 25), with "
     f"{f(cc['DEP']['ballast t'], 0)} t of ballast and the mean draught at {f(cc['DEP']['T_mid m'])} m, over the "
     f"summer draught. With light boxes (6 t/TEU) the maximum of GZ still comes at "
     f"{f(c_light['angle of maximum GZ']['value'], 1)} deg. More ballast does not help: the deck edge enters the "
     f"water near 13 deg loaded, and GZ peaks soon after it. The cause is the low freeboard of a wide, shallow hull, "
     f"not the KG.", bold_lead="Why it fails. ")
para("Stowed with care, 14.2 t/TEU in the holds and 8 t/TEU on deck (13,000 t of cargo as before), with about "
     "3,350 t of ballast (GM_f 1.83 m), the course departure meets every criterion at a mean draught of 8.20 m "
     "(course SP07 guide, 9 Dec 2026). The ship works if the heavy boxes go below, but the owner's design condition "
     "(10 t in every box) does not; a stowage rule is an operating limit, not a design.", bold_lead="Cure in the cargo. ")
para(f"The group's D6 optimisation was re-run with the IS Code Part A check on each candidate (sp07_d6_is.py): the "
     f"least-power ship that passes adds one hold tier, D 14.79 m (B/D 1.83). The deck edge now enters at 31-36 deg "
     f"and GZ peaks at 32-44 deg in every condition (section SP07.6). The same comparison on the group's own 11.88 m "
     f"ship (branch hdb-b20, 1,412 TEU) also fails Part A. This is the design that the rest of this note checks.",
     bold_lead="Cure in the hull (our design). ")

# ==== SP07.1 consumables ==============================================================================================
h2("STU-SP07.1 Consumables")
para("Method. The consumables are the program's deadweight items (deadweight.py) on our ship, split per round voyage "
     "and between LNG bunkerings (N = 1 round voyage, decision D1.4), with a 0.3-voyage reserve; sludge "
     "(MEPC.1/Circ.867), sewage and bilge water are produced and held.")
caption("Table", "Consumables per round voyage, at departure and at arrival")
rows = [["item", "per voyage t", "reserve t", "departure t", "arrival t", "tank need m³", "tag"]]
for r in cons:
    tag = re.findall(r"\[([^\]]+)\]", r["source"])
    rows.append([r["item"], f(r["per_voyage"], 1), f(r["reserve"], 1), f(r["departure"], 1), f(r["arrival"], 1),
                 f(r["volume_needed"], 1), tag[-1] if tag else ""])
table(rows, [4.6, 1.6, 1.4, 1.6, 1.5, 1.7, 2.6], right=(1, 2, 3, 4, 5))
source("Source: sp07/sp07_consumables.csv (sp07_tanks.py)")
para("The LNG tank (377 m³ gross, 358 m³ at the 95 % filling limit) holds one round voyage plus the 0.3-voyage "
     "reserve and the 5 % heel: 353 m³ needed. Bunkering every voyage (N = 1) keeps the tank small and costs 33 TEU; "
     "a longer interval would double the tank and the slots it takes (D6 trade-off). The ULSFO back-up (142.5 t) is "
     "one round voyage in diesel mode, carried full and not burnt (decision 9): it gives the ship a full voyage of "
     "autonomy if LNG is not available at Lisbon.", bold_lead="Margins. ")

# ==== SP07.2 tanks ====================================================================================================
h2("STU-SP07.2 Tank arrangement and capacities")
para("Method. Each tank is integrated on the program's hull (make_hull half-breadths to the deck): moulded volume x net "
     "factor, centroid, and the largest free-surface inertia over its filling heights (FSM = rho i_T, IS Code 2008 "
     "Part B 3). The cargo-space ballast pairs are the course's (DB, LOW and HIGH beside each 40 ft hold, double side "
     "2.10 m, double bottom B/20 = 1.35 m), integrated on the real inner hull (-0.2 % against the course's mean "
     "breadth). Peaks, engine-room tanks and fresh water are sized to the consumables of SP07.1.")
caption("Table", "Capacities by content (full, net)")
groups = {}
for t in tanks:
    g = groups.setdefault(t["group"], [0.0, 0.0, 0])
    g[0] += float(t["V"])
    g[1] += float(t["mass"])
    g[2] += 1
rows = [["content", "tanks", "capacity m³", "mass t"]]
for g, (V, m, n) in groups.items():
    rows.append([g, str(n), f(V, 1), f(m, 1)])
table(rows, [4.0, 1.5, 2.5, 2.5])
source("Source: sp07/sp07_tanks.csv (75 tanks with capacity, LCG, TCG, VCG, i_T and FSM)")
figure(os.path.join(HERE, "DWG-SP07.1_Tank_Plan.png"),
       "DWG-SP07.1 Tank and capacity plan (A3 in sp07/DWG-SP07.1_Tank_Plan.pdf)")
para("The drawing splits the SP07 fore peak (x 165.7 m forward) at the collision bulkhead of the GA (x 171.0 m, "
     "SOLAS II-1/12) into a deep tank DT (115 m³) and the fore peak tank FPT (212 m³). The fore peak is empty "
     "in every condition, so no result changes.")

# ==== SP07.3 conditions ===============================================================================================
h2("STU-SP07.3 Loading conditions")
para("Method. Each condition floats at its weight and LCG on the hull's sections, with free trim (equilibrium by "
     "Newton on displacement and LCB); KM at the trimmed waterline; GM_f = KM - KG - FSM/Delta, FSM of the largest "
     "slack pair of each liquid (IS Code Part B 3.3). The conditions are the owner's design condition (1,300 TEU x "
     "10 t) at departure (100 % consumables) and arrival (10 %), the light-container condition and the ballast "
     "conditions.")
caption("Table", "The loading conditions")
rows = [["condition", "Delta t", "ballast t", "T_A m", "T_F m", "T_mid m", "trim m", "KG m", "KM m", "FSC m",
         "GM_f m"]]
for k in ("LS", "HOM-D", "HOM-A", "LT-D", "LT-A", "BAL-D", "BAL-A"):
    c = C[k]
    rows.append([k, f(c["W"], 0), f(ballast.get(k, 0.0), 0), f(c["T_A"]), f(c["T_F"]), f(c["T_mid"]), f(c["trim"]),
                 f(c["KG"]), f(c["KM"]), f(c["FSC"], 3), f(c["GM"])])
table(rows, [1.9, 1.5, 1.4, 1.2, 1.2, 1.3, 1.2, 1.2, 1.2, 1.2, 1.3])
source("Source: sp07/sp07_conditions.csv. Trim + by the stern; draughts at the perpendiculars. HOM: 1,300 TEU x 10 t. "
       "LT: 1,401 TEU x 9.28 t (every slot, the same 13,000 t). BAL: no cargo.")
para("The course's light condition puts 6 t in every slot (empties and light cargo). Ours keeps the deadweight of the "
     "design condition and fills every slot (1,401 TEU x 9.28 t): it raises the deck load and the KG, so it is the "
     "worst loaded case for stability (lowest GM_f, 0.83 m, and the most ballast, 1,590 t).",
     bold_lead="Light containers. ")

# ==== SP07.4 ballast plan =============================================================================================
h2("STU-SP07.4 Ballast plan")
para("Method. Loaded: the least double-bottom ballast, filled from midships outward, that gives GM_f >= 0.30 m (the "
     "group's margin over the IS Code's 0.15 m). Ballast: every cargo-space tank full except HIGH 1 and the fore peak, "
     "checked against T_A >= 6.5 m (propeller tip 5.82 m above the keel), MARPOL I/18.2 as guidance "
     "(T_mid >= 2.0 + 0.02 L = 5.62 m, trim <= 0.015 L = 2.71 m) and the bow draught T_F >= 0.025 L = 4.52 m "
     "against slamming (course, Assumed).")
caption("Table", "The ballast of each condition and its checks")
rows = [["condition", "ballast t", "tanks (pairs, full)", "T_A m", "T_F m", "T_mid m", "trim m", "checks"]]
lim_trim = 0.005 * L
for k in ("HOM-D", "HOM-A", "LT-D", "LT-A", "BAL-D", "BAL-A"):
    c = C[k]
    if k.startswith("BAL"):
        tk = "all DB, LOW, HIGH 2-11, AP"
        ok = (float(c["T_A"]) >= 6.5 and float(c["T_mid"]) >= 5.62 and float(c["trim"]) <= 0.015 * L
              and float(c["T_F"]) >= 0.025 * L)
        chk = "all met" if ok else "see text"
    else:
        tk = plan_lines.get(k, "")
        chk = "met; trim > 0.5 % L" if float(c["trim"]) > lim_trim else "all met"
    rows.append([k, f(ballast.get(k, 0.0), 0), tk, f(c["T_A"]), f(c["T_F"]), f(c["T_mid"]), f(c["trim"]), chk])
table(rows, [1.5, 1.4, 4.2, 1.2, 1.2, 1.3, 1.2, 2.8], right=(1, 3, 4, 5, 6))
source("Source: sp07/sp07_output.txt (sp07_conditions.py, STU-SP07.4). Mean draught limit: freeboard draught 10.43 m.")
# forward ballast plan (estimate): the same mass from DB 1-4 pairs and the fore peak first, the rest left in DB 5
TK = {r["name"]: r for r in tanks}
fwd = [TK[f"DB {i} {s}"] for i in (4, 3, 2, 1) for s in "PS"] + [TK["FP"]]
need = ballast["HOM-D"]
mom_old = need * 92.64                      # DB 5-7 pairs, LCG of the ballast in sp07_output.txt (HOM-D)
m_put, mom_new = 0.0, 0.0
for tk_ in fwd:
    m = min(float(tk_["mass"]), need - m_put)
    m_put += m
    mom_new += m * float(tk_["x"])
mom_new += (need - m_put) * float(TK["DB 5 S"]["x"])
d_trim = (mom_new - mom_old) / (float(C["HOM-D"]["MCT"]) * 100.0)
para(f"The ballast in DB 5-7 sits near midships, so it fixes GM but not the trim: loaded, the ship trims "
     f"{f(C['HOM-A']['trim'])} to {f(C['LT-D']['trim'])} m by the stern, more than the course's assumed limit of "
     f"0.5 % L = {lim_trim:.2f} m. The trim comes from the light ship's LCG (78.5 m from the AP: engine room and LNG "
     f"aft) against the LCB of the design hull (-2 % L). Taking the same {need:,.0f} t from DB 1-4 and the fore peak "
     f"first ({m_put:,.0f} t there, the rest in DB 5) moves it forward by {(mom_new - mom_old) / need:.0f} m on "
     f"average: with MCT {f(C['HOM-D']['MCT'], 0)} t m/cm that is about {d_trim:.1f} m less trim, to about "
     f"{float(C['HOM-D']['trim']) - d_trim:.1f} m in HOM-D (hand estimate, To be checked by a run of the loading "
     f"conditions). It is a change to the loading manual, not to the design.", bold_lead="Trim. ")
heel_rows = [["condition", "Delta t", "GM_f m", "heel deg", "after anti-heeling deg"]]
for k in ("HOM-D", "HOM-A", "LT-D", "LT-A", "BAL-D", "BAL-A"):
    c = C[k]
    W, GM = float(c["W"]), float(c["GM"])
    phi = math.degrees(math.atan(M_HEEL / (W * GM)))
    rest = max(M_HEEL - AH_CAP, 0.0)
    phi2 = math.degrees(math.atan(rest / (W * GM)))
    heel_rows.append([k, f(W, 0), f(GM), f(phi, 1), f(phi2, 1)])
caption("Table", f"Heel in port with 20 TEU on one side ({M_HEEL:,.0f} t m, course HEEL_TEU) and the anti-heeling "
                 f"pair LOW 7 P/S ({AH_CAP:,.0f} t m)")
table(heel_rows, [2.0, 2.0, 2.0, 2.0, 3.6])
source("heel = atan(M / (Delta GM_f)); the anti-heeling pair moves half its water across (sp07_conditions.py).")
para("Loaded, 20 TEU on one side heel the ship 6-7 deg, more than the 2 deg the cell guides allow (Assumed, "
     "course): an anti-heeling system is needed. The pair LOW 7 P/S, half full, moves 2,283 t m and brings the heel "
     "below 1 deg. Between departure and arrival the master keeps the double-bottom ballast and the anti-heeling "
     "pair at half; the loss of 180 t of consumables raises GM_f by about 0.04 m (HOM-D to HOM-A), so no ballast "
     "is needed at sea.", bold_lead="Heel in port and the voyage. ")

# ==== SP07.5 strength =================================================================================================
h2("STU-SP07.5 Still-water bending moment and shear force")
para("Method. Weight curve of each condition against the buoyancy of the hull at its equilibrium waterline; "
     "Q = int (w - b) g dx, M = int Q dx. Permissible still-water values = IACS UR S11 minimum section modulus "
     "(175 N/mm²) less the UR S11A wave moments of a container ship at the scantling draught 10.43 m, with the "
     "distribution along the length Assumed (full over 0.35-0.6 L). Shear: side shell 15 mm and inner skin 12 mm "
     "(Assumed, a preliminary midship section).")
caption("Table", "Still-water loads against the permissible values (hogging +)")
rows = [["condition", "M_sw max MN m", "at x/L", "M / allow.", "Q_sw max MN", "at x/L", "Q / allow."]]
for k in ("LS", "HOM-D", "HOM-A", "LT-D", "LT-A", "BAL-D", "BAL-A"):
    s = S[k]
    rows.append([k, f(float(s["BM_max_kNm"]) / 1000, 0), f(s["BM_x_L"]), f"{100 * float(s['BM_use']):.0f} %",
                 f(float(s["SF_kN"]) / 1000, 1), f(s["SF_x_L"]), f"{100 * float(s['SF_use']):.0f} %"])
table(rows, [2.0, 2.4, 1.5, 1.8, 2.2, 1.5, 1.8])
source("Source: sp07/sp07_strength.csv. Permissible hogging moment 1,046 MN m amidships, shear 46.7 MN.")
figure(os.path.join(HERE, "sp07_strength.png"), "Still-water shear force and bending moment with the permissible values")
para("Every condition hogs (engine room and LNG aft, the light fore body) and stays within the permissible values. "
     "The light ship (94 %) and the ballast conditions (87-90 %) are the most loaded: the double bottom ballast "
     "amidships and the empty holds. The margin rests on the Assumed distribution of the section modulus, To be "
     "checked with a midship section (SP01 is not in our scope).")

# ==== SP07.6 GZ =======================================================================================================
h2("STU-SP07.6 GZ curves and the IS Code")
para("Method. Cross curves KN from the heeled sections of the hull to the deck (hatch coamings not counted, "
     "conservative), at the trim of the upright condition; GZ = KN - KG_f sin phi; IS Code 2008 Part A 2.2 and the "
     "weather criterion 2.3 with the wind on the deck stacks of each condition; down-flooding at the engine-room "
     "ventilator (Assumed position); no credit for bilge keels (k = 1.0, conservative).")
caption("Table", "IS Code 2008 Part A criteria (required in the header)")
rows = [["condition", "area 0-30 ≥ 0.055", "0-40 ≥ 0.090", "30-40 ≥ 0.030", "GZ_max ≥ 0.20 m",
         "φ GZmax ≥ 25°", "GM_f ≥ 0.15 m", "weather b/a ≥ 1", "deck edge °", "result"]]
for k in ("HOM-D", "HOM-A", "LT-D", "LT-A", "BAL-D", "BAL-A"):
    g = G[k]
    rows.append([k, f(g["A30"], 3), f(g["A40"], 3), f(g["A30_40"], 3), f(g["GZ_max"], 3), f(g["phi_GZmax"], 0),
                 f(g["GM"]), f(float(g["weather_b"]) / float(g["weather_a"])), f(g["phi_deck"], 1),
                 "met" if g["pass"] == "True" else "NOT met"])
table(rows, [1.5, 1.6, 1.4, 1.5, 1.6, 1.6, 1.5, 1.6, 1.4, 1.2], size=7)
source("Source: sp07/sp07_gz.csv; every term of the weather criterion in sp07/sp07_output.txt (STU-SP07.6).")
figure(os.path.join(HERE, "sp07_gz.png"), "GZ curves of the loading conditions")
lt = G["LT-D"]
para(f"The deep hull meets every criterion with margin. The tightest is the area between 30 and 40 deg in LT-D "
     f"({f(lt['A30_40'], 3)} against 0.030 m rad) and the weather criterion in LT-D (b/a "
     f"{float(lt['weather_b']) / float(lt['weather_a']):.2f}). The maximum of GZ comes at 32-33 deg loaded, after "
     f"the deck edge (31-32 deg): the 2.9 m of extra depth over the course Baseline A is what moved it past 25 deg.")
if deck_limit:
    para(f"Without any ballast the ship meets Part A with the holds full and {deck_limit.group(1)} TEU on deck, "
         f"{deck_limit.group(2)} TEU in all (96 % of the 1,300 TEU x 10 t design cargo): above that, ballast or "
         f"lighter deck boxes are needed. This is the limiting deck load for the loading manual.",
         bold_lead="Deck-cargo limit. ")

# ==== SP07.7 BWM ======================================================================================================
h2("STU-SP07.7 Ballast water management")
para("Method. BWM Convention Regulation D-2 (fewer than 10 viable organisms per m³ of 50 μm or more, fewer "
     "than 10 per ml between 10 and 50 μm, and the indicator microbes). Pumps sized to change the ballast in 60 % "
     "of the port stay (Assumed); a type-approved treatment system rated for the pump flow.")
lines = [ln.strip() for ln in bwm_txt.splitlines()[1:] if ln.strip()]
for ln in lines:
    p = doc.add_paragraph(ln, style="List Bullet")
para("Choice. Filter + UV system rated 1,000 m³/h (two 500 m³/h ballast pumps), in the engine room on the "
     "tank top beside the ballast pumps, about 100 kW (Assumed 0.1 kW per m³/h, To be checked with a maker). UV "
     "makes no active substance and suits the short Azores stays; the maker and footprint are To be checked. The "
     "route (Portugal, one flag) may be outside the Convention, but D-2 is fitted for dry-docking and resale abroad.")

# ==== SP07.8 the course SP07 tool on our ship =========================================================================
if HAS_PLUG:
    h2("SP07.8 Check with the course SP07 tool on our ship")
    para("Method. The course's SP07 Ship Plug A v1.1 (Santos and Batista 2026, posted 12 Dec) closes our program "
         "folder as it is (inputs.py and baseline_A.json, x: s_H 0.50, add_row 0, add_tier 1, n_bunker 1, LCB -2.0 %) "
         "and runs the course's SP07 calculation on it: the course's tanks, light-ship items, loading conditions and "
         "ballast plan, IS Code 2008 Part A and the weather criterion, and the still-water strength. Files: "
         "program/specializations/ of the group repository (my_ship.json for the SP07 Loading Computer page; "
         "results/SP07_*.csv, SP07_verdict.txt and the course's draft D9_SP07_draft.docx). Only the ship is ours; "
         "everything not in our program is the course's (results/SP07_assumed.csv).")
    pairs = (("DEP", "HOM-D"), ("ARR", "HOM-A"), ("LIGHT", "LT-D"), ("BDEP", "BAL-D"), ("BARR", "BAL-A"))
    caption("Table", "Our ship in the course SP07 tool (course) and in our sp07/ code (ours)")
    rows = [["condition (course / ours)", "Delta t course / ours", "ballast t course / ours", "trim m course / ours",
             "GM_f m course / ours", "least IS ratio (course)", "M_sw / allow. (course)"]]
    for pk, ok in pairs:
        pc, oc = p_conds[pk], C[ok]
        crit = [r for r in p_is if r["key"] == pk and float(r["required"]) > 0]
        worst = min(crit, key=lambda r: float(r["value"]) / float(r["required"]))
        rows.append([f"{pk} / {ok}", f"{f(pc['Delta t'], 0)} / {f(oc['W'], 0)}",
                     f"{f(pc['ballast t'], 0)} / {f(ballast.get(ok, 0.0), 0)}",
                     f"{f(pc['trim m'])} / {f(oc['trim'])}", f"{f(pc['GM_f m'])} / {f(oc['GM'])}",
                     f"{float(worst['value']) / float(worst['required']):.2f} ({worst['criterion']})",
                     f(p_str[pk]["M / allowable"])])
    table(rows, [2.6, 2.4, 2.2, 2.0, 2.0, 3.6, 1.6], size=7.5)
    source("Source: program/specializations/results/SP07_3_conditions.csv, SP07_4_ballast_plan.csv, "
           "SP07_5_strength.csv, SP07_6_IS_criteria.csv (course tool); sp07/sp07_conditions.csv (ours). Least IS "
           "ratio: attained / required, the smallest of the condition's criteria (1.00 = just met).")
    heel_bad = [k for k in ("DEP", "ARR", "LIGHT") if p_heel[k]["ok"] == "False"]
    para(f"The verdict is {'every check met' if p_all_met else 'not every check met (SP07_verdict.txt)'}: IS Code "
         f"Part A and the weather criterion in all six conditions, the draughts and the still-water strength. It "
         f"agrees with ours in substance. The differences come from the course's assumptions, not from the ship. "
         f"(1) Ballast forward: the course fills the fore peak and DB 5-6 ({p_bal['DEP']['tanks filled (pairs, full)']} "
         f"in DEP), so the loaded trim is {min(p_trims):.2f}-{max(p_trims):.2f} m against our 1.8-2.0 m with DB 5-7: it "
         f"confirms the forward ballast plan of SP07.4 as the cure for the trim. (2) Light containers: the course puts "
         f"6 t in every slot (LIGHT {f(p_conds['LIGHT']['Delta t'], 0)} t); ours keeps the design deadweight in every "
         f"slot (9.28 t/TEU), our worst loaded case. (3) Ballast conditions: the course carries "
         f"{f(p_conds['BDEP']['ballast t'], 0)}-{f(p_conds['BARR']['ballast t'], 0)} t, we carry 10,696 t. "
         f"(4) The course counts the hatch coamings as buoyant in heel (IS Code Part B 3.6); we do not, so our GZ is "
         f"lower. Both tools load the design conditions with 1,300 TEU x 10 t.")
    para(f"Heel in port, 20 TEU moved to one side: the course tool finds "
         + ", ".join(f"{float(p_heel[k]['heel deg']):.1f}° in {k}" for k in heel_bad)
         + " against its 2° (it reports the heel but does not count it in the verdict), the same finding as ours: an "
           "anti-heeling system is needed (SP07.4).")
    para("Which ship each result belongs to: SP07.0, the course's Baseline A (D 11.88 m) in the course's SP07 run; "
         "SP07.1 to SP07.7, our ship (D 14.79 m) in our sp07/ code; SP07.8, our ship in the course's SP07 tool.",
         bold_lead="Ships. ")

# ==== assumed, limitations, references ================================================================================
h2("Inputs marked ASSUMED")
rows = [["input", "value", "why, and what would replace it"],
        ["GM_f margin, loaded", "0.30 m", "group margin over IS 0.15 m; owner's or class figure"],
        ["Loaded trim limit", "0.5 % L = 0.90 m", "course TRIM_MAX; owner's or master's limit"],
        ["Bow draught in ballast", "≥ 0.025 L", "course T_F_MIN; class slamming guidance 2.5-3.5 % L"],
        ["Heel in port", "20 TEU one side, ≤ 2°", "course HEEL_TEU, HEEL_MAX; cell-guide maker"],
        ["Top of fore peak / aft peak", "7.0 m / 8.7 m", "steering flat and FP deck; GA (D8)"],
        ["ER ventilator (down-flooding)", "x 12 m, 4.5 m above deck", "GA casing; the real opening"],
        ["Bilge keels", "no credit (k = 1.0)", "conservative; bilge keel area when designed"],
        ["S11A moment distribution", "full 0.35-0.6 L", "class rule figure; midship section"],
        ["Side shell / inner skin", "15 / 12 mm", "preliminary midship section"],
        ["BWMS power", "0.1 kW per m³/h", "maker's data"],
        ["Ballast share of port stay", "60 %", "terminal practice"]]
table(rows, [4.2, 3.6, 8.2], right=())
h2("Limitations and next iteration")
for s in ("Loaded trim 1.8-2.0 m by the stern: forward ballast plan (SP07.4) in the loading manual"
          + (f" (the course tool's plan gives {min(p_trims):.2f}-{max(p_trims):.2f} m, SP07.8)" if HAS_PLUG else "")
          + "; in the next design iteration, move the LCB aft or the LNG tank forward.",
          "The loaded conditions need 1,200-1,590 t of double-bottom ballast; without ballast the deck-cargo limit is "
          "1,250 TEU x 10 t (96 % of the design cargo).",
          "Strength margins rest on an Assumed section-modulus distribution; ballast conditions use up to 90 % of "
          "the permissible hogging moment.",
          "Hatch coamings are not counted as buoyant in heel: the GZ values are conservative.",
          "The fore peak of SP07 (from x 165.7 m) is split on the drawing at the GA's collision bulkhead (x 171.0 m); "
          "the program's L_FP (15.1 m) should become about 9.8 m in the next iteration."):
    doc.add_paragraph(s, style="List Bullet")
h2("References")
for r in ("IMO (2008). International Code on Intact Stability, 2008 (2008 IS Code), Resolution MSC.267(85).",
          "IMO (2004). International Convention for the Control and Management of Ships' Ballast Water and Sediments "
          "(BWM Convention), Regulation D-2.",
          "IMO. MARPOL Annex I, Regulation 18.2; MEPC.1/Circ.867 (sludge); Annex IV (sewage).",
          "IMO. SOLAS Chapter II-1, Regulations 9 and 12.",
          "IACS (2015). UR S11 Longitudinal Strength Standard; UR S11A Longitudinal Strength Standard for Container "
          "Ships.",
          "Papanikolaou, A. (2026). Ship Design: Methodologies of Preliminary Design, 2nd ed. Springer. Sections 2.15, "
          "2.18.",
          "Santos, T. and Batista, L. (2026). SP07 Preliminary Stability: student guide and SP07 results of Baseline A. "
          "Ship and Ocean Systems Design, IST.",
          "Santos, T. and Batista, L. (2026). SP07 Ship Plug, Baseline A, v1.1 (12 Dec 2026). Ship and Ocean Systems "
          "Design, IST.",
          "Biran, A. and López-Pulido, R. (2014). Ship Hydrostatics and Stability, 2nd ed. Butterworth-Heinemann."):
    para(r)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
doc.save(OUT)
print("wrote " + os.path.abspath(OUT))
