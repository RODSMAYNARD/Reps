"""Monta os lotes da conferência com foto (2026-12-07): para cada exercício com alguma mudança proposta,
o registro atual, a mudança candidata e a miniatura. Uso: python photo_review_prep.py <pasta de saída> [nº de lotes].
Candidatas: alta confiança (catalog.fixed.json), médias confirmadas/modificadas (verified), desempate do Opus e passos en/pt."""
import json, os, sys
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PROP = os.path.join(ROOT, 'data', 'proposals')


def load(p):
    return json.load(open(p, encoding='utf-8'))


orig = {c['id']: c for c in load(os.path.join(PROP, 'backup', 'catalog.original-2026-12-04.json'))}
fixed = {c['id']: c for c in load(os.path.join(PROP, 'catalog.fixed.json'))}


def get(c, k):
    return c['pt']['n'] if k == 'pt_n' else c['pt']['i'] if k == 'pt_i' else c[k]


def candidates():
    cand = {}
    for v in load(os.path.join(PROP, 'catalog-proposals-verified.json')):
        if v['decision'] != 'reject' and v['field'] in ('n', 'pt_n', 'm', 'e', 't', 's'):
            val = v['final_text'] or v['fix_text']
            if val:
                cand.setdefault(v['id'], {})[v['field']] = val
    for v in load(os.path.join(PROP, 'catalog-opus-tiebreak.json')):
        f = v['field']
        if f not in ('n', 'pt_n', 'm', 'e', 't', 's'):
            continue
        if v['outcome'] == 'keep':
            cand.get(v['id'], {}).pop(f, None)
        elif v['final_text']:
            cand.setdefault(v['id'], {})[f] = v['final_text']
    for i in orig:
        for k in ('n', 'pt_n', 'm', 'e', 't', 's'):
            if get(orig[i], k) != get(fixed[i], k):
                cand.setdefault(i, {})[k] = get(fixed[i], k)
        if orig[i]['i'] != fixed[i]['i'] or orig[i]['pt']['i'] != fixed[i]['pt']['i']:
            cand.setdefault(i, {})['steps'] = {'en': fixed[i]['i'], 'pt': fixed[i]['pt']['i']}
    for x in load(os.path.join(PROP, 'catalog-steps-trilingual.json')):
        cand.setdefault(x['id'], {})['steps'] = {'en': x['en'], 'pt': x['pt']}
    for i, d in cand.items():
        if isinstance(d.get('s'), str):
            d['s'] = [s.strip() for s in d['s'].split(',') if s.strip()]
        for k in list(d):
            if k != 'steps' and d[k] == get(orig[i], k):
                del d[k]
    return {i: d for i, d in cand.items() if d}


if __name__ == '__main__':
    out, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8
    os.makedirs(out, exist_ok=True)
    cand = candidates()
    ids = sorted(cand)
    size = (len(ids) + n - 1) // n
    W, H, cols, per = 330, 340, 4, 12
    for b in range(n):
        chunk = ids[b * size:(b + 1) * size]
        recs = []
        for k, i in enumerate(chunk):
            c = orig[i]
            recs.append({'id': i, 'sheet': f'b{b}_s{k // per:02d}.png',
                         'current': {'n': c['n'], 'pt_n': c['pt']['n'], 'm': c['m'], 'e': c['e'], 't': c['t'], 's': c['s'], 'steps': {'en': c['i'], 'pt': c['pt']['i']}},
                         'proposed': cand[i]})
        json.dump(recs, open(os.path.join(out, f'b{b}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        for s in range((len(chunk) + per - 1) // per):
            part = chunk[s * per:(s + 1) * per]
            sheet = Image.new('RGB', (W * cols, H * ((len(part) + cols - 1) // cols)), 'white')
            d = ImageDraw.Draw(sheet)
            for k, i in enumerate(part):
                x, y = (k % cols) * W, (k // cols) * H
                sheet.paste(Image.open(os.path.join(ROOT, 'assets', 'thumbs', f'{i}.jpg')).convert('RGB').resize((300, 300), Image.LANCZOS), (x + 15, y))
                d.rectangle([x, y, x + W - 1, y + H - 1], outline=(170, 170, 170))
                d.text((x + 6, y + 308), f"id {i}", fill=(0, 70, 200))
                d.text((x + 6, y + 322), orig[i]['n'][:50], fill='black')
            sheet.save(os.path.join(out, f'b{b}_s{s:02d}.png'))
        print('lote', b, len(chunk), 'exercícios', flush=True)
    vocab = {k: sorted({c[k] for c in orig.values()}) for k in ('m', 'e', 't')}
    vocab['s'] = sorted({s for c in orig.values() for s in c['s']})
    json.dump(vocab, open(os.path.join(out, 'vocab.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(len(ids), 'exercícios no total')
