from pathlib import Path
import json,csv,math,collections,hashlib
import numpy as np
HERE=Path(__file__).parent;EXP=HERE.parent;OUT=HERE/'results';rows=list(csv.DictReader((OUT/'per_query.csv').open()));fixed=np.load(EXP/'car_study/results/fixed_topk.npz');ids=fixed['query_ids'].tolist();n=len(ids);top40=fixed['all_evidence'][:,-1];topn=int(top40.sum());methods={};arrays={}
def ci(a,b):
 d=np.asarray(a,dtype=int)-np.asarray(b,dtype=int);v,c=np.unique(d,return_counts=True);rng=np.random.default_rng(20261007);boots=rng.multinomial(n,c/n,size=10000)@v/n;return (np.percentile(boots,[2.5,97.5])*100).tolist()
for name in sorted({x['method'] for x in rows}):
 rs={int(r['query_id']):r for r in rows if r['method']==name};assert set(rs)==set(ids)
 a={k:np.array([float(rs[i][k]) for i in ids]) for k in ['sentences','chunks','documents','source_unique_sentences','prompt_tokens','fact_recall','all_evidence']};arrays[name]=a;z={k:float(v.mean()) for k,v in a.items()};z.update(all_evidence_count=int(a['all_evidence'].sum()),token_saving_vs_top40=1-a['prompt_tokens'].mean()/fixed['tokens'][:,-1].mean(),successes_retained_vs_top40=float(a['all_evidence'].sum()/topn),sentence_histogram=dict(sorted(collections.Counter(map(int,a['sentences'])).items())),min_sentences=int(a['sentences'].min()),median_sentences=float(np.median(a['sentences'])),max_sentences=int(a['sentences'].max()),mean_duplicate_sentences=float(np.mean(a['sentences']-a['source_unique_sentences'])),queries_with_source_duplicates=int(np.sum(a['sentences']>a['source_unique_sentences'])))
 methods[name]=z
comparisons={}
for suffix in ['s2','s4','s8','s16','budget2905','budget5746']:
 raw='recomp_'+suffix;new='dedup_'+suffix;a,b=arrays[raw],arrays[new];interval=ci(b['all_evidence'],a['all_evidence']);change=b['prompt_tokens'].mean()/a['prompt_tokens'].mean()-1
 comparisons[suffix]={'wins':int(np.sum(b['all_evidence']>a['all_evidence'])),'losses':int(np.sum(b['all_evidence']<a['all_evidence'])),'quality_delta_count':int(b['all_evidence'].sum()-a['all_evidence'].sum()),'quality_delta_pp':float((b['all_evidence'].mean()-a['all_evidence'].mean())*100),'paired_ci95_pp':interval,'token_delta':float(b['prompt_tokens'].mean()-a['prompt_tokens'].mean()),'token_delta_pct':float(change*100),'improvement_under_declared_rule':bool(interval[0]>0 and change<=.01)}
refs={};fixedsummary=json.loads((EXP/'car_study/results/fixed_topk_summary.json').read_text())
for name,z in methods.items():
 k=int(np.clip(math.floor(z['chunks']+.5),1,40));below=[x for x in fixedsummary if x['prompt_tokens']<=z['prompt_tokens']];above=[x for x in fixedsummary if x['prompt_tokens']>=z['prompt_tokens']];lo=below[-1] if below else None;hi=above[0] if above else None
 closest=min(fixedsummary,key=lambda x:abs(x['prompt_tokens']-z['prompt_tokens']));fk=closest['k'];refs[name]={'source_chunk_k':k,'source_chunk_control':fixedsummary[k-1],'nearest_token_k':fk,'nearest_token_control':closest,'token_bracket':[lo,hi],'token_delta_pct':(z['prompt_tokens']/closest['prompt_tokens']-1)*100,'quality_delta_pp':(z['all_evidence']-closest['all_evidence'])*100,'quality_delta_count':z['all_evidence_count']-closest['all_evidence_count'],'paired_ci95_pp':ci(arrays[name]['all_evidence'],fixed['all_evidence'][:,fk-1]),'fixed_sentence_k':math.floor(z['sentences']+.5)}
# Inspect actual changes without using gold to choose outputs.
details=[json.loads(x) for x in (OUT/'details.jsonl').read_text().splitlines()];sentences=[json.loads(x) for x in (EXP/'recomp/cache/sentences.jsonl').read_text().splitlines()];examples=[]
a,b=arrays['recomp_budget5746'],arrays['dedup_budget5746']
for label,condition in [('recovered',b['all_evidence']>a['all_evidence']),('lost',b['all_evidence']<a['all_evidence']),('no_gain_despite_replacements',(b['all_evidence']==a['all_evidence'])&(a['all_evidence']==0)&(a['sentences']>a['source_unique_sentences']))]:
 pos=next((i for i,v in enumerate(condition) if v),None)
 if pos is None:continue
 d=details[pos];raw=d['methods']['recomp_budget5746'];new=d['methods']['dedup_budget5746'];rs=set(raw['sids']);ns=set(new['sids']);examples.append({'kind':label,'query_id':ids[pos],'question':d['question'],'before_kept':raw['kept'],'after_kept':new['kept'],'before_sentences':int(a['sentences'][pos]),'after_sentences':int(b['sentences'][pos]),'before_tokens':int(a['prompt_tokens'][pos]),'after_tokens':int(b['prompt_tokens'][pos]),'removed':[sentences[x] for x in raw['sids'] if x not in ns][:4],'added':[sentences[x] for x in new['sids'] if x not in rs][:4]})
result={'n':n,'top40_success':topn,'methods':methods,'comparisons':comparisons,'references':refs,'fixed_document_controls':[fixedsummary[k-1] for k in [40,20,10,5]],'primary_decision':comparisons['budget5746']['improvement_under_declared_rule'],'scope':'exact source-specific gold retention, not answer accuracy','source_sha256':{str(p.relative_to(EXP)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [OUT/'per_query.csv',HERE/'protocol.json',EXP/'car_study/results/fixed_topk.npz']}}
(OUT/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));(OUT/'examples.json').write_text(json.dumps(examples,ensure_ascii=False,indent=2));print(json.dumps({'comparisons':comparisons,'budget_methods':{k:v for k,v in methods.items() if 'budget' in k}},ensure_ascii=False,indent=2))
