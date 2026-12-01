"""Locate Austin's Nov 30 edit-catalog patterns per part and section.
usage: python3 locate_patterns.py OUT.md PART=FILE.txt [...]
FILE.txt lines: paragraph number TAB style TAB text (as exported for the dashboard).
Writes a markdown locator: for each catalog type, every hit with part, section, paragraph number, and the matched snippet.
Pattern-only: it lists places; it does not propose wording."""
import sys,re,statistics
from collections import defaultdict,Counter
out=sys.argv[1]; parts=[a.split('=',1) for a in sys.argv[2:]]
def load(path):
    rows=[]
    for ln in open(path,encoding='utf-8'):
        ln=ln.rstrip('\n')
        if not ln.strip(): continue
        n,st,tx=ln.split('\t',2); rows.append((n.lstrip('¶'),st,tx))
    return rows
SENT=re.compile(r'(?<=[.?!”"])\s+(?=[A-Z“"(])')
def sents(t): return [s for s in SENT.split(t) if s]
def snip(t,m,w=70):
    a=max(0,m.start()-w); b=min(len(t),m.end()+w)
    return ('…' if a else '')+t[a:b].replace('\n',' ')+('…' if b<len(t) else '')
AY=r"[A-Z][A-Za-z’'\-]+(?: et al\.| and [A-Z][A-Za-z’'\-]+| & [A-Z][A-Za-z’'\-]+)?(?:’s|'s)? \((?:19|20)\d\d[a-z]?(?:, p+\. [\divxlc–\-]+)?\)"
PAT={
 '1 Navigation pointers / cross-references':[
  r'\breviewed (?:in|here|below|above|earlier|later)\b[^.;,]*',r'\bdiscussed (?:below|above|earlier|later|in)\b[^.;,]*',
  r'\b(?:the|this) (?:next|following|previous|preceding|last|first) (?:section|strand|subsection|part|chapter)\b',
  r'\bin the (?:Canon|Censorship|Moral Panics|Text Selection|Methods)(?: and Canon Wars)? (?:strand|section)\b',
  r'\b(?:Canon|Censorship|Moral Panics|Text Selection) strand\b',r'\b(?:see|as noted|as discussed|as shown) (?:above|below|earlier)\b',
  r'\b(?:reviewed|discussed|examined|considered|traced) (?:above|below)\b',r"\bthe chapter[’']s Synthesis\b",r'\bI take up\b[^.]*'],
 '2 Stock synthesis openers':[
  r'\bRead (?:together|alongside(?: one another)?)\b',r'\bTaken together\b',r'\bOn this reading\b',r'\bIn this sense\b',
  r'\bFor text selection\b',r'\bTogether,? these\b',r'\bIn sum\b',r'\bViewed together\b',r'\bConsidered together\b',r'\bAcross these (?:studies|surveys|sources|histories|works)\b'],
 '3 Sentences that justify or narrate the document':[
  r'\bI (?:include|included|selected|select) (?:them|these|this|it)\b[^.]*',r'\b(?:are|is) (?:reviewed|included) here because\b',
  r'\bThis (?:section|subsection|strand|group) (?:reviews|turns|consists|examines|considers|begins)\b',r'\bThe flow (?:records|lists|counts|reports|also)\b',
  r'\bThe (?:studies|sources|works|surveys) reviewed (?:here|in this section)\b',r'\bI review\b[^.]*\bbecause\b'],
 '4 Genre labels attached as tags':[
  r'\b(?:In|in) an? (?:practitioner|conceptual|theoretical|book|feature|professional|position|policy|reflective|historical|legal|critical)(?: \w+){0,3} (?:article|chapter|column|essay|book|commentary|piece|report|statement|review|analysis|study|history|dissertation|thesis)\b',
  r'\b(?:writing|written) for an? [a-z ]*audience\b',r'\bin a (?:book chapter|practitioner book chapter)\b',r'\bfeature article\b'],
 '5 Corrective antithesis':[
  r'\bmore than (?:a|an|just|simply|merely)\b',r'\bnot (?:simply|merely|only|just)\b[^.]{0,80}\bbut\b',r'\brather than\b',
  r'\bno longer whether\b',r'\bso much as\b',r'\bis not [^.]{1,60}, but\b',r'\bnot because\b[^.]{0,80}\bbut\b',r'\bless (?:a|an) [^.]{1,40} than\b'],
 '11 Semicolon sentences (candidates to split)':[],
 '13 Theory entering through a frame':[r'\bRead through\b',r'\bcan be (?:understood|read|seen) as\b',r'\bthrough the lens of\b',r'\bIn (?:[A-Z]\w+’s|[A-Z]\w+\'s) terms\b',r'\bto borrow\b'],
}
NUMOPEN=re.compile(r'^(?:\d[\d,]*|\d+%)\b')
TENSE_VERBS='argues|asks|finds|shows|traces|describes|notes|examines|writes|reports|identifies|documents|suggests|contends|claims|observes|explains|concludes|presents|offers|analyzes|analyses|investigates|explores|demonstrates|proposes|maintains|emphasizes|recounts|defines|characterizes|discusses|reviews|surveys|interprets|locates|situates|reads|calls|treats|frames|positions|acknowledges|insists|distinguishes|warns|cautions|points|attributes|links|connects|grounds|builds|draws|follows|reconstructs|compares|considers|counts|lists|names|quotes|cites|summarizes|catalogs|details|highlights|reveals|indicates|establishes|places|recalls|remembers|uses|focuses|addresses|develops|extends|questions|rejects|criticizes|critiques|recommends|urges|frames|depicts'
TENSE=re.compile(r"(?:"+AY+r"|\b(?:[A-Z][A-Za-z’'\-]+ (?:et al\.|and [A-Z][A-Za-z’'\-]+))|\b(?:They|He|She|The authors?|The study|The survey|The report|The article|The researchers?|Respondents|Participants|Teachers in (?:the|this|her|his|their) (?:study|sample|survey))) (?:also |further |then |similarly |likewise |instead |therefore |however, )?("+TENSE_VERBS+r")\b")
PAGEONLY=re.compile(r'\((?:p|pp)\. [\divxlc–\-, ]+\)')
AUTHYEAR=re.compile(r'(?:19|20)\d\d[a-z]?\b')
hits=defaultdict(list); counts=defaultdict(Counter); paras_by_sec=defaultdict(list)
for part,path in parts:
    sec=part
    for n,st,tx in load(path):
        if st.startswith('Heading'): sec=tx if st!='Heading1' else part; continue
        if not tx.strip() or st in('TableText','Figure'): continue
        paras_by_sec[(part,sec)].append((n,len(tx.split()),tx))
        for typ,pl in PAT.items():
            for p_ in pl:
                for m in re.finditer(p_,tx): hits[typ].append((part,sec,n,snip(tx,m)))
        for s in sents(tx):
            if ';' in s and (('“' in s) or s.count(';')>=2 or len(s.split())>45): hits['11 Semicolon sentences (candidates to split)'].append((part,sec,n,s[:220]+('…' if len(s)>220 else '')))
            if NUMOPEN.match(s): hits['M Sentences opening with a numeral (mechanical)'].append((part,sec,n,s[:120]))
        for m in TENSE.finditer(tx): hits['10 Present-tense reporting verbs for what a study did/found (mechanical tense)'].append((part,sec,n,snip(tx,m,50)))
        for m in PAGEONLY.finditer(tx):
            before=tx[:m.start()]; ss=sents(before); cur=ss[-1] if ss else ''
            prev=ss[-2] if len(ss)>1 else ''
            if not AUTHYEAR.search(cur):
                hits['9 Page-only citation with no author-year in the same sentence'].append((part,sec,n,snip(tx,m,90)))
        for w in ['Efforts to','efforts to','extend','extended','extends','therefore','however','also','particular','reviewed','shape','shaped','constrain','recurring','continued','I read','In her','In his','In their']:
            counts[(part)][w.lower()]+=len(re.findall(r'\b'+re.escape(w),tx))
# type 6 / 7 / 8 / 12 structural
for (part,sec),ps in paras_by_sec.items():
    first=ps[0][2]
    if re.match(r'^(?:I begin|This section|In this section|Here I|I first|I review|I then|I turn|This strand)',first):
        hits['6 Section openings that are only a route (opening paragraph)'].append((part,sec,ps[0][0],first[:200]+'…'))
    last=ps[-1][2]; ls=sents(last)
    if ls and re.search(r'\b(?:next|following|turn|take up|I then|In the [A-Z]\w+ strand|section that follows|strand that follows)\b',ls[-1]):
        hits['6 Section closings that hand off forward (last sentence)'].append((part,sec,ps[-1][0],ls[-1][:220]))
    med=statistics.median([w for _,w,_ in ps]) if ps else 0
    for n,w,tx in ps:
        if len(ps)>2 and w<0.5*med: hits['12 Paragraphs under half the section median length'].append((part,sec,n,'%d words vs median %d: %s'%(w,med,tx[:120])))
    for (n1,_,t1),(n2,_,t2) in zip(ps,ps[1:]):
        a=' '.join(t1.split()[:3]).lower(); b=' '.join(t2.split()[:3]).lower()
        f1=re.match(r'^(In (?:his|her|their|a|an) [\w\-]+ (?:study|interview|survey|case|analysis|history|ethnography))',t1); f2=re.match(r'^(In (?:his|her|their|a|an) [\w\-]+ (?:study|interview|survey|case|analysis|history|ethnography))',t2)
        if a==b or (f1 and f2): hits['7 Neighbouring paragraphs with the same opening frame'].append((part,sec,n2,'¶%s: %s | ¶%s: %s'%(n1,t1[:80],n2,t2[:80])))
    for n,w,tx in ps:
        for m in re.finditer(r'\b[Tt]he (?:[A-Z][a-z]+ )(?:survey|study|studies|report|case|surveys)\b',tx):
            hits['8 Study nicknames to re-anchor to author and year'].append((part,sec,n,snip(tx,m,60)))
        if re.match(r'^(?:They|Their|It|Its|This|These|He|She|His|Her)\b',tx):
            hits['8 Paragraph opens on a pronoun or bare demonstrative'].append((part,sec,n,tx[:120]))
ORDER=sorted(hits,key=lambda k:(int(re.match(r'\d+',k).group()) if re.match(r'\d+',k) else 99,k))
with open(out,'w',encoding='utf-8') as f:
    f.write('# Revision-pass pattern locator (generated)\n\nPattern search on the current text after Austin\'s Nov 30 edits were applied. Paragraph numbers follow the dashboard numbering. These are places to look, not verdicts: some hits are legitimate (e.g. a cross-reference a sentence needs). Types follow /mnt/project-files/edit_catalog_2026-11-30/Austin_edit_patterns_2026-11-30.md. Type 10 (tense) and M (numerals) are mechanical and handled by Claude; 9 (page-only citations) is evidence work, listed for GPT where the fix needs rewording.\n\n')
    f.write('## Summary counts\n\n| Type | '+' | '.join(p for p,_ in parts)+' |\n|---|'+'---|'*len(parts)+'\n')
    for k in ORDER:
        c=Counter(h[0] for h in hits[k]); f.write('| '+k+' | '+' | '.join(str(c.get(p,0)) for p,_ in parts)+' |\n')
    f.write('\n### Repeated-word counts per part (type 7)\n\n| word | '+' | '.join(p for p,_ in parts)+' |\n|---|'+'---|'*len(parts)+'\n')
    for w in ['efforts to','extend','extended','extends','therefore','however','also','particular','reviewed','shape','shaped','constrain','recurring','continued','i read','in her','in his','in their']:
        f.write('| '+w+' | '+' | '.join(str(counts[p][w]) for p,_ in parts)+' |\n')
    for k in ORDER:
        f.write('\n## '+k+'\n\n')
        cur=None
        for part,sec,n,s in hits[k]:
            if (part,sec)!=cur: f.write('\n**'+part+(' / '+sec if sec!=part else '')+'**\n\n'); cur=(part,sec)
            f.write('- ¶'+str(n)+': '+s.replace('\n',' ')+'\n')
print('wrote',out,{k:len(v) for k,v in hits.items()})
