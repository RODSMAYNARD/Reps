"""Desempate com Opus 5.5 nas correções do catálogo em que o revisor e o verificador discordaram
(decisão 'reject' ou 'modify' em nome, músculo ou equipamento). Saída: data/proposals/catalog-opus-tiebreak.json (só proposta)."""
import json, os, sys, collections, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(__file__))
import common

cat = {x['id']: x for x in json.load(open(os.path.join(common.PROP, 'backup', 'catalog.original-2026-12-04.json'), encoding='utf-8'))}
ver = json.load(open(os.path.join(common.PROP, 'catalog-proposals-verified.json'), encoding='utf-8'))
sel = [v for v in ver if v['type'] in ('name', 'muscle', 'equipment') and v['decision'] in ('reject', 'modify')]
by = collections.defaultdict(list)
for v in sel:
    by[v['id']].append(v)
ids = sorted(by)
OUT = os.path.join(common.PROP, 'raw', 'opus-tiebreak')
os.makedirs(OUT, exist_ok=True)
B = 10
SYSTEM = ("You are the final arbiter on corrections to a gym-app exercise catalog (1,324 exercises, English plus Brazilian Portuguese). "
          "For each exercise, a first reviewer proposed corrections and a second reviewer rejected or modified some of them. "
          "Decide the final outcome for each numbered item: 'apply_original' (first reviewer's fix is right), 'apply_modified' (use the second reviewer's text, given as final_text), "
          "'custom' (neither is right; give your own text in 'final_text'), or 'keep' (the original catalog value is fine). "
          "Be conservative: only change what is clearly wrong; prefer standard gym terminology; names in English must read like standard exercise names; muscle must be one of Abs, Back, Biceps, Calves, Cardio, Chest, Forearms, Glutes, Hamstrings, Quads, Shoulders, Triceps; equipment one of Band, Barbell, Body weight, Cable, Dumbbell, Kettlebell, Machine, Other. "
          "'final_text' is the value to store after your decision (empty when 'keep').")
SCHEMA = {'type': 'object', 'additionalProperties': False, 'required': ['results'], 'properties': {'results': {'type': 'array', 'items': {
    'type': 'object', 'additionalProperties': False, 'required': ['id', 'field', 'outcome', 'final_text', 'why'],
    'properties': {'id': {'type': 'string'}, 'field': {'type': 'string'},
                   'outcome': {'type': 'string', 'enum': ['apply_original', 'apply_modified', 'custom', 'keep']},
                   'final_text': {'type': 'string'}, 'why': {'type': 'string'}}}}}}


def run(bi):
    path = os.path.join(OUT, f'o_{bi:04d}.json')
    if os.path.exists(path):
        return bi, 'skip'
    payload = []
    for i in ids[bi * B:(bi + 1) * B]:
        x = cat[i]
        payload.append({'record': {'id': i, 'n': x['n'], 'm': x['m'], 'e': x['e'], 'k': x['k'], 't': x['t'], 's': x['s'], 'pt_n': x['pt']['n']},
                        'items': [{'field': v['field'], 'problem': v['problem'], 'first_fix': v['fix_text'],
                                   'second_decision': v['decision'], 'second_final_text': v['final_text'], 'second_why': v['why']} for v in by[i]]})
    text, u = common.call('claude-opus-5-5', SYSTEM, json.dumps(payload, ensure_ascii=False), schema=SCHEMA, max_tokens=8000, tag=f'opus-tiebreak:{bi}')
    json.dump(common.parse_json(text), open(path, 'w', encoding='utf-8'), ensure_ascii=False)
    return bi, f"ok out={u.get('output_tokens')}"


n = (len(ids) + B - 1) // B
print(len(sel), 'itens em', len(ids), 'exercícios;', n, 'lotes', flush=True)
with cf.ThreadPoolExecutor(6) as ex:
    futs = [ex.submit(run, i) for i in range(n)]
    for f in cf.as_completed(futs):
        try:
            print(*f.result(), flush=True)
        except SystemExit as e:
            print('PARADO', e); [g.cancel() for g in futs]; break
        except Exception as e:
            print('ERRO', str(e)[:200], flush=True)

res, out = collections.Counter(), []
for fp in sorted(os.listdir(OUT)):
    for r in json.load(open(os.path.join(OUT, fp), encoding='utf-8'))['results']:
        if r['id'] in cat:
            r['name'] = cat[r['id']]['n']
            out.append(r)
            res[r['outcome']] += 1
json.dump(out, open(os.path.join(common.PROP, 'catalog-opus-tiebreak.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(dict(res))
