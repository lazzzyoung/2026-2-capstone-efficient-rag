"""Extract metrics from author-published predictions; never generate answers."""
import ast,collections,json,re,string,hashlib
from pathlib import Path
import ftfy,numpy as np
P=Path(__file__).resolve().parent;R=P/'results';R.mkdir(exist_ok=True)
def functions(file,names,ns):
 tree=ast.parse(file.read_text());body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in names];assert {x.name for x in body}==set(names)
 exec(compile(ast.Module(body=body,type_ignores=[]),str(file),'exec'),ns);return ns
ns=functions(P/'sources/metrics/squad_answer_em_f1.py',['normalize_answer','get_tokens','compute_exact','compute_f1'],{'re':re,'string':string,'collections':collections})
ns=functions(P/'sources/evaluate_final_acc.py',['answer_extractor'],ns)
base=P/'official';test=json.load(open(base/'classifier/data/musique_hotpot_wiki2_nq_tqa_sqd/predict.json'))
metric=np.zeros((len(test),3,4));predictions={};references={};checks=[]
steps=json.load(open(base/'predictions/test/ircot_qa_flan_t5_xl/total/stepNum.json'))
for dataset in sorted({r['dataset_name'] for r in test}):
 truth={r['question_id']:r for r in map(json.loads,(base/'processed_data'/dataset/'test_subsampled.jsonl').read_text().splitlines())}
 for route,prefix in enumerate(['nor','oner','ircot']):
  folder=list((base/'predictions/test').glob(f'{prefix}_qa_flan_t5_xl_{dataset}____*'));assert len(folder)==1
  f=folder[0]/f'prediction__{dataset}_to_{dataset}__test_subsampled.json';p=json.load(open(f))
  indices=[i for i,r in enumerate(test) if r['dataset_name']==dataset];assert len(indices)==500
  correct_ids=json.load(open(folder[0]/f'zero_single_multi_classification__{dataset}_to_{dataset}__test_subsampled.json'))
  for i in indices:
   q=test[i];qid=q['id'];pr=p[qid]
   if isinstance(pr,str):
    if pr.strip().startswith('[') or pr.strip().endswith(']'):pr=[e for e in pr.replace('"','').replace('[','').replace(']','').split(',')]
    else:pr=[pr]
   pred=ftfy.fix_text(ns['answer_extractor'](str(pr[0])));gold=[ftfy.fix_text(x) for x in truth[qid]['answers_objects'][0]['spans']]
   em=max(ns['compute_exact'](g,pred) for g in gold);f1=max(ns['compute_f1'](g,pred) for g in gold)
   acc=int(any(ns['normalize_answer'](g) in ns['normalize_answer'](pred) for g in gold))
   step=(0 if route==0 else 1 if route==1 else steps[qid]);metric[i,route]=[em,f1,acc,step]
   # Official correct-ID lists are the labels used in classifier data.
   q.setdefault('official_success',{})['ABC'[route]]=qid in correct_ids
   predictions.setdefault(str(i),{})['ABC'[route]]=pred;references[str(i)]=gold
  saved=json.load(open(folder[0]/f'evaluation_metrics__{dataset}_to_{dataset}__test_subsampled.json'))
  actual=metric[indices,route].mean(0)
  checks.append({'dataset':dataset,'route':'ABC'[route],'em':float(actual[0]),'f1':float(actual[1]),'steps':float(actual[3]),'official_em':saved['em'],'official_f1':saved['f1'],'em_matches_round3':bool(round(actual[0],3)==saved['em']),'f1_matches_round3':bool(round(actual[1],3)==saved['f1'])})
np.savez_compressed(R/'replay.npz',metrics=metric)
(R/'test_questions.json').write_text(json.dumps(test,ensure_ascii=False))
(R/'saved_answers.json').write_text(json.dumps({'predictions':predictions,'references':references},ensure_ascii=False))
(R/'replay_audit.json').write_text(json.dumps(checks,indent=2))
print(json.dumps(checks,indent=2));print('route mean',metric.mean(0).tolist())
