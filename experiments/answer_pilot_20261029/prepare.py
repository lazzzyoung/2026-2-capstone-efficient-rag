"""Prepare frozen development smoke prompts and measured cache-enabled preprocessing."""
from pathlib import Path
import os,sys,json,time,hashlib,statistics,math,platform
R=Path(__file__).resolve().parents[2];H=Path(__file__).parent;E=R/'experiments';O=H/'results'
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',TIKTOKEN_CACHE_DIR=str(E/'car/.cache/tiktoken'))
sys.path[:0]=[str(E/'recomp'),str(E/'car')]
import numpy as np,torch,tiktoken
from threadpoolctl import threadpool_limits
from transformers import AutoModel,AutoTokenizer
from common import MODEL,evidence_metrics
from selector import encode,rank,budget_prefix
from run import prompt
from tokenizer_local import load,render
read=lambda p:[json.loads(l) for l in Path(p).open()]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
write=lambda p,v:Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2))
def main():
 if (O/'requests.jsonl').exists():raise SystemExit('Prepared run exists; preserve inputs instead of overwriting.')
 O.mkdir(exist_ok=True);t=time.perf_counter()
 queries={q['query_id']:q for q in read(E/'car/results/multihop_top40/retrievals.jsonl')}
 chunks={c['chunk_id']:c for c in read(E/'car/multihop_data/cache/chunks.jsonl')}
 ss=read(E/'recomp/cache/sentences.jsonl');rc={int(k):v for k,v in json.loads((E/'recomp/cache/chunks.json').read_text()).items()}
 vectors=np.load(E/'recomp/cache/sentence_embeddings.npy',mmap_mode='r')
 rankings={q['query_id']:q for q in read(E/'recomp/results/rankings.jsonl')}
 old={q['query_id']:q for q in read(E/'recomp_study/results/details.jsonl')}
 gold=json.loads((E/'car/multihop_data/MultiHopRAG.json').read_text())
 data_load=time.perf_counter()-t;enc=tiktoken.get_encoding('o200k_base');llama,digest=load()
 previous=json.loads((E/'longllmlingua_study/protocol.json').read_text());ids=previous['sampling']['development_ids'][:2]
 assert ids==[0,922] and not(set(ids)&set(previous['sampling']['evaluation_ids']))
 cfg={'study':'Two development questions: execution smoke test, not comparative efficacy study','query_ids':ids,'evaluation_ids_reserved':previous['sampling']['evaluation_ids'],'model':'llama3.2:latest','model_blob_digest':digest,'model_details':json.load(open('/tmp/grade_ollama_show.json'))['details'],'automatic_bos_tokens':1,'num_ctx':16384,'num_predict':64,'temperature':0,'seed':20261029,'threads_preprocessing':4,'preprocessing_repeats':3,'generation_repeats':1,'generation_policy':'fresh Ollama model load per request to avoid prefix cache; report load separately; no paid APIs','instruction_source':'experiments/car/run.py prompt(); fixed explicit Llama3 user/assistant template','fixed_controls':[5,10,20,40],'recomp_methods':['recomp_budget5746','dedup_budget5746'],'budget_unit':'historical o200k_base full prompt tokens; NOT Llama token budget','adaptive_count_control':'Sentence outputs cannot be treated as chunk counts. Use actual Llama-input-token fixed-prefix brackets and retain Top1..40 trend.','data_load_seconds':data_load,'platform':platform.platform(),'timing_scope':'cache-enabled online candidate assembly, RECOMP query encoding, sentence scoring/sorting, selection with trial prompt tokenization, final prompt formatting; excludes frozen retrieval, offline sentence splitting and sentence vectors; measured independently of generation','offline_cost_source':'experiments/recomp/cache/manifest.json; historical time not current-run time','answer_scoring':'normalized exact match and token overlap F1 from car/generate.py; yes/no/noanswer mismatch receives F1=0; unknown preserved as unknown','limitations':['Only 2 development questions, not population quality estimates.','Runtime components are measured separately; their sum is not live retrieval-to-answer latency.','Actual LLM tokens differ from prior o200k estimates.','No new deduplication rule or article-diversity rule tested.']}
 # Freeze the design before any new model answers are observed.
 write(H/'protocol.json',cfg)
 torch.set_num_threads(4);torch.set_num_interop_threads(1);threadpool_limits(1,user_api='blas')
 t=time.perf_counter();tok=AutoTokenizer.from_pretrained(str(MODEL),local_files_only=True);model=AutoModel.from_pretrained(str(MODEL),local_files_only=True).eval();cfg['recomp_model_load_seconds']=time.perf_counter()-t
 encode(['warm up query'],model,tok)
 requests=[];trend=[];timings=[];checks=[]
 for qid in ids:
  q=queries[qid];ids40=[c['chunk_id'] for c in q['top40']];ranked=[ss[i] for i in rankings[qid]['sids']]
  seen=set();ded=[]
  for s in ranked:
   key=(s['doc_id'],s['text'])
   if key not in seen:seen.add(key);ded.append(s)
  selected={m:budget_prefix(d if m.startswith('dedup') else ranked,5746,lambda a:len(enc.encode(prompt(q['query'],[(s['title'],s['text']) for s in a])))) for m,d in [('recomp_budget5746',ranked),('dedup_budget5746',ded)]}
  for m,a in selected.items():assert [s['sid'] for s in a]==old[qid]['methods'][m]['sids']
  for k in range(1,41):
   a=[chunks[c] for c in ids40[:k]];p=prompt(q['query'],[(c['title'],c['text']) for c in a]);wrapped=render(p)
   metrics=evidence_metrics(gold[qid]['evidence_list'],[ss[sid] for c in ids40[:k] for sid in rc[c]['sentence_ids']],rc)
   trend.append(dict(query_id=qid,method=f'top{k}',k=k,prompt_tokens_llama=(1+len(llama.encode(wrapped,allowed_special='all'))),prompt_tokens_o200k=len(enc.encode(p)),all_evidence=metrics['all_evidence'],fact_recall=metrics['fact_recall']))
  for rep in range(3):
   t=time.perf_counter();candidates=[ss[sid] for c in ids40 for sid in rc[c]['sentence_ids']];assembly=(time.perf_counter()-t)*1000
   t=time.perf_counter();qv=encode([q['query']],model,tok)[0];query_ms=(time.perf_counter()-t)*1000
   t=time.perf_counter();fresh,scores=rank(qv,candidates,vectors);score_ms=(time.perf_counter()-t)*1000
   assert [s['sid'] for s in fresh]==rankings[qid]['sids'],(qid,'ranking parity')
   for m in cfg['recomp_methods']:
    t=time.perf_counter();cur=fresh
    if m.startswith('dedup'):
     seen=set();cur=[]
     for s in fresh:
      key=(s['doc_id'],s['text'])
      if key not in seen:seen.add(key);cur.append(s)
    chosen=budget_prefix(cur,5746,lambda a:len(enc.encode(prompt(q['query'],[(s['title'],s['text']) for s in a]))));selection_ms=(time.perf_counter()-t)*1000
    t=time.perf_counter();p=prompt(q['query'],[(s['title'],s['text']) for s in chosen]);wrapped=render(p);packing_ms=(time.perf_counter()-t)*1000
    assert [s['sid'] for s in chosen]==old[qid]['methods'][m]['sids']
    timings.append(dict(query_id=qid,method=m,repeat=rep,candidate_assembly_ms=assembly,query_encoding_ms=query_ms,scoring_sort_ms=score_ms,selection_ms=selection_ms,final_prompt_ms=packing_ms,online_preprocess_ms=assembly+query_ms+score_ms+selection_ms+packing_ms))
   if rep==0:
    checks.append(dict(query_id=qid,ranking_parity=True,selection_parity=True,candidate_sentences=len(candidates)))
  for m,a in selected.items():
   p=prompt(q['query'],[(s['title'],s['text']) for s in a]);wrapped=render(p);metrics=evidence_metrics(gold[qid]['evidence_list'],a,rc)
   requests.append(dict(query_id=qid,question_type=q['question_type'],question=q['query'],gold_answer=q['answer'],method=m,sentence_count=len(a),sids=[s['sid'] for s in a],prompt=wrapped,prompt_tokens_o200k=len(enc.encode(p)),expected_prompt_tokens=(1+len(llama.encode(wrapped,allowed_special='all'))),all_evidence=metrics['all_evidence'],fact_recall=metrics['fact_recall']))
 # Actual-token adjacent fixed controls chosen only from input lengths, never answer results.
 means={k:statistics.mean(r['prompt_tokens_llama'] for r in trend if r['k']==k) for k in range(1,41)};controls=set(cfg['fixed_controls']);brackets={}
 for m in cfg['recomp_methods']:
  avg=statistics.mean(r['expected_prompt_tokens'] for r in requests if r['method']==m)
  lower=max((k for k,v in means.items() if v<=avg),default=1);upper=min((k for k,v in means.items() if v>=avg),default=40)
  controls.update([lower,upper]);brackets[m]={'mean_llama_input_tokens':avg,'lower_k':lower,'upper_k':upper}
 for qid in ids:
  q=queries[qid]
  for k in sorted(controls):
   for rep in range(3):
    t=time.perf_counter();a=q['top40'][:k];selection_ms=(time.perf_counter()-t)*1000
    t=time.perf_counter();docs=[(chunks[c['chunk_id']]['title'],chunks[c['chunk_id']]['text']) for c in a];assembly=(time.perf_counter()-t)*1000
    t=time.perf_counter();p=prompt(q['query'],docs);wrapped=render(p);packing_ms=(time.perf_counter()-t)*1000
    timings.append(dict(query_id=qid,method=f'top{k}',repeat=rep,candidate_assembly_ms=assembly,query_encoding_ms=None,scoring_sort_ms=None,selection_ms=selection_ms,final_prompt_ms=packing_ms,online_preprocess_ms=assembly+selection_ms+packing_ms))
   metrics=next(r for r in trend if r['query_id']==qid and r['k']==k)
   requests.append(dict(query_id=qid,question_type=q['question_type'],question=q['query'],gold_answer=q['answer'],method=f'top{k}',chunk_count=k,prompt=wrapped,expected_prompt_tokens=metrics['prompt_tokens_llama'],prompt_tokens_o200k=metrics['prompt_tokens_o200k'],all_evidence=metrics['all_evidence'],fact_recall=metrics['fact_recall']))
 assert max(r['expected_prompt_tokens'] for r in requests)+cfg['num_predict']+16<cfg['num_ctx']
 # Top-40 first tests the longest input before all remaining cases.
 requests.sort(key=lambda r:(ids.index(r['query_id']),0 if r['method']=='top40' else 1,r['method']))
 for r in requests:r['prompt_sha256']=hashlib.sha256(r['prompt'].encode()).hexdigest()
 (O/'requests.jsonl').write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in requests)+'\n')
 write(O/'fixed_trend.json',trend);write(O/'preprocessing.json',timings);write(O/'parity.json',checks)
 cfg.update(fixed_controls_actual=sorted(controls),token_brackets=brackets,requests=len(requests),max_prompt_tokens=max(r['expected_prompt_tokens'] for r in requests),provenance={str(p.relative_to(R)):sha(p) for p in [E/'car/results/multihop_top40/retrievals.jsonl',E/'recomp/results/rankings.jsonl',E/'recomp_study/results/details.jsonl',H/'prepare.py',H/'tokenizer_local.py']})
 write(H/'protocol.json',cfg);write(O/'offline_preprocessing_historical.json',json.loads((E/'recomp/cache/manifest.json').read_text()))
 print(json.dumps({k:cfg[k] for k in ['query_ids','requests','fixed_controls_actual','token_brackets','max_prompt_tokens']},ensure_ascii=False),flush=True)
if __name__=='__main__':main()
