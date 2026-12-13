"""Sequential, resumable experiment; all selection functions are gold-blind."""
from common import *
import math

DECOMPOSITION = '''You prepare evidence-search requests, NOT answers. Split the question into
2 to 4 complementary factual requirements. Each item must be a complete sentence describing
a fact/relationship to find, NOT keywords, a list of entities, or a question about words already
given. Preserve source names, dates, subjects, conditions and negation when relevant. Combine
related conditions into one request. Never invent an answer or an unknown entity's name.

Example question: Did Company A launch its tablet before Company B launched its tablet?
Example output: {"requirements":["Find the date when Company A launched its tablet.","Find the date when Company B launched its tablet."]}

Example question: Which person founded a robotics company in Harbor City and later sold it
to Orion, according to News X and News Y?
Example output: {"requirements":["Find evidence from News X or News Y identifying the person who founded a robotics company in Harbor City.","Find evidence from News X or News Y linking that robotics company and its founder to a later sale to Orion."]}

Output only {"requirements":["complete factual request", "complete factual request"]}.
Actual question: '''

def decompose(split):
    path=O/f'{split}_decomposition.jsonl';done={x['query_id'] for x in lines(path)}
    qs={q['query_id']:q for q in lines(E/'car/results/multihop_top40/retrievals.jsonl')};enc=tokenizer()
    for qid in cfg()[split+'_ids']:
        if qid in done:continue
        stopcheck();q=qs[qid];p=render(DECOMPOSITION+q['query'])
        print(f'DECOMPOSE {split} Q{qid}',flush=True)
        out=generate(p,256,True);server=out['server']
        assert server['prompt_eval_count']==tokens(enc,p), 'Decomposition token mismatch'
        reason=None
        try:
            a=json.loads(server['response'])['requirements']
            assert isinstance(a,list) and 2<=len(a)<=4
            assert all(isinstance(s,str) and 8<=len(s.strip())<=400 for s in a)
            a=[s.strip() for s in a];assert len(set(s.lower() for s in a))==len(a)
            assert server.get('done_reason')!='length'
        except (ValueError,KeyError,AssertionError,TypeError):
            a=[q['query']];reason='invalid/truncated JSON or requirements; original-question fallback'
        append(path,dict(query_id=qid,question=q['query'],requirements=a,fallback=reason,**out))
        save(O/'progress.json',dict(stage=f'{split}_decomposition',query_id=qid,completed=len(lines(path)),total=len(cfg()[split+'_ids']),updated_at=now()))
    api('/api/generate',dict(model=cfg()['model'],keep_alive=0))

def unique_indices(candidates, raw):
    seen=set();idx=[]
    for i in np.argsort(-raw,kind='stable'):
        s=candidates[i];key=(s['doc_id'],s['text'])
        if key not in seen:idx.append(int(i));seen.add(key)
    return idx

def ordering(orig, sub, method):
    # Input order already follows original raw full-question scores.
    n=len(orig)
    if method=='B':return np.argsort(-(.5*orig+.5*sub.max(axis=1)),kind='stable').tolist()
    assigned=np.zeros(sub.shape[1]);remaining=np.ones(n,dtype=bool);out=[]
    for _ in range(n):
        weighted=sub/np.sqrt(1+assigned)[None,:]
        scores=.5*orig+.5*weighted.max(axis=1);scores[~remaining]=-np.inf
        i=int(np.argmax(scores));j=int(np.argmax(weighted[i]));out.append(i)
        remaining[i]=False;assigned[j]+=1
    return out

def prefix(items, cap, counter):
    lo,hi=0,len(items)
    while lo<hi:
        mid=(lo+hi+1)//2
        if counter(items[:mid])<=cap:lo=mid
        else:hi=mid-1
    result=items[:lo]
    assert counter(result)<=cap
    assert lo==len(items) or counter(items[:lo+1])>cap
    return result

def prepare_inputs(split, selected_method=None):
    dest=O/f'{split}_inputs.jsonl';done={r['query_id'] for r in lines(dest)}
    d=data();enc=tokenizer()
    import torch, tiktoken
    from transformers import AutoModel,AutoTokenizer
    from threadpoolctl import threadpool_limits
    torch.set_num_threads(4);torch.set_num_interop_threads(1);threadpool_limits(1,user_api='blas')
    t=time.perf_counter();tok=AutoTokenizer.from_pretrained(str(MODEL),local_files_only=True)
    model=AutoModel.from_pretrained(str(MODEL),local_files_only=True).eval();load_seconds=time.perf_counter()-t
    def encode(texts):
        with torch.inference_mode():
            batch=tok(texts,padding=True,truncation=True,return_tensors='pt')
            out=model(**batch)[0];mask=batch['attention_mask'].unsqueeze(-1).expand(out.size()).float()
            return (torch.sum(out*mask,1)/torch.clamp(mask.sum(1),min=1e-9)).numpy()
    encode(['warm up query'])
    decomp={x['query_id']:x for x in lines(O/f'{split}_decomposition.jsonl')}
    prior={x['query_id']:x for x in lines(E/'recomp_study/results/details.jsonl')}
    ranks={x['query_id']:x for x in lines(E/'recomp/results/rankings.jsonl')}
    oenc=tiktoken.get_encoding('o200k_base')
    methods=['A','B','C'] if split=='dev' else ['A',selected_method]
    for qi,qid in enumerate(cfg()[split+'_ids']):
        if qid in done:continue
        stopcheck();q=d['qs'][qid];z=decomp[qid];t=time.perf_counter()
        cand=[d['sentences'][sid] for c in q['top40'] for sid in d['rc'][c['chunk_id']]['sentence_ids']]
        vectors=d['vectors'][[s['text_id'] for s in cand]];assembly=time.perf_counter()-t
        t=time.perf_counter();qv=encode([q['query']])[0];q_seconds=time.perf_counter()-t
        t=time.perf_counter();raw=vectors@qv;idx=unique_indices(cand,raw);base_sort=time.perf_counter()-t
        assert [cand[i]['sid'] for i in np.argsort(-raw,kind='stable')]==ranks[qid]['sids'], ('ranking parity',qid)
        canonical=[cand[i] for i in idx]
        pack=lambda ss:render(prompt(q['query'],[(s['title'],s['text']) for s in ss]))
        t=time.perf_counter();a=prefix(canonical,5746,lambda ss:len(oenc.encode(prompt(q['query'],[(s['title'],s['text']) for s in ss]))))
        a_select=time.perf_counter()-t
        assert [s['sid'] for s in a]==prior[qid]['methods']['dedup_budget5746']['sids'], ('baseline parity',qid)
        t=time.perf_counter();ap=pack(a);budget=tokens(enc,ap);a_pack=time.perf_counter()-t
        result=[dict(query_id=qid,method='A',sids=[s['sid'] for s in a],prompt=ap,prompt_sha256=digest(ap),expected_prompt_tokens=budget,
          token_cap=budget,sentence_count=len(a),preprocessing=dict(decomposition_seconds=0.,assembly_seconds=assembly,
          query_encoding_seconds=q_seconds,requirement_encoding_seconds=0.,scoring_seconds=base_sort,
          selection_seconds=a_select,packing_seconds=a_pack,online_seconds=assembly+q_seconds+base_sort+a_select+a_pack))]
        t=time.perf_counter();subv=encode(z['requirements']);sub_encoding=time.perf_counter()-t
        t=time.perf_counter();subraw=vectors[idx]@subv.T
        orig=percentiles(raw[idx]);sub=np.stack([percentiles(subraw[:,j]) for j in range(subraw.shape[1])],axis=1)
        subscore=time.perf_counter()-t
        for method in methods[1:]:
            t=time.perf_counter()
            # Malformed decomposition has no experimental selection change.
            if z['fallback']:
                chosen=a
            else:
                order=ordering(orig,sub,method)
                chosen_idx=prefix(order,budget,lambda ii:tokens(enc,pack([canonical[i] for i in sorted(ii)])))
                chosen=[canonical[i] for i in sorted(chosen_idx)]
            selector=time.perf_counter()-t
            t=time.perf_counter();p=pack(chosen);nt=tokens(enc,p);packing=time.perf_counter()-t
            assert nt<=budget
            timing=dict(decomposition_seconds=z['client_seconds'],assembly_seconds=assembly,query_encoding_seconds=q_seconds,
              requirement_encoding_seconds=sub_encoding,scoring_seconds=base_sort+subscore,selection_seconds=selector,packing_seconds=packing)
            timing['online_seconds']=sum(timing.values())
            result.append(dict(query_id=qid,method=method,sids=[s['sid'] for s in chosen],sentence_count=len(chosen),prompt=p,
              prompt_sha256=digest(p),expected_prompt_tokens=nt,token_cap=budget,preprocessing=timing,
              requirements=z['requirements'],decomposition_fallback=z['fallback']))
        # Evaluation metadata is deliberately attached after gold-blind selection.
        gold=read(E/'car/multihop_data/MultiHopRAG.json')[qid]['evidence_list']
        for row in result:
            row.update(question=q['query'],question_type=q['question_type'],gold_answer=q['answer'])
            row.update(evidence(gold,[d['sentences'][sid] for sid in row['sids']],d['rc']))
        append(dest,dict(query_id=qid,methods=result))
        save(O/'progress.json',dict(stage=f'{split}_selection',completed=qi+1,total=len(cfg()[split+'_ids']),updated_at=now()))
        print(f'SELECT {split} {qi+1}/{len(cfg()[split+"_ids"])} Q{qid}',flush=True)
    save(O/f'{split}_preprocessing_manifest.json',dict(model_load_seconds=load_seconds,threads=4,blas_threads=1,
      offline_cache=True,retrieval_seconds=None,offline_sentence_encoding_seconds=None,
      decomposition='One measured call reused and charged to each B/C. Original-query encoding shared and charged to every method. Cold model reset overhead recorded separately.'))
    if split=='test':prepare_fixed(d,enc)

def prepare_fixed(d,enc):
    path=O/'test_fixed_trend.jsonl'
    if not path.exists():
        for qid in cfg()['test_ids']:
            stopcheck();q=d['qs'][qid]
            for k in range(1,41):
                t=time.perf_counter();ids=[c['chunk_id'] for c in q['top40'][:k]];selection=time.perf_counter()-t
                t=time.perf_counter();p=render(prompt(q['query'],[(d['chunks'][i]['title'],d['chunks'][i]['text']) for i in ids]));nt=tokens(enc,p);packing=time.perf_counter()-t
                kept=[bool(set(g)&set(ids)) for g in q['gold_fact_chunk_options']]
                append(path,dict(query_id=qid,method=f'top{k}',question=q['query'],question_type=q['question_type'],gold_answer=q['answer'],
                  prompt=p,prompt_sha256=digest(p),expected_prompt_tokens=nt,chunk_count=k,all_evidence=int(all(kept)),fact_recall=sum(kept)/len(kept),evidence_kept=kept,
                  preprocessing=dict(decomposition_seconds=0.,selection_seconds=selection,packing_seconds=packing,online_seconds=selection+packing)))
    trend=lines(path);assert len(trend)==4000,'Incomplete fixed trend; audit before resume'
    rows=[r for q in lines(O/'test_inputs.jsonl') for r in q['methods']]
    means={k:float(np.mean([r['expected_prompt_tokens'] for r in trend if r['method']==f'top{k}'])) for k in range(1,41)}
    controls={5,10,20,40};comps={}
    for m in sorted({r['method'] for r in rows}):
        avg=float(np.mean([r['expected_prompt_tokens'] for r in rows if r['method']==m]))
        lo=max((k for k,v in means.items() if v<=avg),default=1);hi=min((k for k,v in means.items() if v>=avg),default=40)
        controls.update([lo,hi]);comps[m]=dict(actual_mean_tokens=avg,lower_k=lo,upper_k=hi)
    save(O/'test_controls.json',dict(fixed_k=sorted(controls),comparators=comps,unit='Sentence counts are not chunk counts; fixed-k controls bracket actual Llama tokens.'))

def jobs(split):
    rows=[r for q in lines(O/f'{split}_inputs.jsonl') for r in q['methods']]
    assert len({r['query_id'] for r in rows})==len(cfg()[split+'_ids'])
    if split=='test':
        controls=read(O/'test_controls.json')['fixed_k'];rows += [r for r in lines(O/'test_fixed_trend.jsonl') if int(r['method'][3:]) in controls]
    methods=sorted({r['method'] for r in rows});order={}
    for i,qid in enumerate(cfg()[split+'_ids']):
        rotated=methods[i%len(methods):]+methods[:i%len(methods)];order[qid]={m:j for j,m in enumerate(rotated)}
    rows.sort(key=lambda r:(r['query_id'],order[r['query_id']][r['method']]))
    return rows

def answers(split):
    rows=jobs(split);dest=O/f'{split}_answers.jsonl';existing=lines(dest)
    by={(r['query_id'],r['prompt_sha256']):r for r in existing};enc=tokenizer();count=len(by)
    keys={(r['query_id'],r['prompt_sha256']) for r in rows};total=len(keys)
    for row in rows:
        key=row['query_id'],row['prompt_sha256']
        if key in by:continue
        stopcheck();print(f'ANSWER {split} {count+1}/{total} Q{row["query_id"]} {row["method"]}',flush=True)
        out=generate(row['prompt']);nt=out['server'].get('prompt_eval_count')
        assert nt==row['expected_prompt_tokens'], ('answer token parity',nt,row['expected_prompt_tokens'])
        prediction=out['server']['response'].strip();em,f1=answer_metrics(prediction,row['gold_answer'])
        record=dict(query_id=row['query_id'],prompt_sha256=row['prompt_sha256'],method=row['method'],prediction=prediction,em=em,f1=f1,
          expected_prompt_tokens=nt,output_truncated=out['server'].get('done_reason')=='length',**out)
        append(dest,record);by[key]=record;count+=1
        save(O/'progress.json',dict(stage=f'{split}_answers',completed=count,total=total,last_method=row['method'],query_id=row['query_id'],last_seconds=out['client_seconds'],updated_at=now()))
    api('/api/generate',dict(model=cfg()['model'],keep_alive=0))
    logical=[]
    for row in rows:
        a=by[row['query_id'],row['prompt_sha256']]
        out={k:v for k,v in row.items() if k!='prompt'}
        out.update(prediction=a['prediction'],em=a['em'],f1=a['f1'],generation_seconds=a['client_seconds'],
          output_tokens=a['server'].get('eval_count'),shared_answer_method=a['method'],output_truncated=a['output_truncated'],
          measured_sum_seconds=row['preprocessing']['online_seconds']+a['client_seconds'])
        logical.append(out)
    save(O/f'{split}_logical.json',logical)

def choose():
    rows=read(O/'dev_logical.json');scores={}
    for m in ['A','B','C']:
        rr=[r for r in rows if r['method']==m];assert len(rr)==30
        scores[m]=dict(correct=sum(r['em'] for r in rr),f1=float(np.mean([r['f1'] for r in rr])),preprocess=float(np.mean([r['preprocessing']['online_seconds'] for r in rr])))
    selected=sorted(['B','C'],key=lambda m:(-scores[m]['correct'],-scores[m]['f1'],scores[m]['preprocess'],m))[0]
    save(O/'frozen_choice.json',dict(selected=selected,scores=scores,selected_at=now(),dev_results_sha256=sha(O/'dev_logical.json'),
      dev_improved=scores[selected]['correct']>scores['A']['correct'],rule=cfg()['development_choice']))
    print('FROZEN CHOICE',selected,scores,flush=True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('action',choices=['decompose','inputs','answers','choose']);p.add_argument('--split',choices=['dev','test'],default='dev');a=p.parse_args()
    if a.action=='decompose':decompose(a.split)
    elif a.action=='inputs':prepare_inputs(a.split,read(O/'frozen_choice.json')['selected'] if a.split=='test' else None)
    elif a.action=='answers':answers(a.split)
    else:choose()
