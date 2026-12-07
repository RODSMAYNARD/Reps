"""Monta data-src/catalog-patch.json a partir da conferência com foto (bN_out.json) das mudanças candidatas.
Uso (raiz do projeto): python scripts/ai/apply_photo_review.py <pasta dos bN_out.json>
accept = valor proposto · custom = texto do revisor · reject = fica como está. Depois rode apply-catalog-patch.py."""
import collections, glob, importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from photo_review_prep import candidates, orig, get  # noqa: E402

# Nomes pelos quais a pessoa procura um exercício que o dataset chama de outra coisa (conferidos nas fotos).
ALIASES = {
    '0058': ['barbell hip thrust', 'hip thrust', 'elevação pélvica com barra'],
    '0410': ['bulgarian split squat', 'dumbbell bulgarian split squat', 'agachamento búlgaro'],
    '0099': ['barbell bulgarian split squat', 'agachamento búlgaro com barra'],
    '0233': ['face pull', 'cable face pull'],
    '0697': ['nordic curl', 'nordic hamstring curl', 'flexão nórdica'],
    '0496': ['nordic curl', 'flexão nórdica'],
    '0430': ['overhead triceps extension', 'dumbbell overhead triceps extension', 'tríceps francês'],
    '2188': ['seated overhead triceps extension', 'tríceps francês sentado'],
    '0381': ['reverse lunge', 'dumbbell reverse lunge', 'avanço reverso', 'afundo reverso'],
}
NEW_IDS = ('N004', 'N006', 'N007')  # os únicos que o catálogo realmente não tinha (o hip thrust já era o 0058, com outro nome)

# mesma padronização de termos em pt do fix-catalog-pt.py (sem executar o script)
src = open(os.path.join(ROOT, 'scripts', 'fix-catalog-pt.py'), encoding='utf-8').read()
rules = {}
exec(src[src.index('NAME_RULES = ['):src.index('cat = json.load')], {'re': re}, rules)


def ptfix(s, name=False):
    for pat, rep in (rules['NAME_RULES'] if name else []) + rules['TEXT_RULES']:
        s = re.sub(pat, rep, s)
    s = re.sub(r'\s{2,}', ' ', s).strip()
    return s[:1].upper() + s[1:] if name else s


cand = candidates()
out = {}
for f in sorted(glob.glob(os.path.join(sys.argv[1], 'b*_out.json'))):
    for r in json.load(open(f, encoding='utf-8')):
        assert r['id'] not in out, ('id repetido', r['id'])
        out[r['id']] = r

vocab = {k: {c[k] for c in orig.values()} for k in ('m', 'e', 't')}
vocab['s'] = {s for c in orig.values() for s in c['s']}
problems, changes, stats = [], {}, collections.Counter()


SPANISH = re.compile(r'(repeticion(es)?|repetición|posición|rodillas?|piernas?|hombros?|espalda|brazos?|mancuernas?|hacia|luego|cadera|muñecas?)', re.I)


def text_ok(v):
    return isinstance(v, str) and bool(v.strip()) and '�' not in v and not SPANISH.search(v)


for i, prop in cand.items():
    r = out.get(i)
    if not r:
        problems.append(f'{i}: sem decisão')
        continue
    for field, value in prop.items():
        dec = r.get('decisions', {}).get(field)
        if dec not in ('accept', 'reject', 'custom'):
            problems.append(f'{i}.{field}: decisão ausente')
            continue
        stats[(field, dec)] += 1
        if dec == 'reject':
            continue
        if dec == 'custom':
            value = r.get('custom', {}).get(field)
        if field == 'steps':
            en, pt = (value or {}).get('en') or [], (value or {}).get('pt') or []
            if not (3 <= len(en) == len(pt) and all(map(text_ok, en + pt))):
                problems.append(f'{i}.steps: inválido ({len(en)} en / {len(pt)} pt)')
                continue
            pt = [ptfix(s) for s in pt]
            if en != orig[i]['i']:
                changes.setdefault(i, {})['i'] = en
            if pt != orig[i]['pt']['i']:
                changes.setdefault(i, {})['pt_i'] = pt
            continue
        if field == 's':
            ok = isinstance(value, list) and all(x in vocab['s'] for x in value)
        elif field in vocab:
            ok = value in vocab[field]
        else:
            ok = text_ok(value)
        if not ok:
            problems.append(f'{i}.{field}: valor fora do padrão: {value!r}')
            continue
        if field == 'pt_n':
            value = ptfix(value, name=True)
        if value != get(orig[i], field):
            changes.setdefault(i, {})[field] = value

# ajustes feitos à mão depois de olhar as fotos (erros que os revisores apontaram fora das propostas)
for i, d in json.load(open(os.path.join(ROOT, 'data', 'proposals', 'catalog-manual-fixes.json'), encoding='utf-8')).items():
    assert i in orig and ('i' in d) == ('pt_i' in d) and len(d.get('i', [])) == len(d.get('pt_i', [])), i
    assert d.get('t', orig[i]['t']) in vocab['t'] and d.get('e', orig[i]['e']) in vocab['e'], i
    changes.setdefault(i, {}).update(d)

# alvo novo não pode continuar repetido nos secundários
SAME = {'Pectorals': {'Chest'}, 'Lats': {'Lats', 'Latissimus dorsi'}, 'Deltoids': {'Deltoids', 'Shoulders'}, 'Abs': {'Abdominals'}, 'Traps': {'Traps', 'Trapezius'}}
for i, d in changes.items():
    if 't' not in d and 's' not in d:
        continue
    t, s = d.get('t', orig[i]['t']), d.get('s', orig[i]['s'])
    clean = [x for x in s if x not in SAME.get(t, {t})]
    if clean != s:
        d['s'] = clean

for i, a in ALIASES.items():
    assert i in orig, i
    changes.setdefault(i, {})['a'] = a

keys = ('id', 'n', 'en', 'm', 'e', 'k', 't', 's', 'i', 'pt')
extra = json.load(open(os.path.join(ROOT, 'data', 'proposals', 'catalog-new-exercises.json'), encoding='utf-8'))
new = [{k: x[k] for k in keys} for x in extra if x['id'] in NEW_IDS]
assert len(new) == len(NEW_IDS)
IMG = {'N006': '0464'}  # a prancha usa a miniatura da "prancha frontal com giro" (a foto é uma prancha simples)
for x in new:
    if x['id'] in IMG:
        x['img'] = IMG[x['id']]
for x in new:
    assert x['m'] in vocab['m'] and x['e'] in vocab['e'] and x['t'] in vocab['t'], (x['id'], x['m'], x['e'], x['t'])
    assert len(x['i']) == len(x['pt']['i']), x['id']
    x['s'] = [{'Adductors': 'Inner thighs', 'Abs': 'Abdominals'}.get(s, s) for s in x['s']]
    assert all(s in vocab['s'] for s in x['s']), (x['id'], x['s'])
    x['pt'] = {'n': ptfix(x['pt']['n'], name=True), 'i': [ptfix(s) for s in x['pt']['i']]}

# renomear não pode criar dois exercícios com o mesmo nome (a pessoa não saberia qual é qual)
for field in ('n', 'pt_n'):
    seen = collections.defaultdict(list)
    for i, c in orig.items():
        seen[changes.get(i, {}).get(field, get(c, field)).lower()].append(i)
    for x in new:
        seen[(x['n'] if field == 'n' else x['pt']['n']).lower()].append(x['id'])
    for name, ids in seen.items():
        touched = [i for i in ids if field in changes.get(i, {}) or i.startswith('N')]
        if len(ids) > 1 and touched:
            print('nome repetido:', field, repr(name), ids)
            for i in touched:
                changes.get(i, {}).pop(field, None)  # fica o nome antigo

for k in sorted(stats):
    print(k[0], k[1], stats[k])
if problems:
    print('\n'.join(problems[:60]))
    sys.exit(f'{len(problems)} problemas; patch NÃO gravado')
json.dump({'changes': dict(sorted(changes.items())), 'new': new},
          open(os.path.join(ROOT, 'data-src', 'catalog-patch.json'), 'w', encoding='utf-8', newline='\n'),
          ensure_ascii=False, indent=1)
print(len(changes), 'exercícios no patch,', len(new), 'novos')
