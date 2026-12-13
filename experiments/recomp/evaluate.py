import sys,json,csv,time,statistics,collections
import numpy as np,torch,tiktoken
from transformers import AutoModel,AutoTokenizer
from threadpoolctl import threadpool_limits
from common import *
from selector import encode,rank,budget_prefix
sys.path.insert(0,str(CAR));from run import prompt

def main():
 torch.set_num_threads(4);torch.set_num_interop_threads(1)
 threadpool_limits(1,user_api='blas')
 cache=ROOT/'cache';out=ROOT/'results';out.mkdir(exist_ok=True)
 manifest=json.loads((cache/'manifest.json').read_text())
 assert manifest['retrievals_sha256']==sha(CAR/'results/multihop_top40/retrievals.jsonl')
 queries=readlines(CAR/'results/multihop_top40/retrievals.jsonl')
 gold=json.loads((CAR/'multihop_data/MultiHopRAG.json').read_text())
 sentences=readlines(cache/'sentences.jsonl');chunks={int(k):v for k,v in json.loads((cache/'chunks.json').read_text()).items()};vectors=np.load(cache/'sentence_embeddings.npy',mmap_mode='r')
 baseline=list(csv.DictReader((ROOT.parent/'taak/results/full/per_query.csv').open()))
 bybaseline={(int(r['query_id']),r['method']):r for r in baseline}
 enc=tiktoken.get_encoding('o200k_base')
 tokenizer=AutoTokenizer.from_pretrained(str(MODEL),local_files_only=True);model=AutoModel.from_pretrained(str(MODEL),local_files_only=True).eval()
 encode(['warm up query'],model,tokenizer)
 rows=[];details=[];start=time.perf_counter();ceilings=[]
 with (out/'rankings.jsonl').open('w') as log:
  for qi,q in enumerate(queries):
   qid=q['query_id'];evidence=gold[qid]['evidence_list']
   candidates=[sentences[sid] for c in q['top40'] for sid in chunks[c['chunk_id']]['sentence_ids']]
   t=time.perf_counter();qv=encode([q['query']],model,tokenizer)[0];ranked,scores=rank(qv,candidates,vectors);rank_ms=(time.perf_counter()-t)*1000
   def tokens(ss):return len(enc.encode(prompt(q['query'],[(s['title'],s['text']) for s in ss])))
   ceiling=evidence_metrics(evidence,candidates,chunks)
   old=bybaseline[qid,'top40']
   assert ceiling['all_evidence']==int(old['all_evidence']),(qid,'all',ceiling,old)
   assert abs(ceiling['fact_recall']-float(old['fact_recall']))<1e-10,(qid,'fact',ceiling,old)
   ceilings.append(ceiling['all_evidence'])
   methods={f'recomp_s{k}':k for k in (2,4,8,16)}
   query_detail=dict(query_id=qid,question=q['query'],question_type=q['question_type'],answer=q['answer'],evidence=evidence,candidate_sentences=len(candidates),top40_kept=ceiling['kept'],methods={})
   for method,k in list(methods.items())+[('recomp_budget2905',2905),('recomp_budget5746',5746)]:
    t=time.perf_counter();selected=budget_prefix(ranked,k,tokens) if 'budget' in method else ranked[:k];packing_ms=(time.perf_counter()-t)*1000
    metrics=evidence_metrics(evidence,selected,chunks)
    row=dict(query_id=qid,question_type=q['question_type'],method=method,sentences=len(selected),chunks=len({s['chunk_id'] for s in selected}),documents=len({s['doc_id'] for s in selected}),unique_texts=len({s['text'] for s in selected}),prompt_tokens=tokens(selected),rank_ms=rank_ms,packing_ms=packing_ms,selection_ms=rank_ms+packing_ms,top40_all_evidence=ceiling['all_evidence'],selection_failure=int(ceiling['all_evidence'] and not metrics['all_evidence']),fact_recall=metrics['fact_recall'],all_evidence=metrics['all_evidence'])
    rows.append(row);query_detail['methods'][method]=dict(sids=[s['sid'] for s in selected],kept=metrics['kept'],**row)
   details.append(query_detail)
   log.write(json.dumps(dict(query_id=qid,sids=[s['sid'] for s in ranked],scores=scores.tolist(),rank_ms=rank_ms))+'\n');log.flush()
   if qi%100==0:print(f'queries {qi+1}/{len(queries)} elapsed {time.perf_counter()-start:.1f}s',flush=True)
 with (out/'per_query.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 (out/'details.jsonl').write_text('\n'.join(json.dumps(d,ensure_ascii=False) for d in details)+'\n')
 summary=dict(n=len(queries),candidate_ceiling_matches_every_query=True,top40_all_evidence_count=sum(ceilings),methods={},baseline_source='../taak/results/full/summary.json',run_seconds=time.perf_counter()-start,manifest=manifest)
 for method in sorted({r['method'] for r in rows}):
  rs=[r for r in rows if r['method']==method]
  m={k:statistics.mean(r[k] for r in rs) for k in ['sentences','chunks','documents','unique_texts','prompt_tokens','rank_ms','packing_ms','selection_ms','fact_recall','all_evidence']}
  m.update(all_evidence_count=sum(r['all_evidence'] for r in rs),selection_failures=sum(r['selection_failure'] for r in rs),selection_ms_p95=float(np.percentile([r['selection_ms'] for r in rs],95)),sentence_histogram=dict(collections.Counter(r['sentences'] for r in rs)),duplicate_sentence_questions=sum(r['unique_texts']<r['sentences'] for r in rs))
  summary['methods'][method]=m
 (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary['methods'],indent=2),flush=True)
if __name__=='__main__':main()
