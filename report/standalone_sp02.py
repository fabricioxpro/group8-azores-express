# Builds report/D9_SP02_Group8.docx from D9.1 of Group8_Report.docx (same wording as the report):
# IST cover, D9.1, the note's references; tables 34-43 -> 1-10, figures 15-19 -> 1-5. Zip the output folder.
import copy, re, os, shutil
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
w=lambda n:'{%s}%s'%(W,n)
import sys
src, out = sys.argv[1], sys.argv[2]  # unpacked Group8_Report.docx folder, output folder
shutil.rmtree(out,ignore_errors=True); shutil.copytree(src,out)
t=etree.parse(f'{out}/word/document.xml'); root=t.getroot(); body=root.find(w('body'))
els=list(body)
cover=[copy.deepcopy(e) for e in els[0:14]]
sec=[copy.deepcopy(e) for e in els[393:466]]
refs=[copy.deepcopy(els[i]) for i in [609,611,615,621,622,623,636,637,639,640,641,647,653]]
sectPr=els[-1]
def settext(p,new):
    ts=list(p.iter(w('t'))); ts[0].text=new
    for x in ts[1:]: x.text=''
settext(cover[5],'D9.1 SP02: Hull, propeller and engine matching')
settext(cover[6],'Specialization note of the design report (D9.1), delivered as a separate document')
pb=etree.SubElement(etree.Element(w('p')),w('r')); etree.SubElement(pb,w('br')).set(w('type'),'page'); pb=pb.getparent()
pb2=copy.deepcopy(pb)
for e in list(body): body.remove(e)
for e in cover+[pb]+sec+[pb2]+refs+[sectPr]: body.append(e)
# renumber SEQ and REF field results
state=None; kind=None
for el in root.iter(w('instrText'),w('fldChar'),w('t')):
    tag=etree.QName(el).localname
    if tag=='instrText':
        s=el.text or ''
        m=re.match(r'\s*(SEQ|REF)\s+(\S+)',s)
        if m: kind=m.group(1)+' '+m.group(2)
    elif tag=='fldChar':
        ft=el.get(w('fldCharType'))
        if ft=='separate': state='res'
        elif ft=='end': state=None; kind=None
        elif ft=='begin': state='ins'
    elif tag=='t' and state=='res' and kind and (el.text or '').strip().isdigit():
        n=int(el.text)
        if 34<=n<=43 and ('Table' in kind or kind.startswith('REF')) and not (15<=n<=19): el.text=str(n-33)
        elif 15<=n<=19 and ('Figure' in kind or kind.startswith('REF')): el.text=str(n-14)
t.write(f'{out}/word/document.xml',xml_declaration=True,encoding='UTF-8',standalone=True)
# footer
for f in os.listdir(f'{out}/word'):
    if f.startswith('footer'):
        p=f'{out}/word/{f}'; x=open(p,encoding='utf8').read()
        x=x.replace('design report','D9.1 SP02 note'); open(p,'w',encoding='utf8').write(x)
# settings: no field-update prompt
p=f'{out}/word/settings.xml'; x=open(p,encoding='utf8').read()
x=re.sub(r'<w:updateFields[^>]*/>','',x); open(p,'w',encoding='utf8').write(x)
# prune unused images
d=open(f'{out}/word/document.xml',encoding='utf8').read()
used=set(re.findall(r'r:(?:embed|id|link)="([^"]+)"',d))
rp=f'{out}/word/_rels/document.xml.rels'; rx=etree.parse(rp); rr=rx.getroot()
for rel in list(rr):
    if rel.get('Type').endswith('/image') and rel.get('Id') not in used:
        tgt=rel.get('Target'); rr.remove(rel)
        fp=os.path.join(out,'word',tgt)
        if os.path.exists(fp): os.remove(fp)
rx.write(rp,xml_declaration=True,encoding='UTF-8',standalone=True)
