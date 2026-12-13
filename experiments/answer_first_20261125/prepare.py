from common import *
import random
def main():
 assert not (H/'protocol.json').exists(),'Do not overwrite a frozen sample'
 old=read(E/'adaptive_prefix_20261124/protocol.json');excluded=set(old['excluded_test_ids']+old['dev_ids']+old['test_ids'])
 qs,chunks=dataset();rng=random.Random(20261125);test=[];pilot=[]
 for typ,n in [('comparison_query',34),('inference_query',33),('temporal_query',33)]:
  pool=sorted(i for i,q in qs.items() if i not in excluded and q['question_type']==typ);rng.shuffle(pool)
  test.extend(pool[:n]);pilot.extend(pool[n:n+10])
 assert len(set(test))==100 and len(set(pilot))==30 and not set(test)&set(pilot) and not (set(test)|set(pilot))&excluded
 c={k:old[k] for k in ['model','model_blob_digest','model_tag_digest','expected_ollama_version']}
 sources=[E/'car/results/multihop_top40/retrievals.jsonl',E/'car/multihop_data/cache/chunks.jsonl',E/'car/run.py',E/'car/generate.py',E/'answer_pilot_20261029/tokenizer_local.py',E/'recomp/cache/sentences.jsonl',E/'recomp/cache/chunks.json']
 c.update(created_at=now(),study='Prespecified answer-first expansion and separate sentence-ID pilot',seed=20261125,test_ids=sorted(test),pilot_ids=sorted(pilot),excluded_ids=sorted(excluded),
  sampling='New test100 comparison34/inference33/temporal33; disjoint new pilot30=10/type. Exclude prior200, initialdev4, priorRECOMP dev30/test100, prior adaptive test100. Query-ID disjoint, not source/topic disjoint; corpus retention statistics previously observed.',
  hypotheses={'u1040':'An explicit unknown answer is a cheaper expansion signal than a separate evidence gate.','u102040':'An intermediate20-prefix can recover answers before40; additional cost may exceed benefit.','citation_pilot':'Generating answer and source sentence IDs in one call may detect non-unknown errors without a separate requirement decomposition call.'},
  routing={'u1040':[10,40],'u102040':[10,20,40]},
  unknown_rule='Full-string case-insensitive unknown with surrounding whitespace and terminal periods/exclamation only. Truncation or other refusal text does NOT silently trigger expansion; flag and report separately.',
  citations='All Top10 original characters retained; insert stable sentence IDs using existing offline sentence boundaries. One schema-constrained call, answer +2-4 evidence conditions/IDs +missing list. Gate requires non-unknown answer, valid untruncated JSON, empty missing, and >=1 valid body sentence ID for every condition. Semantic entailment is not guaranteed.',
  pilot_controls=['citation10 (structured answer, no expansion)','citation_unknown40 (expand only unknown/invalid output)','citation_gap40 (expand unknown/invalid/missing/invalid IDs)','u1040','u102040','fixed5/10/20/40 and matched fixed k'],
  generation=dict(num_ctx=16384,temperature=0,seed=20261029,answer_limit=64,citation_limit=640,repeats=1,reset='Unload before every unique call. Record reset separately.'),
  evaluation='New inference for all sampled questions. Within-question identical direct-answer prompts shared between policies/fixed controls. Prespecified routing evaluated on those fresh calls; cumulative tokens/time charged to every visited step. Logical component sum, not independently measured continuous service latency.',
  controls='Fixed5/10/20/40 + floor/ceil/nearest mean FINAL chunk count for each policy + final-prompt-token and cumulative-input-token brackets within1..40. All fixed1..40 evidence/token trends. Controls determined from routes and token sizes, not EM.',
  stop='Checkpoint every call; STOP file checked before next call. Operational failure stops, no silent retry/tuning on test or pilot results.',
  timing='Store wall epoch and monotonic intervals, server durations, loading, prep, outputs. Suspected sleep queries excluded across all methods from comparative timing; quality stays on full sample. Frozen retrieval, offline splitting/indexing excluded, not zero.',
  limits=['Unknown can miss confidently wrong answers.','Citation IDs prove location, not relevance or complete condition coverage.','Pilot is exploratory; requires independent confirmation before effectiveness claim.','One model and one generation per prompt.','Top40 terminal may still have missing evidence.'],
  source_sha256={str(p.relative_to(R)):sha(p) for p in sources})
 save(H/'protocol.json',c);save(O/'progress.json',dict(stage='prepared',updated_at=now()))
 print(json.dumps(dict(test=len(test),pilot=len(pilot),excluded=len(excluded)),ensure_ascii=False))
if __name__=='__main__':main()
