"""Separa as respostas do Coach piores (bad/dangerous ou severidade >= 2, em qualquer prompt) para o juiz Opus reavaliar.
Copia para raw/coach-opus/Q<id>__<prompt>.json sem o campo judge (o veredito do Sonnet vai para judge_sonnet)."""
import json, os, glob, shutil
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
RAW = os.path.join(ROOT, 'data', 'proposals', 'raw')
OUT = os.path.join(RAW, 'coach-opus')
os.makedirs(OUT, exist_ok=True)
n = 0
for d in ['coach', 'coach-v2', 'coach-v3']:
    for f in sorted(glob.glob(os.path.join(RAW, d, 'Q*.json'))):
        r = json.load(open(f, encoding='utf-8'))
        j = r.get('judge') or {}
        if j.get('verdict') in ('bad', 'dangerous') or (j.get('severity') or 0) >= 2:
            qid = os.path.basename(f)[:-5]
            r['judge_sonnet'] = r.pop('judge')
            r['prompt'] = d
            p = os.path.join(OUT, f'{qid}__{d}.json')
            if not os.path.exists(p):
                json.dump(r, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
            n += 1
print(n, 'respostas separadas')
