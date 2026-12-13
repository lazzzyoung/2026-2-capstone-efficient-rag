"""Freeze two prompts per original100, matching exactly the selected sentence multiset."""
from pathlib import Path
from collections import Counter
import hashlib, json, sys, os
H=Path(__file__).resolve().parent;R=H.parents[1];O=H/'results';OLD=R/'experiments/answer_eval100_20261103'
os.environ['TIKTOKEN_CACHE_DIR']=str(R/'experiments/car/.cache/tiktoken')
sys.path[:0]=[str(R/'experiments/car'),str(R/'experiments/answer_pilot_20261029')]
from run import prompt
from tokenizer_local import load, render
from order import reorder
import tiktoken
def read(p):return [json.loads(l) for l in p.open()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    if (O/'requests.jsonl').exists():raise SystemExit('Frozen inputs exist; refuse overwrite.')
    cfg=json.loads((OLD/'protocol.json').read_text());ids=cfg['query_ids'];sents=read(R/'experiments/recomp/cache/sentences.jsonl')
    chunks=json.loads((R/'experiments/recomp/cache/chunks.json').read_text());corpus=json.loads((R/'experiments/car/multihop_data/corpus.json').read_text())
    originals={r['query_id']:r for r in read(OLD/'results/requests.jsonl') if r['method']=='recomp_dedup5746'}
    enc,digest=load();assert digest==cfg['model_blob_digest'];oenc=tiktoken.get_encoding('o200k_base')
    # Map offsets back to the original article, correcting overlapping chunk boundaries.
    positions={};tokenized={};prefix_lengths={};sidset={i for r in originals.values() for i in r['sids']}
    for sid in sorted(sidset):
        s=sents[sid];c=chunks[str(s['chunk_id'])];body=corpus[s['doc_id']]['body']
        if s['doc_id'] not in tokenized:tokenized[s['doc_id']]=oenc.encode(body)
        key=(s['doc_id'],c['chunk_index'])
        if key not in prefix_lengths:
            prefix_lengths[key]=len(oenc.decode(tokenized[s['doc_id']][:c['chunk_index']*224],errors='ignore'))
        expected=prefix_lengths[key]+s['start'];found=[];start=0
        while (pos:=body.find(s['text'],start))>=0:found.append(pos);start=pos+1
        assert found,('Sentence absent from original article',sid)
        position=min(found,key=lambda x:abs(x-expected))
        assert abs(position-expected)<=8,('Original source offset mismatch',sid,position,expected)
        positions[str(sid)]=position
    (H/'positions.json').write_text(json.dumps(positions,indent=2))
    requests=[];checks=[]
    for i,q in enumerate(ids):
        original=originals[q];selected=[sents[sid] for sid in original['sids']];ordered=reorder(selected,positions)
        assert Counter(s['sid'] for s in selected)==Counter(s['sid'] for s in ordered)
        for m,ss in [('recomp_dedup5746',selected),('recomp_article_order',ordered)]:
            wrapped=render(prompt(original['question'],[(s['title'],s['text']) for s in ss]))
            row={k:v for k,v in original.items() if k not in ['generation_job']}
            row.update(method=m,prompt=wrapped,prompt_sha256=hashlib.sha256(wrapped.encode()).hexdigest(),sids=[s['sid'] for s in ss],expected_prompt_tokens=1+len(enc.encode(wrapped,allowed_special='all')))
            if m=='recomp_dedup5746':assert wrapped==original['prompt']
            # Same texts/titles, unchanged numbering scheme. Record actual token differences.
            row['prompt_tokens_o200k']=len(oenc.encode(prompt(original['question'],[(s['title'],s['text']) for s in ss])))
            requests.append(row)
        a,b=requests[-2:];assert a['evidence_kept']==b['evidence_kept']
        checks.append({'query_id':q,'same_sentence_multiset':True,'same_title_multiset':True,'same_evidence':True,'token_delta':b['expected_prompt_tokens']-a['expected_prompt_tokens'],'same_order':a['sids']==b['sids']})
        if i%2:requests[-2:]=requests[-2:][::-1]
    jobs=[];seen={}
    for row in requests:
        key=(row['query_id'],row['prompt_sha256'])
        if key not in seen:seen[key]=len(jobs);jobs.append(dict(row,alias_methods=[]))
        jobs[seen[key]]['alias_methods'].append(row['method']);row['generation_job']=seen[key]
    source_paths=[OLD/'results/requests.jsonl',H/'positions.json',H/'prepare.py',H/'order.py',R/'experiments/recomp/cache/sentences.jsonl',R/'experiments/recomp/cache/chunks.json',R/'experiments/car/multihop_data/corpus.json']
    cfg.update(study='Original100 paired RECOMP input-order ablation; fresh baseline and variant generation',methods=['recomp_dedup5746','recomp_article_order'],logical_requests=len(requests),distinct_generation_requests=len(jobs),
        source_sha256={str(p.relative_to(R)):sha(p) for p in source_paths},
        intervention='Only permutation of unchanged sentence/title blocks; groups in highest sentence-score order, within-article original character offsets; no merge, deletion or new sentence.',
        limits=['Original100 previously inspected; exploratory post-hoc hypothesis, not untouched confirmatory test.','Fresh same-session baseline and variant generation, one call per distinct prompt.','Retain max output64 and score truncations; no new retrieval or no-dedup ablation.'])
    cfg.update(comparators={},fixed_controls=[],max_prompt_tokens=max(r['expected_prompt_tokens'] for r in requests),
        representative_settings={'recomp_dedup5746':'Frozen original RECOMP sentence set in score order; fresh baseline',
                                 'recomp_article_order':'Same sentence set, article groups by highest score, original source order within group'})
    cfg['preprocessing']['source']='Both RECOMP conditions: fresh query encoding, ranking, selection and packing; cached sentence vectors; no retrieval'
    assert max(r['expected_prompt_tokens'] for r in requests)+80<cfg['num_ctx']
    for name,rows in [('requests.jsonl',requests),('jobs.jsonl',jobs)]: (O/name).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    (H/'protocol.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2))
    (O/'input_validation.json').write_text(json.dumps({'questions':100,'logical_inputs':len(requests),'unique_inputs':len(jobs),'checks':checks,'original_article_positions_verified':True},ensure_ascii=False,indent=2))
    print(json.dumps({'questions':100,'jobs':len(jobs),'token_delta_range':[min(c['token_delta'] for c in checks),max(c['token_delta'] for c in checks)],'same_order_count':sum(c['same_order'] for c in checks)}))
if __name__=='__main__':main()
