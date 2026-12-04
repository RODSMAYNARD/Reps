"""Parte 1: revisa o catálogo de exercícios em lote com a API (Sonnet 5.5). Não altera src/data/catalog.json.
Uso: python scripts/ai/review_catalog.py [--limit N] [--batch 10] [--workers 6] [--model claude-sonnet-5-5]
Saída bruta por lote em data/proposals/raw/catalog/batch_XXXX.json (retomável: lote existente é pulado).
"""
import argparse, json, os, sys, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(__file__))
import common

ap = argparse.ArgumentParser()
ap.add_argument('--limit', type=int, default=0)
ap.add_argument('--batch', type=int, default=10)
ap.add_argument('--workers', type=int, default=6)
ap.add_argument('--model', default='claude-sonnet-5-5')
ap.add_argument('--ids', default='', help='ids separados por vírgula: revisa só esses, num lote extra')
args = ap.parse_args()

cat = json.load(open(os.path.join(common.ROOT, 'src', 'data', 'catalog.json'), encoding='utf-8'))
if args.limit:
    cat = cat[:args.limit]
if args.ids:
    want = set(args.ids.split(','))
    cat = [x for x in cat if x['id'] in want]
    args.batch = len(cat)
OUT = os.path.join(common.PROP, 'raw', 'catalog')
os.makedirs(OUT, exist_ok=True)

MUSCLES = ['Abs', 'Back', 'Biceps', 'Calves', 'Cardio', 'Chest', 'Forearms', 'Glutes', 'Hamstrings', 'Quads', 'Shoulders', 'Triceps']
EQUIP = ['Band', 'Barbell', 'Body weight', 'Cable', 'Dumbbell', 'Kettlebell', 'Machine', 'Other']
KINDS = ['reps', 'weight_reps', 'duration']

SYSTEM = f"""You are a certified strength coach and bilingual (English / Brazilian Portuguese) editor reviewing the exercise catalog of a gym app.
Each exercise has: id; n (English display name); m (app muscle group, one of {MUSCLES}); e (equipment, one of {EQUIP}); k (logging kind: 'weight_reps' = load and reps, 'reps' = bodyweight reps, 'duration' = seconds); t (target muscle); s (secondary muscles); i (English steps); pt (Brazilian Portuguese: n = name, i = steps).

Review every exercise and report ONLY real problems, with a confidence of 'high' (you are sure, objectively wrong, safe to apply automatically), 'medium' (probably wrong or an improvement) or 'low' (a matter of taste). Do not nitpick style. Issue types:
- name: inconsistent / confusing / misspelled English name or pt name (pt must be natural Brazilian gym language: 'supino', 'rosca', 'agachamento', 'elevação pélvica'; not Portugal Portuguese, not literal machine translation).
- muscle: the app muscle group m, the target t, or secondary s is clearly wrong for the movement.
- equipment: equipment e is clearly wrong for the movement.
- kind: logging kind k is wrong (a loaded movement logged as plain reps, a hold logged as reps, etc.).
- steps_en: English steps incomplete, out of order, ambiguous, missing the setup or the breathing/position, or contradicting the name.
- steps_pt: Portuguese steps wrong, missing a step vs English, unnatural or not pt-BR.
- duplicate: the same movement as another exercise you can identify from the batch (give its id in 'other_id').
For each issue give the corrected value in 'fix_text' (single fields: n, m, e, k, t, pt_n) or 'fix_steps' (whole new step list for fields: i, pt_i). For 'duplicate' or when you cannot fix, leave fix empty. m, e, k fixes must use exactly the allowed values above.
Additionally, for EVERY exercise write safety tips: 'tips_en' and 'tips_pt' = 2 or 3 short items each (common mistakes, safety cues, breathing, load advice), concrete to this movement, no generic filler like 'warm up first'. pt tips in natural Brazilian Portuguese with correct accents."""

SCHEMA = {
    'type': 'object', 'additionalProperties': False, 'required': ['results'],
    'properties': {'results': {'type': 'array', 'items': {
        'type': 'object', 'additionalProperties': False, 'required': ['id', 'issues', 'tips_en', 'tips_pt'],
        'properties': {
            'id': {'type': 'string'},
            'issues': {'type': 'array', 'items': {
                'type': 'object', 'additionalProperties': False,
                'required': ['type', 'field', 'confidence', 'problem', 'fix_text', 'fix_steps', 'other_id'],
                'properties': {
                    'type': {'type': 'string', 'enum': ['name', 'muscle', 'equipment', 'kind', 'steps_en', 'steps_pt', 'duplicate']},
                    'field': {'type': 'string', 'enum': ['n', 'm', 'e', 'k', 't', 's', 'i', 'pt_n', 'pt_i', 'none']},
                    'confidence': {'type': 'string', 'enum': ['high', 'medium', 'low']},
                    'problem': {'type': 'string'},
                    'fix_text': {'type': 'string'},
                    'fix_steps': {'type': 'array', 'items': {'type': 'string'}},
                    'other_id': {'type': 'string'},
                }}},
            'tips_en': {'type': 'array', 'items': {'type': 'string'}},
            'tips_pt': {'type': 'array', 'items': {'type': 'string'}},
        }}}},
}


def slim(x):
    return {'id': x['id'], 'n': x['n'], 'm': x['m'], 'e': x['e'], 'k': x['k'], 't': x['t'], 's': x['s'], 'i': x['i'],
            'pt': {'n': x['pt']['n'], 'i': x['pt']['i']}}


def run(idx):
    path = os.path.join(OUT, f'batch_{idx:04d}.json' if not args.ids else 'batch_extra_' + args.ids.split(',')[0] + '.json')
    if os.path.exists(path):
        return idx, 'skip'
    chunk = cat[idx * args.batch:(idx + 1) * args.batch]
    user = 'Review these exercises. Return one result per exercise, in the same order.\n' + json.dumps([slim(x) for x in chunk], ensure_ascii=False)
    text, u = common.call(args.model, SYSTEM, user, schema=SCHEMA, max_tokens=12000, tag=f'catalog:{idx}')
    data = common.parse_json(text)
    json.dump(data, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
    return idx, f"ok in={u.get('input_tokens')} out={u.get('output_tokens')}"


n = (len(cat) + args.batch - 1) // args.batch
print('lotes:', n, flush=True)
with cf.ThreadPoolExecutor(args.workers) as ex:
    futs = [ex.submit(run, i) for i in range(n)]
    for f in cf.as_completed(futs):
        try:
            print(*f.result(), flush=True)
        except SystemExit as e:
            print('PARADO:', e, flush=True)
            for g in futs:
                g.cancel()
            break
        except Exception as e:
            print('ERRO', e, flush=True)
