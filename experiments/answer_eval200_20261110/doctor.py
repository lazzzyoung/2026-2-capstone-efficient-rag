"""Confirm the installed local model/tokenizer before the long experiment."""
from pathlib import Path
import json
import sys
import time
import urllib.request

H = Path(__file__).resolve().parent
R = H.parents[1]
sys.path.insert(0, str(R / 'experiments/answer_pilot_20261029'))
from tokenizer_local import load, render


def api(path, body=None):
    req = urllib.request.Request('http://127.0.0.1:11434' + path,
        data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=120) as response:
        return json.load(response)


def main():
    prior = json.loads((R / 'experiments/answer_eval_20261029/protocol.json').read_text())
    enc, digest = load()
    assert digest == prior['model_blob_digest']
    tags = api('/api/tags')
    tag = next(m for m in tags['models'] if m['name'] == prior['model'])
    old = json.loads((R / 'experiments/answer_eval_20261029/results/run_manifest.json').read_text())
    assert tag['digest'] == old['model_tag']['digest']
    api('/api/generate', {'model': prior['model'], 'keep_alive': 0})
    prompt = render('Reply with OK.')
    expected = 1 + len(enc.encode(prompt, allowed_special='all'))
    start = time.perf_counter()
    result = api('/api/generate', dict(model=prior['model'], prompt=prompt, raw=True, stream=False,
        keep_alive='5m', options={k: prior[k] for k in ['num_ctx', 'num_predict', 'temperature', 'seed']}))
    result.pop('context', None)
    result.update(expected_prompt_tokens=expected, client_wall_seconds=time.perf_counter()-start,
                  token_count_match=result.get('prompt_eval_count') == expected)
    assert result['done'] and result['token_count_match']
    (H / 'results/preflight.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
    api('/api/generate', {'model': prior['model'], 'keep_alive': 0})
    print(json.dumps({'model': tag['name'], 'token_match': True, 'answer': result['response'],
                      'seconds': result['client_wall_seconds']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
