"""Post-hoc diagnosis and cached-answer replay; no new model calls or rule validation."""
from pathlib import Path
import sys,json,re,datetime,hashlib,collections
H=Path(__file__).resolve().parent;R=H.parents[1];BASE=R/'experiments/adaptive_prefix_20261124';O=H/'results'
sys.path.insert(0,str(BASE))
from common import read,lines,save,sha,np

def unknown(text):return bool(re.fullmatch(r'unknown[\s.!]*',text.strip().lower()))
def pair(a,b):
 ids=sorted(a);rng=np.random.default_rng(20261125);diff=np.array([a[i]['em']-b[i]['em'] for i in ids]);sums=np.zeros(10000)
 for typ in sorted({a[i]['question_type'] for i in ids}):
  ix=[j for j,i in enumerate(ids) if a[i]['question_type']==typ];sums+=diff[rng.choice(ix,size=(10000,len(ix)),replace=True)].sum(axis=1)
 return dict(diff_pp=100*float(diff.mean()),ci95_pp=(100*np.percentile(sums/len(ids),[2.5,97.5])).tolist(),wins=[i for i,d in zip(ids,diff) if d>0],losses=[i for i,d in zip(ids,diff) if d<0])
def summary(rows):
 keys=['em','f1','final_prompt_tokens','cumulative_input_tokens','cumulative_output_tokens','total_seconds','all_evidence','fact_recall','calls']
 s={k:float(np.mean([x[k] for x in rows])) for k in keys};s.update(n=len(rows),correct=sum(x['em'] for x in rows),time_p95=float(np.percentile([x['total_seconds'] for x in rows],95)))
 return s
def timing_audit(split):
 tz=datetime.timezone(datetime.timedelta(hours=9));sleep=None;spans=[]
 for line in (H/'sleep_events.txt').read_text().splitlines():
  t=datetime.datetime.strptime(line[:25],'%Y-%m-%d %H:%M:%S %z')
  if 'Entering Sleep state' in line:
   if sleep is None:sleep=t
  elif ('Wake from' in line or 'DarkWake from' in line) and sleep is not None:
   spans.append((sleep,t));sleep=None
 starts={}
 for line in (BASE/f'results/{split}.log').read_text().splitlines():
  match=re.match(r'^CALL (?:dev|test) (\S+) (.+)$',line)
  if match:starts[match[1]]=datetime.datetime.fromisoformat(match[2])
 affected=[]
 for c in lines(BASE/f'results/{split}_calls.jsonl'):
  start=starts[c['key']];end=datetime.datetime.fromisoformat(c['recorded_at']);overlap=sum(max(0,(min(end,b)-max(start,a)).total_seconds()) for a,b in spans)
  wall=(end-start).total_seconds();excess=wall-c['client_seconds']-c['cache_reset_seconds']
  if overlap>0 or excess>30:affected.append(dict(key=c['key'],query_id=int(c['key'].split(':')[0]),sleep_overlap_seconds=overlap,unaccounted_wall_seconds=excess))
 return dict(rule='Exclude entire query from every method if any recorded call intersects logged system sleep or unaccounted wall interval exceeds30s. This is a sensitivity audit, not randomized hardware control.',affected_calls=affected,excluded_query_ids=sorted({a['query_id'] for a in affected}))
def run(split):
 rows=read(BASE/f'results/{split}_logical.json');by={(r['query_id'],r['method']):r for r in rows};routes=lines(BASE/f'results/{split}_routes.jsonl');ids=sorted({r['query_id'] for r in rows});trend={r['query_id']:r['rows'] for r in lines(BASE/f'results/{split}_trend.jsonl')}
 report=dict(gates={},replays={},timing=timing_audit(split));clean=set(ids)-set(report['timing']['excluded_query_ids']);report['timing']['matched_clean_n']=len(clean)
 report['timing']['clean_methods']={m:summary([r for r in rows if r['method']==m and r['query_id'] in clean]) for m in sorted({r['method'] for r in rows})}
 for k in [10,20]:
  vlist=[(r,v) for r in routes for v in r['visits'] if v['k']==k];categories=collections.Counter();gold_expand=[]
  for r,v in vlist:
   category='invalid_parse' if not v['parse_valid'] else 'stop' if v['ready'] else 'all_verified_but_global_false' if all(x['verified'] for x in v['checks']) else 'global_true_but_unverified_requirement' if v['model_sufficient'] else 'missing_support_and_global_false'
   categories[category]+=1
   if not v['ready'] and trend[r['query_id']][k-1]['all_evidence']:gold_expand.append(r['query_id'])
  report['gates'][k]=dict(n=len(vlist),categories=dict(categories),all_gold_present_but_expanded=gold_expand)
 report['requirements_fallback_ids']=[r['query_id'] for r in routes if r['requirements_fallback']]
 for name,levels in [('unknown10to40',[10,40]),('unknown10to20to40',[10,20,40])]:
  replay=[]
  for qid in ids:
   visits=[]
   for k in levels:
    final=by[qid,f'top{k}'];visits.append(final)
    if not unknown(final['prediction']):break
   row=final.copy();row.update(method=name,visited_k=[x['chosen_k'] for x in visits],calls=len(visits),
    cumulative_input_tokens=sum(x['final_prompt_tokens'] for x in visits),cumulative_output_tokens=sum(x['cumulative_output_tokens'] for x in visits),
    total_seconds=sum(x['total_seconds'] for x in visits))
   replay.append(row)
  rby={r['query_id']:r for r in replay}
  report['replays'][name]=dict(summary=summary(replay),matched_clean_timing=summary([r for r in replay if r['query_id'] in clean]),
    exit_counts=dict(collections.Counter(r['chosen_k'] for r in replay)),paired={m:pair(rby,{i:by[i,m] for i in ids}) for m in ['top10','top20','top40']})
  save(O/f'{split}_{name}_replay.json',replay)
 directwrong=[i for i in ids if not unknown(by[i,'top10']['prediction']) and not by[i,'top10']['em']]
 report['non_unknown_top10_errors']=dict(ids=directwrong,top40_could_correct=[i for i in directwrong if by[i,'top40']['em']])
 report['top10_to_top40']=pair({i:by[i,'top40'] for i in ids},{i:by[i,'top10'] for i in ids})
 report['all_gold20_expanded40']=[r['query_id'] for r in routes if r['chosen_k']==40 and trend[r['query_id']][19]['all_evidence']]
 return report
def main():
 result=dict(scope='Post-hoc exploration on already observed dev30/test100. Replays reuse exact stored final answers; no fresh inference or independent validation. Unknown alone cannot detect confident wrong answers. Timing is sum of component calls and reported on a common sleep-screened subset.',splits={s:run(s) for s in ['dev','test']})
 paths=list((BASE/'results').glob('*_logical.json'))+list((BASE/'results').glob('*_routes.jsonl'))+list((BASE/'results').glob('*_calls.jsonl'))
 result['source_sha256']={str(p.relative_to(R)):sha(p) for p in paths}
 save(O/'audit.json',result)
 print(json.dumps({s:{'replays':r['replays'],'timing_excluded':r['timing']['excluded_query_ids'],'clean_n':r['timing']['matched_clean_n']} for s,r in result['splits'].items()},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
