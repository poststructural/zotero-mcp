"""Rebuild the full change list from a compact patch (paragraph sha + diff ops) against the live docx files.
usage: python3 patch_to_changes.py PATCH.json OUT.json [--override=FILE] PART=DOCX [...]
Each patch entry names its paragraph by sha1(text)[:12]; ops are [start,end,replacement] on the original
text (for merge_next: original + ' ' + next paragraph). The rebuilt new text must match newsha."""
import sys,json,hashlib,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from docxedit import Doc,ptext
args=[a for a in sys.argv[1:] if not a.startswith('--')]
opt=dict(a[2:].split('=',1) for a in sys.argv[1:] if a.startswith('--'))
patch=json.load(open(args[0],encoding='utf-8')); files=dict(a.split('=',1) for a in args[2:])
h=lambda s:hashlib.sha1(s.encode()).hexdigest()[:12]
ov=open(opt['override'],encoding='utf-8').read().split('\n',1)[1].strip() if 'override' in opt else None
texts={p:[ptext(x) for x in Doc(f).paras()] for p,f in files.items()}
out=[];bad=0
for e in patch:
    T=texts.get(e['part'])
    if T is None: print(e['id'],'no file for part'); bad+=1; continue
    idx=[i for i,t in enumerate(T) if h(t)==e['orig']]
    if len(idx)!=1: print(e['id'],'paragraph not found uniquely (%d)'%len(idx)); bad+=1; continue
    i=idx[0]; c=dict(id=e['id'],part=e['part'],op=e['op'],orig=T[i])
    if e['op']=='merge_next':
        if h(T[i+1])!=e['next']: print(e['id'],'next paragraph differs'); bad+=1; continue
        c['orig_next']=T[i+1]
    if e['op']!='delete':
        if e.get('new')=='OVERRIDE':
            if not ov: print(e['id'],'needs --override'); bad+=1; continue
            c['new']=ov; c['note']="Austin's own paragraph"
        else:
            base=c['orig']+(' '+c['orig_next'] if e['op']=='merge_next' else '')
            new=base
            for a,b,r in sorted(e['ops'],key=lambda o:-o[0]): new=new[:a]+r+new[b:]
            if h(new)!=e['newsha']: print(e['id'],'rebuilt text does not match newsha'); bad+=1; continue
            c['new']=new
    if e.get('italic'): c['italic']=e['italic']
    out.append(c); print(e['id'],'ok ¶%d'%i)
json.dump(out,open(args[1],'w',encoding='utf-8'),indent=1,ensure_ascii=False)
print(len(out),'rebuilt,',bad,'problems'); sys.exit(1 if bad else 0)
