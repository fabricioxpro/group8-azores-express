"""sp02_report_docx.py : D9 SP02 calculation note of the Azores Express (Word), from the course SP02 package's draft.

G8 (10 Dec 2026). Run from this folder after the course SP02 package (program/specializations, my_design.py),
sp02_course_eedi.py and sp02_arrangement_dwg.py:   python sp02_report_docx.py
Writes ../report/D9_SP02_Group8.docx.

The package's draft (program/specializations/results/D9_SP02_draft.docx) already holds every table and figure of
STU-SP02.1 to .7 for our design. This script keeps them and replaces the draft's bracketed gaps with the group's text,
adds the EEDI consequence of the SP02 engine rating and the drawing DWG-SP02.1. Numbers are read from the package's CSV
files and sp02_course_eedi_output.txt.
"""
import copy
import csv
import os
import re

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "program", "specializations", "results")
OUT = os.path.join(HERE, "..", "report", "D9_SP02_Group8.docx")


def rows(name):
    with open(os.path.join(RES, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def kv(name, col="value"):
    return {r["quantity"]: r[col] for r in rows(name)}


RESIST = {float(r["V kn"]): r for r in rows("SP02_1_resistance.csv")}
MG = kv("SP02_2_margins.csv")
DES = kv("SP02_5_design.csv")
SR = kv("SP02_8_shaft_rudder.csv")
DSG = {r["quantity"]: r for r in rows("SP02_4_designs.csv")}
OPT = {r["point"]: r for r in rows("SP02_3_optimum_propellers.csv")}
CHK = [r for r in rows("SP02_4_checks.csv") if r["design"] == "the group's design"]
eedi = open(os.path.join(HERE, "sp02_course_eedi_output.txt"), encoding="utf-8").read()
E = {}
for key, pat in (("D6", r"D6 program.*?\s([\d,]+)\s+[\d,]+\s+[\d.]+\s+([\d.]+)\s+([+-][\d.]+%)\s+(\w+)"),
                 ("SP02", r"SP02 package, my_design.py.*?\s([\d,]+)\s+[\d,]+\s+[\d.]+\s+([\d.]+)\s+([+-][\d.]+%)\s+(\w+)"),
                 ("NODM", r"without the design margin.*?\s([\d,]+)\s+[\d,]+\s+[\d.]+\s+([\d.]+)\s+([+-][\d.]+%)\s+(\w+)")):
    m = re.search(pat, eedi)
    E[key] = dict(MCR=m.group(1), att=m.group(2), margin=m.group(3), res=m.group(4))
req = re.search(r"required EEDI ([\d.]+)", eedi).group(1)


def g(name, d=0):
    return f"{float(name):,.{d}f}"


r18 = RESIST[18.0]
PB_service = float(DSG["P_B in service kW"]["the group's design"].replace(",", ""))
LRM = float(MG["light-running margin obtained"])
P_PTO = float(DES["PTO shaft power at sea (Baseline A (electric.py))"])
P_PTI = float(DES["PTI shaft power from the gensets"])
V_PTI = float(DES["speed on the gensets through the PTI (service resistance)"])
P_VOP = float(DES["engine at V_OP with the PTO, CPP at nominal speed"])

GAPS = {
    "[Compare with the Baseline": (
        f"At 18 kn the calm-water resistance is {g(r18['R_T kN'])} kN (P_E {g(r18['P_E kW'])} kW). With the course's "
        f"eta_0 = 0.60 the Baseline estimate is P_B = {g(r18['P_B Baseline A kW (eta_0 0.60)'])} kW on trial. The "
        f"B-series propeller that fits the stern (D <= 0.70 T = 5.55 m) reaches eta_0 = {float(MG['open water eta_0']):.3f} "
        f"in service, so eta_0 = 0.60 overestimates the efficiency by about "
        f"{100 * (0.60 / float(MG['open water eta_0']) - 1):.0f} % and underestimates the power by the same amount at "
        f"every speed: the propeller is heavily loaded (small diameter for the thrust; K_T/J^2 high). D6 used "
        f"eta_0 = 0.589 (the group's STU-D3.3 value for D = 0.80 T), close to the package's result."),
    "[Design statement": (
        "Design condition: the contract speed 18.0 kn (Key decision 2) with the hull fouled and the sea up (service), "
        "the engine at its CSR. Margins: design margin 5 % on the Holtrop-Mennen resistance (course value, the "
        "method's uncertainty at this stage); sea margin 10 % (Key decision 7: short sheltered route, frequent hull "
        "cleaning in the weekly service; Klein Woud and Stapersma give 10-25 %); engine margin CSR/MCR = 0.90 "
        "(program ENGINE_LOAD). Efficiencies: shafting 0.99 (direct drive, no gearbox), hull efficiency "
        f"{float(MG['hull efficiency eta_H']):.3f} and relative rotative {float(MG['relative rotative eta_R']):.3f} "
        "from Holtrop-Mennen. Assumptions: calm deep water; the wake and thrust deduction of the Baseline's form."),
    "[Compare the trial": (
        f"The program's optimum (five blades, geared four-stroke at 112 rpm) is the same diameter at every point: the "
        f"stern caps D at 5.55 m. Trial, service and top-speed propellers differ only in P/D (1.00-1.04) and eta_0 "
        f"({float(OPT['trial']['eta_0']):.3f}, {float(OPT['service']['eta_0']):.3f}, {float(OPT['top']['eta_0']):.3f}). "
        f"Our design uses four blades on a direct-drive two-stroke at 108 rpm: a higher pitch (P/D 1.15) for the lower "
        f"speed, eta_0 {float(MG['open water eta_0']):.3f} in service, {PB_service:,.0f} kW at 18 kn. The design "
        f"condition is the service point: designed there, the propeller absorbs the CSR in service at the nominal "
        f"speed and runs lighter on trial, so the fouled hull does not overload the engine (Klein Woud and Stapersma "
        f"11.2). Designed on trial, it would demand more torque than the engine gives once the hull fouls."),
    "[Describe the propeller": (
        f"Propeller: Wageningen B-series, fixed pitch, Z = 4, D = {float(DES['propeller diameter']):.2f} m, "
        f"P/D = {float(DES['pitch ratio P/D (design)']):.2f}, A_E/A_0 = {float(DES['blade area AE/A0']):.2f} (above the "
        f"Keller minimum 0.68), right-handed, moderate skew (about 20 deg, Assumed) for the wake of a single screw, "
        f"nickel-aluminium bronze (Assumed). Four blades are the usual choice "
        f"for a single-screw feeder of this power and pass the package's blade-area check. Engine: WinGD 5X62DF-S2.0, two-stroke "
        f"low-pressure dual-fuel, 5 cylinders, bore 620 mm, derated to SMCR 10,450 kW at 108 rpm (2,090 kW per "
        f"cylinder, inside the X62DF-S2.0 rating field R1 2,110 kW/cyl at 108 rpm, R3 1,600 kW/cyl at 82 rpm; "
        f"wingd.com, checked 7 Dec 2026). Same rating in gas and diesel mode (Otto cycle in gas mode, pilot fuel "
        f"1 g/kWh); Tier III in gas mode without after-treatment. SFOC and the load diagram To be checked in the "
        f"WinGD X62DF-S2.0 Marine Installation Manual."),
    "[Check the margins": (
        f"Service at 18 kn: {PB_service:,.0f} kW at {DSG['propeller rpm in service at 18 kn']['the group' + chr(39) + 's design']} rpm, "
        f"inside the CSR (9,405 kW) and the torque limit in both modes. The two-stroke X-DF has the same rating in gas "
        f"and diesel mode, so the gas mode does not limit the ship; on the program's four-stroke the gas limit fails "
        f"(the package's check). The light-running margin is {100 * LRM:.1f} %, far below the 5-6 % wanted for a fixed "
        f"pitch propeller: on trial the propeller turns only {100 * LRM:.1f} % faster at the CSR power, so after "
        f"fouling the engine reaches its torque limit before its nominal speed. Fixes: a lighter pitch (lower P/D, sized "
        f"for 5 % at a small loss of eta_0), or a CPP. The design keeps P/D 1.15 (design freeze) and reports "
        f"the margin as a weak point."),
    "[Size the PTO": (
        f"Shaft generator/motor on the propeller shaft (Key decision 5), rated 2,000 kW, with a frequency converter so "
        f"that it works at any shaft speed with the fixed-pitch propeller (the package's table assumes a CPP at the "
        f"nominal speed; with the converter the FPP follows the propeller curve). PTO mode at sea: {P_PTO:,.0f} kW to "
        f"the switchboard, the engine at {P_VOP:,.0f} kW at the operating speed 15.44 kn (within the CSR), the gensets "
        f"stopped: the sea load runs on gas. PTI (take-home) mode: the gensets drive the motor with {P_PTI:,.0f} kW at "
        f"the shaft, {V_PTI:.1f} kn against the service resistance, enough to reach port if the main engine is down. "
        f"Booster mode is not used. These electric powers are the inputs of the load balance (SP03, not in our scope)."),
}


def para_after(p, text, style=None):
    new = OxmlElement("w:p")
    p._p.addnext(new)
    np = docx.text.paragraph.Paragraph(new, p._parent)
    np.style = style or "Normal"
    if text:
        np.add_run(text)
    return np


def plain(p):
    """Drop the draft's gap shading and alignment from a paragraph whose gap we filled."""
    ppr = p._p.pPr
    if ppr is not None:
        for tag in ("w:shd", "w:jc", "w:pBdr"):
            for el in ppr.findall(qn(tag)):
                ppr.remove(el)


doc = docx.Document(os.path.join(RES, "D9_SP02_draft.docx"))
doc.paragraphs[0].text = "D9 Specialization SP02: Hull, propeller and engine matching. Azores Express, Group 8"
intro = [p for p in doc.paragraphs if p.text.startswith("A draft written") or p.text.startswith("This draft describes")]
intro[0].text = (
    "Group 8 (students 121529, 121534, 97439). Ship: the deep-hull Azores Express (L 180.80 m, B 27.08 m, D 14.79 m, "
    "design draught 6.93 m, 1,401 TEU, contract speed 18.0 kn). Tables and figures come from the course SP02 package "
    "run with the group's design (program/specializations/my_design.py: WinGD 5X62DF-S2.0, four-blade B-series "
    "propeller); the inputs are tagged GROUP, FIXED or ASSUMED. The text, the EEDI consequence and the drawing "
    "DWG-SP02.1 are the group's (sp02/ of the group repository).")
intro[1].text = (
    f"Result. The propeller and engine meet every check of the package in both modes: 18.05 kn at the CSR in service, "
    f"18.72 kn on trial. Two weak points are reported with their fixes: the light-running margin is {100 * LRM:.1f} % "
    f"(5-6 % wanted), and the engine rating that SP02 needs (SMCR {E['SP02']['MCR']} kW, with the 5 % design margin) "
    f"makes the attained EEDI {E['SP02']['att']} against {req} required ({E['SP02']['margin']}: not met), where D6, with "
    f"{E['D6']['MCR']} kW, met it ({E['D6']['margin']}).")

for p in list(doc.paragraphs):
    for key, text in GAPS.items():
        if p.text.startswith(key):
            p.text = text
            plain(p)
    if p.text.startswith("[DWG-SP02.1"):
        p.text = ""
        plain(p)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(os.path.join(HERE, "DWG-SP02.1_Propulsion_Arrangement.png"), width=Cm(16.0))
        c = para_after(p, "Figure. DWG-SP02.1 Propulsion arrangement (A3 in sp02/DWG-SP02.1_Propulsion_Arrangement.pdf)",
                       style="Caption")
        n = para_after(c, (
            f"Least shaft diameters by IACS UR M68.4: propeller shaft {g(SR['propeller shaft, least diameter'])} mm, "
            f"intermediate shaft {g(SR['intermediate shaft, least diameter'])} mm (sigma_B 600 N/mm2). Rudder: "
            f"semi-balanced, 20.3 m2 drawn against {g(SR['rudder area, DNV guide'], 1)} m2 of the DNV guide. The propeller "
            f"tip is 0.50 m (0.09 D) under the hull, low against the usual 0.2 D: the GA's propeller position and the "
            f"D <= 0.70 T cap leave no room; a next iteration would lower the shaft or raise the counter. The aft peak "
            f"(course L_AP 4.0 m) puts the propeller 1.0 m aft of the aft peak bulkhead, so the stern tube runs in the "
            f"skeg under the engine room."), style="Normal")

# EEDI section before the ASSUMED inputs
anchor = next(p for p in doc.paragraphs if p.text.startswith("Inputs marked ASSUMED"))
prev = anchor._p.getprevious()
prev_p = docx.text.paragraph.Paragraph(prev, anchor._parent) if prev is not None else anchor
h = para_after(prev_p, "SP02 and the EEDI: consequence for the design", style="Heading 2")
t = (f"The program (D6) sized the engine without a design margin and with eta_0 0.589: MCR {E['D6']['MCR']} kW, attained "
     f"EEDI {E['D6']['att']} against {req} ({E['D6']['margin']}, met). SP02, with the course's 5 % design margin and "
     f"the propeller that fits the stern (eta_0 {float(MG['open water eta_0']):.3f}), needs SMCR {E['SP02']['MCR']} kW: "
     f"the EEDI rises to {E['SP02']['att']} ({E['SP02']['margin']}, not met). Without the design margin SP02 needs "
     f"{E['NODM']['MCR']} kW and the EEDI is {E['NODM']['att']} ({E['NODM']['margin']}, met). Only the EEDI was "
     f"recomputed (sp02/sp02_course_eedi.py); fuel, CII and RFR would rise a little with the larger engine.")
p1 = para_after(h, t, style="Normal")
p2 = para_after(p1, "Fixes for a next iteration, each with its cost:", style="Normal")
last = p2
for s in ("Narrower design margin (2-3 %) once the resistance is confirmed by a model test: EEDI met; risk of a "
          "slower ship if the prediction is optimistic.",
          "Larger propeller (D/T 0.80, as the group's own SP02 used): eta_0 about 0.59; needs a deeper stern or "
          "less tip clearance.",
          "Six-cylinder derated engine (lower SFOC at the same power): EEDI counts the rating, so it helps only "
          "through the SFOC; more cost and length.",
          "Feed the SP02 rating back into D6 and let the optimiser choose a slightly faster hull form or lower "
          "contract speed (17.5 kn)."):
    last = para_after(last, s, style="List Bullet")

for sec in doc.sections:
    for fp in sec.footer.paragraphs:
        for r in fp.runs:
            if "draft" in r.text:
                r.text = r.text.replace("D9 draft", "D9 Group 8").replace("draft", "Group 8")

left = [p.text for p in doc.paragraphs if p.text.strip().startswith("[")]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
doc.save(OUT)
print("gaps left:", left)
print("wrote " + os.path.abspath(OUT))
