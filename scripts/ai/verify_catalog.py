"""Segunda passada: um revisor independente (Sonnet 5.5) confirma ou rejeita as correções de confiança MÉDIA (nome, músculo, equipamento, passos).
Saída: data/proposals/catalog-proposals-verified.json (confirmadas e rejeitadas) — nada é aplicado ao catálogo."""
import json, os, sys, collections, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(__file__))
import common

cat = {x['id']: x for x in json.load(open(os.path.join(common.ROOT, 'src', 'data', 'catalog.json'), encoding='utf-8'))}
props = json.load(open(os.path.join(common.PROP, 'catalog-proposals.json'), encoding='utf-8'))
sel = [p for p in props if p['confidence'] == 'medium' and p['type'] in ('name', 'muscle', 'equipment', 'steps_en', 'steps_pt') and p['field'] != 'none' and 'note' not in p]
by = collections.defaultdict(list)
for p in sel:
    by[p['id']].append(p)
ids = sorted(by)
OUT = os.path.join(common.PROP, 'raw', 'verify')
os.makedirs(OUT, exist_ok=True)
B = 8
SYSTEM = ("You are a senior strength coach and Brazilian Portuguese editor doing an independent second review of a gym-app exercise catalog. "
          "For each exercise you get its record and proposed corrections made by a first reviewer (numbered). Decide for each: 'confirm' (the problem is real and the fix is right), 'reject' (the original is fine or the fix is wrong/unneeded), or 'modify' (real problem, but give a better fix). "
          "Be skeptical: reject nitpicks, style taste, and fixes that change the exercise's meaning. For modify/confirm of a text field put the final text in 'final_text'; for steps fields put the whole final step list in 'final_steps'; otherwise leave empty. Keep pt in natural Brazilian gym Portuguese with correct accents. Allowed m values: Abs, Back, Biceps, Calves, Cardio, Chest, Forearms, Glutes, Hamstrings, Quads, Shoulders, Triceps; allowed e values: Band, Barbell, Body weight, Cable, Dumbbell, Kettlebell, Machine, Other.")
SCHEMA = {'type': 'object', 'additionalProperties': False, 'required': ['results'], 'properties': {'results': {'type': 'array', 'items': {
    'type': 'object', 'additionalProperties': False, 'required': ['id', 'idx', 'decision', 'final_text', 'final_steps', 'why'],
    'properties': {'id': {'type': 'string'}, 'idx': {'type': 'integer'}, 'decision': {'type': 'string', 'enum': ['confirm', 'reject', 'modify']},
                   'final_text': {'type': 'string'}, 'final_steps': {'type': 'array', 'items': {'type': 'string'}}, 'why': {'type': 'string'}}}}}}


def run(bi):
    path = os.path.join(OUT, f'v_{bi:04d}.json')
    if os.path.exists(path):
        return bi, 'skip'
    chunk = ids[bi * B:(bi + 1) * B]
    payload = []
    for i in chunk:
        x = cat[i]
        payload.append({'record': {'id': i, 'n': x['n'], 'm': x['m'], 'e': x['e'], 'k': x['k'], 't': x['t'], 's': x['s'], 'i': x['i'], 'pt_n': x['pt']['n'], 'pt_i': x['pt']['i']},
                        'proposals': [{'idx': j, 'field': p['field'], 'problem': p['problem'], 'fix_text': p['fix_text'], 'fix_steps': p['fix_steps']} for j, p in enumerate(by[i])]})
    text, u = common.call('claude-sonnet-5-5', SYSTEM, json.dumps(payload, ensure_ascii=False), schema=SCHEMA, max_tokens=12000, tag=f'verify:{bi}')
    json.dump(common.parse_json(text), open(path, 'w', encoding='utf-8'), ensure_ascii=False)
    return bi, f"ok out={u.get('output_tokens')}"


n = (len(ids) + B - 1) // B
print(len(sel), 'correções em', len(ids), 'exercícios;', n, 'lotes', flush=True)
with cf.ThreadPoolExecutor(8) as ex:
    futs = [ex.submit(run, i) for i in range(n)]
    for f in cf.as_completed(futs):
        try:
            print(*f.result(), flush=True)
        except SystemExit as e:
            print('PARADO', e); [g.cancel() for g in futs]; break
        except Exception as e:
            print('ERRO', str(e)[:200], flush=True)

res = collections.Counter()
out = []
for i in ids:
    pass
for fpath in sorted(os.listdir(OUT)):
    for r in json.load(open(os.path.join(OUT, fpath), encoding='utf-8'))['results']:
        if r['id'] in by and 0 <= r['idx'] < len(by[r['id']]):
            p = by[r['id']][r['idx']]
            res[r['decision']] += 1
            out.append({**p, 'decision': r['decision'], 'final_text': r['final_text'], 'final_steps': r['final_steps'], 'why': r['why']})
json.dump(out, open(os.path.join(common.PROP, 'catalog-proposals-verified.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(dict(res))
