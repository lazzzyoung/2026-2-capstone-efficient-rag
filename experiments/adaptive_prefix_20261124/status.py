from common import *
from collections import Counter
out={}
for f in ['pipeline_status.json','progress.json','launcher.json']:
 if (O/f).exists():out[f]=read(O/f)
for split in ['dev','test']:
 routes=lines(O/f'{split}_routes.jsonl');calls=lines(O/f'{split}_calls.jsonl')
 out[split]=dict(routes=len(routes),questions=len(cfg()[split+'_ids']),exit_counts=dict(Counter(r['chosen_k'] for r in routes)),
    calls=len(calls),answer_calls=sum(':answer' in r['key'] for r in calls),measured_call_seconds=sum(r['client_seconds'] for r in calls))
 if (O/f'{split}_controls.json').exists():
  c=read(O/f'{split}_controls.json');out[split]['fixed_controls']=c;out[split]['expected_answer_calls']=len(cfg()[split+'_ids'])*len(c['fixed_k'])
print(json.dumps(out,ensure_ascii=False,indent=2))
