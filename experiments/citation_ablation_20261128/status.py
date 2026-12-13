from core import *
for f in ['launcher.json','pipeline_status.json','progress.json','selected.json','evaluation_plan.json']:
 if (O/f).exists():
  j=read(O/f)
  if f=='selected.json':j={k:v for k,v in j.items() if k!='development'}
  print(f,json.dumps(j,ensure_ascii=False))
for split in ['development','block1','block2']:
 rows=lines(O/f'{split}_calls.jsonl')
 print(split,dict(calls=len(rows),questions=len({r['query_id'] for r in rows}),elapsed_request_seconds=sum(r['client_seconds'] for r in rows)))
