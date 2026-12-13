"""Freeze common 100-question answer inputs before inspecting any generated answer."""
from pathlib import Path
import sys,json,csv,hashlib,statistics,math,os
H=Path(__file__).parent;R=H.parents[1];E=R/'experiments';O=H/'results';P=E/'answer_pilot_20261029'
sys.path[:0]=[str(E/'car'),str(P)]
from run import prompt,INSTRUCTIONS
from tokenizer_local import load,render
import tiktoken
read=lambda p:[json.loads(l) for l in Path(p).open()]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
write=lambda p,x:Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2))
METHODS=['car_raw','taak_wide','recomp_dedup5746','long_reduced50']
def main():
 if (O/'requests.jsonl').exists():raise SystemExit('Frozen requests exist; refuse overwrite.')
 pilot=json.loads((P/'protocol.json').read_text());lp=json.loads((E/'longllmlingua_study/protocol.json').read_text());ids=json.loads((H/'sample.json').read_text())['query_ids'];assert len(ids)==100
 qs={q['query_id']:q for q in read(E/'car/results/multihop_top40/retrievals.jsonl')};chunks={c['chunk_id']:c for c in read(E/'car/multihop_data/cache/chunks.jsonl')};sent=read(E/'recomp/cache/sentences.jsonl')
 counts={}
 for folder in ['car_study','taak_study']:
  for r in csv.DictReader((E/folder/'results/per_query.csv').open()):counts[int(r['query_id']),r['method']]=int(r['chunks'])
 recomp={r['query_id']:r for r in read(E/'recomp_study/results/details.jsonl')};long={(r['query_id'],r['method']):r for r in read(O/'long_details.jsonl')}
 enc,digest=load();oenc=tiktoken.get_encoding('o200k_base');allrows=[];trend=[]
 def record(q,m,p,**extra):
  wrapped=render(p)
  return dict(query_id=q['query_id'],question=q['query'],question_type=q['question_type'],gold_answer=q['answer'],method=m,prompt=wrapped,prompt_sha256=hashlib.sha256(wrapped.encode()).hexdigest(),expected_prompt_tokens=1+len(enc.encode(wrapped,allowed_special='all')),prompt_tokens_o200k=len(oenc.encode(p)),**extra)
 def chunkrow(q,m,k):
  take=[d['chunk_id'] for d in q['top40'][:k]];hits=[bool(set(g)&set(take)) for g in q['gold_fact_chunk_options']]
  p=prompt(q['query'],[(chunks[c]['title'],chunks[c]['text']) for c in take])
  return record(q,m,p,chunk_count=k,chunk_ids=take,all_evidence=int(all(hits)),fact_recall=sum(hits)/len(hits),evidence_kept=hits)
 for qid in ids:
  q=qs[qid]
  for k in range(1,41):trend.append(chunkrow(q,f'top{k}',k))
  for m in ['car_raw','taak_wide']:allrows.append(chunkrow(q,m,counts[qid,m]))
  a=recomp[qid]['methods']['dedup_budget5746'];selected=[sent[i] for i in a['sids']];p=prompt(q['query'],[(s['title'],s['text']) for s in selected])
  allrows.append(record(q,'recomp_dedup5746',p,sentence_count=len(selected),sids=a['sids'],all_evidence=int(all(a['kept'])),fact_recall=sum(a['kept'])/len(a['kept']),evidence_kept=a['kept']))
  a=long[qid,'reduced50'];assert a['prompt'].startswith(INSTRUCTIONS+'\n\n') and a['prompt'].endswith('\n\nQuestion: '+q['query']+'\nAnswer:')
  allrows.append(record(q,'long_reduced50',a['prompt'],coarse_chunk_count=a['coarse_documents'],all_evidence=a['all_gold_exact'],fact_recall=a['mean_gold_exact_recall'],gold_token_coverage=a['gold_token_coverage'],compression_sha256=hashlib.sha256(a['compression_only'].encode()).hexdigest(),source_record='answer_eval200_20261110/results/long_details.jsonl:reduced50'))
 fixedmeans={k:statistics.mean(r['expected_prompt_tokens'] for r in trend if r['method']==f'top{k}') for k in range(1,41)};controls={5,10,18,19,20,21,22,40};comparators={}
 for m in METHODS:
  rs=[r for r in allrows if r['method']==m];avg=statistics.mean(r['expected_prompt_tokens'] for r in rs);low=max((k for k,v in fixedmeans.items() if v<=avg),default=1);high=min((k for k,v in fixedmeans.items() if v>=avg),default=40);controls.update([low,high]);comp={'token_lower_k':low,'token_upper_k':high,'mean_llama_tokens':avg}
  if m in ['car_raw','taak_wide']:
   mean_count=statistics.mean(r['chunk_count'] for r in rs);ks=sorted({math.floor(mean_count),math.ceil(mean_count),math.floor(mean_count+.5)});controls.update(ks);comp.update(mean_chunks=mean_count,count_floor_ceil_k=ks)
  else:comp['count_control']='Sentences / coarse pre-compression chunks are not equivalent to final chunks; actual tokens control the comparison.'
  comparators[m]=comp
 allrows.extend(r for r in trend if int(r['method'][3:]) in controls)
 methods=[f'top{k}' for k in sorted(controls)]+METHODS
 # Rotate method order per question, before observing generated answers.
 order={}
 for i,qid in enumerate(ids):
  mm=methods[i%len(methods):]+methods[:i%len(methods)];order[qid]={m:j for j,m in enumerate(mm)}
 allrows.sort(key=lambda r:(ids.index(r['query_id']),order[r['query_id']][r['method']]))
 assert len(allrows)==100*len(methods) and max(r['expected_prompt_tokens'] for r in allrows)+64+16<16384
 seen={};jobs=[]
 for r in allrows:
  key=(r['query_id'],r['prompt_sha256'])
  if key not in seen:seen[key]=len(jobs);jobs.append(dict(r,alias_methods=[]))
  jobs[seen[key]]['alias_methods'].append(r['method']);r['generation_job']=seen[key]
 cfg={'study':'New100 extension of frozen common200 evaluation','query_ids':ids,'question_type_counts':{t:sum(qs[i]['question_type']==t for i in ids) for t in sorted({qs[i]['question_type'] for i in ids})},'model':pilot['model'],'model_blob_digest':digest,'model_details':pilot['model_details'],'automatic_bos_tokens':1,'num_ctx':16384,'num_predict':64,'temperature':0,'seed':20261029,'generation_repeats':1,'generation_policy':'fresh model load before each distinct prompt; no prefix cache; byte-identical same-question prompts share one generated answer and one measured generation latency, explicitly marked','methods':methods,'representative_settings':{'car_raw':'independent Algorithm-1-based implementation; raw rank; chosen before this answer evaluation','taak_wide':'official selector functions; modified candidate cutoffs 1..35','recomp_dedup5746':'official HotpotQA model scores in local pipeline; same-article exact dedup; historical o200k full prompt budget5746','long_reduced50':'official LongLLMLingua algorithm with GPT-2 CPU feasibility substitute; rate=.5 and modified context_budget=+100; NOT paper LLaMA-2 compressor'},'fixed_controls':sorted(controls),'comparators':comparators,'logical_requests':len(allrows),'distinct_generation_requests':len(jobs),'max_prompt_tokens':max(r['expected_prompt_tokens'] for r in allrows),'preprocessing':{'sample':'same 100 questions','repeats':1,'threads':4,'numeric_threads':1,'source':'fresh executions; fixed/CAR/TAA/RECOMP measured together; LongLLMLingua separate process with original library environment','cache_mode':'frozen retrieval; pre-split RECOMP sentences and sentence vectors; query encoding and ranking recomputed','retrieval_seconds':None,'sentence_split_seconds':None,'offline_sentence_embedding':'historical record only, excluded from current online time'},'metrics':['normalized answer EM','token-overlap answer F1','Llama input/output tokens','all-gold exact retention','mean gold fact recall','preprocessor mean/p95 seconds','model load/prefill/decode seconds','client generation wall seconds','separately measured preprocessing plus generation sum'], 'uncertainty':'paired, question-type stratified bootstrap; 10000 resamples seed20261029. Does not capture shared-topic dependence or generation nondeterminism. Exploratory contrasts, no multiple-testing-adjusted confirmation.','answer_scoring':pilot['answer_scoring'],'limits':['New100 stratified extension; previous100 answers are reused only in separately labeled cumulative200 analysis.','One 3B quantized generator; results not generalizable to all LLMs.','No retrieval rerun; component sum is not measured end-to-end RAG latency.','Adaptive-RAG routing/repeated retrieval not evaluated here.','Exact source-fact retention is not semantic sufficiency.','Representative choice uses previous selection/compression evidence, not current answer outcomes.','Byte-identical prompts reuse one answer; not independent repeated runs.']}
 src=[E/'car/results/multihop_top40/retrievals.jsonl',E/'car/multihop_data/cache/chunks.jsonl',E/'recomp_study/results/details.jsonl',O/'long_details.jsonl',E/'car_study/results/per_query.csv',E/'taak_study/results/per_query.csv',P/'tokenizer_local.py',E/'car/generate.py',H/'prepare.py',H/'sample.json'];cfg['source_sha256']={str(p.relative_to(R)):sha(p) for p in src}
 cfg['sampling']=json.loads((H/'sample.json').read_text());cfg['output_limit_handling']='Keep num_predict=64; retain and score length-limited outputs; stop on invalid transport/token counts.'
 write(H/'protocol.json',cfg)
 (O/'requests.jsonl').write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in allrows)+'\n');(O/'jobs.jsonl').write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in jobs)+'\n')
 write(O/'fixed_trend.json',[{k:v for k,v in r.items() if k!='prompt'} for r in trend]);print(json.dumps({k:cfg[k] for k in ['methods','fixed_controls','comparators','logical_requests','distinct_generation_requests','max_prompt_tokens']},indent=2),flush=True)
if __name__=='__main__':main()
