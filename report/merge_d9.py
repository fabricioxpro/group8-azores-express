"""merge_d9.py : puts the two specialization notes into chapter D9 of report/Group8_Report.docx.

G8 (12 Dec 2026). Run from the repository root after sp02/sp02_report_docx.py and sp07/sp07_report_docx.py:
    python report/merge_d9.py
D9.1 = report/D9_SP02_Group8.docx, D9.2 = report/D9_SP07_Group8.docx. Each note's title becomes a Heading 2
(D9.1 / D9.2) and its Heading 2 sections become Heading 3; text, tables, figures and captions are copied as they are
(docxcompose copies the images and maps the styles by name). The bracketed D9 gap is replaced by a short intro.
Run it on the report with the D9 gap still in it (backup: report/backup/Group8_Report_before_D9_2026-12-12.docx).
"""
import copy
import os
import sys

import docx
from docxcompose.composer import Composer

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
REPORT = os.path.join(ROOT, "report", "Group8_Report.docx")
NOTES = [("D9.1 SP02: Hull, propeller and engine matching", os.path.join(ROOT, "report", "D9_SP02_Group8.docx")),
         ("D9.2 SP07: Preliminary stability calculation", os.path.join(ROOT, "report", "D9_SP07_Group8.docx"))]
INTRO = ("Group 8 has two specializations (scope sheet 0.5): SP02 Propulsion matching (D9.1) and SP07 Preliminary "
         "stability (D9.2). Each is a calculation note on the frozen deep-hull ship of D1 to D8, whose numbers stay as "
         "they are; where a specialization finds something the baseline does not (the engine rating and the EEDI in "
         "SP02, the trim with a forward ballast plan in SP07), the note says so and the weak points of the summary "
         "repeat it. The notes are also kept as separate files: report/D9_SP02_Group8.docx and "
         "report/D9_SP07_Group8.docx.")


def prepared(title, path):
    """The note with its title as Heading 2 and its sections one level down."""
    d = docx.Document(path)
    for p in d.paragraphs:
        if p.style.name == "Heading 2":
            p.style = d.styles["Heading 3"]
    t = d.paragraphs[0]
    assert t.style.name == "Title", path
    for r in t.runs[1:]:
        r._r.getparent().remove(r._r)
    t.runs[0].text = title
    t.style = d.styles["Heading 2"]
    return d


# Baseline text that a D9 result settles (old -> new), applied once
UPDATES = [(
    "Taking that ballast from the forward double-bottom tanks and the fore peak instead would bring the trim to about "
    "0.8 m (D9 SP07, hand estimate, To be checked), within the 0.5 % L the course assumes.",
    "Taking that ballast from the fore peak and the forward double-bottom tanks instead brings the trim to about "
    "0.8 m (D9.2 SP07.4, hand estimate); the course's SP07 tool, run on our ship with its ballast forward, gives "
    "0.69-0.88 m in the loaded conditions (D9.2 SP07.8), within the 0.5 % L the course assumes.")]


def update_text(rep):
    for old, new in UPDATES:
        for p in rep.paragraphs:
            if old in p.text and len(p.runs) == 1:
                p.runs[0].text = p.runs[0].text.replace(old, new)
                print("  updated: " + old[:60])


def main():
    rep = docx.Document(REPORT)
    update_text(rep)
    gap = next((p for p in rep.paragraphs if p.text.strip().startswith("[The group's specialization")), None)
    if gap is None:
        rep.save(REPORT)
        sys.exit("The D9 gap is not in the report (already merged?): only the text updates were applied.")
    ppr = gap._p.pPr
    if ppr is not None:
        for tag in ("w:shd", "w:jc", "w:pBdr"):
            for el in ppr.findall(docx.oxml.ns.qn(tag)):
                ppr.remove(el)
    for r in list(gap.runs):
        r._r.getparent().remove(r._r)
    gap.style = rep.styles["Normal"]
    gap.add_run(INTRO)
    body = rep.element.body
    idx = list(body).index(gap._p) + 1
    comp = Composer(rep)
    for title, path in NOTES:
        note = prepared(title, path)
        n_before = len(body)
        comp.insert(idx, note)
        idx += len(body) - n_before
        print(f"  inserted {os.path.basename(path)} as '{title}'")
    comp.save(REPORT)
    print("saved " + REPORT)


if __name__ == "__main__":
    main()
