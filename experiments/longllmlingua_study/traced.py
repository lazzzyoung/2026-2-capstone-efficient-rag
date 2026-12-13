"""Record native token deletion masks without changing any compression decision.

Two official methods are inherited verbatim with trace-only statements injected.
Outputs are checked against the untouched class before this observer is used.
"""
from common import *
import inspect,textwrap
import llmlingua.prompt_compressor as official_module
class TracedCompressor(PromptCompressor):
 def control_context_budget(self,*args,**kw):
  result=super().control_context_budget(*args,**kw)
  self.coarse_used=list(result[2]);return result

def traced_method(name):
 s=textwrap.dedent(inspect.getsource(getattr(PromptCompressor,name)))
 if name=='get_compressed_input':
  old='compressed_input_ids = input_ids[attention_mask == 1][need_idx].unsqueeze(0)'
  assert s.count(old)==1
  s=s.replace(old,'self.trace_active = self.trace_active[need_idx.detach().cpu().numpy()]\n    '+old)
 else:
  old='N = (attention_mask == 1).sum()'
  assert s.count(old)==1
  s=s.replace(old,old+'\n    self.trace_original = context\n    self.trace_input_ids = input_ids[0].detach().cpu().tolist()\n    self.trace_active = np.arange(input_ids.shape[1])\n    self.trace_popped = []')
  old='compressed_input_ids = compressed_input_ids[:, e:]'
  assert s.count(old)==1
  s=s.replace(old,'self.trace_popped.extend(self.trace_active[:e].tolist())\n            self.trace_active = self.trace_active[e:]\n            '+old)
  old='return compressed_input_ids[:, start:], compressed_attention_mask[:, start:]'
  assert s.count(old)==1
  s=s.replace(old,'self.trace_final = (self.trace_popped + self.trace_active.tolist())[start:]\n    '+old)
 namespace=dict(official_module.__dict__);exec(compile(s,'<trace-only-'+name+'>','exec'),namespace)
 return namespace[name]
TracedCompressor.get_compressed_input=traced_method('get_compressed_input')
TracedCompressor.iterative_compress_prompt=traced_method('iterative_compress_prompt')

def reconstruct_sources(m,contexts):
 """Assign surviving GPT-2 tokens by their original character offsets, not text guesses."""
 tokenized=m.tokenizer(m.trace_original,add_special_tokens=False,return_offsets_mapping=True)
 assert tokenized['input_ids']==m.trace_input_ids
 offsets=tokenized['offset_mapping'];retained=set(m.trace_final)
 recovered={};position=0
 # First component is the conditioning question; skip it to avoid counting answer words in question.
 # The official wrapper concatenates the question and coarse-selected contexts with double newlines.
 for idx in m.coarse_used:
  source=contexts[idx]
  position=m.trace_original.index(source,position)
  end=position+len(source)
  positions=[i for i,(a,b) in enumerate(offsets) if i in retained and a<end and b>position]
  recovered[idx]=m.tokenizer.decode([tokenized['input_ids'][i] for i in positions])
  position=end
 # Full output must be the exact decoding of retained original tokens.
 reconstructed=m.tokenizer.decode([m.trace_input_ids[i] for i in m.trace_final])
 return recovered,reconstructed
