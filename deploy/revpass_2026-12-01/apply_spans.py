"""Apply exact in-paragraph span replacements (mechanical / evidence fixes) to strand .docx files.
usage: python3 apply_spans.py SPANS.json REPORT.md PART=DOCX [...] [--write]
SPANS.json: list of {part, old, new, why, kind}. 'old' must occur exactly once in that part's text.
Keeps run formatting (docxedit.set_text). Dry run unless --write. Writes a markdown report of each change."""
import sys,json,os,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from docxedit import Doc,ptext,set_text
args=[a for a in sys.argv[1:] if not a.startswith('--')]; write='--write' in sys.argv
spans=json.load(open(args[0],encoding='utf-8')); report=args[1]; files=dict(a.split('=',1) for a in args[2:])
lines=['# Mechanical and evidence fixes applied (%s)\n'%('written' if write else 'dry run'),'| # | part | ¶ | before | after | why | result |','|---|---|---|---|---|---|---|']
bad=0
for part,path in files.items():
    d=Doc(path); ps=d.paras()
    for k,s in enumerate(spans):
        if s['part']!=part: continue
        T=[ptext(p) for p in ps]
        rx=re.compile(re.escape(s['old'])+(r'(?![A-Za-z])' if s['old'][-1:].isalpha() else ''))
        hits=[i for i,t in enumerate(T) if rx.search(t)]
        tot=sum(len(rx.findall(t)) for t in T)
        if tot==0 and any(s['new'] in t for t in T): res='already applied'; i='-'
        elif tot!=1: res='SKIPPED: found %d times'%tot; bad+=1; i='-'
        else:
            i=hits[0]
            try: set_text(ps[i],rx.sub(lambda m:s['new'],T[i],count=1)); res='applied'
            except Exception as e: res='ERROR %s'%e; bad+=1
        esc=lambda x:x.replace('|','\\|')
        lines.append('| %d | %s | %s | %s | %s | %s | %s |'%(k+1,part,i,esc(s['old']),esc(s['new']),esc(s['why']),res))
    if write: d.save(path)
open(report,'w',encoding='utf-8').write('\n'.join(lines)+'\n')
print(len(lines)-3,'rows,',bad,'problems; report',report); sys.exit(1 if bad else 0)
