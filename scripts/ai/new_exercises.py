"""Escreve, no formato do catálogo, exercícios comuns que faltam (proposta; NÃO entram no catálogo sozinhos).
Saída: data/proposals/catalog-new-exercises.json (ids N001...; sem miniatura: o app usa o ícone padrão)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import common
cat = json.load(open(os.path.join(common.ROOT, 'src', 'data', 'catalog.json'), encoding='utf-8'))
ex = [x for x in cat if x['en'] in ('barbell glute bridge', 'dumbbell goblet squat', 'cable pushdown')]
NAMES = ['barbell hip thrust', 'dumbbell bulgarian split squat', 'cable face pull', 'bird dog', 'nordic hamstring curl', 'plank', 'dumbbell floor press', 'dumbbell overhead triceps extension', 'dumbbell reverse lunge']
schema = {'type': 'object', 'additionalProperties': False, 'required': ['items'], 'properties': {'items': {'type': 'array', 'items': {
    'type': 'object', 'additionalProperties': False, 'required': ['n', 'm', 'e', 'k', 't', 's', 'i', 'pt_n', 'pt_i', 'tips_en', 'tips_pt'],
    'properties': {'n': {'type': 'string'}, 'm': {'type': 'string', 'enum': ['Abs', 'Back', 'Biceps', 'Calves', 'Cardio', 'Chest', 'Forearms', 'Glutes', 'Hamstrings', 'Quads', 'Shoulders', 'Triceps']},
                   'e': {'type': 'string', 'enum': ['Band', 'Barbell', 'Body weight', 'Cable', 'Dumbbell', 'Kettlebell', 'Machine', 'Other']},
                   'k': {'type': 'string', 'enum': ['reps', 'weight_reps', 'duration']},
                   't': {'type': 'string', 'enum': ['Abs', 'Pectorals', 'Biceps', 'Glutes', 'Deltoids', 'Triceps', 'Upper back', 'Lats', 'Calves', 'Quadriceps', 'Forearms', 'Cardiovascular system', 'Hamstrings', 'Spine', 'Traps', 'Adductors', 'Serratus anterior', 'Abductors', 'Levator scapulae']},
                   's': {'type': 'array', 'items': {'type': 'string'}}, 'i': {'type': 'array', 'items': {'type': 'string'}},
                   'pt_n': {'type': 'string'}, 'pt_i': {'type': 'array', 'items': {'type': 'string'}},
                   'tips_en': {'type': 'array', 'items': {'type': 'string'}}, 'tips_pt': {'type': 'array', 'items': {'type': 'string'}}}}}}}
sysmsg = ("You write exercise entries for a gym app catalog in the exact style of the examples: English name in the catalog's style (equipment first, lowercase 'en' version is derived), 5-7 clear English steps (setup, movement, return, repeat), "
          "secondary muscles in the same vocabulary as the examples, and a natural Brazilian Portuguese name and steps (same number of steps as English, correct accents, gym language: 'supino', 'rosca', 'elevação pélvica', 'agachamento búlgaro', 'puxada na corda'). "
          "Also 2-3 concrete safety/common-mistake tips in English and Portuguese. Return one item per requested name in the requested order. For timed holds use k='duration'. Name styling: capitalize only the first letter, e.g. 'Barbell hip thrust'.")
user = 'EXAMPLES (existing entries):\n' + json.dumps([{k: x[k] for k in ('n', 'm', 'e', 'k', 't', 's', 'i')} | {'pt_n': x['pt']['n'], 'pt_i': x['pt']['i']} for x in ex], ensure_ascii=False) + '\n\nWRITE THESE: ' + json.dumps(NAMES)
text, u = common.call('claude-sonnet-5-5', sysmsg, user, schema=schema, max_tokens=8000, tag='new-exercises')
items = common.parse_json(text)['items']
out = []
for n, x in enumerate(items, 1):
    out.append({'id': f'N{n:03d}', 'n': x['n'], 'en': x['n'].lower(), 'm': x['m'], 'e': x['e'], 'k': x['k'], 't': x['t'], 's': x['s'], 'i': x['i'],
                'pt': {'n': x['pt_n'], 'i': x['pt_i']}, 'tips': {'en': x['tips_en'], 'pt': x['tips_pt']}})
json.dump(out, open(os.path.join(common.PROP, 'catalog-new-exercises.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for o in out: print(o['id'], o['n'], '|', o['pt']['n'], '|', o['m'], o['e'], o['k'], len(o['i']), len(o['pt']['i']))
