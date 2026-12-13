"""Cross frozen input pipelines with frozen generation modes on fresh questions."""
from util import *
import sys,importlib.util,re,copy,random,math,urllib.error
_spec=importlib.util.spec_from_file_location('factor_reference',E/'generation_factors_20261202/study.py')
f=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(f)
old=f.old;previous=f.previous;np=f.np
MODES=['direct','short','evidence']

def prepare():
 if (H/'protocol.json').exists():return
 p=read(E/'generation_factors_20261202/protocol.json');excluded=set(p['excluded_ids']+p['test_ids']);data=previous.inputs();rng=random.Random(20261204);ids=[]
 for typ,n in [('comparison_query',34),('inference_query',33),('temporal_query',33)]:
  pool=sorted(i for i,q in data[0].items() if i not in excluded and q['question_type']==typ);rng.shuffle(pool);ids+=pool[:n]
 assert len(set(ids))==100 and not set(ids)&excluded and len(excluded)==864
 c={k:p[k] for k in ['model','model_blob_digest','model_tag_digest','expected_ollama_version']}
 dev=[]
 for typ in ['comparison_query','inference_query','temporal_query']:
  dev.extend(sorted(i for i in p['dev_ids'] if data[0][i]['question_type']==typ)[:2])
 c.update(created_at=now(),seed=20261204,dev_ids=sorted(dev),test_ids=sorted(ids),excluded_ids=sorted(excluded),
  input_methods=['top10','recomp','long'],generation_modes=MODES,
  source_settings={'recomp':'Official HotpotQA encoder, masked mean/raw dot product; frozen Top40; same article exact text dedup; historical o200k full original prompt budget5746; keep global score order. Fresh query encoding and parity against all-question cache.',
   'long':'Official LongLLMLingua algorithm with local GPT-2 CPU substitute. Frozen Top40, rate .5, context_budget +100. Same settings as prior reduced50; native/trace parity; no RECOMP hybrid.'},
  generation_modes_detail={'direct':'Historical plain short answer, no added IDs, max64',
   'short':'Exact f10 instruction (BASE+CHECKS+ANSWER), numbered actual delivered text, answer-only JSON, max640',
   'evidence':'Historical citation instruction/schema, numbered actual delivered text, max640'},
  numbering='Top chunks use original cached sentence spans. RECOMP each selected sentence is one delivered document, DnS1. LongLLMLingua compressed text is segmented with pysbd clean=False char_span=True and labeled D1Sn; IDs identify delivered compressed spans, NOT original article sentences. Removing inserted IDs must restore byte-identical delivered text. No restoration of deleted text.',
  sampling='Six previously inspected development questions, two per type, for operational validation only. Fresh100 excludes previous864 query IDs, not article/topic disjoint. All settings frozen; no dev accuracy tuning or early stopping.',
  ablations={'top10:short_noids':'Same short instruction/schema/limit but no sentence labels',
   'top10:short64':'Same numbered short input/instruction/schema but output limit64'},
  controls='Fixed direct Top5/10/20/40. Short/evidence Top10 and Top20. For each input and generation mode add floor/ceil actual input-token-bracketing fixed k using the SAME generation mode. Fixed1..40 evidence/token trend retained. Sentences and compressed spans are not chunk counts. Oversize hypothetical prompts marked non-executable, never silently truncated.',
  metrics='EM/F1, input/output tokens, exact original-fact retention and mean fact recall, selector mean/p95, preprocessing plus generation mean/p95 on shared timing IDs. Unknown rate and malformed output. Semantic citation validity requires manual review.',
  primary_contrasts=[['recomp:short','recomp:direct'],['long:short','long:direct'],['recomp:short','recomp:evidence'],['long:short','long:evidence'],['top10:short','top10:short_noids'],['top10:short64','top10:short']],
  interpretation='Input x generation comparisons, not new training or new compressor algorithm. Adaptive selection claims additionally require same-style token-matched fixed baselines. Dev exploratory; test paired bootstrap and McNemar/Holm for primary contrasts.',
  generation=dict(temperature=0,seed=20261029,num_ctx=16384,short_limit=640,direct_limit=64),
  timing='Native RECOMP/Long preprocessing rerun once per query and charged equally to each mode, plus fresh per-mode serialization/numbering and isolated generation. Compressor/query encoder load separate; generator load included. Original retrieval/offline splitting/embedding unmeasured. Observer run excluded from serving cost. Shared sleep exclusions.',
  retries='Transport failures only, max two retries; failed attempt cost stored separately. No answer/format retries.')
 save(H/'protocol.json',c)

def number_compressed(text):
 import pysbd
 segmenter=pysbd.Segmenter(language='en',clean=False,char_span=True)
 spans=[];cursor=0
 for span in segmenter.segment(text):
  if not span.sent.strip():continue
  assert text[span.start:span.end]==span.sent
  start,end=span.start,span.end
  if start<cursor:
   start=text.find(span.sent,cursor);assert start>=cursor;end=start+len(span.sent)
  spans.append((start,end));cursor=end
 parts=[];cursor=0;valid={}
 for j,(a,b) in enumerate(spans,1):
  name=f'D1S{j}';parts.extend([text[cursor:a],f'[{name}] ',text[a:b]]);valid[name]=text[a:b];cursor=b
 parts.append(text[cursor:]);numbered=''.join(parts)
 assert re.sub(r'\[D1S\d+\] ','',numbered)==text
 return numbered,valid

def load_prepared(split):
 return {name:{r['query_id']:r for r in lines(O/f'{split}_{name}.jsonl')} for name in ['recomp','long']}

def build(q,method,data,prepared):
 source,mode=method.split(':');numbered=mode in ['short','short64','evidence'];t=time.perf_counter();prep=0.;selector=0.;sleep=False;detail={}
 if source.startswith('top'):
  k=int(source[3:]);docs=[data[1][c['chunk_id']] for c in q['top40'][:k]];cids=[d['chunk_id'] for d in docs];selector=time.perf_counter()-t;t=time.perf_counter()
  ctx,valid=previous.context(docs,data[2],data[3],numbered)
  hit=[bool(set(g)&set(cids)) for g in q['gold_fact_chunk_options']];metrics=dict(all_evidence=int(all(hit)),fact_recall=sum(hit)/len(hit),evidence_kept=hit)
  detail=dict(chunk_count=k,chunk_ids=cids)
 else:
  saved=prepared[source][q['query_id']];prep=saved['preprocessing_seconds'];selector=saved['selector_seconds'];sleep=saved['sleep_suspected']
  metrics={k:saved[k] for k in ['all_evidence','fact_recall','evidence_kept']};valid={}
  if source=='recomp':
   ss=[data[3][sid] for sid in saved['sids']];parts=[]
   for j,sentence in enumerate(ss,1):
    text=sentence['text'];name=f'D{j}S1'
    if numbered:valid[name]=text;text=f'[{name}] '+text
    parts.append(f'Document {j}: {sentence["title"]}\n'+text)
   ctx='\n\n'.join(parts);detail=dict(sids=saved['sids'],sentence_count=len(ss))
  else:
   ctx=saved['compression_only']
   if numbered:ctx,valid=number_compressed(ctx)
   detail=dict(compression_sha256=saved['compression_sha256'],coarse_chunk_count=saved['coarse_documents'])
 if mode=='direct':prompt=old.render(previous.INSTRUCTIONS+'\n\n'+ctx+'\n\nQuestion: '+q['query']+'\nAnswer:');schema=None;limit=64
 elif mode in ['short','short64','short_noids']:
  prompt=old.render(f.BASE+f.CHECKS+'\n'+f.ANSWER+ctx+'\n\nQuestion: '+q['query']);schema=copy.deepcopy(previous.ANSWER_SCHEMA);limit=64 if mode=='short64' else 640
 else:
  prompt=old.render(previous.prior.CITATION_PROMPT+ctx+'\n\nQuestion: '+q['query']);schema=copy.deepcopy(previous.prior.CITATION_SCHEMA);limit=640
 packing=time.perf_counter()-t
 return dict(prompt=prompt,schema=schema,limit=limit,valid_ids=valid,input_source=source,generation_mode=mode,
  upstream_preprocessing_seconds=prep,selector_seconds=selector,packing_seconds=packing,
  preprocessing_sleep_suspected=sleep,selection_detail=detail,**metrics)

def sig(spec):return digest(json.dumps({k:spec[k] for k in ['prompt','schema','limit']},sort_keys=True))

def make_plan(split,data,prepared,enc):
 path=O/f'{split}_plan.json'
 if path.exists():return read(path)
 ids=config()[split+'_ids'];core=[f'{src}:{m}' for src in ['top10','recomp','long'] for m in MODES]+['top10:short_noids','top10:short64']
 methods=set(core)|{f'top{k}:direct' for k in [5,10,20,40]}|{f'top20:{m}' for m in ['short','evidence']}
 means={m:{k:[] for k in range(1,41)} for m in MODES};targets={m:[] for m in core};trend=[]
 for qid in ids:
  stop();q=data[0][qid];rr=[]
  for mode in MODES:
   for k in range(1,41):
    s=build(q,f'top{k}:{mode}',data,prepared);nt=old.tokens(enc,s['prompt']);means[mode][k].append(nt)
    rr.append(dict(k=k,mode=mode,input_tokens=nt,executable=nt+s['limit']<16384,all_evidence=s['all_evidence'],fact_recall=s['fact_recall']))
  trend.append(dict(query_id=qid,rows=rr))
  for method in core:
   s=build(q,method,data,prepared);nt=old.tokens(enc,s['prompt']);assert nt+s['limit']<16384,(qid,method,nt);targets[method].append(nt)
 averages={m:{k:float(np.mean(v)) for k,v in vals.items()} for m,vals in means.items()};brackets={}
 for method,v in targets.items():
  src,mode=method.split(':')
  if mode not in MODES:continue
  avg=float(np.mean(v));lo=max((k for k,vv in averages[mode].items() if vv<=avg),default=None);hi=min((k for k,vv in averages[mode].items() if vv>=avg),default=None)
  methods.update(f'top{k}:{mode}' for k in [lo,hi] if k is not None);brackets[method]=dict(mean_input_tokens=avg,lower_k=lo,upper_k=hi,comparison_mode=mode)
 methods=sorted(methods)
 for qid in ids:
  for method in methods:
   s=build(data[0][qid],method,data,prepared);assert old.tokens(enc,s['prompt'])+s['limit']<16384,(qid,method,'context overflow')
 plan=dict(methods=methods,questions=len(ids),total_calls=len(ids)*len(methods),brackets=brackets,fixed_means=averages,frozen_before_generation=now())
 save(path,plan);save(O/f'{split}_trend.json',trend);return plan

def answer(split):
 enc=old.tokenizer();data=previous.inputs();prepared=load_prepared(split);plan=make_plan(split,data,prepared,enc);path=O/f'{split}_calls.jsonl';cache={r['key']:r for r in lines(path)}
 for j,qid in enumerate(config()[split+'_ids']):
  ms=plan['methods'];order=ms[j%len(ms):]+ms[:j%len(ms)]
  for method in order:
   stop();key=f'{qid}:{method}';q=data[0][qid];s=build(q,method,data,prepared);signature=sig(s)
   if key in cache:assert cache[key]['spec_sha256']==signature;continue
   print('CALL',split,key,now(),flush=True);failed=[]
   for attempt in range(3):
    t=time.perf_counter()
    try:out=old.generate(enc,s['prompt'],s['limit'],s['schema']);break
    except (urllib.error.HTTPError,urllib.error.URLError,TimeoutError) as e:
     if isinstance(e,urllib.error.HTTPError) and e.code<500:raise
     event=dict(split=split,key=key,attempt=attempt+1,error=str(e),seconds=time.perf_counter()-t,at=now());append(O/'transport_failures.jsonl',event);failed.append(event)
     if attempt==2:raise
     stop();time.sleep(3)
   t=time.perf_counter();prediction,valid,citation=previous.parse(out,s);validation=time.perf_counter()-t;em,f1=old.answer_metrics(prediction,q['answer'])
   row=dict(key=key,query_id=qid,method=method,question=q['query'],question_type=q['question_type'],gold_answer=q['answer'],prediction=prediction,parse_valid=valid,citation=citation,
    em=em if valid else 0.,f1=f1 if valid else 0.,spec_sha256=signature,**s,**out)
   row['generation_sleep_suspected']=out['sleep_suspected'];row['sleep_suspected']=out['sleep_suspected'] or s['preprocessing_sleep_suspected']
   row['prep_seconds']=s['upstream_preprocessing_seconds']+s['packing_seconds']+validation+(s['selector_seconds'] if s['input_source'].startswith('top') else 0.)
   row.update(total_seconds=row['prep_seconds']+out['client_seconds'],input_tokens=out['server']['prompt_eval_count'],output_tokens=out['server']['eval_count'],validation_seconds=validation,failed_attempt_seconds=sum(x['seconds'] for x in failed))
   append(path,row);cache[key]=row;save(O/'progress.json',dict(stage='generation',split=split,completed_calls=len(cache),total_calls=plan['total_calls'],last_key=key,updated_at=now()))
  if (j+1)%5==0:summarize()
 summarize()

def summarize():
 result={}
 for split in ['dev','test']:
  rows=lines(O/f'{split}_calls.jsonl')
  if not rows:continue
  item=previous.aggregate(rows);item['paired']={}
  for a,b in config()['primary_contrasts']:
   p=previous.paired(rows,a,b)
   if p:item['paired'][f'{a} - {b}']=p
  comparisons=item['paired'];keys=sorted(comparisons,key=lambda k:comparisons[k]['mcnemar_exact_p']);running=0.
  for j,k in enumerate(keys):running=max(running,min(1.,comparisons[k]['mcnemar_exact_p']*(len(keys)-j)));comparisons[k]['holm_p']=running
  item['status']='complete' if len(rows)==read(O/f'{split}_plan.json')['total_calls'] else 'partial_descriptive_only';result[split]=item
 save(O/'summary.json',result)

if __name__=='__main__':
 if sys.argv[1]=='prepare':prepare()
 elif sys.argv[1]=='summary':summarize()
 else:answer(sys.argv[1])
