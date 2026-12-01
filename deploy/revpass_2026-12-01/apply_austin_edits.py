"""Apply Austin's Nov 30 tracked edits (JSON from build_changes.py) to the live strand .docx files.
usage: python3 apply_austin_edits.py <changes.json> <Part>=<docx path> [...] [--write]
Dry run by default. Matches each paragraph by normalized full text; refuses ambiguous/missing matches."""
import sys,json,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from docxedit import Doc,ptext,norm,set_text,set_italic,delete_para
args=[a for a in sys.argv[1:] if not a.startswith('--')]; write='--write' in sys.argv
changes=json.load(open(args[0])); files=dict(a.split('=',1) for a in args[1:])
report=[];ok=True
for part,path in files.items():
    d=Doc(path); n_applied=0
    for c in [c for c in changes if c['part']==part]:
        ps=d.paras(); texts=[norm(ptext(p)) for p in ps]
        hit=[i for i,t in enumerate(texts) if t==norm(c['orig'])]
        if c['op']!='delete' and norm(c['new']) in texts and not hit:
            report.append((c['id'],'already applied')); continue
        if c['op']=='delete' and not hit:
            report.append((c['id'],'already deleted?')); continue
        if len(hit)!=1:
            report.append((c['id'],'NO UNIQUE MATCH (%d)'%len(hit))); ok=False; continue
        p=ps[hit[0]]
        try:
            if c['op']=='delete': delete_para(p)
            elif c['op']=='replace': set_text(p,c['new'])
            elif c['op']=='merge_next':
                nxt=ps[hit[0]+1]
                if norm(ptext(nxt))!=norm(c['orig_next']): raise ValueError('next paragraph differs')
                set_text(p,c['new']); delete_para(nxt)
            for s in c.get('italic',[]): set_italic(p,s)
            n_applied+=1; report.append((c['id'],'applied ¶%d'%hit[0]))
        except Exception as e:
            report.append((c['id'],'ERROR %s'%e)); ok=False
    if write and ok: d.save(path)
    report.append((part,'%d applied, %s'%(n_applied,'WRITTEN' if write and ok else 'dry run')))
for r in report: print(*r)
sys.exit(0 if ok else 1)
