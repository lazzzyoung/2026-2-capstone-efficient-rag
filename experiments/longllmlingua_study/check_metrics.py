"""Cheap checks of fact-position scoring, using a local tokenizer and real data."""
from common import *
from run_study import trace_metrics
from types import SimpleNamespace
from transformers import AutoTokenizer
qs,cs,gold=load_data();q=qs[0];contexts=context_for(q,cs)
tok=AutoTokenizer.from_pretrained(str(ROOT/'model'),local_files_only=True)
original=q['query']+'\n\n'+'\n\n'.join(contexts)
ids=tok(original,add_special_tokens=False)['input_ids']
m=SimpleNamespace(tokenizer=tok,trace_original=original,trace_input_ids=ids,coarse_used=list(range(40)),trace_final=list(range(len(ids))))
full,detail=trace_metrics(m,q,contexts,cs,gold)
assert abs(full['mean_gold_exact_recall']-full['coarse_fact_recall'])<1e-9
assert abs(full['gold_token_coverage']-full['coarse_fact_recall'])<1e-9
m.trace_final=[]
empty,_=trace_metrics(m,q,contexts,cs,gold)
assert empty['mean_gold_exact_recall']==empty['gold_token_coverage']==empty['all_gold_exact']==0
# Keep the question only: words repeated in the query must not count as evidence.
q_end=len(q['query']);offsets=tok(original,add_special_tokens=False,return_offsets_mapping=True)['offset_mapping']
m.trace_final=[i for i,(a,b) in enumerate(offsets) if b<=q_end]
question_only,_=trace_metrics(m,q,contexts,cs,gold)
assert question_only['mean_gold_exact_recall']==question_only['gold_token_coverage']==0
# Attribution excludes identical text from a different source title.
wrong=json.loads(json.dumps(gold));wrong[q['query_id']]['evidence_list']=[dict(f, title='NONMATCHING_SOURCE') for f in wrong[q['query_id']]['evidence_list']]
m.trace_final=list(range(len(ids)))
wrong_source,_=trace_metrics(m,q,contexts,cs,wrong)
assert wrong_source['mean_gold_exact_recall']==wrong_source['gold_token_coverage']==0
protocol=json.loads((ROOT/'protocol.json').read_text())
eval_qs=[x for x in qs if x['query_id'] in protocol['sampling']['evaluation_ids']]
max_rank=max(len(tok(d+x['query']+' We can get the answer to this question in the given documents.',add_special_tokens=False)['input_ids']) for x in eval_qs for d in context_for(x,cs))
assert max_rank<1024
full_pool_checked=0
if '--all-evaluation' in sys.argv:
 for query in eval_qs:
  texts=context_for(query,cs);original=query['query']+'\n\n'+'\n\n'.join(texts)
  ids=tok(original,add_special_tokens=False)['input_ids']
  probe=SimpleNamespace(tokenizer=tok,trace_original=original,trace_input_ids=ids,coarse_used=list(range(40)),trace_final=list(range(len(ids))))
  full,_=trace_metrics(probe,query,texts,cs,gold)
  assert abs(full['mean_gold_exact_recall']-full['coarse_fact_recall'])<1e-9,query['query_id']
  assert full['all_gold_exact']==query['top40_all_evidence'],query['query_id']
  assert abs(full['gold_token_coverage']-full['coarse_fact_recall'])<1e-9,query['query_id']
  full_pool_checked+=1
checks=dict(full_pool_checked=full_pool_checked,max_exact_ranking_input_tokens=max_rank,status='passed',full_text_matches_retrieval_upper_bound=True,empty_output_zero=True,question_words_not_evidence=True,wrong_source_zero=True)
(ROOT/'pilot/metric_checks.json').write_text(json.dumps(checks,indent=2));print(checks)
