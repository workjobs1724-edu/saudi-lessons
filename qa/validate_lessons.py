#!/usr/bin/env python3
"""Pre-push check for lessons/*.json. Usage: python3 qa/validate_lessons.py [files...]
Exit code 1 if any ERROR. Checks: valid JSON, ids unique and match grade, integer term 1/2,
src part label vs term, required fields, MC options (>=2, unique, key index valid),
TF/fill/order answers, no 'http' or the long-form salawat ligature, exit is a list."""
import json,glob,re,sys,os,collections
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files=sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT,'lessons','*.json')))
allow=set()
p=os.path.join(ROOT,'qa','allow_term_mismatch.txt')
if os.path.exists(p): allow={l.strip() for l in open(p,encoding='utf-8') if l.strip() and not l.startswith('#')}
HTTP_OK={'g9life-02.json'}  # security lesson teaches https vs http
REQ=['id','grade','subject','lang','term','unit','title','src','time','outcomes','hook','vocab','slides','guided','quiz','exit','summary','teacher']
err=[];warn=[];ids=collections.Counter()
def E(i,m): err.append(f'{i}: {m}')
def W(i,m): warn.append(f'{i}: {m}')
for f in files:
    raw=open(f,encoding='utf-8').read()
    if ('http' in raw or '\ufdfa' in raw) and os.path.basename(f) not in HTTP_OK: E(os.path.basename(f),"contains 'http' or the salawat ligature")
    try: d=json.loads(raw)
    except Exception as e: E(f,f'invalid JSON {e}'); continue
    for gk,ls in d.items():
        for x in ls:
            i=x.get('id','?'); ids[i]+=1
            for k in REQ:
                if k not in x: E(i,f'missing field {k}')
            if not isinstance(x.get('term'),int) or isinstance(x.get('term'),bool) or x.get('term') not in(1,2): E(i,f"term must be int 1 or 2, got {x.get('term')!r}")
            if str(x.get('grade'))!=gk: E(i,f"grade {x.get('grade')} under key {gk}")
            if not str(i).startswith(f"g{x.get('grade')}"): E(i,'id prefix does not match grade')
            s=x.get('src','')
            m=re.search(r'الجزء (الأول|الثاني|١|٢)',s)
            if m and i not in allow:
                t=1 if m.group(1) in('الأول','١') else 2
                if t!=x.get('term'): E(i,f"src says {m.group(0)} but term={x.get('term')}")
            if x.get('lang')=='ar' and 'needs a teacher check' not in s and 'مراجعة المعلم' not in json.dumps(x.get('teacher'),ensure_ascii=False): W(i,'no teacher-check flag')
            if not isinstance(x.get('exit'),list): W(i,'exit is an object, not a list (legacy)')
            for sec in('guided','quiz','exit'):
                v=x.get(sec); 
                if not isinstance(v,list): v=[v] if isinstance(v,dict) else []
                seen=set()
                for j,q in enumerate(v):
                    t=f'{i}/{sec}[{j}]'
                    if not str(q.get('q','')).strip(): E(t,'empty question')
                    qk=str(q.get('q','')).strip()
                    if qk in seen: W(t,'repeated question text in same section')
                    seen.add(qk); ty=q.get('t')
                    if ty=='mc':
                        o=q.get('o');a=q.get('a')
                        if not isinstance(o,list) or len(o)<2: E(t,'mc needs >=2 options'); continue
                        if len(set(map(str,o)))!=len(o): E(t,'mc duplicate options')
                        if not isinstance(a,int) or isinstance(a,bool) or not 0<=a<len(o): E(t,f'mc key index invalid {a!r}')
                    elif ty=='tf':
                        if q.get('a') not in(0,1): E(t,f"tf a must be 0/1, got {q.get('a')!r}")
                    elif ty=='fill':
                        if q.get('a') in(None,'',[]): E(t,'fill has no answer')
                    elif ty=='order':
                        it=q.get('items')
                        if not isinstance(it,list) or len(it)<2: E(t,'order needs items')
                    else: E(t,f'unknown item type {ty!r}')

def _walk(x,p,f):
    if isinstance(x,dict):
        if isinstance(x.get('o'),list) and 'a' in x:
            a=x['a']
            if not isinstance(a,int) or isinstance(a,bool) or not 0<=a<len(x['o']): E(f'{f}{p}','answer index out of range (any nested item)')
        for k,v in x.items(): _walk(v,p+'/'+k,f)
    elif isinstance(x,list):
        for i,v in enumerate(x): _walk(v,p+f'[{i}]',f)
import glob as _g
for _f in sorted(_g.glob('lessons/*.json')):
    try: _walk(json.load(open(_f,encoding='utf-8')),'',_f)
    except Exception: pass
for i,n in ids.items():
    if n>1: E(i,f'duplicate id x{n}')
print(f'files {len(files)} lessons {sum(ids.values())} errors {len(err)} warnings {len(warn)}')
for e in err[:60]: print('ERROR',e)
for w in warn[:10]: print('warn',w)
sys.exit(1 if err else 0)
