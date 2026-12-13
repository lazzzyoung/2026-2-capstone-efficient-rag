"""Validate all logical results and summarize paired quality/cost without a utility score."""
from pathlib import Path
import json,statistics,hashlib,sys
import numpy as np
H=Path(__file__).parent;R=H.parents[1];O=H/'results'
read=lambda p:[json.loads(l) for l in Path(p).open()]
write=lambda p,x:Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2))
def main():
 cfg=json.loads((H/'protocol.json').read_text());requests=read(O/'requests.jsonl');jobs=read(O/'jobs.jsonl');answers=read(O/'answers.jsonl');run=json.loads((O/'run_manifest.json').read_text())
 assert (O/'completed.json').exists() and len(answers)==len(jobs)==cfg['distinct_generation_requests']
 assert len({r['job_id'] for r in answers})==len(jobs);byjob={r['job_id']:r for r in answers}
 assert all(r['valid'] and r['token_count_match'] and r['server'].get('prompt_eval_cached_count')==0 for r in answers)
 assert all(r['runtime_state']['models'][0]['digest']==run['model_tag']['digest'] and r['runtime_state']['models'][0]['context_length']==cfg['num_ctx'] for r in answers)
 assert run['protocol_sha256']==hashlib.sha256((H/'protocol.json').read_bytes()).hexdigest()
 assert run['requests_sha256']==hashlib.sha256((O/'jobs.jsonl').read_bytes()).hexdigest()
 for rel,digest in cfg['source_sha256'].items():assert hashlib.sha256((R/rel).read_bytes()).hexdigest()==digest,rel
 timing_anomalies=[]
 for a in answers:
  srv=a['server'];parts=sum(srv[k] for k in ['load_duration','prompt_eval_duration','eval_duration'])/1e9;wall=a['client_wall_seconds']
  if abs(parts-wall)>max(1.,wall*.05):timing_anomalies.append({'job_id':a['job_id'],'query_id':a['query_id'],'method':a['method'],'client_timer_seconds':wall,'server_parts_seconds':parts})
 excluded_time_ids={a['query_id'] for a in timing_anomalies}
 pre=read(O/'preprocessing.jsonl')+read(O/'preprocessing_long.jsonl');byp={(r['query_id'],r['method']):r for r in pre};assert len(pre)==len(byp)==len(requests)
 assert all(p['prompt_parity'] for p in pre);rows=[]
 for req in requests:
  a=byjob[req['generation_job']];assert a['prompt_sha256']==req['prompt_sha256'] and a['query_id']==req['query_id']
  p=byp[req['query_id'],req['method']];server=a['server'];row={k:v for k,v in req.items() if k!='prompt'}
  row.update(prediction=a['prediction'],em=a['em'],f1=a['f1'],output_truncated=a['output_truncated'],shared_answer=len(a['alias_methods'])>1,shared_with=a['alias_methods'],generation_job=a['job_id'],input_tokens=server['prompt_eval_count'],output_tokens=server['eval_count'],preprocess_seconds=p['online_preprocess_ms']/1000,selector_seconds=p['selection_ms']/1000,packing_seconds=p['final_prompt_ms']/1000,client_generation_seconds=a['client_wall_seconds'],model_load_seconds=server['load_duration']/1e9,prefill_seconds=server['prompt_eval_duration']/1e9,decode_seconds=server['eval_duration']/1e9,measured_sum_seconds=p['online_preprocess_ms']/1000+a['client_wall_seconds'])
  assert row['input_tokens']==req['expected_prompt_tokens'];rows.append(row)
 (O/'logical_results.jsonl').write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in rows)+'\n')
 ids=cfg['query_ids'];n=len(ids);by={(r['query_id'],r['method']):r for r in rows};types={q:by[q,'top40']['question_type'] for q in ids}
 rng=np.random.default_rng(20261029);strata=[np.array([i for i,q in enumerate(ids) if types[q]==t]) for t in sorted(set(types.values()))]
 samples=np.concatenate([rng.choice(ix,(10000,len(ix)),replace=True) for ix in strata],axis=1)
 metrics=['em','f1','input_tokens','output_tokens','all_evidence','fact_recall','preprocess_seconds','selector_seconds','packing_seconds','client_generation_seconds','model_load_seconds','prefill_seconds','decode_seconds','measured_sum_seconds']
 summary={}
 for method in cfg['methods']:
  group=[by[q,method] for q in ids];s={'n':n,'exact_answers':sum(r['em'] for r in group),'all_gold_questions':sum(r['all_evidence'] for r in group),'truncated_outputs':sum(r['output_truncated'] for r in group),'shared_answer_questions':sum(r['shared_answer'] for r in group)}
  for metric in metrics:
   v=np.array([r[metric] for r in group],dtype=float);boot=v[samples].mean(axis=1);s[metric]={'mean':float(v.mean()),'p95':float(np.percentile(v,95)),'bootstrap_mean_ci95':[float(x) for x in np.percentile(boot,[2.5,97.5])]}
  for count in ['chunk_count','sentence_count','coarse_chunk_count']:
   if all(count in r for r in group):s[count]={'mean':float(np.mean([r[count] for r in group])),'min':min(r[count] for r in group),'max':max(r[count] for r in group)}
  s['by_question_type']={t:{'n':sum(types[r['query_id']]==t for r in group),'em':statistics.mean(r['em'] for r in group if types[r['query_id']]==t),'f1':statistics.mean(r['f1'] for r in group if types[r['query_id']]==t)} for t in sorted(set(types.values()))}
  s['by_retrieval_coverage']={}
  for complete in [True,False]:
   subset=[r for r in group if bool(by[r['query_id'],'top40']['all_evidence'])==complete]
   s['by_retrieval_coverage']['complete' if complete else 'incomplete']={'n':len(subset),'exact_answers':sum(r['em'] for r in subset),'f1':statistics.mean(r['f1'] for r in subset)}
  summary[method]=s
 timing_common={}
 time_keys=[k for k in metrics if k.endswith('_seconds')]
 for method in cfg['methods']:
  group=[by[q,method] for q in ids if q not in excluded_time_ids]
  timing_common[method]={'n':len(group)}
  for key in time_keys:
   v=[r[key] for r in group];timing_common[method][key]={'mean':float(np.mean(v)),'p95':float(np.percentile(v,95))}
 paired={}
 for method,c in cfg['comparators'].items():
  controls=sorted(set([40,c['token_lower_k'],c['token_upper_k']]+c.get('count_floor_ceil_k',[])));pairs={}
  for k in controls:
   base=f'top{k}';pair={}
   for metric in ['em','f1','input_tokens','all_evidence','fact_recall','preprocess_seconds','client_generation_seconds','measured_sum_seconds']:
    v=np.array([by[q,method][metric]-by[q,base][metric] for q in ids],float);ci=np.percentile(v[samples].mean(axis=1),[2.5,97.5]);pair[metric]={'mean_difference':float(v.mean()),'ci95':[float(x) for x in ci]}
   pair['matched_timing_n']=n-len(excluded_time_ids)
   pair['matched_time_sum_difference']=timing_common[method]['measured_sum_seconds']['mean']-timing_common[base]['measured_sum_seconds']['mean']
   pair['em_wins']=[q for q in ids if by[q,method]['em']>by[q,base]['em']];pair['em_losses']=[q for q in ids if by[q,method]['em']<by[q,base]['em']]
   pair['gold_wins']=[q for q in ids if by[q,method]['all_evidence']>by[q,base]['all_evidence']];pair['gold_losses']=[q for q in ids if by[q,method]['all_evidence']<by[q,base]['all_evidence']]
   pair['identical_prompt_questions']=[q for q in ids if by[q,method]['prompt_sha256']==by[q,base]['prompt_sha256']]
   pair['token_saving_fraction']=1-summary[method]['input_tokens']['mean']/summary[base]['input_tokens']['mean'];pairs[base]=pair
  paired[method]=pairs
 result={'scope':'Exploratory shared 24-question local answer evaluation; frozen inputs; no repeated retrieval','questions':n,'logical_results':len(rows),'generation_calls':len(answers),'methods':summary,'paired_comparisons':paired,'all_inputs_untruncated':True,'all_prompt_caches_empty':True,'sample':'8 comparison, 8 inference, 8 temporal; selection/compression outputs previously reviewed','uncertainty':cfg['uncertainty'],'timing':'one warm preprocessing execution and one cold-model answer request per unique prompt; separate periods, component sum excludes retrieval','model':run['model_tag'],'version':run['version']}
 result['timing_anomalies']=timing_anomalies;result['timing_excluded_question_ids']=sorted(excluded_time_ids);result['timing_common']=timing_common;result['timing_note']='6 server component timing inconsistencies in 2 questions; primary timing comparison excludes both questions for every method. Quality retains all 24. Original records unmodified. Cause not established.'
 write(O/'summary.json',result)
 validation={'logical_results':len(rows),'unique_generation_calls':len(answers),'complete_questions':n,'source_hashes_match':True,'token_parity_all':True,'cache_empty_all':True,'selection_and_compression_parity_all':True,'preprocessing_records':len(pre),'truncated_outputs':sum(r['output_truncated'] for r in answers),'shared_results':len(rows)-len(answers),'timing_anomaly_calls':len(timing_anomalies),'timing_excluded_question_ids':sorted(excluded_time_ids),'matched_timing_questions':n-len(excluded_time_ids),'script_hashes':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in H.glob('*.py')}};write(O/'validation.json',validation)
 print(json.dumps({m:{'EM':v['exact_answers'],'F1':round(v['f1']['mean']*100,2),'input':round(v['input_tokens']['mean'],1),'pre_s':round(v['preprocess_seconds']['mean'],3),'call_s':round(v['client_generation_seconds']['mean'],2),'sum_s':round(v['measured_sum_seconds']['mean'],2)} for m,v in summary.items()},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
