"""Estimate only: read frozen inputs/timings. No model inference or API request."""
from pathlib import Path
import json,sys,hashlib,statistics
R=Path(__file__).resolve().parents[2];E=R/'experiments'
sys.path[:0]=[str(E/'car'),str(E/'answer_pilot_20261029')]
from run import prompt
from tokenizer_local import render,load
read=lambda p:[json.loads(l) for l in p.open()]
cfg=json.loads((E/'answer_eval_20261029/protocol.json').read_text());summary=json.loads((E/'answer_eval_20261029/results/summary.json').read_text())
old={r['query_id']:r for r in read(E/'recomp_study/results/details.jsonl')};sent=read(E/'recomp/cache/sentences.jsonl');qs={q['query_id']:q for q in read(E/'car/results/multihop_top40/retrievals.jsonl')};requests=read(E/'answer_eval_20261029/results/requests.jsonl');existing={(r['query_id'],r['prompt_sha256']) for r in requests};ded={r['query_id']:r for r in requests if r['method']=='recomp_dedup5746'};enc,_=load()
rows=[]
for q in cfg['query_ids']:
 a=old[q]['methods']['recomp_budget5746'];p=render(prompt(qs[q]['query'],[(sent[i]['title'],sent[i]['text']) for i in a['sids']]));h=hashlib.sha256(p.encode()).hexdigest();rows.append({'query_id':q,'input_tokens':1+len(enc.encode(p,allowed_special='all')),'matches_existing_answer_input':(q,h) in existing,'same_as_dedup':h==ded[q]['prompt_sha256']})
t=summary['timing_common']['recomp_dedup5746'];rate=t['client_generation_seconds']['mean'];novel=sum(not a['matches_existing_answer_input'] for a in rows)
out={'scope':'planning estimate only; no model or API run','questions':24,'raw_mean_input_tokens':statistics.mean(a['input_tokens'] for a in rows),'dedup_mean_input_tokens':summary['methods']['recomp_dedup5746']['input_tokens']['mean'],'identical_to_dedup':sum(a['same_as_dedup'] for a in rows),'new_inputs_if_reusing_previous_answers':novel,'reference_mean_generation_seconds_common22':rate,'new_generation_only_minutes':novel*rate/60,'fresh_both_48_generation_only_minutes':48*rate/60,'estimated_total_minutes_reuse':[30,45],'estimated_total_minutes_fresh_pair':[45,70],'note':'Includes planning allowance for runner/validation/analysis/reporting; prior timing is a working Mac single pass, not a runtime guarantee. Fresh paired runs recommended for timing comparisons. No LongLLMLingua rerun needed.'}
(E/'meeting_brief_20261029/recomp_runtime_estimate.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));print(json.dumps(out,ensure_ascii=False,indent=2))
