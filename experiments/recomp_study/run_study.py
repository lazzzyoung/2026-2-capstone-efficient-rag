from pathlib import Path
import sys,json,csv,time,hashlib,math,collections
HERE=Path(__file__).parent;EXP=HERE.parent;OUT=HERE/'results';sys.path[:0]=[str(EXP/'recomp'),str(EXP/'car')]
import numpy as np,tiktoken
from common import readlines,evidence_metrics
from selector import budget_prefix
from run import prompt
from variant import unique_source_sentences
protocol=json.loads((HERE/'protocol.json').read_text());qs=readlines(EXP/'car/results/multihop_top40/retrievals.jsonl');gold=json.loads((EXP/'car/multihop_data/MultiHopRAG.json').read_text());sentences=readlines(EXP/'recomp/cache/sentences.jsonl');chunks={int(k):v for k,v in json.loads((EXP/'recomp/cache/chunks.json').read_text()).items()};rankings=readlines(EXP/'recomp/results/rankings.jsonl');oldrows=list(csv.DictReader((EXP/'recomp/results/per_query.csv').open()));old={(int(x['query_id']),x['method']):x for x in oldrows};enc=tiktoken.get_encoding('o200k_base');rows=[];details=[];start=time.perf_counter();parity=0
assert [x['query_id'] for x in rankings]==[q['query_id'] for q in qs]
for i,(q,r) in enumerate(zip(qs,rankings)):
 qid=q['query_id'];ranked=[sentences[sid] for sid in r['sids']];filtered=unique_source_sentences(ranked)
 assert len({(x['doc_id'],x['text']) for x in filtered})==len(filtered)
 assert {x['doc_id'] for x in filtered}=={x['doc_id'] for x in ranked}
 def tokens(ss):return len(enc.encode(prompt(q['query'],[(x['title'],x['text']) for x in ss])))
 d={'query_id':qid,'question':q['query'],'removed_candidates':len(ranked)-len(filtered),'methods':{}}
 for prefix,items in [('recomp',ranked),('dedup',filtered)]:
  for suffix,k in [('s2',2),('s4',4),('s8',8),('s16',16),('budget2905',2905),('budget5746',5746)]:
   name=prefix+'_'+suffix;selected=budget_prefix(items,k,tokens) if suffix.startswith('budget') else items[:k];metrics=evidence_metrics(gold[qid]['evidence_list'],selected,chunks);count=tokens(selected)
   row={'query_id':qid,'question_type':q['question_type'],'method':name,'sentences':len(selected),'chunks':len({x['chunk_id'] for x in selected}),'documents':len({x['doc_id'] for x in selected}),'source_unique_sentences':len({(x['doc_id'],x['text']) for x in selected}),'prompt_tokens':count,'fact_recall':metrics['fact_recall'],'all_evidence':metrics['all_evidence']}
   if prefix=='recomp':
    previous=old[qid,name]
    for key in ['sentences','chunks','documents','prompt_tokens','fact_recall','all_evidence']:assert abs(row[key]-float(previous[key]))<1e-9,(qid,name,key)
    parity+=1
   if suffix.startswith('budget'):assert count<=k
   rows.append(row);d['methods'][name]={'sids':[x['sid'] for x in selected],'kept':metrics['kept']}
 details.append(d)
 if i%100==0:print(f'{i+1}/{len(qs)} {time.perf_counter()-start:.1f}s',flush=True)
# Fixed sentence-count references, predeclared rounding of each method's mean output.
fixed_counts=sorted({math.floor(np.mean([r['sentences'] for r in rows if r['method']==m])+.5) for m in ['recomp_budget2905','recomp_budget5746','dedup_budget2905','dedup_budget5746']})
for q,r in zip(qs,rankings):
 ranked=[sentences[sid] for sid in r['sids']];qid=q['query_id']
 for k in fixed_counts:
  selected=ranked[:k];metrics=evidence_metrics(gold[qid]['evidence_list'],selected,chunks)
  rows.append({'query_id':qid,'question_type':q['question_type'],'method':f'fixed_s{k}','sentences':len(selected),'chunks':len({x['chunk_id'] for x in selected}),'documents':len({x['doc_id'] for x in selected}),'source_unique_sentences':len({(x['doc_id'],x['text']) for x in selected}),'prompt_tokens':len(enc.encode(prompt(q['query'],[(x['title'],x['text']) for x in selected]))),'fact_recall':metrics['fact_recall'],'all_evidence':metrics['all_evidence']})
with (OUT/'per_query.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(OUT/'details.jsonl').write_text('\n'.join(json.dumps(x,ensure_ascii=False) for x in details)+'\n')
manifest={'n':len(qs),'baseline_parity_rows':parity,'fixed_sentence_controls':fixed_counts,'seconds':time.perf_counter()-start,'source_sha256':{str(p.relative_to(EXP)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERE/'protocol.json',HERE/'variant.py',EXP/'recomp/results/rankings.jsonl',EXP/'recomp/results/per_query.csv',EXP/'recomp/cache/sentences.jsonl']}}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2),flush=True)
