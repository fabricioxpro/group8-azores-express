"""front_refs.py : front page, footer and reference list of report/Group8_Report.docx for the hand-in.

G8 (12 Dec 2026). Run from the repository root:   python report/front_refs.py
- front page: group and members; "draft design report" -> "design report"; the generator's note on bracketed text
  becomes a note on where the numbers come from;
- footer: "draft report" -> "design report";
- references: the reefer entry completed, the group's own sources added, the list sorted.
Each change is applied once (a second run changes nothing). Backup: report/backup/Group8_Report_before_refs_2026-12-12.docx
"""
import os

import docx

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
REPORT = os.path.join(ROOT, "report", "Group8_Report.docx")

GROUP = "Group 8: Fabricio Grijalva (121529), Chady Mohammed (121534), Érica Barros (97439)"
NOTE = ("Every number, table and figure of D1 to D8 and D10 comes from one run of the course program (version 5.1, "
        "with the group's changes logged in program/GROUP8_CHANGES.txt) that wrote baseline_A.json on 2026-12-09 "
        "(SHA-256 92f4f1f7a3668fbc…); D9 adds the two specialization notes. Code, data and run printouts are in the "
        "group repository.")

REF_FIX = {
    "Sustainable Ships (2026). The average power of a reefer container":
        "Sustainable Ships (2026). Average power demand increase ≈ 4.38 kW per reefer. "
        "sustainable-ships.org/stories/2026/reefer-power-demand-container-ships (accessed December 2026).",
}
REF_NEW = [
    "Yeh, C.-K., Lin, C., Shen, H.-C., Cheruiyot, N.K., Nguyen, D.-H. and Chang, C.-C. (2022). Real-time energy "
    "consumption and air pollution emission during the transpacific crossing. Scientific Reports, 12, 15272. "
    "doi:10.1038/s41598-022-19605-7.",
    "IMO (1974). International Convention for the Safety of Life at Sea (SOLAS), as amended: Chapter II-1, "
    "Regulations 9 and 12; Chapter V, Regulation 22.",
    "RINA (2019). Significant Ships of 2018. London: The Royal Institution of Naval Architects.",
    "RINA (2020). Significant Ships of 2019. London: The Royal Institution of Naval Architects.",
    "Classification society registers: ABS Record, Bureau Veritas Fleet, ClassNK Register of Ships, DNV Vessel "
    "Register (online, accessed December 2026), for the reference ships of D2; each ship's sources (owners, yards, "
    "trade press) are listed in d2/d2_reference_ships.csv.",
    "Portos dos Açores (2016). Edital n.º 244/2016: Porto da Praia da Vitória (quays, draughts, length limits).",
    "Portos dos Açores (2017). Edital n.º 813/2017: Porto de Ponta Delgada (quays, draughts, pilotage).",
    "Yilport Liscont (2026). Alcântara container terminal, Lisbon: berths, depths and ship-to-shore cranes. "
    "yilport.com (accessed December 2026).",
    "WinGD (2026). X62DF-S2.0 dual-fuel engine: rating field, ratings per cylinder, SFOC in gas and diesel mode. "
    "wingd.com (accessed December 2026).",
    "Santos, T. and Batista, L. (2026). Ship and Ocean Systems Design 2026: Baseline A program, Stages 1 to 4, "
    "v5.1; SP02 package Baseline_A_SP02 v1.0; SP07 results of Baseline A and SP07 Ship Plug A v1.1. IST, Lisbon "
    "(github.com/L-u-i-s-B-a-t-i-s-t-a/PNSO-2026).",
]
PLACEHOLDER = "[The group's own references"


def set_text(p, text):
    ppr = p._p.pPr
    if ppr is not None:
        for tag in ("w:shd", "w:pBdr"):
            for el in ppr.findall(docx.oxml.ns.qn(tag)):
                ppr.remove(el)
    runs = p.runs
    if runs:
        runs[0].text = text
        runs[0].italic = None
        runs[0].font.color.rgb = None
        for r in runs[1:]:
            r._r.getparent().remove(r._r)
    else:
        p.add_run(text)


def main():
    d = docx.Document(REPORT)
    P = d.paragraphs
    # front page
    for p in P[:8]:
        t = p.text.strip()
        if t == "[Group number and the names of its members]":
            set_text(p, GROUP)
            print("  front: group and members")
        elif t == "Baseline A: draft design report":
            set_text(p, "Baseline A: design report")
            print("  front: title")
        elif t.startswith("Written by the program (report_doc.py"):
            set_text(p, NOTE)
            print("  front: note on the numbers")
    # footer
    for s in d.sections:
        for part in (s.footer, s.first_page_footer, s.even_page_footer):
            for p in part.paragraphs:
                for r in p.runs:
                    if "draft report" in r.text:
                        r.text = r.text.replace("draft report", "design report")
                        print("  footer")
    # references
    i0 = next(i for i, p in enumerate(P) if p.style.name == "Heading 1" and p.text.startswith("References"))
    i1 = next(i for i, p in enumerate(P) if i > i0 and p.style.name == "Heading 1")
    refs = [p for p in P[i0 + 1:i1] if p.text.strip()]
    texts = []
    for p in refs:
        t = p.text.strip()
        if t.startswith(PLACEHOLDER):
            continue
        for start, new in REF_FIX.items():
            if t.startswith(start):
                t = new
        texts.append(t)
    for t in REF_NEW:
        if t not in texts:
            texts.append(t)
    texts.sort(key=lambda s: s.lower().replace("é", "e"))
    # rewrite: reuse the existing paragraphs, add after the last one if needed
    last = refs[-1]
    for k, t in enumerate(texts):
        if k < len(refs):
            set_text(refs[k], t)
        else:
            new = docx.oxml.OxmlElement("w:p")
            last._p.addnext(new)
            np_ = docx.text.paragraph.Paragraph(new, last._parent)
            np_.style = refs[0].style
            np_.add_run(t)
            last = np_
    for p in refs[len(texts):]:
        p._p.getparent().remove(p._p)
    print(f"  references: {len(texts)} entries")
    d.save(REPORT)


if __name__ == "__main__":
    main()
