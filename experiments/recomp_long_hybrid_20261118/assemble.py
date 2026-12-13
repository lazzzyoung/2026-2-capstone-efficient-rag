from hc import *
import sys,statistics
sys.path.insert(0,str(FIRST));import common as base

def main():
    c=read(H/'protocol.json');d=base.data();enc=base.tokenizer();gold=read(E/'car/multihop_data/MultiHopRAG.json')
    prepared={r['query_id']:r for r in lines(O/'prepared.jsonl')};rows=lines(O/'compressed.jsonl')
    assert len(rows)==60
    for qid in c['query_ids']:
        p=prepared[qid];q=d['qs'][qid];a=p['baseline'];a.update(query_id=qid,question=q['query'],question_type=q['question_type'],gold_answer=q['answer'],token_cap=p['token_cap'],underfill_tokens=0)
        a.update(base.evidence(gold[qid]['evidence_list'],[d['sentences'][sid] for sid in a['sids']],d['rc']));rows.append(a)
    trend=[]
    for qid in c['query_ids']:
        q=d['qs'][qid]
        for k in range(1,41):
            t=time.perf_counter();ids=[x['chunk_id'] for x in q['top40'][:k]];sel=time.perf_counter()-t
            t=time.perf_counter();p=base.render(base.prompt(q['query'],[(d['chunks'][i]['title'],d['chunks'][i]['text']) for i in ids]));nt=base.tokens(enc,p);pack=time.perf_counter()-t
            hits=[bool(set(g)&set(ids)) for g in q['gold_fact_chunk_options']]
            trend.append(dict(query_id=qid,method=f'top{k}',question=q['query'],question_type=q['question_type'],gold_answer=q['answer'],prompt=p,
              prompt_sha256=digest(p),expected_prompt_tokens=nt,chunk_count=k,all_evidence=int(all(hits)),fact_recall=sum(hits)/len(hits),evidence_kept=hits,
              preprocessing=dict(online_seconds=sel+pack,selection_seconds=sel,packing_seconds=pack)))
    fixedmeans={k:statistics.mean(r['expected_prompt_tokens'] for r in trend if r['method']==f'top{k}') for k in range(1,41)}
    controls={5,10,20,40};comparators={}
    for m in ['A','L','H']:
        avg=statistics.mean(r['expected_prompt_tokens'] for r in rows if r['method']==m)
        lo=max((k for k,v in fixedmeans.items() if v<=avg),default=1);hi=min((k for k,v in fixedmeans.items() if v>=avg),default=40)
        controls.update([lo,hi]);comparators[m]=dict(mean_tokens=avg,lower_k=lo,upper_k=hi)
    save(O/'controls.json',dict(fixed_k=sorted(controls),comparators=comparators))
    save(O/'fixed_trend.json',[{k:v for k,v in r.items() if k!='prompt'} for r in trend])
    rows += [r for r in trend if int(r['method'][3:]) in controls]
    methods=sorted({r['method'] for r in rows});order={}
    for i,qid in enumerate(c['query_ids']):order[qid]={m:j for j,m in enumerate(methods[i%len(methods):]+methods[:i%len(methods)])}
    rows.sort(key=lambda r:(r['query_id'],order[r['query_id']][r['method']]))
    assert max(r['expected_prompt_tokens'] for r in rows)+64+16<16384
    save(O/'requests.json',rows);print('Requests',len(rows),'distinct',len({(r['query_id'],r['prompt_sha256']) for r in rows}))
if __name__=='__main__':main()
