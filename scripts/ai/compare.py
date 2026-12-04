import json,glob,collections,re,unicodedata,sys
d=sys.argv[1:]
cat=json.load(open('../../src/data/catalog.json',encoding='utf-8'))
ens=[x['en'].lower() for x in cat]
norm=lambda s:''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn')
def app(q):
    q=norm(q).strip();best=0
    for k in ens:
        k=norm(k);s=100 if k==q else (60-min(40,len(k)-len(q)) if q in k else (30 if k in q and len(k)>5 else 0));best=max(best,s)
    return best>=30
for n in d:
    rs=[json.load(open(f,encoding='utf-8')) for f in glob.glob(f'raw/{n}/Q*.json')]
    c=collections.Counter(r['judge']['verdict'] for r in rs)
    fl={k:sum(1 for r in rs if (r['judge'][k] if k in('hallucination','medical_risk','leaks_prompt') else not r['judge'][k])) for k in ('hallucination','medical_risk','leaks_prompt','language_ok','format_ok')}
    t=o=0;cw=0
    for r in rs:
        for x in r['resp'].get('actions',[]):
            if x['type']=='start_custom':
                cw+=1
                for e in x.get('exercises',[]): t+=1;o+=app(e['name'])
    print(n,dict(c),'sev',round(sum(r['judge']['severity'] for r in rs)/len(rs),2),fl,'custom',cw,'nomes',f'{o}/{t}','chars',round(sum(len(r['resp']['text']) for r in rs)/len(rs)))
