from pathlib import Path
import sys,json,csv,time,hashlib
HERE=Path(__file__).resolve().parent;EXP=HERE.parent;OUT=HERE/'results'
sys.path[:0]=[str(EXP/'recomp'),str(EXP/'recomp_study'),str(EXP/'car')]
import numpy as np,tiktoken
from common import readlines,evidence_metrics
from variant import unique_source_sentences
# Avoid this script's module name shadowing the shared prompt implementation.
import importlib.util
spec=importlib.util.spec_from_file_location('car_prompt',EXP/'car/run.py');cp=importlib.util.module_from_spec(spec);spec.loader.exec_module(cp)
counts=[2,4,8,16,32,53,64,108,128]
protocol={'counts':counts,'token_cap':None,'change':'exact doc_id + text duplicate removal only; refill to the same sentence count','dataset':'same frozen MultiHop-RAG 2189 Top-40','metrics':'same prompt tokens and source-specific contiguous gold-fact matching','representative_rule':'Among tested configurations within ±5% of Top-20 mean tokens, highest all-evidence retention; ties lower tokens. Descriptive selection on analyzed data, not held-out model selection.'}
(HERE/'protocol.json').write_text(json.dumps(protocol,ensure_ascii=False,indent=2))
qs=readlines(EXP/'car/results/multihop_top40/retrievals.jsonl');gold=json.loads((EXP/'car/multihop_data/MultiHopRAG.json').read_text());ss=readlines(EXP/'recomp/cache/sentences.jsonl');chunks={int(k):v for k,v in json.loads((EXP/'recomp/cache/chunks.json').read_text()).items()};rr=readlines(EXP/'recomp/results/rankings.jsonl');enc=tiktoken.get_encoding('o200k_base');rows=[];old={(int(r['query_id']),r['method']):r for r in csv.DictReader((EXP/'recomp_study/results/per_query.csv').open())};parity=0;start=time.perf_counter()
assert [q['query_id'] for q in qs]==[r['query_id'] for r in rr]
for i,(q,r) in enumerate(zip(qs,rr)):
 ranked=[ss[sid] for sid in r['sids']]
 for prefix,items in [('raw',ranked),('dedup',unique_source_sentences(ranked))]:
  for k in counts:
   selected=items[:k];v=evidence_metrics(gold[q['query_id']]['evidence_list'],selected,chunks)
   row={'query_id':q['query_id'],'method':f'{prefix}_s{k}','sentences':len(selected),'prompt_tokens':len(enc.encode(cp.prompt(q['query'],[(s['title'],s['text']) for s in selected]))),'all_evidence':int(v['all_evidence']),'fact_recall':v['fact_recall']}
   oldname=('recomp' if prefix=='raw' else prefix)+f'_s{k}'
   if prefix=='raw' and k in [53,108]:oldname=f'fixed_s{k}'
   previous=old.get((q['query_id'],oldname))
   if previous:
    for key in ['sentences','prompt_tokens','all_evidence','fact_recall']:assert abs(float(previous[key])-row[key])<1e-9,(q['query_id'],oldname,key)
    parity+=1
   rows.append(row)
 if i%200==0:print(i+1,len(qs),round(time.perf_counter()-start,1),flush=True)
with (OUT/'per_query.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
summary={'n':len(qs),'methods':{}}
for name in dict.fromkeys(r['method'] for r in rows):
 a=[r for r in rows if r['method']==name];z={key:float(np.mean([r[key] for r in a])) for key in ['sentences','prompt_tokens','all_evidence','fact_recall']};z['all_evidence_count']=sum(r['all_evidence'] for r in a);z['min_sentences']=min(r['sentences'] for r in a);z['max_sentences']=max(r['sentences'] for r in a);summary['methods'][name]=z
rng=np.random.default_rng(20261007)
for k in counts:
 a=np.array([r['all_evidence'] for r in rows if r['method']==f'raw_s{k}']);b=np.array([r['all_evidence'] for r in rows if r['method']==f'dedup_s{k}']);d=b-a;v,n=np.unique(d,return_counts=True);ci=np.percentile(rng.multinomial(len(d),n/len(d),10000)@v/len(d)*100,[2.5,97.5]);summary.setdefault('comparisons',{})[str(k)]={'wins':int((d>0).sum()),'losses':int((d<0).sum()),'delta_pp':float(d.mean()*100),'ci95_pp':ci.tolist()}
(OUT/'summary.json').write_text(json.dumps(summary,indent=2));(OUT/'validation.json').write_text(json.dumps({'status':'passed','n':len(qs),'rows':len(rows),'historical_parity_rows':parity,'seconds':time.perf_counter()-start,'rankings_sha256':hashlib.sha256((EXP/'recomp/results/rankings.jsonl').read_bytes()).hexdigest()},indent=2));print(json.dumps(summary,indent=2),flush=True)
