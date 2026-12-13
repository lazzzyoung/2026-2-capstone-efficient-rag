from pathlib import Path
import json,datetime
H=Path(__file__).parent;O=H/'results'
def main():
 cfg=json.loads((H/'protocol.json').read_text());state=json.loads((O/'pipeline_status.json').read_text());out={'stage':'failed' if state.get('state')=='failed' else state['stage']}
 lp=O/'preprocessing_long.jsonl';l=[json.loads(x) for x in lp.open()] if lp.exists() else [];out['long_preprocessing']=len(l)
 ap=O/'answers.jsonl';a=[json.loads(x) for x in ap.open()] if ap.exists() else [];out.update(answers=len(a),total=cfg['distinct_generation_requests'],token_mismatches=sum(not r['token_count_match'] for r in a),truncated=sum(r.get('output_truncated',False) for r in a))
 if a:
  wall=sum(r['client_wall_seconds'] for r in a);tokens=sum(r['expected_prompt_tokens'] for r in a);jobs=[json.loads(x) for x in (O/'jobs.jsonl').open()];remaining=sum(r['expected_prompt_tokens'] for i,r in enumerate(jobs) if i not in {x['job_id'] for x in a});out['remaining_minutes_rough']=round(remaining/tokens*wall/60,1);out['last']=a[-1]['query_id'],a[-1]['method'];out['last_seconds']=round(a[-1]['client_wall_seconds'],1)
 print(json.dumps(out,ensure_ascii=False))
 if state['stage']=='long_preprocessing':
  from status import render_progress
  render_progress()
if __name__=='__main__':main()
