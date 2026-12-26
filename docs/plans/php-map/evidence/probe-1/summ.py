import json,sys,collections
j=json.load(open(sys.argv[1]))
by=collections.defaultdict(list)
for r in j['results']:
    rid=r['check_id'].split('.')[-1]
    ec=r['extra'].get('enclosing_context')
    ecs=None
    if ec: ecs=[(e.get('kind'),e.get('name')) for e in ec] if isinstance(ec,list) else ec
    by[rid].append((r['path'].split('/')[-1],r['start']['line'],r['end']['line'],r['extra']['lines'].strip()[:70],ecs))
for k,v in sorted(by.items()):
    print('==',k,'lines:',sorted(set((x[0],x[1]) for x in v)))
    if '-v' in sys.argv:
        for x in v: print('   ',x)
for e in j.get('errors',[]):
    print('ERR',e.get('level'),e.get('type'),e.get('message','')[:300],e.get('path'),e.get('spans'))
print('scanned',[p.split('/')[-1] for p in j.get('paths',{}).get('scanned',[])])
