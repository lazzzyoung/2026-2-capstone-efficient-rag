from core import *

def main():
 assert not (H/'protocol.json').exists(),'Refuse to replace a frozen protocol'
 O.mkdir(parents=True,exist_ok=True)
 p=old.cfg();excluded=set(p['excluded_ids']+p['test_ids']+p['pilot_ids'])
 qs,*_=inputs();rng=random.Random(20261128);blocks=[[],[]]
 for typ,counts in [('comparison_query',[34,33]),('inference_query',[33,34]),('temporal_query',[33,33])]:
  pool=sorted(i for i,q in qs.items() if i not in excluded and q['question_type']==typ);rng.shuffle(pool);offset=0
  for block,n in zip(blocks,counts):block.extend(pool[offset:offset+n]);offset+=n
 ids=[i for b in blocks for i in b]
 assert len(ids)==len(set(ids))==200 and not set(ids)&excluded
 config={k:p[k] for k in ['model','model_blob_digest','model_tag_digest','expected_ollama_version']}
 config.update(created_at=now(),seed=20261128,dev_ids=p['pilot_ids'],test_blocks=[sorted(b) for b in blocks],test_ids=ids,excluded_ids=sorted(excluded),
  sampling='Old inspected pilot30 becomes development only. Fresh200 (two prespecified blocks100); exclude all564 previous question IDs. Not topic/article-disjoint. No stopping or retuning based on block1.',
  development_methods=DEV,simple_candidates=SIMPLE,new_candidates=NEW,
  selection='Within each family choose maximum dev EM, then F1, then lower mean output tokens, then method name. Always carry citation10 reference and best simple and best new even if development change is negative. Choices fixed before evaluation; no test-driven adaptation.',
  evaluation_methods='fixed5/10/20/40, citation10, chosen simple, chosen new; fixed lower/upper mean input-token brackets computed without answers, include k10 as count match. One fresh generation per query/method. Same input specs can share calls only if exactly identical; current methods all separate.',
  primary_contrasts=['citation10 vs top10','selected simple vs top10','selected new vs citation10'],
  uncertainty='Question-paired, type-stratified bootstrap4000. Exact McNemar p and Holm-adjusted p over three primary contrasts. Query/article dependencies and one model/seed limit generalization. Block1 interim is descriptive only; final inference on200.',
  ablations='Top10 unmodified vs same prompt max640; numbering only; answer-only JSON only; numbering+JSON; task-aware answer-only JSON. Citation bundle changes instructions, numbering, schema and limit together. Ablations do not alone prove semantic faithfulness.',
  methods={'citation_meta10':'Same citation prompt and ten chunks plus source and publication timestamp from corpus.json, with note distinguishing publication/event date. No gold metadata.',
   'citation_rrf10':'Offline BM25 statistics over6464 corpus chunks, lowercase alphanumeric tokens, no stopword removal, k1=1.2,b=.75. Within frozen40 fuse original rank and lexical rank with equal RRF weights, constant60; ties original rank. Select10 and preserve all their original characters. No new retrieval.',
   'facts_first10':'Same numbered10, same citation instructions plus evidence/missing first instruction and JSON key order evidence,missing,answer. Single call max640; compare to answer-first citation10.'},
  timing='One isolated call, model unload between calls; client request includes model load and input processing and generation. Add measured local selection/packing/parsing. Reset management separate. Corpus indexing startup separately measured, original retrieval and existing sentence segmentation not newly timed. Common sleep exclusions across all methods per block and final200; quality retains every question.',
  no_gold='Answer and gold_fact_chunk_options used after generation for scoring only. Inputs sourced from frozen retrieval chunks and original corpus metadata.',
  generation=dict(temperature=0,seed=20261029,num_ctx=16384,short_limit=64,citation_limit=640),
  limits=['Development already inspected; no confirmatory inference from30.','Semantic citation support needs case audit; valid IDs alone insufficient.','Unknown suppression or yes/no bias can increase EM without grounding.','200 questions from same corpus do not establish broad generalization.'],
  bibliography=[
   dict(url='https://data-scientist-jeong.tistory.com/55',role='User-supplied discovery source; technical claims checked against primary sources'),
   dict(url='https://arxiv.org/html/2312.10997v5',role='Metadata, query optimization, context curation and generation taxonomy'),
   dict(url='https://aclanthology.org/2023.emnlp-main.398/',role='Separate answer correctness and citation quality; not an ALCE reproduction'),
   dict(url='https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf',role='Equal rank fusion constant60; independently implemented'),
   dict(url='https://www.anthropic.com/research/contextual-retrieval',role='Lexical matching and contextual information motivate candidate; not full contextual retrieval reproduction'),
   dict(url='https://arxiv.org/abs/2307.03172',role='Context location can affect usage; does not establish mechanism of our results')])
 save(H/'protocol.json',config)
 save(O/'progress.json',dict(stage='prepared',updated_at=now()))
 print(json.dumps(dict(development=30,fresh_evaluation=200,excluded=len(excluded)),ensure_ascii=False))
if __name__=='__main__':main()
