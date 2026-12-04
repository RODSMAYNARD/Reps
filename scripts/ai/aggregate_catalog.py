"""Junta os lotes de data/proposals/raw/catalog e gera:
- data/proposals/catalog.fixed.json   cópia do catálogo com SÓ as correções de alta confiança (o original não é tocado)
- data/proposals/catalog-applied.json correções aplicadas
- data/proposals/catalog-proposals.json correções NÃO aplicadas (média/baixa confiança, mudança de tipo k, duplicatas) para o Rod decidir
- data/proposals/catalog-tips.json    dicas de segurança/erros comuns (en/pt) por exercício
- data/proposals/catalog-summary.json contagens
"""
import copy, glob, json, os, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import common

cat = json.load(open(os.path.join(common.ROOT, 'src', 'data', 'catalog.json'), encoding='utf-8'))
byid = {x['id']: x for x in cat}
fixed = copy.deepcopy(cat)
fbyid = {x['id']: x for x in fixed}
MUSCLES = {'Abs', 'Back', 'Biceps', 'Calves', 'Cardio', 'Chest', 'Forearms', 'Glutes', 'Hamstrings', 'Quads', 'Shoulders', 'Triceps'}
EQUIP = {'Band', 'Barbell', 'Body weight', 'Cable', 'Dumbbell', 'Kettlebell', 'Machine', 'Other'}

VOCAB_T = {x['t'] for x in cat}
applied, proposals, tips = [], [], {}
seen = set()
by_type = collections.Counter()
by_conf = collections.Counter()
with_issue = set()
by_type_ex = collections.defaultdict(set)

for p in sorted(glob.glob(os.path.join(common.PROP, 'raw', 'catalog', 'batch_*.json'))):
    for r in json.load(open(p, encoding='utf-8'))['results']:
        i = r['id']
        if i not in byid:
            continue
        tips[i] = {'en': r['tips_en'], 'pt': r['tips_pt']}
        for iss in r['issues']:
            by_type[iss['type']] += 1
            by_conf[iss['confidence']] += 1
            with_issue.add(i)
            by_type_ex[iss['type']].add(i)
            rec = {'id': i, 'name': byid[i]['n'], **iss}
            ok = False
            f = iss['field']
            if iss['confidence'] == 'high' and (i, f) not in seen and iss['type'] != 'duplicate':
                tx, st = iss['fix_text'].strip(), [s.strip() for s in iss['fix_steps'] if s.strip()]
                x = fbyid[i]
                if f == 'n' and tx:
                    x['n'], x['en'] = tx, tx.lower(); ok = True
                elif f == 'm' and tx in MUSCLES:
                    x['m'] = tx; ok = True
                elif f == 'e' and tx in EQUIP:
                    x['e'] = tx; ok = True
                elif f == 't' and tx in VOCAB_T:
                    x['t'] = tx; ok = True
                elif f == 'pt_n' and tx:
                    x['pt']['n'] = tx; ok = True
                elif f == 'i' and len(st) >= 3:
                    x['i'] = st; ok = True
                elif f == 'pt_i' and len(st) >= 3:
                    x['pt']['i'] = st; ok = True
                # 'k' (tipo de registro) nunca é aplicado sozinho: muda a tela de registrar treino
            if ok:
                seen.add((i, f)); applied.append(rec)
            else:
                proposals.append(rec)

# trava: se a correção deixou os passos en/pt com quantidades diferentes (e antes batiam), desfaz e manda para propostas
for i in list(fbyid):
    o, x = byid[i], fbyid[i]
    if len(x['i']) != len(x['pt']['i']) and len(o['i']) == len(o['pt']['i']):
        x['i'], x['pt']['i'] = o['i'], o['pt']['i']
        for rec in [r for r in applied if r['id'] == i and r['field'] in ('i', 'pt_i')]:
            applied.remove(rec); proposals.append({**rec, 'note': 'revertido: passos en/pt ficariam com quantidades diferentes'})

W = lambda n, o: json.dump(o, open(os.path.join(common.PROP, n), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
W('catalog.fixed.json', fixed)
W('catalog-applied.json', applied)
W('catalog-proposals.json', proposals)
W('catalog-tips.json', tips)
summ = {'revisados': len(tips), 'exercicios_com_problema': len(with_issue), 'problemas_total': sum(by_type.values()),
        'por_tipo': dict(by_type), 'exercicios_por_tipo': {k: len(v) for k, v in by_type_ex.items()},
        'por_confianca': dict(by_conf), 'aplicados': len(applied), 'nao_aplicados': len(proposals)}
W('catalog-summary.json', summ)
print(json.dumps(summ, ensure_ascii=False, indent=1))
