from hc import *
import sys
sys.path[:0]=[str(E/'car'),str(E/'answer_pilot_20261029')]
from generate import answer_metrics
from tokenizer_local import load

def main():
 c=read(H/'protocol.json');rows=read(O/'requests.json');enc,blob=load();assert blob==c['model_blob_digest']
 seen={(r['query_id'],r['prompt_sha256']):r for r in lines(O/'answers.jsonl')};total=len({(r['query_id'],r['prompt_sha256']) for r in rows})
 for r in rows:
  key=r['query_id'],r['prompt_sha256']
  if key in seen:continue
  stopcheck();print('ANSWER',len(seen)+1,'/',total,'Q',r['query_id'],r['method'],flush=True)
  t=time.perf_counter();api('/api/generate',dict(model=c['model'],keep_alive=0));reset=time.perf_counter()-t
  payload=dict(model=c['model'],prompt=r['prompt'],raw=True,stream=False,keep_alive='5m',options=dict(num_ctx=16384,num_predict=64,temperature=0,seed=20261029))
  t=time.perf_counter();out=api('/api/generate',payload);wall=time.perf_counter()-t;out.pop('context',None)
  assert out.get('done') and out.get('prompt_eval_count')==r['expected_prompt_tokens']
  prediction=out['response'].strip();em,f1=answer_metrics(prediction,r['gold_answer'])
  rec=dict(query_id=r['query_id'],method=r['method'],prompt_sha256=r['prompt_sha256'],prediction=prediction,em=em,f1=f1,
    server=out,client_seconds=wall,cache_reset_seconds=reset,request_sha256=digest(json.dumps(payload,sort_keys=True)))
  append(O/'answers.jsonl',rec);seen[key]=rec
  save(O/'progress.json',dict(stage='answers',completed=len(seen),total=total,query_id=r['query_id'],last_method=r['method'],last_seconds=wall,updated_at=now()))
 api('/api/generate',dict(model=c['model'],keep_alive=0));logical=[]
 for r in rows:
  a=seen[r['query_id'],r['prompt_sha256']];x={k:v for k,v in r.items() if k!='prompt'}
  x.update(prediction=a['prediction'],em=a['em'],f1=a['f1'],generation_seconds=a['client_seconds'],measured_sum_seconds=r['preprocessing']['online_seconds']+a['client_seconds'],
    output_tokens=a['server'].get('eval_count'),shared_answer_method=a['method'],output_truncated=a['server'].get('done_reason')=='length')
  logical.append(x)
 save(O/'logical.json',logical)
if __name__=='__main__':main()
