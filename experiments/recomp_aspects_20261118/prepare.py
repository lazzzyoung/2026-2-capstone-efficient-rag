"""Freeze sampling and rules BEFORE any new answers; audit historical200 separately."""
from common import *
import random, collections

def main():
    assert not (H/'protocol.json').exists(), 'Protocol exists; refuse resampling.'
    prior=read(E/'answer_eval200_20261110/protocol.json')
    excluded=set(prior['query_ids']+prior['sampling']['previous100']+prior['sampling']['excluded_development'])
    qs=lines(E/'car/results/multihop_top40/retrievals.jsonl')
    rng=random.Random(20261118);dev=[];test=[]
    for typ,n in [('comparison_query',34),('inference_query',33),('temporal_query',33)]:
        pool=sorted(q['query_id'] for q in qs if q['query_id'] not in excluded and q['question_type']==typ)
        rng.shuffle(pool);dev.extend(pool[:10]);test.extend(pool[10:10+n])
    dev.sort();test.sort();assert len(dev)==30 and len(test)==100 and not set(dev)&set(test)
    assert not (set(dev)|set(test))&excluded
    manifest=read(E/'answer_eval200_20261110/results/run_manifest.json')
    sources=[E/'car/results/multihop_top40/retrievals.jsonl',E/'recomp/cache/sentences.jsonl',
      E/'recomp/cache/sentence_embeddings.npy',E/'recomp/results/rankings.jsonl',E/'recomp_study/results/details.jsonl']
    protocol=dict(created_at=now(),study='RECOMP information-requirement selection; prospective question-ID split',
      model=prior['model'],model_blob_digest=prior['model_blob_digest'],model_tag_digest=manifest['model_tag']['digest'],
      expected_ollama_version=manifest['version'],dev_ids=dev,test_ids=test,excluded_ids=sorted(excluded),seed=20261118,
      hypotheses={'B':'Question-only information requirements improve selection vs whole-question scoring.',
      'C':'Penalizing repeated allocation to the same estimated requirement improves selection beyond B.'},
      methods={'A':'Historical exact-source dedup RECOMP, o200k prompt budget5746; parity with stored sentence IDs.',
       'B':'0.5 original score percentile + 0.5 max requirement percentile; choose prefix under A actual Llama token cap.',
       'C':'0.5 original percentile + 0.5 max(requirement percentile/sqrt(1+assigned count)); greedily allocate and update; prefix under A cap.'},
      serialization='All A/B/C selected sentences sorted by original full-question raw score; same title format. Selection membership changes; absolute positions can still change.',
      decompose='Local llama3.2, question only, 2-4 self-contained information requests, max256 output; parse/length failures fall back to original question; no retries.',
      selector_input='Question, generated requirements, frozen candidate sentences/vectors only. No answer, gold facts, or question-type label.',
      budget='B/C actual wrapped Llama prompt tokens <= per-question A actual tokens. Whole-sentence underfill reported; sentence counts are not chunks.',
      development_choice='Select B or C by dev EM, then F1, then lower mean online preprocessing time, then B. Freeze choice before test answers. Test best modification even if dev result is negative; report that fact.',
      generation=dict(num_ctx=16384,num_predict=64,temperature=0,seed=20261029,repeats=1,cache='unload before each unique prompt; byte-identical prompts within a question share answer'),
      fixed_controls='Test fixed5,10,20,40 plus floor/ceil fixed-k means bracketing A and chosen modification actual tokens. All fixed1..40 token/evidence trend.',
      primary='Paired heldout100 EM difference vs A, type-stratified bootstrap95%; F1 and quality/cost reported separately. No universal quality-cost score.',
      timing='Fresh per-query decomposition + encoding + scoring + selection + packing; answer generation recorded separately; selector model loading reported separately; frozen retrieval and offline sentence vectors excluded, not zero.',
      scope_limits=['Historical200 diagnostic only; dev/test disjoint query IDs, not topic/article-disjoint.',
       'Corpus selection/evidence results previously inspected; new answer holdout is not a pristine corpus holdout.',
       'No model training, new retrieval, LongLLMLingua combination, or rule tuning on heldout answers.',
       'Three-billion-parameter quantized model; a single deterministic-config generation does not measure repeat variability.',
       'Assigned requirement balance is a heuristic, not semantic proof of evidence coverage.'],
      source_sha256={str(p.relative_to(R)):sha(p) for p in sources})
    save(H/'protocol.json',protocol)
    old=[]
    for folder in ['answer_eval100_20261103','answer_eval200_20261110']:
        old+=lines(E/folder/'results/logical_results.jsonl')
    by={(x['query_id'],x['method']):x for x in old};gold=read(E/'car/multihop_data/MultiHopRAG.json')
    historical=sorted(set(prior['query_ids']+prior['sampling']['previous100']));rows=[]
    for qid in historical:
        a=by[qid,'recomp_dedup5746'];t=by[qid,'top40'];lost=[i for i,(x,y) in enumerate(zip(t['evidence_kept'],a['evidence_kept'])) if x and not y]
        stage='retrieval_missing' if not t['all_evidence'] else ('selection_missing' if not a['all_evidence'] else 'all_gold_retained')
        rows.append(dict(query_id=qid,question=a['question'],question_type=a['question_type'],prediction=a['prediction'],gold_answer=a['gold_answer'],em=a['em'],
          stage=stage,top40_all=t['all_evidence'],selected_all=a['all_evidence'],lost_after_selection=lost,
          missing_facts=[gold[qid]['evidence_list'][i] for i in lost]))
    counts={s:dict(n=sum(x['stage']==s for x in rows),wrong=sum(x['stage']==s and x['em']==0 for x in rows)) for s in sorted({x['stage'] for x in rows})}
    examples=[]
    for typ in ['comparison_query','inference_query','temporal_query']:
        matches=[x for x in rows if x['question_type']==typ and x['stage']=='selection_missing' and not x['em']]
        examples+=matches[:1]
    examples += [x for x in rows if x['stage']=='all_gold_retained' and not x['em']][:2]
    save(O/'historical_audit.json',dict(n=200,counts=counts,any_retrieved_fact_lost=sum(bool(x['lost_after_selection']) for x in rows),examples=examples,rows=rows,
      interpretation='Exact gold retention is a diagnostic proxy. Categories are not proven causes of wrong answers; retrieved-missing questions may also lose facts during selection.'))
    print(json.dumps(dict(dev30=dev,test100=test,audit=counts),ensure_ascii=False))

if __name__=='__main__':main()
