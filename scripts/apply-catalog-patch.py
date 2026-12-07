"""Aplica as correções conferidas (data-src/catalog-patch.json) em src/data/catalog.json.

Rodar da raiz do projeto, DEPOIS de build-catalog.py e fix-catalog-pt.py (senão elas se perdem).
Pode rodar quantas vezes quiser: o resultado é o mesmo.
`changes`: {id: {n, pt_n, m, e, t, s, i, pt_i, a}} · `new`: exercícios inteiros que o dataset não traz.
"""
import json

PATH = 'src/data/catalog.json'

patch = json.load(open('data-src/catalog-patch.json', encoding='utf-8'))
cat = json.load(open(PATH, encoding='utf-8'))
by_id = {c['id']: c for c in cat}

for i, d in patch['changes'].items():
    c = by_id[i]
    for k, v in d.items():
        if k == 'pt_n':
            c['pt']['n'] = v
        elif k == 'pt_i':
            c['pt']['i'] = v
        else:
            c[k] = v
for x in patch['new']:
    if x['id'] in by_id:
        by_id[x['id']].update(x)
    else:
        cat.append(x)

json.dump(cat, open(PATH, 'w', encoding='utf-8', newline=''), ensure_ascii=False, separators=(',', ':'))
print(len(patch['changes']), 'exercícios corrigidos,', len(patch['new']), 'novos; catálogo com', len(cat))
