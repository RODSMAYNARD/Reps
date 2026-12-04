"""Utilitários para chamar a API da Anthropic em lote (2026-12-04).
- A chave ANTHROPIC_API_KEY é lida em memória do arquivo .env do ARTEMIS e NUNCA é impressa nem gravada.
- Cada chamada registra tokens em data/proposals/usage-log.jsonl (sem texto de prompt, sem chave).
- Trava de gasto: nenhuma chamada depois de 20:30 (horário local, BRT).
"""
import json, os, re, time, threading, datetime, requests

ENV_FILE = r'C:\Users\user\artemis\.env'
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PROP = os.path.join(ROOT, 'data', 'proposals')
LOG = os.path.join(PROP, 'usage-log.jsonl')
CUTOFF = (20, 30)
_lock = threading.Lock()
_key = None
os.makedirs(PROP, exist_ok=True)


def key():
    global _key
    if _key:
        return _key
    k = os.environ.get('ANTHROPIC_API_KEY')
    if not k:
        for line in open(ENV_FILE, encoding='utf-8'):
            m = re.match(r'\s*(?:export\s+)?ANTHROPIC_API_KEY\s*=\s*(.*)$', line)
            if m:
                k = m.group(1).strip().strip('"').strip("'")
                break
    if not k:
        raise SystemExit('ANTHROPIC_API_KEY nao encontrada')
    _key = k
    return k


def past_cutoff():
    n = datetime.datetime.now()
    return (n.hour, n.minute) >= CUTOFF


def call(model, system, user, schema=None, max_tokens=8000, tag='', retries=4, effort=None):
    """Devolve (texto, usage). Usa saída estruturada quando recebe schema; senão texto livre."""
    if past_cutoff():
        raise SystemExit('Passou das 20:30: gasto de API encerrado.')
    body = {'model': model, 'max_tokens': max_tokens, 'messages': [{'role': 'user', 'content': user}]}
    if system:
        body['system'] = system
    oc = {}
    if schema:
        oc['format'] = {'type': 'json_schema', 'schema': schema}
    if effort:
        oc['effort'] = effort
    if oc:
        body['output_config'] = oc
    headers = {'x-api-key': key(), 'anthropic-version': '2023-06-01', 'content-type': 'application/json'}
    last = None
    for a in range(retries):
        try:
            r = requests.post('https://api.anthropic.com/v1/messages', headers=headers, json=body, timeout=300)
        except requests.RequestException as e:
            last = f'net {type(e).__name__}'
            time.sleep(3 * (a + 1))
            continue
        if r.status_code in (429, 500, 502, 503, 529):
            last = f'http {r.status_code}'
            time.sleep(5 * (a + 1))
            continue
        if r.status_code != 200:
            raise RuntimeError(f'http {r.status_code}: {r.text[:400]}')
        j = r.json()
        u = j.get('usage', {})
        text = ''.join(b.get('text', '') for b in j.get('content', []) if b.get('type') == 'text')
        with _lock:
            with open(LOG, 'a', encoding='utf-8') as f:
                f.write(json.dumps({'t': datetime.datetime.now().isoformat(timespec='seconds'), 'model': model, 'tag': tag,
                                    'in': u.get('input_tokens', 0), 'out': u.get('output_tokens', 0),
                                    'cache_read': u.get('cache_read_input_tokens', 0),
                                    'cache_write': u.get('cache_creation_input_tokens', 0),
                                    'stop': j.get('stop_reason')}) + '\n')
        return text, u
    raise RuntimeError(f'falhou apos {retries} tentativas: {last}')


def parse_json(text):
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*|\s*```$', '', text)
    return json.loads(text)
