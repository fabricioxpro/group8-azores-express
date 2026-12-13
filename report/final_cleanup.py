"""final_cleanup.py : last edits on the hand-in report (13 Dec 2026, group's request).

    python report/final_cleanup.py IN.docx OUT.docx

1. Deletes D1 "Inputs still to be checked" (heading, paragraph, Table 4 and its caption) and its entries in the
   Contents and the List of Tables.
2. Deletes the leftover sentence "In this note SP07.0 refers to ..." at the end of D9.2.
3. Renumbers: cached results of the SEQ caption fields, the REF cross-references, the List of Tables entries and
   typed "Table n" references.
4. Sets w:updateFields so that Word refreshes every field (page numbers of the Contents and the lists) on opening.
"""
import re
import sys

import docx
from docx.oxml.ns import qn

W_T, W_R, W_P = qn("w:t"), qn("w:r"), qn("w:p")


def text(el):
    return "".join(t.text or "" for t in el.iter(W_T))


def style(el):
    s = el.find(qn("w:pPr") + "/" + qn("w:pStyle"))
    return s.get(qn("w:val")) if s is not None else ""


def parse_fields(body):
    """Complex fields in document order: dict(instr, runs_result, begin_run). Also the set of runs inside any field."""
    fields, stack, inside = [], [], set()
    for r in body.iter(W_R):
        fc = r.find(qn("w:fldChar"))
        if fc is not None:
            typ = fc.get(qn("w:fldCharType"))
            if typ == "begin":
                stack.append({"instr": "", "result": [], "state": "instr", "begin": r})
            elif typ == "separate" and stack:
                stack[-1]["state"] = "result"
            elif typ == "end" and stack:
                fields.append(stack.pop())
            inside.add(r)
            continue
        if stack:
            inside.add(r)
            it = r.find(qn("w:instrText"))
            if it is not None and stack[-1]["state"] == "instr":
                stack[-1]["instr"] += it.text or ""
            elif stack[-1]["state"] == "result" and r.find(W_T) is not None:
                stack[-1]["result"].append(r)
    return fields, inside


def set_result(f, new):
    ts = [t for r in f["result"] for t in r.iter(W_T)]
    if not ts:
        return False
    old = "".join(t.text or "" for t in ts)
    if old == new:
        return False
    ts[0].text = new
    ts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for t in ts[1:]:
        t.text = ""
    return True


def main(src, out):
    d = docx.Document(src)
    body = d.element.body
    log = []

    # --- 1. the D1 subsection
    els = list(body)
    a = next(i for i, e in enumerate(els)
             if e.tag == W_P and style(e) == "Heading2" and text(e).strip() == "Inputs still to be checked")
    b = next(i for i, e in enumerate(els) if i > a and e.tag == W_P and style(e).startswith("Heading"))
    gone = els[a:b]
    bm_gone = {bm.get(qn("w:name")) for e in gone for bm in e.iter(qn("w:bookmarkStart"))}
    for e in gone:
        body.remove(e)
    log.append(f"deleted D1 subsection: {len(gone)} elements ({', '.join(e.tag.split('}')[1] for e in gone)})")

    # its lines in the Contents / List of Tables (hyperlinks to the deleted bookmarks)
    for p in list(body.iter(W_P)):
        hl = p.find(qn("w:hyperlink"))
        if hl is not None and hl.get(qn("w:anchor")) in bm_gone:
            fc = [f.get(qn("w:fldCharType")) for f in p.iter(qn("w:fldChar"))]
            assert fc.count("begin") == fc.count("end"), "TOC field starts or ends in the deleted entry"
            log.append(f"deleted list entry: {text(p)[:60]!r}")
            p.getparent().remove(p)

    # --- 2. the leftover SP07.0 sentence
    hit = [p for p in body.iter(W_P) if text(p).startswith("In this note SP07.0 refers to")]
    assert len(hit) == 1, len(hit)
    hit[0].getparent().remove(hit[0])
    log.append("deleted the SP07.0 sentence")

    # --- 3. renumbering
    fields, inside = parse_fields(body)
    n = {"Table": 0, "Figure": 0}
    bm_num, changed = {}, 0
    for f in fields:
        m = re.match(r"\s*SEQ\s+(\w+)", f["instr"])
        if m and m.group(1) in n:
            n[m.group(1)] += 1
            changed += set_result(f, str(n[m.group(1)]))
            p = f["begin"].getparent()
            while p is not None and p.tag != W_P:
                p = p.getparent()
            for bm in p.iter(qn("w:bookmarkStart")):
                bm_num[bm.get(qn("w:name"))] = (m.group(1), n[m.group(1)])
    log.append(f"captions: {n}, {changed} renumbered")

    broken, changed = [], 0
    for f in fields:
        m = re.match(r"\s*REF\s+(\S+)", f["instr"])
        if not m:
            continue
        if m.group(1) not in bm_num:
            broken.append(m.group(1))
            continue
        old = "".join(t.text or "" for r in f["result"] for t in r.iter(W_T))
        new = re.sub(r"\d+", str(bm_num[m.group(1)][1]), old, count=1)
        changed += set_result(f, new)
    log.append(f"cross-references: {changed} renumbered" + (f"; BROKEN {broken}" if broken else ""))

    # List of Tables / Figures entries: number after "Table "/"Figure " in the hyperlink text
    changed = 0
    for p in body.iter(W_P):
        hl = p.find(qn("w:hyperlink"))
        if hl is None or hl.get(qn("w:anchor")) not in bm_num:
            continue
        kind, num = bm_num[hl.get(qn("w:anchor"))]
        for t in hl.iter(W_T):  # entry text up to the tab (the page number after it is a PAGEREF field)
            if t.getparent().getprevious() is not None and any(
                    s.find(qn("w:tab")) is not None for s in t.getparent().itersiblings(preceding=True)):
                break
            new =re.sub(rf"^({kind}\s+)?\d+", lambda m_: (m_.group(1) or "") + str(num), t.text or "", count=1) \
                if re.match(rf"^({kind}\s+)?\d+", t.text or "") else t.text
            if new != t.text:
                t.text, changed = new, changed + 1
            if re.search(r"\d", t.text or ""):
                break
    log.append(f"list entries: {changed} renumbered")

    # typed references in the text (outside fields and captions): Table n > 4 -> n - 1
    pat = re.compile(r"\b(Tables?\s+)(\d+)((?:\s*(?:,|and|to|–|-)\s*\d+)*)")
    changed, to_four = 0, []
    for p in body.iter(W_P):
        if style(p) in ("Caption", "TableofFigures"):
            continue
        for r in p.iter(W_R):
            if r in inside:
                continue
            for t in r.iter(W_T):
                def sub(m_):
                    def one(x):
                        k = int(x.group())
                        if k == 4:
                            to_four.append(text(p)[:70])
                        return str(k - 1) if k > 4 else x.group()
                    return m_.group(1) + re.sub(r"\d+", one, m_.group(2) + m_.group(3))
                new = pat.sub(sub, t.text or "")
                if new != t.text:
                    t.text, changed = new, changed + 1
    log.append(f"typed references: {changed} runs renumbered" + (f"; to Table 4: {to_four}" if to_four else ""))

    # --- 4. Word refreshes the fields (page numbers) on opening
    st = d.settings.element
    if st.find(qn("w:updateFields")) is None:
        uf = st.makeelement(qn("w:updateFields"), {qn("w:val"): "true"})
        after = ["hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars", "rsids", "mathPr",
                 "attachedSchema", "themeFontLang", "clrSchemeMapping", "doNotIncludeSubdocsInStats",
                 "doNotAutoCompressPictures", "forceUpgrade", "captions", "readModeInkLockDown", "smartTagType",
                 "schemaLibrary", "shapeDefaults", "doNotEmbedSmartTags", "decimalSymbol", "listSeparator"]
        nxt = next((c for c in st if c.tag.split("}")[1] in after), None)
        (nxt.addprevious(uf) if nxt is not None else st.append(uf))
    d.save(out)
    print("\n".join(log))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
