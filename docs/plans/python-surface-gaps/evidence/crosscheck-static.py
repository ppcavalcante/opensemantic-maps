import yaml, re, sys, pathlib, collections, json
sys.path.insert(0,'build')
from common import load_map, load_surface
from coverage import dispositions
doc=load_map('maps/python.yaml'); surf=load_surface(doc['surface']); disp=dispositions(doc,surf)
# alias index: surface lines carry aliases=
alias={}
for l in open('coverage/python-api-surface.txt'):
    if l.startswith('#') or not l.strip(): continue
    f=l.rstrip('\n').split('\t'); sid=f[0]
    m=re.search(r'aliases=([^;]*)',f[-1])
    if m:
        for a in m.group(1).split(','): alias.setdefault(a,sid)
tops={s.split('.')[0] for s in surf}
root=pathlib.Path('../opengrep/tests/semgrep-rules/python')
PAT_KEYS={'pattern','pattern-inside','pattern-not','pattern-not-inside','pattern-either','patterns','pattern-sources','pattern-sinks','pattern-sanitizers','pattern-propagators','pattern-regex'}
tok=re.compile(r'(?<![\w.$])([A-Za-z_][\w]*(?:\.[A-Za-z_]\w*)+)')
def strings(x,out):
    if isinstance(x,str): out.append(x)
    elif isinstance(x,list): [strings(i,out) for i in x]
    elif isinstance(x,dict):
        for k,v in x.items():
            if k in ('message','metadata','fix','paths','id','languages','severity','options','focus-metavariable','metavariable-regex','metavariable-pattern','metavariable-comparison'): 
                if k=='metavariable-pattern': strings(v,out)
                continue
            strings(v,out)
rows=[]; nrules=0
for f in sorted(root.rglob('*.yaml')):
    try: d=yaml.safe_load(open(f))
    except Exception as e: continue
    for r in (d or {}).get('rules',[]) or []:
        if 'python' not in [l.lower() for l in r.get('languages',[])]: continue
        nrules+=1
        ss=[]; strings({k:v for k,v in r.items() if k not in ('message','metadata','fix','id')},ss)
        names=set()
        for s in ss:
            for n in tok.findall(s):
                if n.split('.')[0] in tops: names.add(n)
        cat=str(f.relative_to(root)).split('/')
        for n in names:
            sid=n if n in surf else alias.get(n)
            state=disp[sid][0] if sid else 'not-in-surface'
            rows.append((cat[0]+'/'+cat[1], r['id'], n, sid or '', state))
json.dump(rows,open('/tmp/xc/static.json','w'))
c=collections.Counter(r[4] for r in rows)
print('python rules',nrules,'(rule,name) pairs',len(rows),dict(c))
names=collections.defaultdict(set)
for cat,rid,n,sid,st in rows: names[(n,sid,st)].add(rid)
st=collections.Counter(k[2] for k in names); print('distinct names',len(names),dict(st))
