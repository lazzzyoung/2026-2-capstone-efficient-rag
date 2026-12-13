from common import *
import random
def main():
 assert not (H/'protocol.json').exists(),'Do not resample an existing protocol'
 prior=read(E/'recomp_aspects_20261118/protocol.json')
 excluded=set(prior['excluded_ids']+prior['dev_ids']+prior['test_ids'])
 qs,_=dataset();rng=random.Random(20261124);test=[]
 for typ,n in [('comparison_query',34),('inference_query',33),('temporal_query',33)]:
  pool=sorted(i for i,q in qs.items() if i not in excluded and q['question_type']==typ);rng.shuffle(pool);test.extend(pool[:n])
 assert len(set(test))==100 and not set(test)&excluded
 dev=prior['dev_ids'];smoke=[next(i for i in dev if qs[i]['question_type']==t) for t in ['comparison_query','inference_query','temporal_query']]
 c={k:prior[k] for k in ['model','model_blob_digest','model_tag_digest','expected_ollama_version']}
 c.update(created_at=now(),seed=20261124,dev_ids=dev,test_ids=sorted(test),smoke_ids=smoke,excluded_test_ids=sorted(excluded),
  study='Question-requirement evidence gate, frozen Top10 -> Top20 -> Top40; custom policy, not official Adaptive-RAG',
  hypothesis='Expand only when source-backed requirements are missing; test answer quality and total online cost jointly.',
  route=[10,20,40],gate='Question-only 2-4 requirements; at10/20 require every item supported with at least one verified exact source quote and sufficient=true. Invalid/truncated output expands conservatively. Top40 is terminal; unchanged final answer prompt may abstain.',
  max_tokens=dict(requirements=256,gate=768,answer=64),
  final_answer='Identical existing direct-answer prompt. Verified quotes are NOT supplied to final answer, isolating prefix choice. Byte-identical prefix answer calls shared with fixed baseline and charged to each logical method.',
  controls='Fixed5/10/20/40 plus floor/ceil/nearest mean final k, actual final-token bracketing k, and cumulative-input bracketing k if within1..40. All fixed1..40 token/evidence trends. Baselines freshly generated.',
  sampling='Existing dev30 reused. New test100 excludes all previous200, olddev4, previous dev30 and test100. Query-ID disjoint, not article/topic-disjoint. Corpus-level evidence statistics previously seen.',
  freeze='No EM-based threshold tuning. After smoke and dev, freeze code and rule before test. Operational gate: >=80% valid dev requirement parses, >=70% valid gate parses; failures stop for diagnosis, no silent continue.',
  timing='Cold-model call wall time including model loading; cache-reset overhead separately recorded. Route prep includes requirements+all visited10/20 gates+packing/validation. Logical sum with identical final-answer call, not a single fresh end-to-end trace. Frozen retrieval/offline indexing excluded, not zero.',
  limits=['Source substring validation does not prove relevance, complete condition coverage, or truth.','Requirement generation may omit or alter question conditions.','Top40 terminal does not guarantee sufficient evidence.','One generation per prompt; no repeat variability estimate.','Model default runtime backend retained; record /api/ps rather than assume CPU/GPU.'],
  source_sha256={str(p.relative_to(R)):sha(p) for p in [E/'car/results/multihop_top40/retrievals.jsonl',E/'car/multihop_data/cache/chunks.jsonl',E/'car/run.py',E/'car/generate.py',E/'answer_pilot_20261029/tokenizer_local.py']})
 save(H/'protocol.json',c);save(O/'progress.json',dict(stage='prepared',updated_at=now()))
 print(json.dumps(dict(dev=len(dev),test=len(test),smoke=smoke),ensure_ascii=False))
if __name__=='__main__':main()
