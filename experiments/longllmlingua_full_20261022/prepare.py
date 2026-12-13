from shared import *
import shutil,collections

def main():
 if (FULL/'protocol.json').exists():print('Frozen protocol already exists; not overwritten.');return
 qs,chunks,gold=load_data();old=json.loads((PILOT/'protocol.json').read_text())
 prior=json.loads((PROJECT/'experiments/tradeoff/results/timing.json').read_text())
 other=json.loads((PROJECT/'experiments/recomp_study/results/timing.json').read_text())
 timing_ids=[r['query_id'] for r in prior['rows']]
 assert timing_ids==[r['query_id'] for r in other['rows']] and len(timing_ids)==32
 ids=[q['query_id'] for q in qs];assert len(ids)==len(set(ids))==2189
 assert all(q['query_id'] in ids for q in prior['rows'])
 audit=json.loads((PILOT/'evaluation/consistency_audit.json').read_text());assert audit['status']=='passed'
 for rel,h in old['provenance'].items():assert sha(PROJECT/rel)==h
 sources=dict(old['provenance'])
 for rel in ['experiments/car_study/results/fixed_topk.npz','experiments/tradeoff/results/timing.json','experiments/recomp_study/results/timing.json','experiments/longllmlingua_study/evaluation/details.jsonl','experiments/longllmlingua_study/evaluation/summary.json','experiments/longllmlingua_study/protocol.json','experiments/longllmlingua_study/pilot/trace_audit.json','experiments/longllmlingua_study/pilot/variant_audit.json']:
  sources[rel]=sha(PROJECT/rel)
 model_hashes={p.name:sha(p) for p in (PILOT/'model').iterdir() if p.is_file()}
 code_paths=list(FULL.glob('*.py'))+[PILOT/n for n in ['common.py','traced.py','run_study.py']]
 codes={str(p.relative_to(PROJECT)):sha(p) for p in code_paths}
 reviewed=set(old['sampling']['evaluation_ids']+old['sampling']['development_ids'])
 p={'created_at':now(),'status':'frozen full-pool extension; exploratory, not a new untouched test set',
 'question_ids':ids,'question_type_counts':dict(collections.Counter(q['question_type'] for q in qs)),
 'reviewed_pilot_or_development_ids':sorted(reviewed),'new_to_compression_count':len(set(ids)-reviewed),
 'pilot_reuse_ids':old['sampling']['evaluation_ids'],'reuse':'96 pilot quality records after input/code/metric checks; pilot timings excluded from repeated timing analysis',
 'model':old['model'],'official':old['official'],'fixed':old['fixed'],
 'methods':[{'name':n,'rate':r,'context_budget':b} for n,r,b in METHODS],
 'change':'Only context_budget *2 -> +100 within each rate; no new tuning after pilot',
 'timing':{'query_ids':timing_ids,'repeats':3,'torch_threads':1,'numeric_threads':1,'implementation':'untouched official compressor; no evidence trace observer','summary':'per-question median of three runs; mean and p95 across 32 questions','included':'document scoring + coarse selection + token deletion','excluded':'model loading, retrieval, final prompt construction, evidence scoring, answer generation','fixed_prefix_batch':1000,'caveat':'same question IDs and thread policy as prior common timing, different run date; working Mac, not isolated server'},
 'quality_execution':{'threads':4,'total_pairs':len(ids)*4,'order':'query order as cached retrieval; rotate method order by query index','checkpoint':'append and fsync after each completed query-method pair'},
 'fixed_comparators':'Top1..40 reused from prior validated matrix; highlight 5/10/20/40 plus mean count floor/ceil/round and actual-token brackets',
 'hypothesis':old['hypotheses'],'metrics':old['metric_definitions'],
 'analysis':'paired changes, 2000 query-type-stratified bootstrap; no universal utility score; separate previous-review cohort and new compression cohort',
 'input_hashes':sources,'model_hashes':model_hashes,'code_hashes':codes}
 (FULL/'results').mkdir(exist_ok=True);writejson(FULL/'protocol.json',p)
 writejson(FULL/'results/status.json',{'state':'prepared','updated_at':now(),'timing_completed':0,'timing_total':384,'quality_completed':0,'quality_total':8756})
 shutil.copy2(PILOT/'requirements.lock.txt',FULL/'requirements.lock.txt')
 print(json.dumps({'queries':len(ids),'pairs':len(ids)*4,'reuse_pairs':96,'remaining_pairs':len(ids)*4-96,'timing_queries':len(timing_ids),'timing_calls':384,'new_to_compression_queries':len(set(ids)-reviewed)},ensure_ascii=False))
if __name__=='__main__':main()
