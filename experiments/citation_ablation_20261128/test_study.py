import unittest
from core import *
class Invariants(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.data=inputs();cls.bm=BM25(cls.data[1]);cls.q=next(iter(cls.data[0].values()))
 def test_gold_independence(self):
  q=self.q.copy();q['answer']='POISON';q['gold_fact_chunk_options']=[[999999]]
  for m in DEV:
   a=build(self.q,m,self.data,self.bm);b=build(q,m,self.data,self.bm)
   self.assertEqual(a['prompt'],b['prompt']);self.assertEqual(a['chunk_ids'],b['chunk_ids'])
 def test_historical_parity(self):
  data=self.data;q=self.q
  self.assertEqual(build(q,'top10',data,self.bm)['prompt'],prior.direct_prompt(q,prior.docs_for(q,data[1],10)))
  expected,ids=prior.cited_prompt(q,data[1],data[2],data[3])
  s=build(q,'citation10',data,self.bm);self.assertEqual(s['prompt'],expected);self.assertEqual(s['valid_ids'],ids)
 def test_numbering_retains_raw_characters(self):
  docs=prior.docs_for(self.q,self.data[1],10)
  raw,_=context(docs,self.data[2],self.data[3]);numbered,_=context(docs,self.data[2],self.data[3],True)
  self.assertEqual(raw,re.sub(r'\[D\d+S\d+\] ','',numbered))
 def test_rrf_is_frozen_pool(self):
  s=build(self.q,'citation_rrf10',self.data,self.bm)
  self.assertEqual(len(set(s['chunk_ids'])),10);self.assertTrue(set(s['chunk_ids'])<=set(x['chunk_id'] for x in self.q['top40']))
 def test_invalid_is_failure(self):
  s=build(self.q,'json10',self.data,self.bm)
  pred,valid,_=parse({'server':{'response':'{"answer":','done_reason':'length'}},s)
  self.assertFalse(valid);self.assertNotEqual(pred,'unknown')
 def test_answer_is_last(self):
  s=build(self.q,'facts_first10',self.data,self.bm)
  self.assertEqual(list(s['schema']['properties']),['evidence','missing','answer'])
 def test_all_cached_bodies_preserved(self):
  for ca in self.data[2].values():
   raw=ca['body'];ss=[self.data[3][i] for i in ca['sentence_ids']]
   numbered,_=number_body_checked(raw,ss,1)
   self.assertEqual(raw,re.sub(r'\[D\d+S\d+\] ','',numbered))
 def test_completed_development_requests_unchanged(self):
  rows=lines(O/'development_calls.jsonl');self.assertEqual(len(rows),300)
  for r in rows:
   s=build(self.data[0][r['query_id']],r['method'],self.data,self.bm)
   signature=old.digest(json.dumps({k:s[k] for k in ['prompt','schema','limit']},sort_keys=True))
   self.assertEqual(r['spec_sha256'],signature)
 def test_split_disjoint(self):
  p=protocol();self.assertEqual(len(set(p['test_ids'])),200)
  self.assertFalse(set(p['test_ids'])&set(p['excluded_ids']));self.assertFalse(set(p['test_blocks'][0])&set(p['test_blocks'][1]))
if __name__=='__main__':unittest.main()
