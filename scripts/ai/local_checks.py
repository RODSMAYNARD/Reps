"""Checagens locais do catálogo (sem API): estrutura, texto pt vazio/igual ao inglês, duplicatas prováveis.
Grava data/proposals/local-checks.json e imprime um resumo."""
import json, os, re, sys, collections, itertools
sys.path.insert(0, os.path.dirname(__file__))
import common

cat = json.load(open(os.path.join(common.ROOT, 'src', 'data', 'catalog.json'), encoding='utf-8'))
out = collections.defaultdict(list)
norm = lambda s: re.sub(r'[^a-z0-9 ]', '', s.lower()).split()
STOP = {'the', 'a', 'of', 'with', 'on', 'to'}

for x in cat:
    i = x['id']
    if len(x['i']) < 3: out['en_poucos_passos'].append(i)
    if len(x['pt']['i']) != len(x['i']): out['pt_passos_diferentes'].append(i)
    if x['pt']['n'].strip().lower() == x['n'].strip().lower(): out['pt_nome_igual_ao_ingles'].append(i)
    if any(not s.strip() for s in x['pt']['i']): out['pt_passo_vazio'].append(i)
    if re.search(r'[�]', json.dumps(x, ensure_ascii=False)): out['caractere_quebrado'].append(i)
    if any(re.search(r'\b(você|voce)\b.*\b(tu|ti)\b', s) for s in x['pt']['i']): out['pt_mistura_tu_voce'].append(i)
    if re.search(r'\b(rapariga|autocarro|ecrã|equipa)\b', ' '.join(x['pt']['i']).lower()): out['pt_portugal'].append(i)
    if x['k'] == 'weight_reps' and x['e'] == 'Body weight': out['kind_peso_mas_equip_peso_corporal'].append(i)
    if x['k'] != 'weight_reps' and x['e'] in ('Barbell', 'Machine', 'Cable', 'Dumbbell', 'Kettlebell'): out['kind_sem_carga_mas_equip_carga'].append(i)
    if x['k'] == 'duration' and not re.search(r'second|minute|hold|min|seg', ' '.join(x['i']).lower()): out['duration_sem_tempo_no_texto'].append(i)

# duplicatas prováveis: mesmo nome normalizado, ou mesmo conjunto de palavras
groups = collections.defaultdict(list)
for x in cat:
    groups[' '.join(sorted(w for w in norm(x['n']) if w not in STOP))].append(x['id'])
out['duplicata_mesmo_conjunto_de_palavras'] = [g for g in groups.values() if len(g) > 1]
byname = collections.defaultdict(list)
for x in cat:
    byname[x['pt']['n'].strip().lower()].append(x['id'])
out['duplicata_mesmo_nome_pt'] = [g for g in byname.values() if len(g) > 1]

json.dump(out, open(os.path.join(common.PROP, 'local-checks.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k, v in out.items():
    print(f'{k}: {len(v)}')
