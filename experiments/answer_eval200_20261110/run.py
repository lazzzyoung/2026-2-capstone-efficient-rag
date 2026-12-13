"""Local-only, resumable common 100-question answer evaluation. Every request resets the model cache."""
from pathlib import Path
import json,time,urllib.request,hashlib,sys,datetime
H=Path(__file__).parent;R=H.parents[1];O=H/'results'
sys.path[:0]=[str(R/'experiments/car'),str(R/'experiments/answer_pilot_20261029')]
from generate import answer_metrics
from tokenizer_local import load,render
from status import render_progress
BASE='http://127.0.0.1:11434'
def api(path,body=None):
 req=urllib.request.Request(BASE+path,data=None if body is None else json.dumps(body).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=900) as r:return json.load(r)
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2))
def main():
 cfg=json.loads((H/'protocol.json').read_text());reqs=[json.loads(l) for l in (O/'jobs.jsonl').open()];enc,digest=load();assert digest==cfg['model_blob_digest']
 options=dict(num_ctx=cfg['num_ctx'],num_predict=cfg['num_predict'],temperature=0,seed=cfg['seed'])
 model=cfg['model'];tags=api('/api/tags');tag=next(m for m in tags['models'] if m['name']==model)
 manifest={'version':api('/api/version'),'model_tag':tag,'started_at':datetime.datetime.now().astimezone().isoformat(),'context':cfg['num_ctx'],'options':options,'protocol_sha256':hashlib.sha256((H/'protocol.json').read_bytes()).hexdigest(),'requests_sha256':hashlib.sha256((O/'jobs.jsonl').read_bytes()).hexdigest()}
 if (O/'run_manifest.json').exists():
  prev=json.loads((O/'run_manifest.json').read_text());assert prev['model_tag']['digest']==tag['digest'];assert prev['protocol_sha256']==manifest['protocol_sha256'];assert prev['requests_sha256']==manifest['requests_sha256']
 else:save(O/'run_manifest.json',manifest)
 # Explicit known input validates local GGUF token count against the server.
 if not (O/'preflight.json').exists():
  api('/api/generate',dict(model=model,keep_alive=0))
  p=render('Reply with OK.');expected=1+len(enc.encode(p,allowed_special='all'));t=time.perf_counter()
  data=api('/api/generate',dict(model=model,prompt=p,raw=True,stream=False,keep_alive='5m',options=options));wall=time.perf_counter()-t
  data.pop('context',None);data.update(expected_prompt_tokens=expected,client_wall_seconds=wall,token_count_match=data.get('prompt_eval_count')==expected)
  save(O/'preflight.json',data);print('preflight',data['response'],data['prompt_eval_count'],'expected',expected,flush=True)
  if not data['token_count_match']:raise RuntimeError('Tokenizer parity failed; stop before study calls')
 assert json.loads((O/'preflight.json').read_text())['token_count_match'], 'Stored preflight failed'
 path=O/'answers.jsonl';old=[json.loads(l) for l in path.open()] if path.exists() else [];done={r['job_id'] for r in old}
 assert all(r.get('valid') for r in old), 'Invalid stored response requires audit before resume'
 for i,row in enumerate(reqs):
  payload=dict(model=model,prompt=row['prompt'],raw=True,stream=False,keep_alive='5m',options=options)
  request_sha=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
  if i in done:continue
  if (H/'STOP').exists():
   api('/api/generate',dict(model=model,keep_alive=0));raise SystemExit(75)
  print(f'START {i+1}/{len(reqs)} Q{row["query_id"]} {row["method"]} input={row["expected_prompt_tokens"]}',flush=True)
  t=time.perf_counter();unload=api('/api/generate',dict(model=model,keep_alive=0));reset_seconds=time.perf_counter()-t
  t=time.perf_counter();data=api('/api/generate',payload);wall=time.perf_counter()-t
  state=api('/api/ps');prediction=data.get('response','').strip();em,f1=answer_metrics(prediction,row['gold_answer'])
  context=data.pop('context',None)
  record={k:v for k,v in row.items() if k!='prompt'}
  record.update(job_id=i,output_truncated=data.get('done_reason')=='length',request_sha256=request_sha,prediction=prediction,em=em,f1=f1,token_count_match=data.get('prompt_eval_count')==row['expected_prompt_tokens'],client_wall_seconds=wall,cache_reset_seconds=reset_seconds,server=data,runtime_state=state,returned_context_length=None if context is None else len(context),valid=data.get('done') is True and data.get('prompt_eval_count')==row['expected_prompt_tokens'])
  with path.open('a') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n');f.flush()
  save(O/'progress.json',dict(done_jobs=i+1,total_jobs=len(reqs),last_query=row['query_id'],last_method=row['method'],last_seconds=wall,updated_at=datetime.datetime.now().astimezone().isoformat()))
  render_progress()
  print(f'DONE {i+1}/{len(reqs)} answer={prediction!r} EM={em} elapsed={wall:.1f}s tokens={data.get("prompt_eval_count")} match={record["token_count_match"]}',flush=True)
  if not record['valid']:
   api('/api/generate',dict(model=model,keep_alive=0));raise RuntimeError('Invalid response saved; no later requests run')
 api('/api/generate',dict(model=model,keep_alive=0))
 save(O/'completed.json',{'completed_at':datetime.datetime.now().astimezone().isoformat(),'requests':len(reqs),'generation_scope':'common 100-question evaluation','model_unloaded':True})
if __name__=='__main__':main()
