"""Frozen-rule routing replay with paired quality/cost comparisons."""
import json,csv,hashlib
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;R=P/'results';rng=np.random.default_rng(20261007)
q=json.load(open(R/'test_questions.json'));pred=json.load(open(R/'official_routes.json'));a=np.load(R/'replay.npz')['metrics'];n=len(q);ix=np.arange(n);ds=np.array([r['dataset_name'] for r in q]);datasets=sorted(set(ds));groups=[np.where(ds==s)[0] for s in datasets]
assert [r['id'] for r in q]==[r['id'] for r in pred]
b=np.array(['ABC'.index(r['baseline']) for r in pred]);m=np.array(['ABC'.index(r['fallback']) for r in pred]);prob=np.array([r['probabilities'] for r in pred]);assert np.array_equal(m,np.where((b!=2)&(prob.max(1)<.6),2,b))
correct=np.array([[r['official_success'][c] for c in 'ABC'] for r in q]);assert np.array_equal(correct,a[:,:,0].astype(bool))
label=np.where(correct.any(1),correct.argmax(1),-1);oracle=np.where(label<0,1,label)
choices={'all_A':np.zeros(n,int),'all_B':np.ones(n,int),'all_C':np.full(n,2,int),'router':b,'fallback':m,'oracle':oracle}
arr={name:a[ix,k] for name,k in choices.items()}
def aggregate(k,v):
 return {'em':float(v[:,0].mean()),'em_count':int(v[:,0].sum()),'f1':float(v[:,1].mean()),'acc':float(v[:,2].mean()),'steps':float(v[:,3].mean()),'step_p95':float(np.percentile(v[:,3],95)),'route_counts':{c:int(np.sum(k==j)) for j,c in enumerate('ABC')}}
summary={'n':n,'methods':{name:aggregate(k,arr[name]) for name,k in choices.items()},'by_dataset':{},'labelled_subset':{},'changed_questions':int(np.sum(m!=b))}
for d in datasets:
 z=ds==d;summary['by_dataset'][d]={name:aggregate(k[z],arr[name][z]) for name,k in choices.items()}
valid=label>=0
for name in ['router','fallback']:
 k=choices[name];cm=np.zeros((3,3),int)
 for l,p in zip(label[valid],k[valid]):cm[l,p]+=1
 summary['labelled_subset'][name]={'n':int(valid.sum()),'accuracy':float(np.mean(k[valid]==label[valid])),'confusion':cm.tolist(),'class_counts':np.bincount(label[valid],minlength=3).tolist()}
# Same expected step budget: query-independent B/C or A/B mixture, not actual deployment.
mixtures={}
for name in ['router','fallback']:
 cost=arr[name][:,3].mean();lo,hi=('all_B','all_C') if cost>=1 else ('all_A','all_B');lv,hv=arr[lo],arr[hi];w=float((cost-lv[:,3].mean())/(hv[:,3].mean()-lv[:,3].mean()));assert 0<=w<=1
 v=(1-w)*lv+w*hv;mixtures[name]=v
 summary.setdefault('cost_matched_mixture',{})[name]={'low':lo,'high':hi,'high_probability':w,'expected_em':float(v[:,0].mean()),'expected_f1':float(v[:,1].mean()),'expected_steps':float(v[:,3].mean()),'f1_gap':float((arr[name][:,1]-v[:,1]).mean())}
# Paired stratified bootstrap; no re-training and no threshold fitting on test set.
diffs={'fallback_minus_router':arr['fallback']-arr['router'],'router_minus_mixture':arr['router']-mixtures['router'],'fallback_minus_mixture':arr['fallback']-mixtures['fallback']}
for name,diff in diffs.items():
 boots=np.array([diff[np.concatenate([rng.choice(g,len(g),replace=True) for g in groups])].mean(0) for _ in range(2000)])
 summary.setdefault('paired',{})[name]={'difference':diff.mean(0).tolist(),'ci95_low':np.quantile(boots,.025,axis=0).tolist(),'ci95_high':np.quantile(boots,.975,axis=0).tolist(),'em_wins':int(np.sum(diff[:,0]>0)),'em_losses':int(np.sum(diff[:,0]<0))}
# Route-count-matched random routing (step budgets vary with questions).
for name in ['router','fallback']:
 vals=np.array([a[ix,rng.permutation(choices[name])].mean(0) for _ in range(1000)])
 summary.setdefault('same_route_count_random',{})[name]={'mean':vals.mean(0).tolist(),'q025':np.quantile(vals,.025,axis=0).tolist(),'q975':np.quantile(vals,.975,axis=0).tolist(),'observed_f1_above_fraction':float(np.mean(arr[name][:,1].mean()>vals[:,1]))}
# Modification-specific control: randomly upgrade the same numbers of A/B decisions.
vals=[]
for _ in range(1000):
 route=b.copy()
 for c in [0,1]:
  pool=np.where(b==c)[0];count=int(np.sum((b==c)&(m==2)));route[rng.choice(pool,count,replace=False)]=2
 vals.append(a[ix,route].mean(0))
vals=np.array(vals);summary['random_upgrade']={'mean':vals.mean(0).tolist(),'q025':np.quantile(vals,.025,axis=0).tolist(),'q975':np.quantile(vals,.975,axis=0).tolist(),'observed_f1_above_fraction':float(np.mean(arr['fallback'][:,1].mean()>vals[:,1]))}
# Confidence reliability is empirical, not a calibrated probability guarantee.
summary['confidence_bins']=[]
for lo,hi in [(0,.6),(.6,.8),(.8,1.000001)]:
 z=(prob.max(1)>=lo)&(prob.max(1)<hi);v=z&valid
 summary['confidence_bins'].append({'low':lo,'high':min(hi,1),'n':int(z.sum()),'labelled_n':int(v.sum()),'label_accuracy':float(np.mean(b[v]==label[v])) if v.any() else None,'cached_answer_em':float(arr['router'][z,0].mean()) if z.any() else None})
ood=json.load(open(R/'multihop_routes.json'));summary['multihop_route_only']={'n':len(ood),'baseline':dict(zip('ABC',[sum(r['baseline']==c for r in ood) for c in 'ABC'])),'fallback':dict(zip('ABC',[sum(r['fallback']==c for r in ood) for c in 'ABC'])),'changed':sum(r['baseline']!=r['fallback'] for r in ood),'mean_question_tokens':float(np.mean([r['question_tokens'] for r in ood])),'quality':None,'actual_retrievals':None}
answers=json.load(open(R/'saved_answers.json'));cases={}
for name,cond in [('recovered',(arr['fallback'][:,0]>arr['router'][:,0])),('lost',(arr['fallback'][:,0]<arr['router'][:,0])),('extra_work_no_gain',(m!=b)&(arr['fallback'][:,0]==arr['router'][:,0]))]:
 cases[name]=[]
 for i in np.where(cond)[0][:3]:
  cases[name].append({'id':q[i]['id'],'dataset':q[i]['dataset_name'],'question':q[i]['question'],'confidence':float(prob[i].max()),'before':'ABC'[b[i]],'after':'ABC'[m[i]],'answers':answers['predictions'][str(i)],'gold':answers['references'][str(i)],'before_metrics':arr['router'][i].tolist(),'after_metrics':arr['fallback'][i].tolist()})
summary['cases']=cases;summary['timing']=json.load(open(R/'timing.json'));summary['checkpoint']=json.load(open(R/'checkpoint.json'));summary['training']=json.load(open(R/'training_complete.json'))
summary['greedy_outside_ABC_count']=sum(not r['greedy_is_ABC'] for r in pred)
(R/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
with (R/'per_query.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['id','dataset','baseline','fallback','confidence','baseline_em','fallback_em','baseline_f1','fallback_f1','baseline_steps','fallback_steps'])
 for i in ix:w.writerow([q[i]['id'],ds[i],'ABC'[b[i]],'ABC'[m[i]],prob[i].max(),*arr['router'][i,[0]],*arr['fallback'][i,[0]],*arr['router'][i,[1]],*arr['fallback'][i,[1]],*arr['router'][i,[3]],*arr['fallback'][i,[3]]])
# Important numerical and isolation checks; inherited artefact scores are not forced to match.
splits=json.load(open(R/'split.json'));train=json.load(open(P/'official/classifier/data/musique_hotpot_wiki2_nq_tqa_sqd/flan_t5_xl/binary_silver/train.json'))
norm=lambda s:' '.join(s.lower().split());assert not ({norm(x['question']) for x in train}&{norm(x['question']) for x in q})
assert not ({norm(train[i]['question']) for i in splits['train']}&{norm(train[i]['question']) for i in splits['validation']})
assert a.shape==(3000,3,4);assert np.allclose(prob.sum(1),1);assert np.isfinite(a).all();assert np.all(arr['fallback'][:,3]>=arr['router'][:,3]);assert all(np.sum(ds==d)==500 for d in datasets)
audit=json.load(open(R/'replay_audit.json'));mismatches=[x for x in audit if not(x['em_matches_round3'] and x['f1_matches_round3'])]
validation={'status':'passed','scope':'T5-small routing + cached-answer replay + confidence intervention; not full paper reproduction','checks':['3000 queries x 3 cached routes complete','9000 recomputed EM flags exactly match official correct-ID labels','train/validation/test normalized question overlap absent','threshold 0.60 and checkpoint selected without test outcomes','all changed routes are low-confidence A/B -> C','no new answer generation'],'archived_aggregate_metric_mismatches':mismatches,'metric_note':'uniform official SQuAD helper + answer_extractor over processed answer spans; differs from native alias-aware scoring and some archived metrics; do not equate with paper table','hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [R/'summary.json',R/'per_query.csv',R/'replay.npz',P/'protocol.json']}}
(R/'validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2));print(json.dumps({k:summary[k] for k in ['methods','changed_questions','paired','multihop_route_only']},indent=2))
