"""Count Llama-3 tokens directly from the installed GGUF vocabulary.
Pattern from Meta llama3/llama/tokenizer.py; no network or model inference.
"""
import struct,json
from pathlib import Path
import tiktoken
PAT=r"(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\r\n\p{L}\p{N}]?\p{L}+|\p{N}{1,3}| ?[^\s\p{L}\p{N}]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+"
def gguf_metadata(path):
 with open(path,'rb') as f:
  def read(fmt):return struct.unpack('<'+fmt,f.read(struct.calcsize('<'+fmt)))[0]
  def string():return f.read(read('Q')).decode('utf-8')
  def value(t):
   if t==8:return string()
   if t==9:
    kind=read('I');count=read('Q');return [value(kind) for _ in range(count)]
   return read({0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'f',7:'?',10:'Q',11:'q',12:'d'}[t])
  assert f.read(4)==b'GGUF';version=read('I');assert version in [2,3]
  read('Q');n=read('Q');out={}
  for _ in range(n):
   k=string();out[k]=value(read('I'))
  return out

def load():
 base=Path.home()/'.ollama/models';manifest=json.loads((base/'manifests/registry.ollama.ai/library/llama3.2/latest').read_text())
 digest=next(x['digest'] for x in manifest['layers'] if x['mediaType']=='application/vnd.ollama.image.model')
 m=gguf_metadata(base/'blobs'/digest.replace(':','-'))
 assert m['tokenizer.ggml.pre']=='llama-bpe',m.get('tokenizer.ggml.pre')
 bs=list(range(ord('!'),ord('~')+1))+list(range(161,173))+list(range(174,256));cs=bs[:];n=0
 for b in range(256):
  if b not in bs:bs.append(b);cs.append(256+n);n+=1
 decoder={chr(c):b for b,c in zip(bs,cs)}
 tokens=m['tokenizer.ggml.tokens'];ranks={bytes(decoder[c] for c in t):i for i,t in enumerate(tokens[:128000])}
 special={t:i for i,t in enumerate(tokens) if i>=128000}
 enc=tiktoken.Encoding(name='installed_llama32',pat_str=PAT,mergeable_ranks=ranks,special_tokens=special)
 return enc,digest

def render(prompt):
 # Ollama raw mode prepends BOS automatically; do not duplicate it.
 # Explicit single-turn Llama-3 chat template, fixed across all methods.
 return '<|start_header_id|>user<|end_header_id|>\n\n'+prompt+'<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n'
if __name__=='__main__':
 e,d=load();print(d,len(e.encode(render('Reply with OK.'),allowed_special='all')))
