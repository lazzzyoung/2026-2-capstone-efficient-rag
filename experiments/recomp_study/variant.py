"""One intervention: same-source exact sentence deduplication; no gold input."""
def unique_source_sentences(ranked):
 seen=set();result=[]
 for sentence in ranked:
  key=(sentence['doc_id'],sentence['text'])
  if key not in seen:
   seen.add(key);result.append(sentence)
 return result
