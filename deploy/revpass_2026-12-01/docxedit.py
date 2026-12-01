"""Minimal paragraph-level text edits on .docx files, keeping run formatting.
Stdlib + lxml only. Used for the Dec 1 2026 revision pass (Austin's Nov 30 tracked edits)."""
import copy, difflib, re, zipfile, shutil, os
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
XML='http://www.w3.org/XML/1998/namespace'
def q(t): return '{%s}%s'%(W,t)
NS={'w':W}

def norm(s):
    s=s.replace(' ',' ').replace('’',"'").replace('‘',"'").replace('“','"').replace('”','"')
    s=s.replace('–','-').replace('—','-')
    return re.sub(r'\s+',' ',s).strip()

class Doc:
    def __init__(self,path):
        self.path=path
        with zipfile.ZipFile(path) as z:
            self.xml=etree.fromstring(z.read('word/document.xml'))
        self.body=self.xml.find(q('body'))
    def paras(self):
        return [p for p in self.body.iter(q('p'))]
    def save(self,out):
        tmp=out+'.tmp'
        with zipfile.ZipFile(self.path) as zin, zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as zout:
            for it in zin.infolist():
                data=zin.read(it.filename)
                if it.filename=='word/document.xml':
                    data=etree.tostring(self.xml,xml_declaration=True,encoding='UTF-8',standalone=True)
                zout.writestr(it,data)
        os.replace(tmp,out)

def text_runs(p):
    """runs whose text counts (not inside w:del), in document order"""
    out=[]
    for r in p.iter(q('r')):
        if any(etree.QName(a).localname=='del' for a in r.iterancestors()): continue
        if r.find(q('t')) is None and r.find(q('tab')) is None: continue
        out.append(r)
    return out

def run_text(r):
    s=''
    for c in r:
        n=etree.QName(c).localname
        if n=='t': s+=c.text or ''
        elif n=='tab': s+='\t'
    return s

def ptext(p): return ''.join(run_text(r) for r in text_runs(p))

def has_complex(p):
    for n in ('drawing','fldChar','footnoteReference','endnoteReference','object','pict'):
        if p.find('.//'+q(n)) is not None: return True
    return False

def _mkrun(src,text):
    r=etree.Element(q('r'))
    rpr=src.find(q('rPr'))
    if rpr is not None: r.append(copy.deepcopy(rpr))
    t=etree.SubElement(r,q('t')); t.text=text; t.set('{%s}space'%XML,'preserve')
    return r

def set_text(p,new):
    if has_complex(p): raise ValueError('paragraph has fields/drawings; refusing')
    runs=text_runs(p)
    if not runs: raise ValueError('no text runs')
    chars=[];owner=[]
    for i,r in enumerate(runs):
        s=run_text(r); chars+=list(s); owner+=[i]*len(s)
    old=''.join(chars)
    sm=difflib.SequenceMatcher(None,old,new,autojunk=False)
    newown=[]
    for op,a,b,c,d in sm.get_opcodes():
        if op=='equal': newown+=owner[a:b]
        elif op in('replace','insert'):
            src=owner[a-1] if a>0 else (owner[a] if a<len(owner) else 0)
            # prefer the replaced span's own run for replace
            if op=='replace': src=owner[a]
            newown+=[src]*(d-c)
    groups=[]
    for ch,o in zip(new,newown):
        if groups and groups[-1][0]==o: groups[-1][1].append(ch)
        else: groups.append([o,[ch]])
    first=runs[0]; parent=first.getparent(); idx=parent.index(first)
    newruns=[_mkrun(runs[o],''.join(cs)) for o,cs in groups]
    for nr in reversed(newruns): parent.insert(idx,nr)
    for r in runs: r.getparent().remove(r)
    # drop empty ins/hyperlink wrappers left behind
    for el in list(p):
        if etree.QName(el).localname in('ins','hyperlink','smartTag') and el.find('.//'+q('r')) is None: p.remove(el)
    assert ptext(p)==new,(ptext(p)[:80],new[:80])

def set_italic(p,sub,occurrence=None,on=True):
    """italicize every occurrence of sub (or the nth) by splitting runs"""
    full=ptext(p); starts=[m.start() for m in re.finditer(re.escape(sub),full)]
    if not starts: raise ValueError('substring not found: '+sub)
    if occurrence is not None: starts=[starts[occurrence]]
    for s in starts:
        e=s+len(sub); pos=0
        for r in list(text_runs(p)):
            t=run_text(r); rs,re_=pos,pos+len(t); pos=re_
            if re_<=s or rs>=e or '\t' in t: continue
            a=max(s,rs)-rs; b=min(e,re_)-rs
            parts=[(t[:a],False),(t[a:b],True),(t[b:],False)]
            parent=r.getparent(); i=parent.index(r)
            for txt,it in parts:
                if not txt: continue
                nr=_mkrun(r,txt)
                if it:
                    rpr=nr.find(q('rPr'))
                    if rpr is None: rpr=etree.Element(q('rPr')); nr.insert(0,rpr)
                    for x in rpr.findall(q('i')): rpr.remove(x)
                    iel=etree.Element(q('i'))
                    # schema order: rStyle,rFonts,b,bCs,i,...: insert after rFonts/b/bCs/rStyle
                    k=0
                    for j,ch in enumerate(rpr):
                        if etree.QName(ch).localname in('rStyle','rFonts','b','bCs'): k=j+1
                    rpr.insert(k,iel)
                parent.insert(i,nr); i+=1
            parent.remove(r)

def delete_para(p): p.getparent().remove(p)
