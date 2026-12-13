"""Read-only diagnosis of the finished 200-question study. No new LLM calls."""
import importlib.util,sys
from pathlib import Path
H=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('generation_factors',H/'study.py')
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
import json,re,collections,html

def norm(t):return re.sub(r'\s+',' ',t.strip().lower())
def unknown(t):return bool(re.fullmatch(r'unknown[.!\s]*',t.strip().lower()))
def main():
 data=s.previous.inputs();enc=s.old.tokenizer();rows=sum([s.lines(s.previous.O/f'block{i}_calls.jsonl') for i in [1,2]],[])
 grouped=collections.defaultdict(dict)
 for r in rows:grouped[r['query_id']][r['method']]=r
 methods=['top10','task_json10','citation10','citation_meta10'];parts=[]
 for qid,rr in grouped.items():
  q=data[0][qid];docs=[data[1][d['chunk_id']] for d in q['top40'][:10]]
  headers='\n\n'.join(f'Document {rank}: {d["title"]}\n' for rank,d in enumerate(docs,1))
  raw,_=s.previous.context(docs,data[2],data[3]);numbered,_=s.previous.context(docs,data[2],data[3],True)
  meta,_=s.previous.context(docs,data[2],data[3],True,data[4]);tail='\n\nQuestion: '+q['query']
  count=lambda t:s.old.tokens(enc,s.old.render(t))
  empty=count('');question=count(tail);titles=count(headers+tail);body=count(raw+tail);ids=count(numbered+tail);metadata=count(meta+tail)
  for m in methods:
   r=rr[m];number=m in ['citation10','citation_meta10'];hasmeta=m=='citation_meta10';context_count=metadata if hasmeta else ids if number else body
   comp=dict(wrapper_and_bos=empty,question_and_separator=question-empty,document_labels_and_titles=titles-question,
    body=body-titles,sentence_number_delta=ids-body if number else 0,metadata_delta=metadata-ids if hasmeta else 0,
    instruction_and_answer_cue_delta=r['input_tokens']-context_count)
   assert sum(comp.values())==r['input_tokens'];assert s.old.tokens(enc,r['prompt'])==r['input_tokens']
   parts.append(dict(query_id=qid,method=m,components=comp,input_tokens=r['input_tokens'],output_tokens=r['output_tokens'],output_limit=r['limit']))
 average={m:{k:float(s.np.mean([r['components'][k] for r in parts if r['method']==m])) for k in parts[0]['components']} for m in methods}
 changes={}
 for m in methods[1:]:
  wins=[i for i,d in grouped.items() if d[m]['em']>d['top10']['em']];losses=[i for i,d in grouped.items() if d[m]['em']<d['top10']['em']]
  changes[m]=dict(wins=wins,losses=losses,wins_from_unknown=[i for i in wins if unknown(grouped[i]['top10']['prediction'])],
   wins_from_nonunknown=[i for i in wins if not unknown(grouped[i]['top10']['prediction'])],
   by_gold_answer_class={cl:dict(n=sum((norm(d['top10']['gold_answer']) in ['yes','no'])==yn for d in grouped.values()),
    old_correct=sum(d['top10']['em'] for d in grouped.values() if (norm(d['top10']['gold_answer']) in ['yes','no'])==yn),
    new_correct=sum(d[m]['em'] for d in grouped.values() if (norm(d['top10']['gold_answer']) in ['yes','no'])==yn)) for cl,yn in [('yes_no',True),('other',False)]},
   output_distribution=dict(collections.Counter(norm(d[m]['prediction']) if norm(d[m]['prediction']) in ['yes','no'] or unknown(d[m]['prediction']) else 'other' for d in grouped.values())),
   by_question_type={typ:dict(wins=[i for i in wins if grouped[i][m]['question_type']==typ],losses=[i for i in losses if grouped[i][m]['question_type']==typ]) for typ in ['comparison_query','inference_query','temporal_query']})
 cases=[]
 for qid in [290,724,2405]:
  d=grouped[qid];r=d['citation10'];links=[]
  for e in r['citation'].get('evidence',[]):
   links.append(dict(condition=e['condition'],sentences=[dict(id=k,text=r['valid_ids'].get(k),id_exists=k in r['valid_ids']) for k in e['sentence_ids']]))
  note={290:'기존 Gary Wang에서 Sam Bankman-Fried로 변경. 지시문이 인물 혼동에 영향을 주었을 가능성이나 내부 원인은 미확인.',
        724:'정답 Yes와 별개로 D6S7은 인도 선수 계약 내용이며 잉글랜드 선수 출전 가능성을 뒷받침하지 않음. D7S11도 기사 전체에 출전 문제 언급이 없다는 부재 주장을 단독으로 증명하지 않음.',
        2405:'기존 New Zealand와 정답 All Blacks는 같은 뉴질랜드 럭비 대표팀을 지칭할 수 있음. EM 개선을 모두 새로운 사실 추론 성공으로 해석하면 안 됨.'}[qid]
  cases.append(dict(query_id=qid,question=r['question'],gold=r['gold_answer'],predictions={m:d[m]['prediction'] for m in methods},citation_links=links,manual_note=note))
 summary=dict(source=str(s.previous.O),n=200,created_at=s.now(),token_components_mean=average,
  token_attribution='Exact telescoping token differences in fixed order: wrapper, question, labels/titles, body, numbering, metadata, instructions. Order-dependent BPE boundary allocation, not unique intrinsic per-part counts. API format schema is not included in reported prompt_eval_count.',
  outputs={m:dict(mean=float(s.np.mean([r['output_tokens'] for r in parts if r['method']==m])),p95=float(s.np.percentile([r['output_tokens'] for r in parts if r['method']==m],95)),limit=next(r['output_limit'] for r in parts if r['method']==m)) for m in methods},
  changes=changes,cases=cases,case_scope='Purposive diagnostic examples, not a representative estimate of semantic citation accuracy. No automated semantic entailment judgment.')
 s.save(s.O/'historical_audit.json',summary);s.save(s.O/'token_components.json',parts)
 # A stratified review queue with full source texts; pending fields are never scored automatically.
 rng=s.random.Random(20261202);queue=[]
 strata={label:[i for i,d in grouped.items() if label==('improved' if d['citation10']['em']>d['top10']['em'] else 'worsened' if d['citation10']['em']<d['top10']['em'] else 'stable_correct' if d['citation10']['em'] else 'stable_wrong')] for label in ['improved','worsened','stable_correct','stable_wrong']}
 for label,ids0 in strata.items():
  picked=rng.sample(sorted(ids0),min(8,len(ids0)))
  for qid in picked:
   r=grouped[qid]['citation10'];queue.append(dict(query_id=qid,stratum=label,question=r['question'],prediction=r['prediction'],gold=r['gold_answer'],evidence=r['citation'].get('evidence'),valid_ids=r['valid_ids'],prompt=r['prompt'],review_status='pending',condition_coverage=None,citation_support=None,review_notes=None))
 s.save(s.O/'citation_review_queue.json',queue)
 print(json.dumps(dict(n=200,components=average,changes={m:dict(wins=len(v['wins']),losses=len(v['losses']),unknown_recoveries=len(v['wins_from_unknown']),by_answer_class=v['by_gold_answer_class']) for m,v in changes.items()},review_queue=len(queue)),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
