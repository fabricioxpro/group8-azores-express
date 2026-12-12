"""datasheet.py : 0.4 Datasheet of the Azores Express on the course template (one A4 page), and the same page in D10.

G8 (12 Dec 2026). Run from the repository root:   python report/datasheet.py
Writes report/0.4_Datasheet_G8.docx (the hand-in page) and, if D10 has no datasheet page yet, inserts it at the start
of chapter D10 of report/Group8_Report.docx (backup: report/backup/Group8_Report_before_D10_2026-12-12.docx).
Template: course repo groups/G8/0.4_Datasheet_Template_G8.pdf (fields, units and order kept).
Every value is the report's: program/results/D10_datasheet.csv, D4_voyage.csv, D4_finance.csv, D3_power.csv,
d8/d8_layout.json and the D7 / D9 text, as noted beside each line.
"""
import csv
import json
import os
import sys

import docx
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RES = os.path.join(ROOT, "program", "results")
OUT = os.path.join(ROOT, "report", "0.4_Datasheet_G8.docx")
REPORT = os.path.join(ROOT, "report", "Group8_Report.docx")
GA = os.path.join(ROOT, "d8", "GA_sheet1.png")
PROFILE = os.path.join(ROOT, "report", "datasheet_ga_profile.png")


def rows(name):
    with open(os.path.join(RES, name), newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


ds = {r[0]: r[1] for r in rows("D10_datasheet.csv")[1:] if len(r) > 1}
voy = {r[1]: r for r in rows("D4_voyage.csv")[1:]}
lay = json.load(open(os.path.join(ROOT, "d8", "d8_layout.json")))
rv = voy["total"]                                     # round voyage: hours, LNG t, gas oil t
loa = lay["x_max"] - lay["x_min"]


def n(key, d=0):
    return f"{float(ds[key]):,.{d}f}"


PRINCIPAL = [
    ("Length overall, LOA", f"{loa:.2f} m"),                                   # d8_layout.json (D8)
    ("Length between perpendiculars, LPP", f"{n('L_BP', 2)} m"),
    ("Beam, B", f"{n('B', 2)} m"),
    ("Depth, D", f"{n('D', 2)} m"),
    ("Design draught, T", f"{n('T design', 2)} m"),
    ("Block coefficient, CB", n("C_B", 3)),
    ("Displacement, Δ", f"{n('displacement')} t"),
    ("Lightship", f"{n('light ship')} t"),
    ("Deadweight, DWT", f"{n('deadweight (design)')} t"),
    ("Capacity", f"{n('TEU capacity')} TEU (hold 678 + deck 723)"),           # D8.2
    ("Gross tonnage", f"{n('GT')} GT"),
]
MACHINERY = [
    ("Main engine or motors", "WinGD 5X62DF-S2.0, two-stroke dual-fuel (LNG), direct drive"),   # decision 5, D9.1
    ("Installed power (MCR)", f"{n('MCR')} kW (D6); engine rated 10,450 kW at 108 rpm (SP02, D9.1)"),
    ("Propeller(s)", "1 × 5.55 m, fixed pitch, 4 blades"),                     # D3.3 (SP02: 5.54 m)
    ("Generators and PTI/PTO", "4 × 900 kW gensets; shaft generator/motor 2,000 kW"),  # D3.3, D9.1
    ("Energy storage", f"{n('LNG tank')} m³ LNG (type C)"),
    ("Bow thruster", "836 kW"),                                                # D3.3
]
PERFORMANCE = [
    ("Service speed", f"{n('contract speed', 1)} kn at 90 % MCR, T = {n('T design', 2)} m"),
    ("Round voyage or loop", f"7 days (weekly; {float(rv[2]):.1f} h at {n('operating speed', 2)} kn)"),
    ("Fuel or energy per voyage", f"{float(rv[3]):.1f} t LNG + {float(rv[4]):.1f} t gas oil"),
]
COMPLIANCE = [
    ("Attained / required EEDI", f"{n('EEDI attained', 2)} / {n('EEDI required', 2)} g CO₂/t·nm"),
    ("CII rating", f"{ds['CII rating 2029']} (2029; C to 2032, D from 2033)"),     # D7.1
    ("GM, design condition", f"{float(ds['GM departure']):.2f} m"),
    ("Freeboard, summer", "4,374 mm"),                                         # D7.4
]
ECONOMICS = [
    ("Building cost", f"{float(ds['price']) / 1e6:.2f} M€"),
    ("Required freight rate", f"{float(ds['RFR']):.0f} €/TEU"),
    ("NPV", "0 M€ at the RFR (8 %); +47.96 M€ at 1.1 RFR"),                    # D4.2 NPV table
    ("Class and flag", "Bureau Veritas · Portugal"),
]


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear")
    s.set(qn("w:color"), "auto")
    s.set(qn("w:fill"), fill)
    tcPr.append(s)


def borders(tbl):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), "8A9BB0")
        b.append(e)
    tblPr.append(b)


def run(p, text, size=8.5, bold=False, color=None):
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.bold = bold
    if color:
        r.font.color.rgb = RGBColor.from_string(color)
    return r


def block_table(doc, left, right, after=None):
    """A 4-column table: two blocks side by side, each (title, [(label, value), ...])."""
    nrow = 1 + max(len(left[1]), len(right[1]))
    t = doc.add_table(rows=nrow, cols=4)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t)
    widths = [Cm(3.9), Cm(5.0), Cm(3.6), Cm(5.5)]
    for i in range(nrow):
        for j in range(4):
            c = t.cell(i, j)
            c.width = widths[j]
            c.paragraphs[0].paragraph_format.space_after = Pt(0)
            c.paragraphs[0].paragraph_format.space_before = Pt(0)
    for col, (title, items) in ((0, left), (2, right)):
        if title is None:
            continue
        run(t.cell(0, col).paragraphs[0], title, 9, True)
        run(t.cell(0, col + 1).paragraphs[0], "Value", 9, True)
        shade(t.cell(0, col), "E8EEF4")
        shade(t.cell(0, col + 1), "E8EEF4")
        for i, (lab, val) in enumerate(items, start=1):
            run(t.cell(i, col).paragraphs[0], lab)
            run(t.cell(i, col + 1).paragraphs[0], val)
    if after is not None:
        after.addnext(t._tbl)
    return t


def build(doc, body_start=None):
    """Adds the datasheet page to doc (at the end)."""
    p = doc.add_paragraph()
    run(p, "Azores Express – Datasheet", 16, True, "1F3A5F")
    p.paragraph_format.space_after = Pt(0)
    p = doc.add_paragraph()
    run(p, "0.4 Datasheet · Ship Design Project 2026 · Group 8 · Baseline A · One A4 page, part of D10", 8.5,
        color="555555")
    block_table(doc, ("Principal particulars", PRINCIPAL), ("Machinery and energy", MACHINERY + [("", "")]
                                                             + [("Performance", "Value")] + PERFORMANCE))
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    block_table(doc, ("Compliance", COMPLIANCE), ("Economics", ECONOMICS))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.add_run().add_picture(PROFILE, width=Cm(17.5))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run(p, "General arrangement, profile (DWG-D8.1 sheet 1). Values as in the report: D6 design (program), "
           "SP02 engine rating in D9.1.", 7.5, color="555555")
    p = doc.add_paragraph()
    run(p, "T. Santos, L. Batista · Ship and Ocean Systems Design 2026 · 0.4 Datasheet Template, Group 8 · "
           "filled by Group 8 (students 121529, 121534, 97439)", 7, color="777777")


def bold_subheaders(doc):
    """The 'Performance / Value' line inside the machinery block is a sub-header: bold and shaded."""
    for t in doc.tables:
        for r in t.rows:
            if r.cells[2].text == "Performance":
                for c in (r.cells[2], r.cells[3]):
                    for rr in c.paragraphs[0].runs:
                        rr.bold = True
                        rr.font.size = Pt(9)
                    shade(c, "E8EEF4")


def main():
    Image.open(GA).crop((85, 105, 3240, 880)).save(PROFILE)
    # the hand-in page
    d = docx.Document()
    s = d.sections[0]
    s.page_width, s.page_height, s.orientation = Cm(21.0), Cm(29.7), WD_ORIENT.PORTRAIT
    s.left_margin = s.right_margin = Cm(1.5)
    s.top_margin = s.bottom_margin = Cm(1.5)
    d.styles["Normal"].font.name = "Calibri"
    build(d)
    bold_subheaders(d)
    d.save(OUT)
    print("wrote " + os.path.abspath(OUT))

    # the same page at the start of D10
    rep = docx.Document(REPORT)
    if any(p.text.startswith("Azores Express – Datasheet") for p in rep.paragraphs):
        print("D10 already has the datasheet page: report unchanged")
        return
    h = next(p for p in rep.paragraphs if p.style.name == "Heading 1" and p.text.startswith("D10"))
    from docxcompose.composer import Composer
    intro = docx.oxml.OxmlElement("w:p")
    h._p.addnext(intro)
    ip = docx.text.paragraph.Paragraph(intro, h._parent)
    ip.add_run("The one-page datasheet (0.4, course template) comes first; the program's full datasheet table "
               "follows it. The hand-in page is also kept as report/0.4_Datasheet_G8.docx.")
    body = rep.element.body
    comp = Composer(rep)
    page = docx.Document(OUT)
    comp.insert(list(body).index(intro) + 1, page)
    comp.save(REPORT)
    print("inserted the datasheet page at the start of D10")


if __name__ == "__main__":
    main()
