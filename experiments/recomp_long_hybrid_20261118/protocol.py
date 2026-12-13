from hc import *
def main():
 assert not (H/'protocol.json').exists()
 first=read(FIRST/'protocol.json')
 c=dict(created_at=now(),study='RECOMP protected-sentence + LongLLMLingua support compression pilot',query_ids=first['dev_ids'],
  model=first['model'],model_blob_digest=first['model_blob_digest'],model_tag_digest=first['model_tag_digest'],expected_ollama_version=first['expected_ollama_version'],
  scope='30 previously declared development questions,10 per type; exploratory combination pilot, NOT heldout confirmation.',
  prerequisite='Wait for first information-requirement experiment pipeline state complete; never run heavy work concurrently with first.',
  methods={'A':'Historical RECOMP exact-source dedup with5746 o200k full-prompt budget, original full-question scores, fresh timing and answers.',
   'L':'Official LongLLMLingua algorithm, local GPT-2 CPU substitute, context_budget+100, target adjusted to per-query A actual Llama token cap.',
   'H':'Top original RECOMP sentence prefix protected verbatim within20% of A actual full-prompt token cap. Remove identical same-source sentence occurrences from support pool. Compress remaining Top40 content with same LongLLMLingua settings into remaining budget.'},
  protected_fraction=.2,protection='Estimated relevant sentences, NOT gold-known evidence. Prefix sorted by original RECOMP scores. All protected text placed before compressed support.',
  budget='A actual wrapped Llama token count is cap for L/H. Convert remaining Llama body allowance to GPT-2 target using input-body token ratio. One compression call, no quality-dependent retries. If output still exceeds cap, truncate compressed support only at GPT-2 token boundary; protected sentences never truncated. Report underfill and cap trimming.',
  limits=['Native LongLLMLingua paper uses different compressor; GPT-2 is a feasibility substitute.',
   'H changes content protection, support pool, and placement together; pilot does not isolate protection from placement.',
   'No claim of novelty or guaranteed benefit; no first-test answer outcomes used to tune this fixed20% design.',
   'Repeated use of development30 is exploratory. No extra retrieval, training, question decomposition or use of gold in selection.',
   'One generator, one generation per distinct prompt; same prompts share explicitly marked answers.'],
  fixed_controls='Fixed5,10,20,40 plus fixed-k means bracketing actual A/L/H tokens; full1..40 evidence/token trend. Sentences are not chunks.',
  timing='Wait until first experiment ends. Fresh online encoding/ranking for A/H; native compression timing for L/H, trace instrumentation parity run excluded as offline diagnostic. Include packing/cap adjustment; model loading separately. Retrieval/sentence vectors reused and not counted as zero.',
  metrics=['EM/F1 overall and by type','paired improvements/regressions and bootstrap95%','actual input/output tokens','exact source fact preservation reconstructed from original character retention masks','mean/p95 selection/compression, preprocessing and prep+generation'],
  source_sha256={str(p.relative_to(R)):sha(p) for p in [FIRST/'protocol.json',E/'longllmlingua_study/common.py',E/'longllmlingua_study/traced.py',E/'recomp/cache/manifest.json']})
 save(H/'protocol.json',c);print('Frozen hybrid pilot:',len(c['query_ids']),'questions; protected_fraction=.2')
if __name__=='__main__':main()
