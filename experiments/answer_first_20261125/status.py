from common import *
out={}
for f in ['pipeline_status.json','progress.json','launcher.json']:
 if (O/f).exists():out[f]=read(O/f)
for split in ['test','pilot']:
 rr=lines(O/f'{split}_calls.jsonl');ids=cfg()[split+'_ids'];keys={r['key'] for r in rr}
 out[split]=dict(questions=len(ids),base_questions_complete=sum(all(f'{i}:answer{k}' in keys for k in [5,10,20,40]) for i in ids),calls=len(rr),
  base_calls=sum(r['key'].split(':')[-1] in ['answer5','answer10','answer20','answer40'] for r in rr),citation_calls=sum(r['key'].endswith(':citation10') for r in rr),
  measured_call_seconds=sum(r['client_seconds'] for r in rr),sleep_suspected_calls=sum(r['sleep_suspected'] for r in rr))
 if (O/f'{split}_controls.json').exists():
  c=read(O/f'{split}_controls.json');out[split]['controls']=c;out[split]['expected_calls']=len(ids)*(len(c['fixed_k'])+(split=='pilot'))
print(json.dumps(out,ensure_ascii=False,indent=2))
