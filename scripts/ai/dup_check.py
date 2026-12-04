"""Confirma duplicatas prováveis (de local_checks.py) com o Sonnet. Saída: data/proposals/catalog-duplicates.json"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import common

cat = {x['id']: x for x in json.load(open(os.path.join(common.ROOT, 'src', 'data', 'catalog.json'), encoding='utf-8'))}
lc = json.load(open(os.path.join(common.PROP, 'local-checks.json'), encoding='utf-8'))
groups = lc['duplicata_mesmo_conjunto_de_palavras'] + lc['duplicata_mesmo_nome_pt']
seen, uniq = set(), []
for g in groups:
    k = tuple(sorted(g))
    if k not in seen:
        seen.add(k); uniq.append(list(k))
payload = [[{'id': i, 'n': cat[i]['n'], 'pt': cat[i]['pt']['n'], 'm': cat[i]['m'], 'e': cat[i]['e'], 't': cat[i]['t'], 'steps': cat[i]['i'][:2]} for i in g] for g in uniq]
schema = {'type': 'object', 'additionalProperties': False, 'required': ['groups'], 'properties': {'groups': {'type': 'array', 'items': {
    'type': 'object', 'additionalProperties': False, 'required': ['ids', 'is_duplicate', 'reason', 'suggested_pt_names'],
    'properties': {'ids': {'type': 'array', 'items': {'type': 'string'}}, 'is_duplicate': {'type': 'boolean'}, 'reason': {'type': 'string'},
                   'suggested_pt_names': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False, 'required': ['id', 'pt_name'],
                                                                      'properties': {'id': {'type': 'string'}, 'pt_name': {'type': 'string'}}}}}}}}}
sysmsg = ("You curate a gym-app exercise catalog. Each group is a set of exercises with the same Brazilian Portuguese name or the same English words. "
          "Say whether they are the SAME movement (true duplicate: keep one) or genuinely different movements that merely share a name. "
          "If they are different, suggest distinct, natural pt-BR names for each id (include the difference: equipment, grip, unilateral, incline...). Reason in pt-BR, one sentence.")
text, u = common.call('claude-sonnet-5-5', sysmsg, json.dumps(payload, ensure_ascii=False), schema=schema, max_tokens=16000, tag='dups')
out = common.parse_json(text)
json.dump(out, open(os.path.join(common.PROP, 'catalog-duplicates.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(uniq), 'grupos;', sum(1 for g in out['groups'] if g['is_duplicate']), 'duplicatas confirmadas')
