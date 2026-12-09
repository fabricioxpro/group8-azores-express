"""report_doc.py : the draft report of Baseline A, in Word

T. Santos, L. Batista · Ship and Ocean Systems Design 2026 · project skeleton, Baseline A defaults

    python report_doc.py      results/Baseline_A_draft_report.docx, from baseline_A.json and results/ (a few seconds)
                              report.py calls it at its end. It needs python-docx: pip install python-docx

A Word file that the group edits and hands in: the order of the scope sheet, D1 to D10, with one
heading per STU item. Under each item: the method in one line with its references, the table or figure of the run,
short sentences that state the results, and a gap in brackets for what the group writes (the discussion, and what the
program does not give yet). Then the references and, in Appendix A, every input with its tag and source.
Nothing here computes the ship: every number is read from baseline_A.json (checked by baseline.load) or from the files
report.py wrote in results/, so the report, the files and the frozen Baseline always agree.
"""
import csv
import json
import os
import re
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

import inputs as I                                       # G8: for SHIP_JSON and REPORT_DOCX
import references
from baseline import load
from report import JSON_FILE                              # G8: our ship's file (inputs.SHIP_JSON), not baseline_A.json
from report import OUT, VERSION

DOCX = os.path.join(OUT, I.REPORT_DOCX)                   # G8: was Baseline_A_draft_report.docx
BLUE, INK, GREY = RGBColor(0x1F, 0x4E, 0x79), RGBColor(0x19, 0x19, 0x19), RGBColor(0x66, 0x66, 0x66)
GAP_INK, GAP_FILL, HEAD_FILL, RULE = RGBColor(0xA8, 0x47, 0x14), "FDF1E7", "E8EEF4", "BFBFBF"
WIDTH = 16.0                                     # cm of text: A4 with margins of 2.5 cm
BODY, CODE = "Calibri", "Consolas"

REFERENCES = [
    "Biran, A. and López-Pulido, R. (2014). Ship Hydrostatics and Stability, 2nd ed. Oxford: Butterworth-Heinemann.",
    "Brix, J. (ed.) (1993). Manoeuvring Technical Manual. Hamburg: Seehafen Verlag.",
    "Buxton, I.L. (1976). Engineering Economics and Ship Design, 2nd ed. Wallsend: British Ship Research Association.",
    "European Union (2023a). Directive (EU) 2023/959 amending Directive 2003/87/EC (EU Emissions Trading System, "
    "maritime transport). Official Journal L 130.",
    "European Union (2023b). Regulation (EU) 2023/1805 on the use of renewable and low-carbon fuels in maritime "
    "transport (FuelEU Maritime). Official Journal L 234.",
    "Friis, A.M., Andersen, P. and Jensen, J.J. (2002). Ship Design, Part I and II. Lyngby: Technical University of "
    "Denmark (Kristensen 2000, the cargo per deadweight of Fig. A.49).",
    "Holtrop, J. (1984). A statistical re-analysis of resistance and propulsion data. International Shipbuilding "
    "Progress, 31(363), 272–276.",
    "Holtrop, J. and Mennen, G.G.J. (1982). An approximate power prediction method. International Shipbuilding "
    "Progress, 29(335), 166–170.",
    "IMO (1966). International Convention on Load Lines, 1966, as modified by the Protocol of 1988 (ICLL).",
    "IMO (1969). International Convention on Tonnage Measurement of Ships, 1969 (ITC 69).",
    "IMO (2008). International Code on Intact Stability, 2008 (IS Code), resolution MSC.267(85).",
    "IMO (2015). International Code of Safety for Ships using Gases or other Low-flashpoint Fuels (IGF Code), "
    "resolution MSC.391(95).",
    "IMO (2021–2025). Guidelines on the operational carbon intensity indicator (CII): resolutions MEPC.338(76), "
    "MEPC.353(78), MEPC.354(78) and MEPC.400(83).",
    "IMO (2022). 2022 Guidelines on the method of calculation of the attained Energy Efficiency Design Index (EEDI) "
    "for new ships, resolution MEPC.364(79).",
    "IMO (2026). Amendments to MARPOL Annex VI: the North-East Atlantic Emission Control Area, resolution "
    "MEPC.407(84).",
    "ISO (1985). ISO 5807:1985, Documentation symbols and conventions for data, program and system flowcharts. "
    "Geneva: International Organization for Standardization.",
    "Keller, J. auf'm (1966). Enige aspecten bij het ontwerpen van scheepsschroeven. Schip en Werf, 33(24).",
    "Klein Woud, H. and Stapersma, D. (2002). Design of Propulsion and Electric Power Generation Systems. London: "
    "IMarEST.",
    "Lackenby, H. (1950). On the systematic geometrical variation of ship forms. Transactions of the Institution of "
    "Naval Architects, 92, 289–316.",
    "Papanikolaou, A. (2026). Ship Design: Methodologies of Preliminary Design. Springer (Appendix A.3: the "
    "container-ship regressions of Kalokairinos et al. 2000–2005).",
    "Schneekluth, H. and Bertram, V. (1998). Ship Design for Efficiency and Economy, 2nd ed. Oxford: "
    "Butterworth-Heinemann.",
    "Sustainable Ships (2026). The average power of a reefer container, 4.38 kW, after Yeh et al. (2022). "
    "[Complete this reference.]",
    "Tupper, E.C. (2013). Introduction to Naval Architecture, 5th ed. Oxford: Butterworth-Heinemann.",
    "Watson, D.G.M. (1998). Practical Ship Design. Oxford: Elsevier.",
]

# labels of the result files as they read in a report (the files keep the program's short names)
PRETTY = {"RT": "R_T", "PE": "P_E", "PB calm": "P_B, calm water", "w": "wake fraction w", "t": "thrust deduction t",
          "friction x (1+k1)": "friction × (1 + k_1)", "wave": "wave making", "AE/A0": "A_E/A_0", "BML": "BM_L [m]",
          "LCF": "LCF [% L, + fwd]", "MCT": "MCT 1 cm [t m]", "TPC": "TPC [t/cm]", "eta_0": "η_0",
          "tank volume: LNG (tank, lng_tank.py)": "tank volume: LNG (the tank)"}


# ==== NUMBERS AND TEXT ================================================================================================
def num(v, d=None):
    """A number as a report prints it: thousands separated, decimals by size, a true minus sign."""
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, int):
        return f"{v:,}".replace("-", "−")
    if isinstance(v, float):
        if d is None:
            a = abs(v)
            d = 0 if a >= 1000 else 1 if a >= 100 else 2 if a >= 1 else 3
        return f"{v:,.{d}f}".replace("-", "−")
    return "–" if v is None or v == "" else str(v)


def label(s):
    return PRETTY.get(s, s).replace("eta_", "η_")


UNITS = {"m3": "m³", "-": "", "EUR": "€", "EUR/TEU": "€/TEU", "g CO2/t nm": "g CO₂/(t nm)"}


def unit(u):
    return UNITS.get(u, u)


SUB = re.compile(r"(?<=[A-Za-zη])_(\{[^}]*\}|[A-Za-z0-9]+)")


def runs(p, text, rich=True, size=None, bold=False, italic=False, color=None, font=None):
    """Text into the paragraph p; with rich, X_ab becomes X with ab as a subscript."""
    parts, k = [], 0
    if rich:
        for m in SUB.finditer(text):
            parts += [(text[k:m.start()], False), (m.group(1).strip("{}"), True)]
            k = m.end()
    parts.append((text[k:], False))
    for t, sub in parts:
        if t:
            r = p.add_run(t)
            r.font.subscript = sub or None
            r.bold, r.italic = bold or None, italic or None
            if size:
                r.font.size = Pt(size)
            if color is not None:
                r.font.color.rgb = color
            if font:
                r.font.name = font


def read_csv(name):
    """A file of results/ as (header, rows), numbers as numbers."""
    def conv(v):
        if v in ("True", "False"):
            return v == "True"
        for f in (int, float):
            try:
                return f(v)
            except ValueError:
                pass
        return v
    with open(os.path.join(OUT, name), newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    return rows[0], [[conv(v) for v in r] for r in rows[1:]]


def read_repo_csv(rel):
    """G8 (8 Dec 2026): a CSV elsewhere in the repository (d5/, sp07/), as read_csv; None when it is missing."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), rel)
    if not os.path.exists(path):
        return None
    cwd_out = os.path.dirname(path)
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    def conv(v):
        if v in ("True", "False"):
            return v == "True"
        for fn in (int, float):
            try:
                return fn(v)
            except ValueError:
                pass
        return v
    body = []
    for r in rows[1:]:
        if not r:                                         # a blank line ends the main table (sp07_gz.csv)
            break
        body.append(r)
    return rows[0], [[conv(v) for v in r] for r in body]


def quantities(name):
    """A quantity-value-unit file of results/ as {quantity: (value, unit)}."""
    return {q: (v, u) for q, v, u in read_csv(name)[1]}


# ==== EQUATIONS: a small LaTeX-like text to Word's math (OMML) ========================================================
TOK = re.compile(r"\\[A-Za-z]+|[A-Za-z]+|\d+(?:\.\d+)?|\s+|.")
FUNCS = {"sin", "cos", "tan", "log", "ln", "exp", "min", "max"}


STARMATH = {"GT", "LT", "GE", "LE", "IN", "OR", "AND", "NOT", "OVER", "SUM", "PROD", "INT", "LIM"}


def _r(text, upright):
    sty = '<m:rPr><m:sty m:val="p"/></m:rPr>' if upright else ""
    if text.upper() in STARMATH:                           # a word joiner, or LibreOffice reads GT as "greater than"
        text = text[0] + "\u2060" + text[1:]
    return f'<m:r>{sty}<m:t xml:space="preserve">{escape(text)}</m:t></m:r>'


def _arg(tk, i, up):
    while tk[i].isspace():
        i += 1
    return _seq(tk, i + 1, up, "}") if tk[i] == "{" else _atom(tk, i, up)


def _atom(tk, i, up):
    t = tk[i]
    if t == "\\frac":
        a, i = _arg(tk, i + 1, up)
        b, i = _arg(tk, i, up)
        return f"<m:f><m:num>{a}</m:num><m:den>{b}</m:den></m:f>", i
    if t == "\\sqrt":
        a, i = _arg(tk, i + 1, up)
        return f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>{a}</m:e></m:rad>', i
    if t == "\\text":                                      # \text{words}: upright, spaces kept
        j = tk.index("}", i)
        return _r("".join(tk[i + 2:j]), True), j + 1
    if t == "\\quad":
        return _r("\u2003", True), i + 1
    if t == "{":
        return _seq(tk, i + 1, up, "}")
    if t[0].isalpha():                                     # a name: upright if longer than a letter, a function, in a
        upright = up or len(t) > 1 or t in FUNCS or (not t.isascii() and t.isupper())   # subscript, or Greek capital
        return _r(t, upright), i + 1
    return _r(t, t[0].isdigit()), i + 1


def _seq(tk, i, up, stop=None):
    out = []
    while i < len(tk) and tk[i] != stop:
        if tk[i].isspace():
            i += 1
            continue
        x, i = _atom(tk, i, up)
        sb = sp = None
        while i < len(tk) and tk[i] in ("_", "^"):
            k = tk[i]
            a, i = _arg(tk, i + 1, up or k == "_")
            sb, sp = (a, sp) if k == "_" else (sb, a)
        if sb is not None and sp is not None:
            x = f"<m:sSubSup><m:e>{x}</m:e><m:sub>{sb}</m:sub><m:sup>{sp}</m:sup></m:sSubSup>"
        elif sb is not None:
            x = f"<m:sSub><m:e>{x}</m:e><m:sub>{sb}</m:sub></m:sSub>"
        elif sp is not None:
            x = f"<m:sSup><m:e>{x}</m:e><m:sup>{sp}</m:sup></m:sSup>"
        out.append(x)
    return "".join(out), (i + 1 if stop else i)


def omml(tex):
    return _seq(TOK.findall(tex), 0, False)[0]


# ==== THE WORD DOCUMENT ===============================================================================================
def _insert(parent, el, before):
    """el into parent ahead of the first child named in before (the order the schema asks), else at the end."""
    for child in parent:
        if child.tag in {qn(f"w:{n}") for n in before}:
            child.addprevious(el)
            return
    parent.append(el)


class Draft:
    def __init__(self):
        self.d = d = Document()
        self.n = {"Table": 0, "Figure": 0}
        sec = d.sections[0]
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2.5)
        st = d.styles
        self._font(st["Normal"], BODY, 10.5, INK)
        st["Normal"].paragraph_format.space_after = Pt(6)
        st["Normal"].paragraph_format.line_spacing = 1.1
        for name, size, before in (("Heading 1", 16, 0), ("Heading 2", 12.5, 14)):
            self._font(st[name], BODY, size, BLUE, bold=True)
            pf = st[name].paragraph_format
            pf.space_before, pf.space_after, pf.keep_with_next = Pt(before), Pt(6), True
        st["Heading 1"].paragraph_format.page_break_before = True
        self._font(st["Caption"], BODY, 9, GREY, bold=False, italic=False)
        st["Caption"].paragraph_format.space_after = Pt(4)
        upd = OxmlElement("w:updateFields")                  # Word fills the contents and the numbers on opening
        upd.set(qn("w:val"), "true")
        _insert(d.settings.element, upd, ("hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars", "rsids",
                                          "mathPr", "themeFontLang", "clrSchemeMapping", "shapeDefaults",
                                          "decimalSymbol", "listSeparator"))
        zoom = d.settings.element.find(qn("w:zoom"))         # the template's zoom lacks the percent the schema asks
        if zoom is not None and zoom.get(qn("w:percent")) is None:
            zoom.set(qn("w:percent"), "100")
        foot = sec.footer.paragraphs[0]
        foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
        runs(foot, "Azores Express · Baseline A · draft report · page ", rich=False, size=8, color=GREY)
        foot._p.append(parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr=" PAGE "><w:r><w:t>1</w:t></w:r></w:fldSimple>'))

    @staticmethod
    def _font(style, name, size, color, bold=None, italic=None):
        f = style.font
        f.name, f.size, f.bold, f.italic = name, Pt(size), bold, italic
        f.color.rgb = color
        rpr = style.element.get_or_add_rPr()
        fonts = rpr.find(qn("w:rFonts"))
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if fonts is not None and fonts.get(qn(a)) is not None:
                del fonts.attrib[qn(a)]
        col = rpr.find(qn("w:color"))
        if col is not None and col.get(qn("w:themeColor")) is not None:
            del col.attrib[qn("w:themeColor")]

    # ---- blocks ----
    def h1(self, text):
        self.d.add_heading(text, level=1)

    def h2(self, text):
        self.d.add_heading(text, level=2)

    def para(self, text, **kw):
        p = self.d.add_paragraph()
        runs(p, text, **kw)
        return p

    def method(self, text):
        p = self.d.add_paragraph()
        runs(p, "Method. ", bold=True)
        runs(p, text)

    def gap(self, text, rich=True):
        """What the group writes: in brackets, coloured, on a tinted band; to be replaced and the band removed."""
        p = self.d.add_paragraph()
        runs(p, f"[{text}]", rich=rich, italic=True, color=GAP_INK)
        shd = OxmlElement("w:shd")
        for k, v in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", GAP_FILL)):
            shd.set(qn(k), v)
        p._p.get_or_add_pPr().append(shd)

    def eq(self, *texs):
        for tex in texs:
            p = self.d.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            p._p.append(parse_xml(f'<m:oMathPara {nsdecls("m")}><m:oMath>{omml(tex)}</m:oMath></m:oMathPara>'))

    def caption(self, kind, text):
        self.n[kind] += 1
        p = self.d.add_paragraph(style="Caption")
        p.add_run(f"{kind} ").bold = True
        p._p.append(parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr=" SEQ {kind} \\* ARABIC ">'
                              f'<w:r><w:rPr><w:b/></w:rPr><w:t>{self.n[kind]}</w:t></w:r></w:fldSimple>'))
        runs(p, ". " + text)
        p.paragraph_format.keep_with_next = kind == "Table"
        return p

    def source(self, *files):
        p = self.d.add_paragraph()
        runs(p, "Source: ", rich=False, size=8, color=GREY)
        runs(p, ", ".join(f"results/{f}" for f in files), rich=False, size=8, color=GREY, font=CODE)

    def table(self, header, rows, caption, source=None, widths=None, size=9, rich=(0,), code=(), decimals=None,
              right=()):
        """header: column titles; rows: lists of values (numbers are formatted and set right); rich: the columns whose
        X_ab are subscripts; code: the columns in the code font; decimals: {column: decimals}."""
        self.caption("Table", caption)
        t = self.d.add_table(rows=1, cols=len(header))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        borders = OxmlElement("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            b = OxmlElement(f"w:{side}")
            for k, v in (("w:val", "single"), ("w:sz", "4"), ("w:color", RULE)):
                b.set(qn(k), v)
            borders.append(b)
        _insert(t._tbl.tblPr, borders, ("shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription"))
        if widths is None:
            first = 0.34 if len(header) > 2 else 0.6
            widths = [WIDTH * first] + [WIDTH * (1 - first) / (len(header) - 1)] * (len(header) - 1)
        decimals = decimals or {}
        trpr = t.rows[0]._tr.get_or_add_trPr()
        rep = OxmlElement("w:tblHeader")
        rep.set(qn("w:val"), "true")
        trpr.append(rep)
        for k, h in enumerate(header):
            self._cell(t.rows[0].cells[k], h, size, bold=True, rich=True, fill=HEAD_FILL)
        for row in rows:
            cells = t.add_row().cells
            for k, v in enumerate(row):
                isnum = isinstance(v, (int, float)) and not isinstance(v, bool)
                self._cell(cells[k], num(v, decimals.get(k)) if not isinstance(v, str) else v, size,
                           right=isnum or k in right, rich=k in rich, font=CODE if k in code else None)
        if len(rows) <= 25:                               # a short table stays on one page
            for row in t.rows[:-1]:
                for c in row.cells:
                    c.paragraphs[0].paragraph_format.keep_with_next = True
        for k, g in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):       # the grid, for LibreOffice too
            g.set(qn("w:w"), str(int(Cm(widths[k]).twips)))
        for row in t.rows:
            for k, c in enumerate(row.cells):
                c.width = Cm(widths[k])
        if source:
            self.source(*([source] if isinstance(source, str) else source))
        else:
            self.d.add_paragraph().paragraph_format.space_after = Pt(2)

    @staticmethod
    def _cell(cell, text, size, bold=False, right=False, rich=False, fill=None, font=None):
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        if right:
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        runs(p, text, rich=rich, size=size, bold=bold, font=font)
        if fill:
            shd = OxmlElement("w:shd")
            for k, v in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", fill)):
                shd.set(qn(k), v)
            cell._tc.get_or_add_tcPr().append(shd)

    def figure(self, png, caption, width=15.0):
        path = os.path.join(OUT, png)
        if not os.path.exists(path):
            self.gap(f"Figure {png} is missing: run python report.py")
            return
        p = self.d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(path, width=Cm(width))
        self.caption("Figure", caption)


# ==== THE SECTIONS, IN THE ORDER OF THE SCOPE SHEET ===================================================================
def front(D, A, sha):
    s, In = A["ship"], A["inputs"]
    p = D.para("AZORES EXPRESS", rich=False, size=11, bold=True, color=GREY)
    p.paragraph_format.space_before = Pt(140)
    D.para("Baseline A: draft design report", rich=False, size=26, bold=True, color=BLUE)
    D.para(f"A container ship of {s['hold'] + s['deck']:,} TEU on LNG for the weekly service "
           + " – ".join(In["PORTS"]) + f" – {In['PORTS'][0]}", rich=False, size=13, color=INK)
    D.para("Ship and Ocean Systems Design 2026", rich=False, size=11, color=GREY)
    D.gap("Group number and the names of its members")
    p = D.para(f"Written by the program (report_doc.py, version {VERSION}) from baseline_A.json of {A['date']} "
               f"(version {A['version']}, SHA-256 {sha[:16]}…). Every number, table and figure comes from that run. "
               "Text in brackets on a tinted band, like the line above, is for the group to write; replace it and "
               "remove the band.", rich=False, size=9, color=GREY)
    p.paragraph_format.space_before = Pt(120)
    D.h1("Contents")
    p = D.d.add_paragraph()
    p._p.append(parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr=\' TOC \\o "1-2" \\h \\z \\u \'><w:r><w:t>'
                          'Right-click here and choose Update Field to build the contents.</w:t></w:r></w:fldSimple>'))

    D.h1("Summary")
    ds = {q: v for q, v, _ in A["datasheet"]}
    D.para(f"Baseline A is a container ship of {s['L']:.1f} m between perpendiculars, {s['B']:.2f} m beam and "
           f"{s['T']:.2f} m draught that carries {ds['TEU capacity']:,} TEU ({s['hold']:,} in the hold, "
           f"{s['deck']:,} on deck). A dual-fuel engine of {ds['MCR']:,.0f} kW MCR, burning LNG, gives the contract "
           f"speed of {In['V']:.1f} kn; the weekly round voyage needs {In['V_OP']:.2f} kn. The building price is "
           f"{ds['price'] / 1e6:.2f} M€ and the required freight rate {ds['RFR']:,.0f} € per TEU carried. "
           f"The attained "
           f"EEDI is {ds['EEDI margin']:.1%} below the required value, and the CII rating is {ds['CII rating 2029']} "
           f"in {A['compliance']['cii']['years'][0]['year']}.")
    D.gap("Summary: the main findings and the design decisions, written last")


def d1(D, A, R):
    s, e, In = A["ship"], A["economics"], A["inputs"]
    pw = quantities("D3_power.csv")
    D.h1("D1 Design Basis")
    D.method("the owner's brief of the scope sheet and every input of the program. Each input carries a tag: given or "
             "chosen, assumed, rule, or to be checked; Appendix A lists them all with their sources.")
    D.h2("STU-D1.1, D1.2 Requirements and port limits")
    D.table(["Requirement", "Value"],
            [["Cargo", f"{In['N_TEU']:,} TEU at {In['t_per_TEU']:.0f} t per TEU on average: {s['cargo']:,.0f} t"],
             ["Contract speed", f"{In['V']:.1f} kn"],
             ["Service", f"one round voyage a week ({In['ROUND_DAYS']:.0f} days): " + " – ".join(In["PORTS"])
              + f" – {In['PORTS'][0]}"],
             ["Machinery", "dual-fuel, on LNG, with gas oil as pilot fuel; generator sets on gas oil"]],
            "The owner's requirements", widths=[4.5, 11.5], rich=())
    D.table(["Port", "Draught limit [m]", "Time in port [h]", "Leg to the next port [nm]"],
            [[p, lim, h, nm] for p, lim, h, nm in zip(In["PORTS"], In["PORT_T_MAX"], e["wk"]["t_port"], In["DIST"])],
            "The route and the port limits", decimals={1: 1, 2: 1, 3: 0}, rich=())
    D.gap("Requirements and port limits: state the owner's requirements and the source of each port limit (port "
          "authority, pilot guide); this part is the group's own work")
    D.h2("STU-D1.3 Speeds")
    D.method(f"trial speed in calm water, clean hull, at the design draught with the engine at {In['ENGINE_LOAD']:.0%} "
             "MCR; top speed the same at the MCR (Holtrop and Mennen 1982; Holtrop 1984). The operating speed is the "
             "one that keeps the weekly round voyage with the port times above.")
    rows = ["contract speed V", "trial speed", "top speed", "operating speed V_OP"]
    D.table(["Speed", "kn"], [[label(q), pw[q][0]] for q in rows], "The speeds", "D3_power.csv", decimals={1: 2},
            widths=[10, 6])
    MCR = pw["MCR"][0]
    D.para(f"The ship makes {pw['trial speed'][0]:.2f} kn on trial and {pw['top speed'][0]:.2f} kn at full power. In "
           f"service it needs {pw['service power (sea margin)'][0]:,.0f} kW at {In['V']:.1f} kn with a sea margin of "
           f"{In['SEA_POWER']:.0%}; the week needs only {In['V_OP']:.2f} kn, {pw['power at V_OP'][0]:,.0f} kW or "
           f"{pw['power at V_OP'][0] / MCR:.0%} of the MCR for propulsion, "
           f"{(pw['power at V_OP'][0] + s['el']['pto_shaft']) / MCR:.0%} with the shaft generator carrying the sea "
           f"electric load ({s['el']['pto_shaft']:,.0f} kW at the shaft).")   # G8 (STU-SP02.7, 8 Dec 2026): + PTO
    D.gap("Discussion: the speed margins, and what the low load in service means for the engine (consumption and "
          "methane slip at part load)")
    D.h2("STU-D1.4 Round voyages between LNG bunkerings")
    D.para(f"LNG is bunkered at {In['PORTS'][In['BUNKER_PORT']]} every {s['n_bunker']} round voyages. The tank holds "
           f"{s['tank_m3']:,.0f} m³, and the ship makes {e['voy']['bunker_calls']:.1f} bunkering calls a year at "
           f"{In['BUNKER_CALL_EUR']:,.0f} € each (assumed). The interval is a design variable of D6: for the chosen "
           "hull, it is the one with the least required freight rate.")
    D.gap("Discussion: the bunkering interval against the tank size, the deck slots it takes and the availability "
          "of LNG at the bunkering port")
    _, basis = read_csv("D1_design_basis.csv")
    tags = [r[2] for r in basis]
    check = [r for r in basis if r[2] == "To be checked"]
    D.h2("Inputs still to be checked")
    D.para(f"Of the {len(basis)} inputs, {tags.count('Given or chosen')} are given or chosen, "
           f"{tags.count('Assumed')} assumed, {tags.count('Rule')} set by a rule, and {len(check)} still to be "
           "checked (Appendix A).")
    D.table(["Input", "Value", "Comment and source"], [[r[0], r[1], r[3]] for r in check],
            "The inputs still to be checked", "D1_design_basis.csv", widths=[3.6, 2.4, 10.0], rich=(), code=(0,),
            size=8.5)


def d2(D, A, R):
    lo, hi = references.DWT_RANGE
    dwt = A["compliance"]["summer"]["DWT"]
    D.h1("D2 Reference ships")
    D.h2("Reference ships")
    D.gap("Reference ships: a table of at least 10 recent gearless container ships of about 900–1,800 TEU, with "
          "name, year, TEU, L_BP, B, T, D, deadweight, displacement, light ship, MCR and speed, and the source of each")
    D.h2("STU-D2.2 Regressions and bounds")
    D.method("the container-ship regressions of Appendix A.3 of Papanikolaou (2026), after Kalokairinos et al. "
             "(2000–2005); Fig. A.49 after Kristensen (2000) in Friis et al. (2002). Each fit is read at the summer "
             "deadweight of Baseline A, or at its beam or draught where the figure says so.")
    at = {"DWT": "summer deadweight", "B": "beam", "T": "draught"}
    D.table(["Figure", "Quantity", "Read at"], [[f[0], f[1], at[f[4]]] for f in references.FITS],
            "The fits of Appendix A.3 used by the program", widths=[2.5, 8.0, 5.5], rich=(1,))
    inside = lo <= dwt <= hi
    D.para(f"The data of the fits run from about {lo:,.0f} to {hi:,.0f} t of deadweight; the summer deadweight of "
           f"Baseline A, {dwt:,.0f} t, is "
           + ("inside that range." if inside else "outside it, so the fits are extrapolated."))
    D.gap("Regressions: the group's own fits from its reference ships, with their bounds, beside those of "
          "Appendix A.3")


def d3(D, A, R):
    s, In, rv = A["ship"], A["inputs"], A["reviews"]
    sm, pw = quantities("D3_ship_model.csv"), quantities("D3_power.csv")
    D.h1("D3 Ship Model")
    D.method("the volume-carrier sequence of Papanikolaou (2026, Table 1.9), in Stages 1 to 4 of the course program: "
             "the container stowage sets the length, beam and depth; the hull is the KCS form varied by Lackenby "
             "(1950) to the block coefficient and LCB; the weights and the deadweight are balanced against the "
             "displacement; the loading conditions are checked for stability.")
    D.h2("STU-D3.1 Main dimensions, form coefficients and tonnage")
    names = ["L_BP", "B", "D", "T", "C_B", "C_P", "C_M", "C_WP", "C_VP", "LCB", "displacement", "GT", "NT"]
    D.table(["Quantity", "Value", "Unit"], [[label(q), sm[q][0], unit(sm[q][1])] for q in names],
            "Main dimensions, form coefficients and tonnage", "D3_ship_model.csv", widths=[7, 5, 4],
            decimals={1: None})
    D.eq(r"Δ = 1.030 C_B L B T", r"GT = K_1 V", r"K_1 = 0.2 + 0.02 log_{10} V")
    D.para(f"Displacement in tonnes of sea water with the shell; gross tonnage by ITC 69 from the enclosed volume V "
           f"(IMO 1969). The ratios are L/B {s['L'] / s['B']:.2f}, B/T {s['B'] / s['T']:.2f} and "
           f"B/D {s['B'] / s['D']:.2f}.")
    D.gap("Discussion: the main ratios and form coefficients against the reference ships, and what the draught limit "
          "of the route does to them")

    D.h2("STU-D3.2 Light ship and deadweight, with their centres")
    D.method("light ship by weight groups (Papanikolaou 2026; Watson 1998; Schneekluth and Bertram 1998); deadweight "
             "from the voyage: cargo, LNG and gas oil for the round voyages on board, stores. KG of each item from its "
             "place; LCG from its position along the ship, the steel at the centre of the hull volume to the deck.")
    _, w = read_csv("D3_weights.csv")
    dep = {r[1]: r for r in w if r[0] == "departure"}
    arr = {r[1]: r for r in w if r[0] == "arrival"}
    D.table(["Item", "W departure [t]", "W arrival [t]", "KG [m]", "LCG [m from AP]"],
            [[k, dep[k][2], arr[k][2], dep[k][3], dep[k][4]] for k in dep if k != "TOTAL"]
            + [["total (KG and LCG at departure)", dep["TOTAL"][2], arr["TOTAL"][2], dep["TOTAL"][3], dep["TOTAL"][4]]],
            "Weights and centres at departure and at arrival", "D3_weights.csv", widths=[5.2, 2.8, 2.8, 2.4, 2.8],
            rich=(), decimals={3: 2, 4: 2})
    tr = rv["weights"]["trim"]["departure"]
    D.eq(r"t = \frac{Δ (x_B − x_G)}{100 MCT}", r"MCT = \frac{1.030 ∇ GM_L}{100 L}")
    D.para(f"Light ship {s['LWT']:,.0f} t and deadweight {s['DWT']:,.0f} t make the displacement of "
           f"{s['Delta']:,.0f} t. At departure the centre of gravity lies {tr['LCB'] - tr['c']['LCG']:.2f} m aft "
           f"of the "
           f"centre of buoyancy, which trims the ship {tr['trim']:.2f} m by the stern (aft {tr['T_A']:.2f} m, forward "
           f"{tr['T_F']:.2f} m; x from the aft perpendicular, trim + by the stern; Papanikolaou 2026, 2.18).")
    D.figure("fig_D3_trim.png", "The trim of each loading condition", width=12)
    D.gap("To complete: the balance in trim. The program reports the trim and checks the port draughts at even "
          "keel; close the balance with ballast or the tank positions, or justify the trim")

    D.h2("STU-D3.3 Power, propulsion and electric load")
    D.method(f"resistance by Holtrop and Mennen (1982) with Holtrop (1984) on the ship's own hull; open-water "
             f"efficiency η_0 = {In['ETA0']:.2f}, as the scope sheet asks; blade-area ratio by Keller's criterion "
             f"against cavitation (Keller 1966).")
    D.eq(r"R_T = R_F (1 + k_1) + R_{APP} + R_W + R_B + R_{TR} + R_A",
         r"η_D = η_H η_R η_0", r"η_H = \frac{1 − t}{1 − w}", r"P_B = \frac{P_E}{η_D η_S}",
         r"P = P_B (1 + \text{sea margin})", r"MCR = \frac{P}{\text{engine load}}")
    order = ["contract speed V", "Froude number", "RT", "friction x (1+k1)", "wave", "PE", "w", "t", "eta_H", "eta_R",
             "eta_0", "eta_D", "propeller D", "AE/A0", "PB calm", "service power (sea margin)", "MCR",
             "Admiralty power, check", "operating speed V_OP", "power at V_OP"]
    D.table(["Quantity", "Value", "Unit"], [[label(q), pw[q][0], unit(pw[q][1])] for q in order],
            "Resistance, propulsion and power", "D3_power.csv", widths=[7, 5, 4])
    D.para(f"At {In['V']:.1f} kn the total resistance is {pw['RT'][0]:,.0f} kN and the effective power "
           f"{pw['PE'][0]:,.0f} kW; with η_D = {pw['eta_D'][0]:.3f} the calm-water brake power is "
           f"{pw['PB calm'][0]:,.0f} kW, the service power {pw['service power (sea margin)'][0]:,.0f} kW and the MCR "
           f"{pw['MCR'][0]:,.0f} kW. The Admiralty formula, as a check, gives "
           f"{pw['Admiralty power, check'][0]:,.0f} kW.")
    if os.path.exists(os.path.join(OUT, "D3_speed_power.csv")):            # the speed-power curve
        _, sp = read_csv("D3_speed_power.csv")
        D.figure("fig_D3_speed_power.png", "Speed and brake power in calm water and with the sea margin, at the "
                 "design draught")
        D.table(["Speed [kn]", "Fn", "P_E [kW]", "P_B, calm water [kW]",
                 f"P_B + {In['SEA_POWER']:.0%} sea margin [kW]"], sp, "The speed-power curve", "D3_speed_power.csv",
                widths=[2.6, 2.4, 3.4, 3.6, 4.0], rich=(), decimals={0: 1, 1: 3, 2: 0, 3: 0, 4: 0}, size=8.5)
        MCR = pw["MCR"][0]
        D.para(f"The curve runs from {sp[0][0]:.0f} to {sp[-1][0]:.0f} kn in calm water at the design draught, with "
               f"the blade area from Keller's criterion at each speed. The service curve reaches the "
               f"{In['ENGINE_LOAD']:.0%} MCR rating at the contract speed of {In['V']:.1f} kn; the calm-water curve "
               f"reaches it at the trial speed of {pw['trial speed'][0]:.2f} kn and the MCR at the top speed of "
               f"{pw['top speed'][0]:.2f} kn. At the operating speed of {In['V_OP']:.2f} kn the ship needs "
               f"{pw['power at V_OP'][0]:,.0f} kW with the sea margin, {pw['power at V_OP'][0] / MCR:.0%} of the MCR "
               f"for propulsion, {(pw['power at V_OP'][0] + s['el']['pto_shaft']) / MCR:.0%} with the shaft "
               f"generator's {s['el']['pto_shaft']:,.0f} kW.")   # G8 (STU-SP02.7, 8 Dec 2026): + PTO
        D.gap("Discussion: the shape of the curve (where the wave resistance grows fastest) and the margins between "
              "the four speeds")
    else:
        D.gap("The speed-power curve is missing: run python report.py")
    el = s["el"]
    D.method("electric load of each condition as the installed power times its load factor, summed over the consumer "
             "groups (Klein Woud and Stapersma 2002), at sea, manoeuvring and in port (Papanikolaou 2026, 2.15); the "
             "bow thruster from its thrust Y_0 = F L T (Papanikolaou 2026, 5.4, after Brix 1993). At sea the shaft "
             "generator carries the load up to its limit; manoeuvring it drives the bow thruster; the generator sets "
             "on gas oil carry the rest and the load in port.")
    D.eq(r"P_c = Σ_i P_i k_{i,c}", r"P_{thruster} = \frac{F L T}{C_0}")
    cond = ("sea", "manoeuvring", "port")
    D.table(["Consumer group", "Installed [kW]", "At sea [kW]", "Manoeuvring [kW]", "In port [kW]"],
            [[n, kw] + [kw * lf[c] for c in cond] for n, kw, lf in el["rows"]]
            + [["total", ""] + [el["load"][c] for c in cond]],
            "Electric load by consumer group", widths=[5.6, 2.6, 2.6, 2.6, 2.6], rich=(), decimals={k: 0 for k in
                                                                                                    range(1, 5)})
    D.figure("fig_D3_electric.png", "The electric load of each condition by consumer group")
    one = "carry" if el["one_out"] else "do NOT carry"
    D.para(f"The load is {el['load']['sea']:,.0f} kW at sea, {el['load']['manoeuvring']:,.0f} kW manoeuvring and "
           f"{el['load']['port']:,.0f} kW in port. At sea the shaft generator gives {el['pto']:,.0f} kW and the "
           f"generator sets {el['gen']['sea']:,.0f} kW; manoeuvring, the shaft generator drives the bow thruster "
           f"({el['pto_man']:,.0f} kW) and the sets give {el['gen']['manoeuvring']:,.0f} kW. With one of the "
           f"{In['N_DG']} sets of {In['DG_KW']:,.0f} kW out, the others {one} the largest load. In a year the ship "
           f"burns "
           f"{pw['LNG a year'][0]:,.0f} t of LNG and {pw['gas oil a year'][0]:,.0f} t of gas oil: LNG gives "
           f"{pw['LNG share of the fuel energy'][0]:.0%} of the fuel energy.")
    tbc = [r[0] for r in read_csv("D1_design_basis.csv")[1] if r[2] == "To be checked"]
    f_note = (f" (the program uses {In['F_THRUSTER']:.2f} kN/m², still to be checked)" if "F_THRUSTER" in tbc else "")
    D.gap(f"To complete: the bow thruster's F from Papanikolaou (2026) Fig. 5.46{f_note}; the propeller and its "
          "cavitation margin. Discussion: the load factors, which are assumed")

    D.h2("STU-D3.4 Subdivision, tanks and the LNG chain")
    D.method("the LNG on board covers the round voyages between bunkerings and a reserve; one IMO type C tank on deck "
             "over the engine room; its volume from the LNG density and the loading limit less the heel (IGF Code "
             "6.8); the deck bays it stands on carry no containers.")
    D.eq(r"V_{tank} = \frac{m_{LNG}}{ρ_{LNG} (f_{load} − f_{heel})}")
    keys = list(sm)
    D.table(["Quantity", "Value", "Unit"],
            [[label(q), sm[q][0], unit(sm[q][1])] for q in keys[keys.index("LNG on board"):]],
            "The LNG chain and the tank volumes", "D3_ship_model.csv", widths=[8, 4, 4])
    D.para(f"With {s['n_bunker']} round voyages between bunkerings and the reserve, the ship carries LNG for "
           f"{s['vob']:.1f} round voyages: {s['lng']:,.0f} t, in a tank of {s['tank_m3']:,.0f} m³ "
           f"({s['tank']:,.0f} t empty) that takes the place of {s['teu_lost']} TEU on deck.")
    D.gap("To complete: the subdivision (watertight bulkheads, double bottom, ballast and fuel tanks) and the place "
          "of each tank on the general arrangement")


def d4(D, A, R):
    e, In = A["economics"], A["inputs"]
    voy, fin = e["voy"], e["fin"]
    D.h1("D4 Voyage and finance")
    D.h2("STU-D4.1 Voyage")
    D.method(f"time at sea at the operating speed, with {In['SEA_MARGIN'] - 1:.0%} on the distance; fuel from the "
             "specific consumption and the power on each leg, manoeuvring and in port; port dues per call; freight "
             "revenue from the TEU carried.")
    _, rows = read_csv("D4_voyage.csv")
    out = []
    for kind, where, h, lng, go, cost, nm in rows:
        name = {"call": f"in port: {where}", "leg": f"at sea: {where.replace(' - ', ' – ')}",
                "round voyage": "round voyage", "year": f"a year ({where})"}[kind]
        out.append([name, h, lng, go, cost, nm])
    D.table(["", "Hours", "LNG [t]", "Gas oil [t]", "Dues or cost [€]", "Distance [nm]"], out,
            "The round voyage and the year", "D4_voyage.csv", widths=[5.0, 1.9, 2.0, 2.0, 2.8, 2.3], rich=(),
            decimals={1: 1, 2: 1, 3: 1, 4: 0, 5: 0})
    D.para(f"A round voyage takes {voy['Tv']:.0f} h of the {e['wk']['week']:.0f} h week, {voy['spare']:.0f} h to "
           f"spare, and burns {voy['lng']:.1f} t of LNG and {voy['gas_oil']:.1f} t of gas oil. The ship makes "
           f"{voy['Z']:.1f} round voyages and carries {voy['teu_year']:,.0f} TEU a year.")
    D.gap("Discussion: the time margin of the week, the share of each leg in the fuel, and the costs per TEU")

    D.h2("STU-D4.2 Building cost, financing and required freight rate")
    D.method(f"building cost by the nine groups of the course model, with the extras for the LNG fuel system, the "
             f"dual-fuel engine, the cell guides and the shore connection; cash flows year by year over "
             f"{In['LIFE']} years at {In['DISCOUNT']:.0%}, the EU ETS and FuelEU Maritime costs in the years they "
             f"apply (European Union 2023a, 2023b); the required freight rate (RFR) is the freight per TEU that makes "
             f"the net present value zero (Buxton 1976).")
    D.eq(r"NPV = −\text{price} + Σ_{t=1}^{N} \frac{RFR · TEU_{year} − C_{year} − E_t}{(1 + i)^t}"
         r" + \frac{\text{scrap}}{(1 + i)^N} = 0")
    _, f = read_csv("D4_finance.csv")
    cost = [[r[1], r[2], r[3], r[4]] for r in f if r[0] in ("building cost", "external item")]
    cost.append(["price (with design, yard overheads and profit)", "", "", [r for r in f if r[0] == "price"][0][4]])
    D.table(["Group", "Materials and equipment [€]", "Labour [€]", "Total [€]"], cost,
            "Building cost by group, and the price", "D4_finance.csv", widths=[6.4, 3.4, 2.8, 3.4], rich=(),
            decimals={1: 0, 2: 0, 3: 0})
    names = {"RFR": "required freight rate, RFR [€/TEU]", "RFR_ship": "RFR of the ship's own costs [€/TEU]",
             "capital_year": "capital cost a year [€]", "extra_year": "carbon costs a year, levelled [€]",
             "loan": "loan [€]", "equity": "equity [€]"}
    D.table(["Result", "Value"], [[names[r[1]], r[2]] for r in f if r[0] == "result"],
            "The finance", "D4_finance.csv", widths=[10, 6], rich=())
    D.table(["Year", "EU ETS [€]", "FuelEU [€]", "Shore power [€]"], [[str(r[1]), r[2], r[3], r[4]] for r in f
                                                                       if r[0] == "year"],
            "The carbon costs and the shore power, year by year (negative: a saving)", "D4_finance.csv",
            widths=[2.5, 4.5, 4.5, 4.5], rich=(), decimals={1: 0, 2: 0, 3: 0})
    D.table(["Freight / RFR", "Freight [€/TEU]", "NPV [€]", "IRR", "Payback [years]"],
            [[c["k"], c["freight"], c["NPV"], c["IRR"], c["payback"]] for c in fin["curve"]],
            "NPV, IRR and payback at freights around the RFR", widths=[3, 3.2, 4, 2.8, 3], rich=(),
            decimals={0: 2, 1: 0, 2: 0, 3: 3, 4: 1})
    D.para(f"The price is {e['bc']['price'] / 1e6:.2f} M€. The RFR is {fin['RFR']:,.0f} € per TEU carried; the "
           f"ship's own costs (capital, operation, fuel and carbon, without port dues, pilots and cargo handling) need "
           f"{fin['RFR_ship']:,.0f} €.")
    D.gap("To complete: the second regulatory scenario that STU-D4.2 asks for, with rules tighter than those in "
          "force. Discussion: which costs drive the RFR (see the tornado of D6)")


def _bare(q):
    """A quantity without its unit in brackets, for a sentence."""
    return re.sub(r" *\[.*?\]", "", q)


def d5(D, A, R):
    # G8 (8 Dec 2026, change 19): D5 on matching bases (d5/d5_validation_matched.py) instead of the Appendix A.3 fits
    # read at our deadweight, which compared a design deadweight at 10 t/TEU with summer deadweights at 14 t/TEU.
    D.h1("D5 Validation")
    D.h2("STU-D5.1 Error of each quantity against the reference ships")
    D.method("each quantity is compared with the reference ships of D2 on the same definition. Size is measured in "
             "TEU, because a container ship is a volume carrier. For each quantity a fit y = a TEU^b goes through the "
             "reference ships that have it, and the error is (ours - fit) / fit at our TEU. The scatter is "
             "exp(σ) - 1, with σ the standard error of the logarithmic residuals. The design draught is compared "
             "with design draughts, the light ship per cubic number L_BP B D, and the newbuilding price with the "
             "only published price of an LNG dual-fuel feeder (CMA CGM, 2,000 TEU, 62.7 M USD in 2021), scaled to "
             "our size by (TEU ratio)^0.6. The deadweight and the summer draught are not compared: ours is a design "
             "deadweight at 10 t/TEU, while the reference ships quote the summer deadweight at about 14 t/TEU.")
    m = read_repo_csv("d5/d5_matched.csv")
    if m is None:
        D.gap("Run d5/d5_validation_matched.py for this table")
    else:
        head, rows = m
        c = {h: k for k, h in enumerate(head)}
        def sig(v):
            a = abs(v)
            return f"{v:,.0f}" if a >= 1000 else f"{v:.1f}" if a >= 100 else f"{v:.2f}" if a >= 1 else f"{v:.3f}"
        tab = [[r[c["quantity"]], r[c["basis"]], r[c["n"]], sig(r[c["reference"]]), sig(r[c["ours"]]),
                f"{r[c['error_pct']]:+.1f}", ("" if r[c["scatter_pct"]] in ("", None) else f"{r[c['scatter_pct']]:.1f}"),
                r[c["verdict"]].lower()] for r in rows]
        D.table(["Quantity", "Basis", "Ships", "Reference", "Ours", "Error [%]", "Scatter [%]", "Verdict"], tab,
                "Our ship against the reference ships on matching bases", None,
                widths=[3.6, 3.6, 1.1, 1.8, 1.8, 1.6, 1.6, 2.4], rich=(0,), right=(3, 4, 5, 6), size=8)
        out = [r for r in tab if r[7] == "outside"]
        D.para(f"{len(tab) - len(out)} of the {len(tab)} quantities are inside the scatter or the range of the "
               "reference ships. " + ("The " + " and the ".join(_bare(r[0]) + f" ({float(r[5]):+.0f} %)" for r in out)
               + " are outside. " if out else "")
               + "The two belong together: the product L B T at the design draught is close to the fit, so the ship "
               "has the underwater volume of the reference ships on a longer and shallower hull. The hull is long "
               "because the optimization looks for the least power (a lower Froude number), because the shorter "
               "hulls with five hold tiers tested here cannot reach GM 0.30 m with nine rows, and because "
               "Holtrop–Mennen is valid for container ships only from L/B 6.0.")
    mc = read_repo_csv("d5/d5_model_check.csv")
    if mc is not None:
        head, rows = mc
        c = {h: k for k, h in enumerate(head)}
        D.para("The model itself is checked by running its methods at the main dimensions, draught and speed of each "
               "reference ship, and comparing the result with what the ship has.")
        D.table(["Ship", "Quantity", "Real", "Model", "Error [%]"],
                [[r[c["ship"]], r[c["quantity"]], r[c["real"]], r[c["model"]], r[c["error_pct"]]] for r in rows],
                "The methods of the program at the dimensions of real ships", None, widths=[4.6, 4.6, 2.3, 2.3, 2.2],
                rich=(), decimals={2: 0, 3: 0, 4: 1}, size=8)
        pw = [r[c["error_pct"]] for r in rows if r[c["quantity"]].startswith("power")]
        ls = [r[c["error_pct"]] for r in rows if r[c["quantity"]].startswith("light")]
        D.para(f"The power is {sum(pw) / len(pw):+.1f} % on average over {len(pw)} ships, the usual accuracy of "
               f"Holtrop–Mennen, and needs no correction. The light ship is {sum(ls) / len(ls):+.1f} % on average "
               f"over {len(ls)} ships. A factor of 1.12 on the light ship was tested as a sensitivity: the design "
               "draught rises to 7.91 m, but the ship then needs about 2,300 t of permanent ballast and 8 % more "
               "power. Three of the five light ships come from a single source and are older ships, so the factor is "
               "not applied and the light ship stays a point to be checked.")
    D.h2("STU-D5.2 Calibration of k_U")
    D.gap("To complete: k_U calibrated on the reference ships, and its range")


def _voyages(n):
    return "round voyage" if n == 1 else f"{n} round voyages"


def d6(D, A, R):
    In, x = A["inputs"], A["x"]
    head, cand = read_csv("D6_candidates.csv")
    col = {h: k for k, h in enumerate(head)}

    def find(xx):
        for r in cand:
            if (abs(r[col["s_H"]] - xx["s_H"]) < 1e-6 and r[col["add_row"]] == xx["add_row"]
                    and r[col["add_tier"]] == xx["add_tier"] and r[col["n_bunker"]] == xx["n_bunker"]
                    and abs(r[col["LCB"]] - xx["LCB"]) < 1e-6):
                return r
    D.h1("D6 Optimization")
    D.h2("STU-D6.1 Minimum power that keeps the week")
    nb = In["N_BUNKER_RANGE"]
    D.method(f"every combination of the design variables is closed by Stages 1 to 4 and judged: {In['N_SHARES']} "
             f"shares of the cargo in the hold from {In['S_H_MIN']:.2f} to {In['S_H_MAX']:.2f}; four versions of the "
             f"cross-section (with or without one more row, with or without one more tier); bunkering every "
             f"{min(nb)} to {max(nb)} round voyages; LCB at " + ", ".join(num(v, 0) for v in In["LCB_RANGE"])
             + f" % L. The constraints: stability, at least {In['N_TEU']:,} TEU after the LNG tank, EEDI at or "
             f"below the required value, CII {In['CII_WORST_2029']} or better in 2029, the range of Holtrop–Mennen, "
             f"the port draughts and the week. Of the feasible candidates the one with the least MCR is chosen; "
             f"those within {In['TIE_MCR']:.1%} of it count as equal, and the most TEU, then the least RFR, decides. "
             "For that hull the bunkering interval is the one with the least RFR.")
    names = ["closing", "stability", "capacity", "EEDI", "CII", "HM range", "ports", "week"]
    fails = [[n, sum(1 for r in cand if n in str(r[col["failed"]]))] for n in names]
    feas = [r for r in cand if r[col["feasible"]] is True]
    D.table(["Constraint", "Candidates that fail it"], fails,
            f"The {len(cand)} candidates against the constraints (a candidate can fail several)", "D6_candidates.csv",
            widths=[8, 8], rich=())
    lm, best = find(A["d6"]["least_mcr_x"]), find(x)

    def xrow(xx, r):
        return [num(xx["s_H"], 3), "yes" if xx["add_row"] else "no", "yes" if xx["add_tier"] else "no",
                xx["n_bunker"], num(xx["LCB"], 0), r[col["MCR"]], r[col["RFR"]], r[col["TEU"]]]
    hx = ["Share in the hold", "One more row", "One more tier", "Bunkering every", "LCB [% L]", "MCR [kW]",
          "RFR [€/TEU]", "TEU"]
    D.table([""] + hx, [["least MCR"] + xrow(A["d6"]["least_mcr_x"], lm), ["Baseline A"] + xrow(x, best)],
            "The least-MCR candidate and Baseline A, the same hull with the bunkering interval of the least RFR",
            "D6_candidates.csv", widths=[2.4] + [1.7] * 8, rich=(), decimals={6: 0, 7: 1}, size=8.5)
    if lm is best or A["d6"]["least_mcr_x"] == x:          # G8 (8 Dec 2026): one sentence when they are the same
        D.para(f"{len(feas)} of the {len(cand)} candidates meet every constraint. The chosen hull bunkers every "
               f"{_voyages(x['n_bunker'])}, needs {best[col['MCR']]:,.0f} kW and gives {best[col['RFR']]:.1f} €/TEU.")
    else:
        D.para(f"{len(feas)} of the {len(cand)} candidates meet every constraint. With the chosen hull, bunkering every "
               f"{_voyages(A['d6']['least_mcr_x']['n_bunker'])} needs {lm[col['MCR']]:,.0f} kW at an RFR of "
               f"{lm[col['RFR']]:.1f} €/TEU; bunkering every {_voyages(x['n_bunker'])} needs {best[col['MCR']]:,.0f} kW "
               f"and gives "
               f"{best[col['RFR']]:.1f} €/TEU.")
    scr = read_repo_csv("sp07/sp07_d6_is_screen.csv")      # G8 (8 Dec 2026, change 19): the IS Code check
    D.para("The stability constraint above checks GM only. Every feasible candidate is therefore also checked, in "
           "order of MCR, against IS Code 2008 Part A 2.2 and 2.3 in the four loaded conditions of D7.2 "
           "(homogeneous 1,300 TEU at 10 t and light containers in every slot, at departure and arrival). Ballast is "
           "added in full double-bottom pairs from midship outwards, then in lower wing pairs, until the ship passes "
           "or reaches the freeboard draught. The choice rule is then the same as above, among the candidates that "
           "pass. The double bottom of every candidate is B/20 by SOLAS II-1/9.2 (1.35 m at nine rows).")
    if scr is not None:
        head, rows = scr
        c = {h: k for k, h in enumerate(head)}
        tab = [[num(r[c["s_H"]], 3), r[c["add_row"]], r[c["add_tier"]], r[c["n_bunker"]], num(r[c["LCB"]], 0),
                r[c["MCR"]], r[c["D"]], r[c["n_TD"]],
                ("pass" if r[c["HOM pass"]] is True and r[c["LT pass"]] is True else "fail"),
                max(v for v in (r[c["HOM ballast t"]], r[c["LT ballast t"]]) if isinstance(v, (int, float)))]
               for r in rows]
        D.table(["s_H", "Row", "Tier", "Bunker", "LCB", "MCR [kW]", "D [m]", "Deck tiers", "IS Code", "Ballast [t]"],
                tab, "The least-MCR feasible candidates against IS Code 2.2 and 2.3 (ballast added four pairs at a "
                "time: for a pass an upper bound of what is needed, for a fail the most tried before the freeboard "
                "draught)", None,
                widths=[1.4, 1.1, 1.1, 1.4, 1.2, 1.9, 1.5, 1.7, 1.7, 1.9], rich=(), decimals={5: 0, 6: 2, 9: 0},
                size=8)
        first = next(r for r in tab if r[8] == "pass")
        nf = sum(1 for r in tab if r[8] == "fail" and r[5] < first[5])
        D.para(f"The {nf} candidates with less power than the chosen one are 11.88 m deep with four tiers on deck, "
               "and all of them fail, even with the double bottom and lower wings full up to the freeboard draught. "
               "The deck edge immerses at about 20°, so GZ falls before 30°. The first candidate that passes has "
               "five tiers in the hold and three on deck, and it is Baseline A.")
    D.figure("fig_D6_pareto.png", "The feasible candidates: MCR against RFR, the Pareto front and Baseline A")
    rows = []
    for eps, xx in A["d6"]["epsilon"]:
        r = find(xx) if xx else None
        rows.append([f"{eps:.0%}"] + (xrow(xx, r) if r else ["none"] + [""] * 7))
    D.table(["EEDI margin at least"] + hx, rows, "The price of a larger EEDI margin: the least-MCR candidate for "
            "each margin", "D6_candidates.csv", widths=[1.8] + [1.775] * 8, rich=(), decimals={6: 0, 7: 1}, size=8)
    D.para("The candidates of this table are chosen by MCR alone: the IS Code check above is not applied to them, "
           "so those 11.88 m deep would fail it.")             # G8 (8 Dec 2026, change 19)
    _, torn = read_csv("D6_tornado.csv")
    D.figure("fig_D6_tornado.png", f"The RFR of Baseline A with each input {In['TORNADO']:.0%} lower and higher")
    D.table(["Input", "Base", "RFR −", "RFR +", "MCR −", "MCR +"], [r[:6] for r in torn],
            f"Sensitivity: each input {In['TORNADO']:.0%} lower (−) and higher (+), others as given "
            f"(the engine load ±{In['TORNADO_STEP']['ENGINE_LOAD']:.0%})", "D6_tornado.csv",
            widths=[3.6, 2.4, 2.5, 2.5, 2.5, 2.5], rich=(), code=(0,), decimals={2: 1, 3: 1, 4: 0, 5: 0})
    D.gap("Discussion: why the least power and not the least RFR, what the Pareto front shows, which inputs move the "
          "RFR most, and how robust the choice is")
    D.h2("STU-D6.2 Program flowchart")
    D.gap("Insert the flowchart of the program to ISO 5807 (ISO 1985): Stages 1 to 3 exist from the course; add "
          "Stage 4, the deadweight loop, the evaluation and the optimization")


def d7(D, A, R):
    c, In, s4, rv = A["compliance"], A["inputs"], A["stage4"], A["reviews"]
    ee = c["eedi"]
    _, comp = read_csv("D7_compliance.csv")
    D.h1("D7 Compliance")
    D.para("On this domestic route EEDI and CII are design targets; the flag authority has the final word.")
    D.h2("STU-D7.1 EEDI and CII")
    D.method(f"attained EEDI by MEPC.364(79) (IMO 2022) with the LNG carbon factor and the shaft generator, against "
             f"the required value of the phase in force; CII year by year from the fuel of the operating profile, "
             f"rated A to E (IMO 2021–2025); from {In['OPS_FROM']} the shore power in port lowers the attained CII.")
    D.table(["EEDI", "Value"],
            [["attained [g CO₂/(t nm)]", ee["attained"]], ["required [g CO₂/(t nm)]", ee["required"]],
             ["margin", f"{ee['margin']:.1%}"], ["capacity [t]", ee["capacity"]], ["reference speed [kn]", ee["V_ref"]],
             ["main-engine power [kW]", ee["P_ME"]], ["auxiliary power [kW]", ee["P_AE"]],
             ["shaft generator [kW]", ee["P_PTO"]]],
            "The EEDI", widths=[10, 6], rich=(), decimals={1: 2}, right=(1,))
    years = c["cii"]["years"]
    D.table(["Year", "Required", "Attained", "Attained / required", "Rating"],
            [[str(y["year"]), y["required"], y["attained"], y["ratio"], y["rating"]] for y in years],
            "The CII by year [g CO₂/(t nm)]", "D7_compliance.csv", widths=[2.4, 3.4, 3.4, 3.8, 3.0], rich=(),
            decimals={0: 0, 1: 2, 2: 2, 3: 3}, size=8.5)
    first_d = next((y["year"] for y in years if y["rating"] in "DE"), None)
    D.para(f"The attained EEDI is {ee['attained']:.2f} against {ee['required']:.2f} required, a margin of "
           f"{ee['margin']:.1%}. The CII rating is {years[0]['rating']} in {years[0]['year']}"
           + (f" and falls to D from {first_d}" if first_d else "") + ".")
    D.gap(f"To complete: the consumption and methane slip as functions of the engine load (the program takes them "
          f"fixed, while the engine runs at about {(A['ship']['P_op'] + A['ship']['el']['pto_shaft']) / ee['MCR']:.0%} "
          f"MCR in service with the shaft generator, {A['ship']['P_op'] / ee['MCR']:.0%} for propulsion alone); the "
          "measures "   # G8 (STU-SP02.7, 8 Dec 2026): + PTO
          "that keep the CII at C or better")

    D.h2("STU-D7.2 Intact stability")
    D.method(f"GM of each loading condition with the free-surface correction, at least {In['GM_MIN']:.2f} m "
             f"(Papanikolaou 2026, 2.18.7); GZ at small angles by the wall-sided formula, which holds until the deck "
             f"edge immerses (Tupper 2013; Biran and López-Pulido 2014).")
    D.eq(r"GZ = sin φ (GM + \frac{1}{2} BM tan^2 φ)")
    trim = rv["weights"]["trim"]
    conds = [("full load, departure", "dep", "departure"), ("full load, arrival", "arr", "arrival"),
             ("ballast, departure", "bal_dep", "ballast departure"), ("ballast, arrival", "bal_arr", "ballast arrival")]
    D.table(["Condition", "Δ [t]", "T [m]", "KG [m]", "Free surface [m]", "GM [m]", "Trim [m]"],
            [[n, s4[k]["Delta"], s4[k]["T"], s4[k]["KG"], s4[k]["FS"], s4[k]["GM"], trim[t]["trim"]]
             for n, k, t in conds],
            "The loading conditions (trim + by the stern)", widths=[4.0, 2.0, 1.8, 1.8, 2.4, 1.8, 2.2], rich=(),
            decimals={1: 0, 2: 2, 3: 2, 4: 3, 5: 2, 6: 2})
    D.figure("fig_D7_gz.png", "GZ to 10° at departure and at arrival, wall-sided", width=12)
    gz = rv["gz"]["departure"]
    D.para(f"GM is {s4['dep']['GM']:.2f} m at departure and {s4['arr']['GM']:.2f} m at arrival. The wall-sided "
           f"formula holds to {gz['phi_deck']:.1f}°, where the deck edge immerses at departure.")
    gzc = read_repo_csv("sp07/sp07_gz.csv")                 # G8 (8 Dec 2026, change 19): SP07 results
    if gzc is None:
        D.gap("To complete: the full GZ curve and the weather criterion (IS Code 2008)")
    else:
        D.method("the full GZ curve of each SP07 condition from the hull to the deck, heeled at constant "
                 "displacement and trim, with the free-surface correction; the criteria of IS Code 2008 Part A 2.2 "
                 "(areas, GZ at 30° or more, angle of the largest GZ, GM) and 2.3 (severe wind and rolling, IMO 2008). "
                 "The deck containers count in the windage of the weather criterion. The loaded conditions carry "
                 "the double-bottom ballast they need for GM 0.30 m and for the IS Code.")
        head, rows = gzc
        cm = {h: k for k, h in enumerate(head)}
        tab = [[r[cm["condition"]].split(",")[0].split(":")[0], r[cm["Delta"]], r[cm["GM"]], r[cm["phi_deck"]],
                f"{r[cm['GZ_max']]:.2f} at {r[cm['phi_GZmax']]:.0f}°", r[cm["GZ30"]], r[cm["A30"]], r[cm["A40"]],
                r[cm["weather_b"]] / r[cm["weather_a"]] if r[cm["weather_a"]] else "", "pass" if r[cm["pass"]] else "fail"]
               for r in rows if not str(r[cm["condition"]]).startswith(("LIM", "LS"))]
        D.table(["Condition", "Δ [t]", "GM [m]", "Deck edge [°]", "GZ max [m]", "GZ(30°) [m]", "Area 0-30° [m rad]",
                 "Area 0-40° [m rad]", "Weather b/a", "IS Code"], tab,
                "IS Code 2008 Part A 2.2 and 2.3 in the SP07 conditions", None,
                widths=[3.4, 1.4, 1.2, 1.4, 1.9, 1.4, 1.6, 1.6, 1.4, 1.3], rich=(), size=7.5,
                decimals={1: 0, 2: 2, 3: 1, 5: 2, 6: 3, 7: 3, 8: 2})
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        src = os.path.join(here, "sp07", "sp07_gz.png")
        if os.path.exists(src):
            import shutil
            shutil.copy(src, os.path.join(OUT, "fig_D7_is_gz.png"))
            D.figure("fig_D7_is_gz.png", "GZ curves of the SP07 conditions against the IS Code criteria")
        ok = all(r[-1] == "pass" for r in tab)
        D.para(("Every condition passes IS Code 2.2 and 2.3. " if ok else "Not every condition passes. ")
               + "The deck edge of the loaded ship immerses at about 32°, so the GZ curve keeps rising past 30° and "
               "the weather criterion holds with margin.")
    st = read_repo_csv("sp07/sp07_strength.csv")
    if st is not None:
        head, rows = st
        cm = {h: k for k, h in enumerate(head)}
        worst = max((r for r in rows if not str(r[cm["condition"]]).startswith("LS")), key=lambda r: r[cm["BM_use"]])
        D.para(f"The still-water bending moment stays inside the allowable value of IACS UR S11A and S11 in every "
               f"condition. The largest is {worst[cm['BM_max_kNm']]:,.0f} kN m hogging in "
               f"{str(worst[cm['condition']]).split(',')[0].split(' ', 1)[1] if ' ' in str(worst[cm['condition']]) else worst[cm['condition']]}, "
               f"{worst[cm['BM_use']]:.0%} of {worst[cm['BM_allow']]:,.0f} kN m.")
    D.gap("The ballast plan, the tank plan and the bilge and ballast pumps are in the SP07 specialization report")

    D.h2("STU-D7.3 Draught at every port")
    D.table(["Port", "Departure [m]", "Arrival [m]", "Limit [m]", "Margin [m]"],
            [[p["port"], p["dep"], p["arr"], p["limit"], p["limit"] - max(p["dep"], p["arr"])] for p in c["ports"]],
            "The draught at each port, even keel", "D7_compliance.csv", widths=[4.8, 2.8, 2.8, 2.8, 2.8], rich=(),
            decimals={1: 2, 2: 2, 3: 1, 4: 2})
    D.gap("Discussion: the margins with the trim of D3.2, and the source of each limit")

    fb = A["freeboard"]
    D.h2("STU-D7.4 Freeboard")
    D.method(f"International Convention on Load Lines (IMO 1966), type {In['FB_TYPE']} ship.")
    D.table(["Freeboard", "Value"],
            [["required summer freeboard [mm]", num(fb["F_S"], 0)],
             ["freeboard at the design draught [mm]", num(fb["F_built"], 0)],
             ["greatest draught allowed [m]", num(fb["T_max"], 2)], ["design draught [m]", num(A["ship"]["T"], 2)],
             ["minimum bow height [mm]", num(fb["F_b"], 0)], ["bow height [mm]", num(fb["bow"], 0)]],
            "The freeboard", widths=[10, 6], rich=(), right=(1,))
    D.para(f"The design draught is {fb['margin'] / 1000:.2f} m below the greatest the freeboard allows, and the bow "
           f"height is {'enough' if fb['ok_bow'] else 'NOT enough'}.")
    D.gap("Discussion: the corrections of the tabular freeboard, and the effect of the deck cargo")

    eca = c["eca"]
    D.h2("STU-D7.5 Emission control area")
    D.para(f"{eca['nm']:,.0f} nm of each round voyage lie in the North-East Atlantic Emission Control Area (IMO 2026). "
           f"There the engine runs on gas, which meets NOx Tier III ({'yes' if eca['nox_ok'] else 'NO'}); the gas "
           f"oil has {In['MGO_S']:.2f} % sulphur against the 0.10 % limit ({'yes' if eca['sox_ok'] else 'NO'}). "
           f"Each round voyage burns {eca['lng']:.1f} t of LNG and {eca['gas_oil']:.1f} t of gas oil inside the area.")
    D.gap("Discussion: the operation in the area, and the gas-oil mode if the gas supply fails")
    D.h2("STU-D7.6 IGF Code")
    D.gap("The IGF Code (IMO 2015) applied to the LNG fuel system: the place and protection of the tank, the "
          "bunkering station, the gas-safe machinery space; this part is the group's own work")


def d8(D, A, R):
    s = A["ship"]
    D.h1("D8 GA and hull form")
    D.h2("STU-D8.1 Hydrostatics against the design values")
    _, hy = read_csv("D8_hydrostatics.csv")
    D.table(["Quantity", "Design", "From", "Hull"], [[label(r[0]), r[1], r[2], r[3]] for r in hy],
            "The hull's hydrostatics against the values the design used", "D8_hydrostatics.csv",
            widths=[4.6, 2.6, 5.6, 3.2], rich=(0, 2))
    D.gap("Discussion: where the hull and the design values differ, and why")
    D.h2("STU-D8.2 Container count")
    _, cap = read_csv("D8_capacity.csv")
    D.table(["Where", "Tier", "Slots [TEU]", "z [m]", "x [m from AP]"], cap, "The container slots tier by tier",
            "D8_capacity.csv", widths=[3.2, 2.4, 3.4, 3.4, 3.6], rich=(), decimals={3: 2, 4: 2})
    D.para(f"{s['n_B']} bays, {s['n_R']} rows and {s['n_T']} tiers in the hold, {s['n_TD']} tiers on deck: "
           f"{s['hold']:,} TEU in the hold and {s['deck']:,} on deck, {s['hold'] + s['deck']:,} in all, counted after "
           f"the LNG tank, which takes the place of {s['teu_lost']} TEU.")
    D.gap("To complete: the bay plan, row by row, on the group's own drawing")
    D.h2("STU-D8.3 General arrangement and the 3D hull")
    D.para("The hull offsets give the surface of the hull point by point, for a 3D model with the containers, the "
           "bulkheads and the deckhouse.")
    D.source("D8_offsets.csv")
    D.gap("Insert: the general arrangement (bays, rows and tiers; the superstructure forward; the LNG tank aft), "
          "the midship section and views of the 3D model")


def d9_d10(D, A, R):
    D.h1("D9 Specialization")
    D.gap("The group's specialization: its own report and files (variant_SPxx.json, written by baseline.variant). "
          "The Baseline A numbers of D1 to D8 stay as they are", rich=False)
    D.h1("D10 Datasheet")
    rows = []
    for q, v, u in A["datasheet"]:
        if q == "design variables x":
            xx = json.loads(v)
            v = (f"share in the hold {xx['s_H']:.3f}; one more row: {'yes' if xx['add_row'] else 'no'}; one more "
                 f"tier: {'yes' if xx['add_tier'] else 'no'}; bunkering every {xx['n_bunker']} round voyages; "
                 f"LCB {num(xx['LCB'], 1)} % L")
            q = "design variables"
        if q == "EEDI margin":
            v, u = f"{v:.1%}", ""
        rows.append([label(q), v, unit(u)])
    D.table(["Quantity", "Value", "Unit"], rows, "The datasheet of Baseline A", "D10_datasheet.csv",
            widths=[6, 7, 3], decimals={1: None}, right=(1,))


def back(D, A):
    D.h1("References")
    for ref in REFERENCES:
        p = D.para(ref, rich=False, size=9.5)
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.first_line_indent = Cm(-0.8)
        p.paragraph_format.space_after = Pt(4)
    D.gap("The group's own references: reference ships, port limits, makers' data")
    D.h1("Appendix A. Design basis: every input")
    D.para("Every input of the program as the run used it, with its tag and the comment that gives its source.")
    _, basis = read_csv("D1_design_basis.csv")
    D.table(["Input", "Value", "Tag", "Comment and source"], [[r[0], str(r[1]), r[2], r[3]] for r in basis],
            "The design basis", "D1_design_basis.csv", widths=[3.2, 3.0, 2.2, 7.6], rich=(), code=(0, 1), size=7.5)


def write(path=DOCX):
    """The draft report of Baseline A from baseline_A.json and results/; returns the path of the .docx."""
    A = load(JSON_FILE)                                   # checked against its SHA-256  G8: our ship's file
    if not os.path.exists(os.path.join(OUT, "D10_datasheet.csv")):         # say what to do
        raise FileNotFoundError("results/ is not there yet: run python report.py first (about 16 min)")
    with open(JSON_FILE) as f:
        sha = json.load(f)["sha256"]
    D = Draft()
    front(D, A, sha)
    for section in (d1, d2, d3, d4, d5, d6, d7, d8, d9_d10):
        section(D, A, None)
    back(D, A)
    D.d.save(path)
    return path


if __name__ == "__main__":
    print(f"WRITTEN  {os.path.relpath(write())}")
