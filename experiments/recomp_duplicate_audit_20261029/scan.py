"""Read-only audit of frozen RECOMP rankings; no model or answer calls."""
from pathlib import Path
import json,re,collections,hashlib,time
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
read=lambda p:[json.loads(l) for l in (ROOT/p).open()]
sentences=read('experiments/recomp/cache/sentences.jsonl');rankings=read('experiments/recomp/results/rankings.jsonl')
qs={r['query_id']:r for r in read('experiments/recomp/results/details.jsonl')}
words=[set(re.findall(r'[a-z0-9]+',x['text'].lower())) for x in sentences]
stop=set('the a an and or of in to on for as is was are were be by it that this with at from its has have had he she his her their they we i you not but'.split())
words=[s-stop for s in words]
candidates={'same_article':{},'different_articles':{}};summary=collections.Counter();exact=[]
for r in rankings:
 qid=r['query_id'];raw=r['sids'][:108];seen=set();ded=[]
 for sid in r['sids']:
  s=sentences[sid];k=(s['doc_id'],s['text'])
  if k not in seen:seen.add(k);ded.append(sid)
  if len(ded)==108:break
 groups=collections.defaultdict(list)
 for pos,sid in enumerate(raw,1):
  s=sentences[sid];groups[(s['doc_id'],s['text'])].append((pos,sid))
 duplicates=[v for v in groups.values() if len(v)>1]
 summary['queries']+=1;summary['raw108_queries_with_same_article_exact']+=bool(duplicates)
 summary['raw108_redundant_same_article_copies']+=sum(len(v)-1 for v in duplicates)
 textgroups=collections.defaultdict(set)
 for sid in ded:textgroups[sentences[sid]['text']].add(sentences[sid]['doc_id'])
 summary['dedup108_queries_with_cross_article_exact']+=any(len(v)>1 for v in textgroups.values())
 if duplicates and len(exact)<100:exact.append({'query_id':qid,'pairs':duplicates,'question':qs[qid]['question']})
 # Candidate discovery only: top 32 selected sentences; lexical overlap is NOT a semantic label.
 for i,a in enumerate(ded[:32]):
  wa=words[a]
  if len(wa)<8:continue
  for j in range(i+1,min(32,len(ded))):
   b=ded[j];wb=words[b]
   if len(wb)<8:continue
   overlap=len(wa&wb);jac=overlap/len(wa|wb);contain=overlap/min(len(wa),len(wb))
   if jac<.42 or contain<.60:continue
   kind='same_article' if sentences[a]['doc_id']==sentences[b]['doc_id'] else 'different_articles'
   pair=tuple(sorted((a,b)))
   rec={'query_id':qid,'sids':[a,b],'selected_ranks':[i+1,j+1],'jaccard':jac,'containment':contain,'question':qs[qid]['question'],'texts':[sentences[a]['text'],sentences[b]['text']],'titles':[sentences[a]['title'],sentences[b]['title']]}
   if pair not in candidates[kind]:candidates[kind][pair]=rec
out={k:sorted(v.values(),key=lambda r:(-r['jaccard'],sum(r['selected_ranks']))) for k,v in candidates.items()}
(OUT/'candidates.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));(OUT/'exact_candidates.json').write_text(json.dumps(exact,ensure_ascii=False,indent=2))
(OUT/'scan_summary.json').write_text(json.dumps(dict(summary),indent=2))
print(dict(summary));print({k:len(v) for k,v in out.items()})
for k,rows in out.items():
 print('\n',k)
 for x in rows[:12]:print(json.dumps(x,ensure_ascii=False))
