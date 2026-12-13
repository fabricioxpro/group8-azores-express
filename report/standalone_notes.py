# Builds a standalone specialization note from one D9 section of Group8_Report.docx (same wording as the report):
# IST cover, the section, the note's references; tables and figures renumbered from 1 (captions and cross-references).
# usage: python3 build_note.py <unpacked report> <output folder> sp02 | sp07
import copy, re, os, shutil, sys
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
w=lambda n:'{%s}%s'%(W,n)
NOTES={'sp02':dict(start='D9.1 SP02: Hull, propeller and engine matching', end='D9.2 SP07: Preliminary stability calculation',
  title='D9.1 SP02: Hull, propeller and engine matching', footer='D9.1 SP02 note',
  refs=['References','Bernitsas','Carlton','Holtrop, J. (1984)','Holtrop, J. and Mennen','IACS (2005','Keller','Klein Woud','MAN Energy','Molland','Oosterveld','Santos, T. and Batista, L. (2026). Ship','WinGD']),
 'sp07':dict(start='D9.2 SP07: Preliminary stability calculation', end='D10 Datasheet',
  title='D9.2 SP07: Preliminary stability calculation', footer='D9.2 SP07 note',
  refs=['References','Alfa Laval','Biran','DESMI','IACS (2015)','IMO (1966)','IMO (1973/78)','IMO (1974)','IMO (2004)','IMO (2008)','Papanikolaou','Santos, T. and Batista, L. (2026). Ship','Santos, T. and Batista, L. (2026). SP07','Tupper'])}
src,out,key=sys.argv[1],sys.argv[2],sys.argv[3]; N=NOTES[key]
shutil.rmtree(out,ignore_errors=True); shutil.copytree(src,out)
t=etree.parse(f'{out}/word/document.xml'); root=t.getroot(); body=root.find(w('body'))
els=list(body); vis=lambda e:''.join(x.text or '' for x in e.iter(w('t')))
def find(txt,after=0,style=None):
    for i,e in enumerate(els):
        if i>=after and vis(e).startswith(txt):
            st=e.find('.//'+w('pStyle'))
            if style is None or (st is not None and st.get(w('val'))==style): return i
    raise SystemExit('not found: '+txt)
a=find(N['start'],60); b=find(N['end'],a)
rh=find('References',a,'Heading1')
cover=[copy.deepcopy(e) for e in els[0:14]]
sec=[copy.deepcopy(e) for e in els[a:b]]
refs=[copy.deepcopy(els[rh])]+[copy.deepcopy(els[i]) for i in range(rh+1,len(els)-1) if any(vis(els[i]).startswith(k) for k in N['refs'][1:])]
def settext(p,new):
    ts=list(p.iter(w('t'))); ts[0].text=new
    for x in ts[1:]: x.text=''
settext(cover[5],N['title'])
settext(cover[6],'Specialization note of the design report ('+N['title'].split()[0]+'), delivered as a separate document')
def pagebreak():
    p=etree.Element(w('p')); r=etree.SubElement(p,w('r')); etree.SubElement(r,w('br')).set(w('type'),'page'); return p
sectPr=els[-1]
for e in list(body): body.remove(e)
for e in cover+[pagebreak()]+sec+[pagebreak()]+refs+[sectPr]: body.append(e)
# pass 1: new SEQ numbers, and bookmark -> number
cnt={}; bm={}; cur_bm=None; kind=None; state=None
for el in body.iter(w('bookmarkStart'),w('instrText'),w('fldChar'),w('t')):
    tag=etree.QName(el).localname
    if tag=='bookmarkStart' and el.get(w('name')).startswith('_Ref'): cur_bm=el.get(w('name'))
    elif tag=='instrText':
        m=re.match(r'\s*(SEQ|REF)\s+(\S+)',el.text or '')
        if m: kind=(m.group(1),m.group(2))
    elif tag=='fldChar':
        ft=el.get(w('fldCharType'))
        state={'begin':'ins','separate':'res','end':None}[ft]
        if ft=='end': kind=None
    elif tag=='t' and state=='res' and kind and kind[0]=='SEQ' and (el.text or '').strip().isdigit():
        cnt[kind[1]]=cnt.get(kind[1],0)+1; el.text=str(cnt[kind[1]])
        if cur_bm: bm[cur_bm]=el.text; cur_bm=None
# pass 2: REF results
kind=None; state=None; miss=set()
for el in body.iter(w('instrText'),w('fldChar'),w('t')):
    tag=etree.QName(el).localname
    if tag=='instrText':
        m=re.match(r'\s*(SEQ|REF)\s+(\S+)',el.text or '')
        if m: kind=(m.group(1),m.group(2))
    elif tag=='fldChar':
        ft=el.get(w('fldCharType')); state={'begin':'ins','separate':'res','end':None}[ft]
        if ft=='end': kind=None
    elif tag=='t' and state=='res' and kind and kind[0]=='REF' and (el.text or '').strip().isdigit():
        if kind[1] in bm: el.text=bm[kind[1]]
        else: miss.add(kind[1])
print('SEQ',cnt,'REF missing',miss)
t.write(f'{out}/word/document.xml',xml_declaration=True,encoding='UTF-8',standalone=True)
for f in os.listdir(f'{out}/word'):
    if f.startswith('footer'):
        p=f'{out}/word/{f}'; x=open(p,encoding='utf8').read(); open(p,'w',encoding='utf8').write(x.replace('design report',N['footer']))
p=f'{out}/word/settings.xml'; x=open(p,encoding='utf8').read(); open(p,'w',encoding='utf8').write(re.sub(r'<w:updateFields[^>]*/>','',x))
d=open(f'{out}/word/document.xml',encoding='utf8').read(); used=set(re.findall(r'r:(?:embed|id|link)="([^"]+)"',d))
rp=f'{out}/word/_rels/document.xml.rels'; rx=etree.parse(rp); rr=rx.getroot()
for rel in list(rr):
    if rel.get('Type').endswith('/image') and rel.get('Id') not in used:
        fp=os.path.join(out,'word',rel.get('Target')); rr.remove(rel)
        if os.path.exists(fp): os.remove(fp)
rx.write(rp,xml_declaration=True,encoding='UTF-8',standalone=True)
print('refs',len(refs)-1)
