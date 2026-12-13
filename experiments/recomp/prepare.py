import json,time,sys,platform
from pathlib import Path
import numpy as np,pysbd,torch,transformers
from transformers import AutoTokenizer,AutoModel
from common import *
torch.set_num_threads(4);torch.set_num_interop_threads(1)
cache=ROOT/'cache';cache.mkdir(exist_ok=True)
queries=readlines(CAR/'results/multihop_top40/retrievals.jsonl')
allchunks=readlines(CAR/'multihop_data/cache/chunks.jsonl');used={c['chunk_id'] for q in queries for c in q['top40']}
segmenter=pysbd.Segmenter(language='en',clean=False,char_span=True)
sentences=[];texts=[];textids={};chunks={}
for c in allchunks:
 if c['chunk_id'] not in used:continue
 body=c['text'][len(c['title'])+1:] if c['text'].startswith(c['title']+'\n') else c['text']
 chunks[c['chunk_id']]={**c,'body':body,'sentence_ids':[]}
 for span in segmenter.segment(body):
  if not span.sent.strip():continue
  assert body[span.start:span.end]==span.sent
  text=span.sent.strip()
  if text not in textids:textids[text]=len(texts);texts.append(text)
  sid=len(sentences);chunks[c['chunk_id']]['sentence_ids'].append(sid)
  sentences.append(dict(sid=sid,chunk_id=c['chunk_id'],doc_id=c['doc_id'],title=c['title'],text=text,
   start=span.start,end=span.end,text_id=textids[text]))
(cache/'sentences.jsonl').write_text('\n'.join(json.dumps(s,ensure_ascii=False) for s in sentences)+'\n')
(cache/'chunks.json').write_text(json.dumps(chunks,ensure_ascii=False))
(cache/'unique_texts.json').write_text(json.dumps(texts,ensure_ascii=False))
print(f'{len(queries)} queries; {len(chunks)} chunks; {len(sentences)} sentence occurrences; {len(texts)} unique texts',flush=True)
start=time.perf_counter();tokenizer=AutoTokenizer.from_pretrained(str(MODEL),local_files_only=True);model=AutoModel.from_pretrained(str(MODEL),local_files_only=True).eval().to('cpu');load_seconds=time.perf_counter()-start
# Same AutoTokenizer max length and official mean pooling; no unit normalization.
lengths=[len(tokenizer(t,add_special_tokens=True,truncation=False)['input_ids']) for t in texts]
order=np.argsort(lengths,kind='stable');vectors=np.empty((len(texts),model.config.hidden_size),dtype=np.float32)
start=time.perf_counter()
with torch.inference_mode():
 for j in range(0,len(order),32):
  ids=order[j:j+32];inputs=tokenizer([texts[i] for i in ids],padding=True,truncation=True,return_tensors='pt')
  vectors[ids]=mean_pooling(model(**inputs)[0],inputs['attention_mask']).numpy()
  if j%320==0:print(f'embed {min(j+32,len(order))}/{len(order)}',flush=True)
encoding_seconds=time.perf_counter()-start
np.save(cache/'sentence_embeddings.npy',vectors)
manifest=dict(dataset='same frozen CAR MultiHop-RAG Top-40',queries=len(queries),chunks=len(chunks),sentence_occurrences=len(sentences),unique_sentence_texts=len(texts),
 model='fangyuan/hotpotqa_extractive_compressor',revision=MODEL.name,model_sha256=sha(MODEL/'pytorch_model.bin'),source_sha256=sha(SOURCE/'run_extractive_compressor.py'),
 retrievals_sha256=sha(CAR/'results/multihop_top40/retrievals.jsonl'),chunks_sha256=sha(CAR/'multihop_data/cache/chunks.jsonl'),
 segmentation='pysbd 0.3.4 clean=False char_span=True; body only; no gold used; duplicate occurrences retained',
 pooling='unchanged official masked mean; dot product; no L2 normalization',tokenizer_max_length=tokenizer.model_max_length,
 truncated_unique_sentences=sum(n>tokenizer.model_max_length for n in lengths),device='cpu',torch_threads=4,batch_size=32,
 torch=torch.__version__,transformers=transformers.__version__,python=sys.version,platform=platform.platform(),
 model_load_seconds=load_seconds,offline_sentence_encoding_seconds=encoding_seconds)
(cache/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2),flush=True)
