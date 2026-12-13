from common import *
from traced import TracedCompressor,reconstruct_sources
import argparse,time,csv,datetime,platform

def norm_map(s):
 out=[];positions=[]
 for i,ch in enumerate(s):
  if ch=='_' or ch.isalnum():
   for c in ch.lower():out.append(c);positions.append(i)
 return ''.join(out),positions

def trace_metrics(m,q,contexts,chunks,gold):
 recovered,decoded=reconstruct_sources(m,contexts)
 ids=[x['chunk_id'] for x in q['top40']];selected=[ids[i] for i in m.coarse_used]
 coarse_hits=[bool(set(opts)&set(selected)) for opts in q['gold_fact_chunk_options']]
 offsets=m.tokenizer(m.trace_original,add_special_tokens=False,return_offsets_mapping=True)['offset_mapping']
 retained=set(m.trace_final);starts={};pos=0
 for i in m.coarse_used:
  pos=m.trace_original.index(contexts[i],pos);starts[i]=pos;pos+=len(contexts[i])
 hits=[];coverage=[];evidence=[]
 for fact in gold[q['query_id']]['evidence_list']:
  needle=norm(fact['fact']);hit=False;best=0.;matching=[]
  for i,s in recovered.items():
   if chunks[ids[i]]['title']!=fact['title']:continue
   clean,positions=norm_map(contexts[i]);at=clean.find(needle)
   if at<0:continue
   hit=hit or needle in norm(s)
   a=starts[i]+positions[at];b=starts[i]+positions[at+len(needle)-1]+1
   span=[j for j,(x,y) in enumerate(offsets) if x<b and y>a]
   ratio=sum(j in retained for j in span)/len(span) if span else 0
   best=max(best,ratio);matching.append(dict(context_index=i,chunk_id=ids[i],token_coverage=ratio))
  hits.append(hit);coverage.append(best);evidence.append(dict(title=fact['title'],fact=fact['fact'],exact_kept=hit,token_coverage=best,matching_chunks=matching))
 return dict(coarse_documents=len(selected),coarse_all_gold=int(all(coarse_hits)),coarse_fact_recall=float(np.mean(coarse_hits)),all_gold_exact=int(all(hits)),mean_gold_exact_recall=float(np.mean(hits)),gold_token_coverage=float(np.mean(coverage))),dict(coarse_indices=m.coarse_used,source_outputs=recovered,evidence=evidence)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--split',choices=['development','evaluation'],default='development');args=ap.parse_args()
 protocol=json.loads((ROOT/'protocol.json').read_text());qs,chunks,gold=load_data();byid={q['query_id']:q for q in qs}
 for rel,h in protocol['provenance'].items():assert sha(PROJECT/rel)==h
 selected=protocol['sampling'][args.split+'_ids'];out=ROOT/args.split;out.mkdir(exist_ok=True)
 dest=out/'details.jsonl';existing=readlines(dest) if dest.exists() else []
 done={(r['query_id'],r['method']) for r in existing};enc=tiktoken.get_encoding('o200k_base')
 m=model(TracedCompressor);m.model.eval()
 m.compress_prompt(['A small test sentence.','A second test sentence.'],question='What is a test?',rate=.5,rank_method='longllmlingua',condition_in_question='after_condition',condition_compare=True)
 methods=[('base25',.25,'*2'),('reduced25',.25,'+100'),('base50',.5,'*2'),('reduced50',.5,'+100')]
 if args.split=='development':methods=[('base50',.5,'*2'),('reduced50',.5,'+100')]
 started=time.perf_counter()
 with dest.open('a') as f:
  for qnum,qid in enumerate(selected):
   q=byid[qid];contexts=context_for(q,chunks)
   for name,rate,budget in methods[qnum%len(methods):]+methods[:qnum%len(methods)]:
    if (qid,name) in done:continue
    m.context_idxs=[]
    t=time.perf_counter();result=m.compress_prompt(contexts,**kwargs(q,rate,budget));seconds=time.perf_counter()-t
    metrics,detail=trace_metrics(m,q,contexts,chunks,gold)
    decoded=m.tokenizer.decode([m.trace_input_ids[i] for i in m.trace_final]).replace('<s> ','').replace('<s>','').strip()
    assert decoded==result['compressed_prompt'].strip(),'trace/native mismatch'
    full=make_prompt(q,[result['compressed_prompt']]);tokens=len(enc.encode(full))
    record=dict(query_id=qid,question_type=q['question_type'],method=name,rate=rate,context_budget=budget,prompt_tokens=tokens,compression_seconds=seconds,**metrics,
      top40_all_gold=q['top40_all_evidence'],prompt=full,compression_only=result['compressed_prompt'],details=detail)
    f.write(json.dumps(record,ensure_ascii=False)+'\n');f.flush()
    progress=dict(split=args.split,query=qnum+1,total_queries=len(selected),query_id=qid,method=name,tokens=tokens,coarse=metrics['coarse_documents'],exact_recall=metrics['mean_gold_exact_recall'],seconds=round(seconds,2),elapsed_seconds=round(time.perf_counter()-started,1))
    (out/'progress.json').write_text(json.dumps(progress,indent=2));print(json.dumps(progress),flush=True)
 rows=readlines(dest)
 required={(qid,n) for qid in selected for n,_,_ in methods};assert {(r['query_id'],r['method']) for r in rows}==required
 assert len(rows)==len(required)
 fields=['query_id','question_type','method','rate','context_budget','prompt_tokens','compression_seconds','coarse_documents','coarse_all_gold','coarse_fact_recall','all_gold_exact','mean_gold_exact_recall','gold_token_coverage','top40_all_gold']
 with (out/'per_query.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:r[k] for k in fields} for r in rows)
 fixed=[]
 for qid in selected:
  q=byid[qid];ids=[x['chunk_id'] for x in q['top40']]
  for k in range(1,41):
   t=time.perf_counter();take=ids[:k];ms=(time.perf_counter()-t)*1000
   hits=[bool(set(opts)&set(take)) for opts in q['gold_fact_chunk_options']]
   fixed.append(dict(query_id=qid,method=f'top{k}',k=k,prompt_tokens=len(enc.encode(make_prompt(q,context_for(q,chunks,take)))),all_gold_exact=int(all(hits)),mean_gold_exact_recall=float(np.mean(hits)),gold_token_coverage=float(np.mean(hits)),compression_seconds=ms/1000,coarse_documents=k))
 (out/'fixed_topk.json').write_text(json.dumps(fixed))
 max_rank_context=max(m.get_token_length(c+'\n\n'+byid[qid]['query']) for qid in selected for c in context_for(byid[qid],chunks))
 assert max_rank_context<m.max_position_embeddings,(max_rank_context,m.max_position_embeddings)
 manifest=dict(split=args.split,count=len(selected),settings=len(methods),device='cpu',threads=torch.get_num_threads(),torch=torch.__version__,platform=platform.platform(),model_revision=protocol['model']['revision'],protocol_sha256=sha(ROOT/'protocol.json'),completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),max_document_question_tokens=max_rank_context,model_context_window=m.max_position_embeddings,scope='No answer generation. Native LongLLMLingua scoring/compression with GPT-2 instead of paper LLaMA-2-7B-Chat. Token position tracing is observational only.')
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2));print('COMPLETE',json.dumps(manifest),flush=True)
if __name__=='__main__':main()
