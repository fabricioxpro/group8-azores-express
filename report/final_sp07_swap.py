"""final_sp07_swap.py : replaces D9.2 of report/Group8_Report.docx with Erica's SP07 report v2.

G8 (13 Dec 2026, final hand-in). Run from the repository root on Chady's revision of the report:
    python report/final_sp07_swap.py
Decision (13 Dec, group's yes): D9.2 = sp07/G8_SP07_Erica/report/G8_D9_SP07_Report_v2.docx in full (course SP07
Ship Plug v1.1 and Loading Computer on our ship of record); the old D9.2 (SP07.0, our-code SP07.1-7, SP07.8) leaves
the report. D7.2/D7.3 keep the group's own calculation and point to D9.2.
Steps: cut the old D9.2 (Heading 2 'D9.2 ...' up to Heading 1 'D10 ...'); insert Erica's report (title -> Heading 2,
Heading 2 -> 3, Heading 3 -> 4, author line dropped); shift the typed 'Table n' / 'Figure n' references; write the
cached numbers of every SEQ caption field; update the SP07 numbers quoted outside D9.2.
Backup: report/backup/Group8_Report_before_final_handin_2026-12-13.docx (before Chady's revision).
"""
import copy
import os
import re
import sys

import docx
from docx.oxml.ns import qn
from docxcompose.composer import Composer

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
REPORT = os.path.join(ROOT, "report", "Group8_Report.docx")
ERICA = os.path.join(ROOT, "sp07", "G8_SP07_Erica", "report", "G8_D9_SP07_Report_v2.docx")
TITLE = "D9.2 SP07: Preliminary stability calculation"

# Text quoted outside D9.2 (old -> new). T_{A} writes a subscript A.
UPDATES = [
    ("SP07 explains why the course Baseline A (D 11.88 m) fails IS Code 2.2 and shows that the deep hull passes it in "
     "all six loading conditions, both in the calculations of the group and in the SP07 tool of the course. With the "
     "ballast placed forward, the trim in the loaded conditions is 0.69 to 0.88 m.",
     "SP07 was carried out with the SP07 tool of the course (Ship Plug v1.1 and Loading Computer) on the ship of the "
     "group. All six loading conditions meet IS Code 2008 Part A 2.2 and 2.3, the summer draught, MARPOL I/18.2 and "
     "the still-water strength, and the comparison with the course Baseline A (D 11.88 m), which fails IS Code 2.2, "
     "shows that the deeper hull moves the angle of maximum GZ beyond 25°. With 906 to 1,763 t of ballast, placed in "
     "the double bottom amidships and forward, the trim in the loaded conditions is 0.76 to 0.81 m."),
    ("and the loaded conditions need 1,200 to 1,590 t of ballast in the double bottom.",
     "and the loaded conditions need up to 1,763 t of ballast (D9.2)."),
    ("Second, in the loading conditions of SP07, with the 1,200 to 1,590 t of ballast in the double bottom that the GM "
     "requires, the trim is 1.8 to 2.0 m by the stern and TA stays at or below 8.16 m. Third, if this ballast is placed "
     "in the fore peak and in the forward double-bottom tanks, the trim falls to about 0.8 m (D9.2, SP07.4, hand "
     "estimate). The SP07 tool of the course, run on this ship with the ballast forward, gives 0.69 to 0.88 m in the "
     "loaded conditions (D9.2, SP07.8), which is within the 0.5% L assumed by the course.",
     "Second, in the loading conditions of D7.2, with the ballast in the double bottom that the GM requires, the trim "
     "is 1.8 to 2.0 m by the stern and T_{A} stays at or below 8.16 m. Third, the SP07 tool of the course places the "
     "ballast in the double bottom amidships and in the fore peak, and the trim in the loaded conditions falls to "
     "0.76 to 0.81 m (D9.2, STU-SP07.4), which is within the limit of 0.90 m (0.5% L) assumed by the course."),
    ("The tanks are described in D9.2 and drawn in DWG-SP07.1.",
     "The tanks below are those of the design program. The SP07 tool builds its own tanks from the hull (35 ballast "
     "tanks, 12,688 m³ in all), which are described in D9.2 and drawn in DWG-SP07.1."),
    ("The full GZ curve of each loading condition of SP07 is computed",
     "In the stability calculation of the group (sp07/ in the repository), the full GZ curve of each loading "
     "condition is computed"),
    ("for a GM of 0.30 m and for the IS Code.",
     "for a GM of 0.30 m and for the IS Code. D9.2 repeats the check with the SP07 tool of the course and its own "
     "ballast plan, and every criterion is met there as well."),
    ("and in the loaded conditions of SP07, with their ballast, it is at most 8.16 m.",
     "and in the loaded conditions of D7.2, with their ballast, it is at most 8.16 m (7.61 m with the ballast plan of "
     "D9.2)."),
    ("or the trim with a forward ballast plan in SP07",
     "or the ballast, the trim and the heel in port in SP07"),
    ("thanks to the SP07 ballast plan (aft draught about 1.25 D).",
     "with the ballast plan of D9.2; with the 5.55 m propeller of SP02, two more aft wing pairs are needed (D9.2, "
     "STU-SP07.4)."),
]
# Inside Erica's text: it is now a section of the report
ERICA_UPDATES = [("This report presents our work", "This section presents our work"),
                 ("and the report ends with our verdict", "and the section ends with our verdict")]


def all_paragraphs(doc_or_el):
    body = doc_or_el.element.body if hasattr(doc_or_el, "element") else doc_or_el
    return [docx.text.paragraph.Paragraph(p, None) for p in body.iter(qn("w:p"))]


def replace_span(p, old, new):
    """Replace old by new in paragraph p, even across runs; new takes the format of the span's first run."""
    runs = [r for r in p._p.iter(qn("w:r")) if r.find(qn("w:t")) is not None]
    texts = ["".join(t.text or "" for t in r.iter(qn("w:t"))) for r in runs]
    full = "".join(texts)
    i = full.find(old)
    if i < 0:
        return False
    j = i + len(old)
    pos, first = 0, None
    for r, t in zip(runs, texts):
        a, b = pos, pos + len(t)
        pos = b
        if b <= i or a >= j:
            continue
        keep_l, keep_r = t[:max(0, i - a)], t[max(0, j - a):]
        if first is None:
            first = r
            _set_text(r, keep_l)
            anchor = r
            for k, seg in enumerate(re.split(r"_\{(.*?)\}", new)):
                if not seg:
                    continue
                nr = copy.deepcopy(r)
                _set_text(nr, seg)
                rpr = nr.find(qn("w:rPr"))
                if rpr is None:
                    rpr = nr.makeelement(qn("w:rPr"), {})
                    nr.insert(0, rpr)
                for va in rpr.findall(qn("w:vertAlign")):
                    rpr.remove(va)
                if k % 2:
                    va = rpr.makeelement(qn("w:vertAlign"), {qn("w:val"): "subscript"})
                    rpr.append(va)
                anchor.addnext(nr)
                anchor = nr
            if keep_r:
                tail = copy.deepcopy(r)
                _set_text(tail, keep_r)
                anchor.addnext(tail)
        else:
            _set_text(r, keep_r)
    for r in runs:
        if r.getparent() is not None and not "".join(t.text or "" for t in r.iter(qn("w:t"))):
            r.getparent().remove(r)
    return True


def _set_text(r, text):
    ts = list(r.iter(qn("w:t")))
    ts[0].text = text
    ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for t in ts[1:]:
        t.getparent().remove(t)


def seq_kind(instr):
    m = re.match(r"\s*SEQ\s+(\w+)", instr or "")
    return m.group(1) if m else None


def count_seq(elements):
    """Number of SEQ Table / SEQ Figure fields in a list of body elements."""
    n = {"Table": 0, "Figure": 0}
    for el in elements:
        for f in el.iter(qn("w:fldSimple")):
            k = seq_kind(f.get(qn("w:instr")))
            if k in n:
                n[k] += 1
        for it in el.iter(qn("w:instrText")):
            k = seq_kind(it.text)
            if k in n:
                n[k] += 1
    return n


def shift_refs(paragraphs, fn):
    """Apply fn(kind, n) -> new n to every typed 'Table n' / 'Figure n' (run by run; reports refs split over runs)."""
    pat = re.compile(r"\b(Table|Figure|Tables|Figures)(\s+)(\d+)((?:\s*(?:,|and|to|–|-)\s*\d+)*)")
    split = []
    for p in paragraphs:
        if p.style is not None and p.style.name == "Caption":
            continue
        for r in p._p.iter(qn("w:r")):
            for t in r.iter(qn("w:t")):
                if not t.text:
                    continue

                def sub(m):
                    kind = m.group(1).rstrip("s")
                    nums = re.sub(r"\d+", lambda x: str(fn(kind, int(x.group()))), m.group(3) + m.group(4))
                    return m.group(1) + m.group(2) + nums
                t.text = pat.sub(sub, t.text)
        whole = len(re.findall(r"\b(?:Table|Figure)s?\s+\d", p.text))
        parts = sum(len(re.findall(r"\b(?:Table|Figure)s?\s+\d", t.text or "")) for t in p._p.iter(qn("w:t")))
        if whole != parts:
            split.append(p.text[:80])
    return split


def fill_seq_cache(doc):
    """Write the running number into the cached result of every SEQ Table / SEQ Figure field."""
    n = {"Table": 0, "Figure": 0}
    body = doc.element.body
    for el in body.iter():
        if el.tag == qn("w:fldSimple"):
            k = seq_kind(el.get(qn("w:instr")))
            if k in n:
                n[k] += 1
                ts = list(el.iter(qn("w:t")))
                if ts:
                    ts[0].text = str(n[k])
                    for t in ts[1:]:
                        t.text = ""
                else:
                    r = el.makeelement(qn("w:r"), {})
                    t = r.makeelement(qn("w:t"), {})
                    t.text = str(n[k])
                    r.append(t)
                    el.append(r)
        elif el.tag == qn("w:instrText"):
            k = seq_kind(el.text)
            if k not in n:
                continue
            n[k] += 1
            # walk forward to 'separate', then the result runs up to 'end'
            r = el.getparent()
            state, done = "instr", False
            nxt = r.getnext()
            while nxt is not None and not done:
                fc = nxt.find(qn("w:fldChar"))
                if fc is not None:
                    typ = fc.get(qn("w:fldCharType"))
                    if typ == "separate":
                        state = "result"
                    elif typ == "end":
                        if state == "instr":  # no result part: add one
                            sep = copy.deepcopy(nxt)
                            sep.find(qn("w:fldChar")).set(qn("w:fldCharType"), "separate")
                            res = nxt.makeelement(qn("w:r"), {})
                            t = res.makeelement(qn("w:t"), {})
                            t.text = str(n[k])
                            res.append(t)
                            nxt.addprevious(sep)
                            nxt.addprevious(res)
                        done = True
                elif state == "result":
                    ts = list(nxt.iter(qn("w:t")))
                    if ts:
                        ts[0].text = str(n[k])
                        for t in ts[1:]:
                            t.text = ""
                        state = "written"
                nxt = nxt.getnext()
    return n


def fill_ref_cache(doc):
    """REF fields to caption bookmarks: write the caption's number as the cached result. Returns broken refs."""
    num = {}
    for p in doc.element.body.iter(qn("w:p")):
        names = [b.get(qn("w:name")) for b in p.iter(qn("w:bookmarkStart"))]
        if not names:
            continue
        val = None
        for f in p.iter(qn("w:fldSimple")):
            if seq_kind(f.get(qn("w:instr"))):
                val = "".join(t.text or "" for t in f.iter(qn("w:t")))
        if val is None:  # complex SEQ field: result run after 'separate'
            for it in p.iter(qn("w:instrText")):
                if seq_kind(it.text):
                    r = it.getparent().getnext()
                    while r is not None and val is None:
                        fc = r.find(qn("w:fldChar"))
                        if fc is None and r.find(qn("w:t")) is not None:
                            val = "".join(t.text or "" for t in r.iter(qn("w:t")))
                        r = r.getnext()
        if val:
            for nm in names:
                num[nm] = val
    broken, done = [], 0
    for f in doc.element.body.iter(qn("w:fldSimple")):
        m = re.match(r"\s*REF\s+(\S+)", f.get(qn("w:instr")) or "")
        if not m:
            continue
        if m.group(1) not in num:
            broken.append(m.group(1))
            continue
        ts = list(f.iter(qn("w:t")))
        if ts:
            ts[0].text = num[m.group(1)]
            for t in ts[1:]:
                t.text = ""
            done += 1
    for it in doc.element.body.iter(qn("w:instrText")):
        if re.match(r"\s*REF\s+", it.text or ""):
            broken.append("complex REF field (not updated): " + it.text.strip())
    return done, broken


def main():
    rep = docx.Document(REPORT)
    body = rep.element.body
    els = list(body)

    def heading(el, level, start):
        if el.tag != qn("w:p"):
            return False
        p = docx.text.paragraph.Paragraph(el, None)
        sid = el.find(qn("w:pPr") + "/" + qn("w:pStyle"))
        name = rep.styles.get_by_id(sid.get(qn("w:val")), docx.enum.style.WD_STYLE_TYPE.PARAGRAPH).name if sid is not None else ""
        return name == level and p.text.strip().startswith(start)

    a = next(i for i, el in enumerate(els) if heading(el, "Heading 2", "D9.2"))
    b = next(i for i, el in enumerate(els) if i > a and heading(el, "Heading 1", "D10"))
    old = els[a:b]
    assert not any(el.find(".//" + qn("w:sectPr")) is not None for el in old), "section break inside D9.2"
    before = count_seq(els[:a])
    old_n = count_seq(old)
    print(f"  old D9.2: elements {a}-{b}, {old_n}; captions before it: {before}")
    for el in old:
        body.remove(el)

    # Erica's report, prepared
    er = docx.Document(ERICA)
    paras = er.paragraphs
    assert paras[0].style.name == "Title", "Erica's first paragraph is not the title"
    if paras[1].text.startswith("Group 8 ("):
        paras[1]._p.getparent().remove(paras[1]._p)
    for old_t, new_t in ERICA_UPDATES:
        hit = [p for p in er.paragraphs if old_t in p.text]
        ok = hit and replace_span(hit[0], old_t, new_t)
        print(("  erica: " if ok else "  ERICA NOT FOUND: ") + old_t)
    er_n = count_seq(list(er.element.body))
    styles = {p._p: p.style.name for p in er.paragraphs}
    ins_start = a
    n0 = len(body)
    comp = Composer(rep)
    comp.insert(a, er)
    n_ins = len(body) - n0
    inserted = list(body)[ins_start:ins_start + n_ins]
    print(f"  inserted Erica v2: {n_ins} elements, {er_n}")

    # heading levels: Title -> H2 (D9.2 title), H2 -> H3, H3 -> H4
    remap = {"Title": "Heading 2", "Heading 2": "Heading 3", "Heading 3": "Heading 4"}
    ins_paras = [docx.text.paragraph.Paragraph(el, rep._body) for el in inserted if el.tag == qn("w:p")]
    first = True
    for p in ins_paras:
        nm = p.style.name
        if nm in remap:
            p.style = rep.styles[remap[nm]]
            if first and nm == "Title":
                for r in p.runs[1:]:
                    r._r.getparent().remove(r._r)
                p.runs[0].text = TITLE
                first = False

    # typed references
    ins_all = [docx.text.paragraph.Paragraph(p, rep._body) for el in inserted for p in el.iter(qn("w:p"))]
    split = shift_refs(ins_all, lambda k, n: n + before[k])
    after_ins = set(id(p) for el in inserted for p in el.iter(qn("w:p")))
    rest = [docx.text.paragraph.Paragraph(p, rep._body) for p in body.iter(qn("w:p")) if id(p) not in after_ins]
    limit = {k: before[k] + old_n[k] for k in before}
    delta = {k: er_n[k] - old_n[k] for k in before}
    into_old = []

    def fn_rest(k, n):
        if before[k] < n <= limit[k]:
            into_old.append(f"{k} {n}")
            return n
        return n + delta[k] if n > limit[k] else n
    split += shift_refs(rest, fn_rest)
    if into_old:
        print("  WARNING references into the old D9.2 outside it:", into_old)
    if split:
        print("  check by hand (reference split over runs):", split)

    # SP07 numbers quoted elsewhere
    allp = all_paragraphs(rep)
    for old_t, new_t in UPDATES:
        hit = [p for p in allp if old_t in p.text and id(p._p) not in after_ins]
        if len(hit) != 1:
            print(f"  NOT UNIQUE ({len(hit)}): {old_t[:70]}")
            continue
        print("  updated: " + old_t[:70] if replace_span(hit[0], old_t, new_t) else "  FAILED: " + old_t[:70])

    # D10 (the one-page datasheet) starts on a new page, as before
    d10 = next(p for p in rep.paragraphs if p.style.name == "Heading 1" and p.text.strip().startswith("D10"))
    d10.paragraph_format.page_break_before = True

    n = fill_seq_cache(rep)
    print(f"  caption numbers written: {n}")
    done, broken = fill_ref_cache(rep)
    print(f"  cross-references updated: {done}" + (f"; BROKEN: {broken}" if broken else ""))
    rep.save(REPORT)
    print("saved " + REPORT)


if __name__ == "__main__":
    main()
