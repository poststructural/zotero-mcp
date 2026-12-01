"""Build a paragraph change list from a marked-up dashboard export (Word tracked changes).
usage: python3 build_changes.py <marked-up export.docx> <out.json> [--override=<file>]
--override: text file whose content replaces the paragraph that starts with the same first 8 words
            as the override's 'match:' line (format: first line 'match: <start of original paragraph>', rest = new text).
Parts are detected from Heading1 paragraphs. Italics: runs whose tracked formatting change turned italic on,
and italic runs inside insertions. Cleanup applied to new text: trim, leading '. ', double spaces, '..',
missing space after a sentence period ('a.B'), and en dash restored in page ranges changed to hyphens."""
import sys,re,json,zipfile,difflib
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
def q(t):return '{%s}%s'%(W,t)
args=[a for a in sys.argv[1:] if not a.startswith('--')]
opt=dict(a[2:].split('=',1) for a in sys.argv[1:] if a.startswith('--'))
x=etree.fromstring(zipfile.ZipFile(args[0]).read('word/document.xml'))
def anc(el): return {etree.QName(a).localname for a in el.iterancestors()}
def txt(p,mode):
    s=''
    for el in p.iter(q('t'),q('delText'),q('tab')):
        a=anc(el)
        if mode=='orig' and 'ins' in a: continue
        if mode=='new' and ('del' in a or etree.QName(el).localname=='delText'): continue
        s+='\t' if etree.QName(el).localname=='tab' else (el.text or '')
    return s
def rtext(r): return ''.join(t.text or '' for t in r.iter(q('t')))
P=[];part=None
for p in x.find(q('body')).iter(q('p')):
    st=p.find(q('pPr')+'/'+q('pStyle')); style=st.get(q('val')) if st is not None else ''
    o=txt(p,'orig')
    if style=='Heading1': part=re.sub(r'^\d+\.\s*','',o).strip()
    changed=bool(list(p.iter(q('ins')))) or bool(list(p.iter(q('del')))) or bool(list(p.iter(q('rPrChange'))))
    pdel=p.find(q('pPr')+'/'+q('rPr')+'/'+q('del')) is not None
    ital=[]
    for c in p.iter(q('rPrChange')):
        rpr=c.getparent()
        if rpr.find(q('i')) is not None and c.find('.//'+q('i')) is None: ital.append(rtext(rpr.getparent()))
    for ins in p.iter(q('ins')):
        for r in ins.iter(q('r')):
            if r.find(q('rPr')+'/'+q('i')) is not None and rtext(r).strip(): ital.append(rtext(r))
    P.append(dict(part=part,style=style,orig=o,new=txt(p,'new'),changed=changed,pdel=pdel,ital=list(dict.fromkeys(ital))))
def clean(s):
    s=s.strip()
    if s.startswith('. '): s=s[2:]
    s=re.sub(r' {2,}',' ',s).replace('..','.')
    s=re.sub(r'([a-z]{3,})\.([A-Z][a-z])',r'\1. \2',s)
    s=re.sub(r'([a-z])\s*\bThework\b','\\1 The work',s).replace('Thework','The work')
    s=re.sub(r'\(pp\. (\d+)-(\d+)\)',r'(pp. \1–\2)',s)
    return s
ov=None
if 'override' in opt:
    lines=open(opt['override'],encoding='utf-8').read().split('\n',1)
    ov=(lines[0].split(':',1)[1].strip(),lines[1].strip())
out=[];skip=set()
for i,p in enumerate(P):
    if i in skip or not(p['changed'] or p['pdel']) or p['style'].startswith('Heading'): continue
    cid='a%d'%i
    newtxt=clean(p['new'])
    if p['pdel'] and not newtxt:
        out.append(dict(id=cid,part=p['part'],op='delete',orig=p['orig']));continue
    if p['pdel']:
        nx=P[i+1]; new=newtxt+' '+clean(nx['new']); skip.add(i+1)
        d=dict(id=cid,part=p['part'],op='merge_next',orig=p['orig'],orig_next=nx['orig'],new=new)
        if ov and (p['orig'].startswith(ov[0]) or nx['orig'].startswith(ov[0])):
            d['new']=ov[1]; d['note']="replaced by Austin's own paragraph (override file)"
        if p['ital']+nx['ital']: d['italic']=p['ital']+nx['ital']
        out.append(d);continue
    if newtxt==p['orig']: continue
    d=dict(id=cid,part=p['part'],op='replace',orig=p['orig'],new=newtxt)
    if p['ital']: d['italic']=p['ital']
    out.append(d)
json.dump(out,open(args[1],'w'),indent=1,ensure_ascii=False)
from collections import Counter
print(len(out),dict(Counter(c['part'] for c in out)))
