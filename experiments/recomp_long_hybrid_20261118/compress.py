"""Use original CPU LongLLMLingua environment; native/observer output parity."""
from hc import *
import sys
sys.path[:0]=[str(E/'longllmlingua_study'),str(E/'answer_pilot_20261029')]
import common as lc
from traced import TracedCompressor
from tokenizer_local import load,render
from threadpoolctl import threadpool_limits
from support import contexts_with_maps,retained_masks,fact_hits

def main():
    c=read(H/'protocol.json');enc,blob=load();assert blob==c['model_blob_digest']
    count=lambda p:1+len(enc.encode(p,allowed_special='all'))
    qs,chunks,gold=lc.load_data();qs={q['query_id']:q for q in qs}
    rc={int(k):v for k,v in read(E/'recomp/cache/chunks.json').items()};ss=lines(E/'recomp/cache/sentences.jsonl')
    prepared={r['query_id']:r for r in lines(O/'prepared.jsonl')}
    t=time.perf_counter();native=lc.model();traced=lc.model(TracedCompressor);load_s=time.perf_counter()-t
    threadpool_limits(1,user_api='blas')
    native.compress_prompt(['A small test sentence.','Another sentence.'],question='What is a sentence?',rate=.5,rank_method='longllmlingua',condition_in_question='after_condition',condition_compare=True)
    dest=O/'compressed.jsonl';done={(r['query_id'],r['method']) for r in lines(dest)}
    for qi,qid in enumerate(c['query_ids']):
        q=qs[qid];p=prepared[qid]
        for method in (['L','H'] if qi%2==0 else ['H','L']):
            if (qid,method) in done:continue
            stopcheck();t=time.perf_counter();protected=[ss[i] for i in p['protected_sids']] if method=='H' else []
            block=p['protected_block'] if method=='H' else ''
            contexts,maps,cids=contexts_with_maps(q,chunks,rc,ss,protected)
            full=lambda support:render(lc.make_prompt(q,[s for s in [block,support] if s]))
            if not block:assert full('')==render(lc.make_prompt(q,[]))
            cap=p['token_cap'];remaining=cap-count(full(''));assert remaining>=0
            input_text='\n\n'.join(contexts)
            llama_body=max(1,len(enc.encode(input_text,allowed_special='all')))
            gpt_body=sum(native.get_token_length(text) for text in contexts)
            target=max(1,min(gpt_body,int(gpt_body*remaining/llama_body)))
            kw=lc.kwargs(q,.5,'+100');kw['target_token']=target
            assembly=time.perf_counter()-t
            print(f'COMPRESS {qi+1}/30 Q{qid} {method} target={target}',flush=True)
            native.context_idxs=[];t=time.perf_counter();out=native.compress_prompt(contexts,**kw);native_s=time.perf_counter()-t
            # Observer is diagnostic only, never substitutes its execution time for native time.
            traced.context_idxs=[];t=time.perf_counter();traceout=traced.compress_prompt(contexts,**kw);trace_s=time.perf_counter()-t
            assert out['compressed_prompt']==traceout['compressed_prompt'], ('native trace parity',qid,method)
            positions=list(traced.trace_final);ids=[traced.trace_input_ids[i] for i in positions]
            clean=lambda s:s.replace('<s> ','').replace('<s>','').strip()
            decode=lambda n:clean(native.tokenizer.decode(ids[:n]))
            assert decode(len(ids))==out['compressed_prompt'].strip(), ('trace decoding',qid,method)
            t=time.perf_counter();raw_tokens=count(full(decode(len(ids))));n=len(ids)
            if raw_tokens>cap:
                lo,hi=0,n
                while lo<hi:
                    mid=(lo+hi+1)//2
                    if count(full(decode(mid)))<=cap:lo=mid
                    else:hi=mid-1
                n=lo
            compressed=decode(n);prompt=full(compressed);nt=count(prompt);assert nt<=cap
            assert not block or block in prompt
            packing=time.perf_counter()-t
            masks=retained_masks(traced,contexts,maps,cids,rc,protected,positions[:n])
            hits=fact_hits(gold[qid]['evidence_list'],masks,rc)
            prep=assembly+native_s+packing+(p['hybrid_base_seconds'] if method=='H' else 0)
            append(dest,dict(query_id=qid,method=method,question=q['query'],question_type=q['question_type'],gold_answer=q['answer'],
              prompt=prompt,prompt_sha256=digest(prompt),expected_prompt_tokens=nt,token_cap=cap,
              protected_sids=p['protected_sids'] if method=='H' else [],protected_sentence_count=len(protected),
              all_evidence=int(all(hits)),fact_recall=sum(hits)/len(hits),evidence_kept=hits,
              preprocessing=dict(online_seconds=prep,assembly_seconds=assembly,compression_seconds=native_s,packing_seconds=packing,
                recomp_base_seconds=p['hybrid_base_seconds'] if method=='H' else 0,selection_seconds=native_s+(p['hybrid_base_components']['selection_seconds'] if method=='H' else 0)),
              native_trace_parity=True,trace_diagnostic_seconds=trace_s,gpt2_target=target,raw_prompt_tokens=raw_tokens,
              cap_trimmed_tokens=len(ids)-n,underfill_tokens=cap-nt,
              support_context_ids=cids,coarse_selected_ids=[cids[i] for i in traced.coarse_used]))
            save(O/'progress.json',dict(stage='compression',completed=len(lines(dest)),total=60,query_id=qid,method=method,last_native_seconds=native_s,updated_at=now()))
    save(O/'compression_manifest.json',dict(model_load_seconds=load_s,device='cpu',threads=4,blas_threads=1,native_timing=True,
      tracing='A second output-matched run reconstructs source masks; excluded from online serving time.',compressor='GPT-2 substitute, not original paper model'))
if __name__=='__main__':main()
