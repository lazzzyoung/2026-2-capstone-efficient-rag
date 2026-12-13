"""Character provenance, independent of gold during support construction."""
def contexts_with_maps(q,chunks,rc,sentences,protected):
    keys={(s['doc_id'],s['text']) for s in protected};contexts=[];maps=[];ids=[]
    for i,item in enumerate(q['top40']):
        cid=item['chunk_id'];body=rc[cid]['body'];full=chunks[cid]['text'];start=full.find(body)
        assert start>=0
        header=f'Document {len(protected)+i+1}: {chunks[cid]["title"]}\n'
        text=header+full;mapping=[None]*len(text);offset=len(header)+start
        for j in range(len(body)):mapping[offset+j]=j
        omit=set()
        for sid in rc[cid]['sentence_ids']:
            s=sentences[sid]
            if (s['doc_id'],s['text']) in keys:omit.update(range(offset+s['start'],offset+s['end']))
        take=[j for j in range(len(text)) if j not in omit]
        remaining=''.join(text[j] for j in take);position_map=[mapping[j] for j in take]
        if not any(x is not None and body[x].strip() for x in position_map):continue
        contexts.append(remaining);maps.append(position_map);ids.append(cid)
    return contexts,maps,ids

def normalized_positions(text):
    out=[];pos=[]
    for i,ch in enumerate(text):
        if ch=='_' or ch.isalnum():
            for c in ch.lower():out.append(c);pos.append(i)
    return ''.join(out),pos

def fact_hits(facts,masks,rc):
    hits=[]
    for fact in facts:
        needle=normalized_positions(fact['fact'])[0];hit=False
        for cid,mask in masks.items():
            if rc[cid]['title']!=fact['title']:continue
            text,positions=normalized_positions(rc[cid]['body']);start=0
            while needle and (at:=text.find(needle,start))>=0:
                if all(mask[positions[j]] for j in range(at,at+len(needle))):hit=True;break
                start=at+1
            if hit:break
        hits.append(hit)
    return hits

def retained_masks(traced,contexts,maps,cids,rc,protected,final_positions):
    masks={cid:[False]*len(rc[cid]['body']) for cid in cids}
    for s in protected:
        mask=masks.setdefault(s['chunk_id'],[False]*len(rc[s['chunk_id']]['body']))
        mask[s['start']:s['end']]=[True]*(s['end']-s['start'])
    if not contexts:return masks
    tok=traced.tokenizer(traced.trace_original,add_special_tokens=False,return_offsets_mapping=True)
    assert tok['input_ids']==traced.trace_input_ids
    position=0;ranges=[]
    for idx in traced.coarse_used:
        start=traced.trace_original.index(contexts[idx],position);end=start+len(contexts[idx]);ranges.append((start,end,idx));position=end
    retained=set(final_positions);kept={cid:set() for cid in cids};removed={cid:set() for cid in cids}
    for tid,(a,b) in enumerate(tok['offset_mapping']):
        for start,end,idx in ranges:
            if a>=end or b<=start:continue
            mapping=maps[idx]
            for j in range(max(a,start)-start,min(b,end)-start):
                original=mapping[j]
                if original is not None:(kept if tid in retained else removed)[cids[idx]].add(original)
    # Multiple byte-BPE tokens can cover one Unicode character: require all pieces.
    for cid in cids:
        for pos in kept[cid]-removed[cid]:masks[cid][pos]=True
    return masks
