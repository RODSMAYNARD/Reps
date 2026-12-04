"""Completa os 'como fazer' dos exercícios com correção de passos verificada (381):
- gera os passos finais em en, pt-BR e es, com o MESMO número de passos nos três idiomas;
- usa os passos já verificados como base (final_steps) e traduz/ajusta o outro idioma quando só um foi corrigido.
Saída: data/proposals/catalog-steps-trilingual.json (só proposta; o catálogo não é alterado)."""
import json, os, sys, collections, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(__file__))
import common

cat = {x['id']: x for x in json.load(open(os.path.join(common.PROP, 'catalog.fixed.json'), encoding='utf-8'))}
ver = json.load(open(os.path.join(common.PROP, 'catalog-proposals-verified.json'), encoding='utf-8'))
per = collections.defaultdict(dict)
for v in ver:
    if v['type'] in ('steps_en', 'steps_pt') and v['decision'] in ('confirm', 'modify'):
        per[v['id']][v['type']] = v['final_steps'] or v['fix_steps']
ids = sorted(per)
OUT = os.path.join(common.PROP, 'raw', 'steps3')
os.makedirs(OUT, exist_ok=True)
B = 8
SYSTEM = ("You write the 'how to' steps of exercises for a gym app, in three languages: English (en), Brazilian Portuguese (pt, natural gym Portuguese with correct accents, 'você' forms, no Portugal-isms) and Spanish (es, neutral Latin American). "
          "For each exercise you get its name, equipment, target muscle and the best available steps (the reviewed list in en and/or pt; one of them may be missing or an unreviewed older version). "
          "Return the same steps in all three languages: the SAME number of steps in en, pt and es, in the same order, each step one clear sentence, accurate for the named exercise and equipment, safe technique, no invented equipment. "
          "Treat the reviewed steps as the source of truth; if only one language was reviewed, translate it; if both were, keep both (lightly polish only if wrong). Also return the exercise name in es (es_name).")
SCHEMA = {'type': 'object', 'additionalProperties': False, 'required': ['results'], 'properties': {'results': {'type': 'array', 'items': {
    'type': 'object', 'additionalProperties': False, 'required': ['id', 'en', 'pt', 'es', 'es_name'],
    'properties': {'id': {'type': 'string'}, 'es_name': {'type': 'string'},
                   'en': {'type': 'array', 'items': {'type': 'string'}}, 'pt': {'type': 'array', 'items': {'type': 'string'}}, 'es': {'type': 'array', 'items': {'type': 'string'}}}}}}}


def run(bi):
    path = os.path.join(OUT, f's_{bi:04d}.json')
    if os.path.exists(path):
        return bi, 'skip'
    payload = []
    for i in ids[bi * B:(bi + 1) * B]:
        x = cat[i]
        d = per[i]
        payload.append({'id': i, 'name': x['n'], 'pt_name': x['pt']['n'], 'equipment': x['e'], 'target': x['t'],
                        'reviewed_en': d.get('steps_en'), 'reviewed_pt': d.get('steps_pt'), 'current_en': x['i'], 'current_pt': x['pt']['i']})
    text, u = common.call('claude-sonnet-5-5', SYSTEM, json.dumps(payload, ensure_ascii=False), schema=SCHEMA, max_tokens=14000, tag=f'steps3:{bi}')
    json.dump(common.parse_json(text), open(path, 'w', encoding='utf-8'), ensure_ascii=False)
    return bi, f"ok out={u.get('output_tokens')}"


n = (len(ids) + B - 1) // B
print(len(ids), 'exercícios;', n, 'lotes', flush=True)
with cf.ThreadPoolExecutor(8) as ex:
    futs = [ex.submit(run, i) for i in range(n)]
    for f in cf.as_completed(futs):
        try:
            print(*f.result(), flush=True)
        except SystemExit as e:
            print('PARADO', e); [g.cancel() for g in futs]; break
        except Exception as e:
            print('ERRO', str(e)[:200], flush=True)

out, bad = [], 0
for fp in sorted(os.listdir(OUT)):
    for r in json.load(open(os.path.join(OUT, fp), encoding='utf-8'))['results']:
        if r['id'] not in cat:
            continue
        r['name'] = cat[r['id']]['n']
        r['balanced'] = len(r['en']) == len(r['pt']) == len(r['es']) and len(r['en']) > 0
        bad += 0 if r['balanced'] else 1
        out.append(r)
json.dump(out, open(os.path.join(common.PROP, 'catalog-steps-trilingual.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'exercícios; desbalanceados:', bad)
