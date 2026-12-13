"""Optional paid generation; defaults to 30 tuning questions, 4 methods (120 calls).

No key is read from files or logged. Resume keys include full request SHA256.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import string
import time
import urllib.request
ROOT = Path(__file__).resolve().parent

def normalize(text):
    text = ''.join(c for c in text.lower() if c not in string.punctuation)
    return ' '.join(re.sub(r'\b(a|an|the)\b', ' ', text).split())

def answer_metrics(prediction, gold):
    p, g = normalize(prediction), normalize(gold)
    em = float(p == g)
    if (p in ['yes','no','noanswer'] or g in ['yes','no','noanswer']) and p != g:
        return em, 0.0
    if not p or not g:
        return em, em
    overlap = sum((Counter(p.split()) & Counter(g.split())).values())
    if not overlap:
        return em, 0.0
    precision, recall = overlap/len(p.split()), overlap/len(g.split())
    return em, 2*precision*recall/(precision+recall)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--split', choices=['pilot','evaluation'], default='pilot')
    ap.add_argument('--model', default='gpt-4.1-mini-2025-04-14')
    ap.add_argument('--execute', action='store_true', help='Without this flag, only print a cost estimate')
    args = ap.parse_args()
    import tiktoken
    os.environ.setdefault('TIKTOKEN_CACHE_DIR', str(ROOT/'.cache/tiktoken'))
    enc = tiktoken.get_encoding('o200k_base')
    out = ROOT/'results'/args.split
    rows = [json.loads(s) for s in (out/'prompts.jsonl').read_text().splitlines()]
    rows = [r for r in rows if r['method'] in ['top2','top5','top10','car_raw']]
    tokens = sum(len(enc.encode(r['prompt'])) for r in rows)
    print(json.dumps(dict(requests=len(rows), model=args.model, prompt_text_tokens=tokens,
                         estimated_usd_at_20260920_prices=tokens*.4/1e6+len(rows)*64*1.6/1e6,
                         note='Approximate, excludes message overhead/retries; no cached-input discount assumed.')))
    if not args.execute:
        return
    key = os.environ.get('OPENAI_API_KEY')
    if not key:
        raise SystemExit('OPENAI_API_KEY is not configured. No API calls made. Set it in your terminal; never paste it into chat.')
    gold = {r['id']:r['answer'] for r in map(json.loads, (ROOT/'data/samples.jsonl').read_text().splitlines())}
    path = out/'answers.jsonl'
    old = [json.loads(s) for s in path.read_text().splitlines()] if path.exists() else []
    done = {r['request_sha256']:r for r in old}
    results = []
    for i, row in enumerate(rows):
        payload = dict(model=args.model, input=row['prompt'], temperature=0, max_output_tokens=64, store=False)
        encoded = json.dumps(payload, sort_keys=True).encode()
        request_hash = hashlib.sha256(encoded).hexdigest()
        if request_hash in done:
            results.append(done[request_hash])
            continue
        req = urllib.request.Request('https://api.openai.com/v1/responses', data=encoded,
               headers={'Content-Type':'application/json', 'Authorization':'Bearer '+key})
        start = time.perf_counter()
        with urllib.request.urlopen(req, timeout=120) as response:
            data = json.load(response)
        seconds = time.perf_counter()-start
        prediction = ''.join(c.get('text','') for item in data.get('output',[]) if item.get('type')=='message'
                             for c in item.get('content',[]) if c.get('type')=='output_text').strip()
        em, f1 = answer_metrics(prediction, gold[row['id']])
        result = dict(id=row['id'], method=row['method'], model=data.get('model'),
                      request_sha256=request_hash, response_id=data.get('id'), status=data.get('status'),
                      prediction=prediction, em=em, f1=f1, generation_seconds=seconds, usage=data.get('usage'),
                      incomplete_details=data.get('incomplete_details'))
        with path.open('a') as f:
            f.write(json.dumps(result, ensure_ascii=False)+'\n')
        results.append(result)
        print(f'{i+1}/{len(rows)} {row["method"]}: EM={em}', flush=True)
    summary = {}
    for method in ['top2','top5','top10','car_raw']:
        group = [r for r in results if r['method']==method]
        summary[method] = dict(n=len(group), **{k:sum(r[k] for r in group)/len(group)
                  for k in ['em','f1','generation_seconds']},
                  incomplete=sum(r['status']!='completed' for r in group),
                  input_tokens=sum(r['usage']['input_tokens'] for r in group),
                  output_tokens=sum(r['usage']['output_tokens'] for r in group))
    (out/'generation_summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))

if __name__ == '__main__':
    main()
