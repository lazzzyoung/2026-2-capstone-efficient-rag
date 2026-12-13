import unittest
from support import *
class SupportTest(unittest.TestCase):
 def test_protected_sentence_removed_only_from_same_source(self):
  q={'top40':[{'chunk_id':1},{'chunk_id':2}]};chunks={i:dict(title='T'+str(i),text='Alpha. Beta.') for i in [1,2]}
  rc={1:dict(body='Alpha. Beta.',title='T1',sentence_ids=[0,1]),2:dict(body='Alpha. Beta.',title='T2',sentence_ids=[2])}
  ss=[dict(sid=0,doc_id=1,chunk_id=1,text='Alpha.',start=0,end=6),dict(sid=1,doc_id=1,chunk_id=1,text='Beta.',start=7,end=12),dict(sid=2,doc_id=2,chunk_id=2,text='Alpha.',start=0,end=6)]
  cs,maps,ids=contexts_with_maps(q,chunks,rc,ss,[ss[0]])
  self.assertNotIn('Alpha.',cs[0]);self.assertIn('Alpha.',cs[1]);self.assertEqual(ids,[1,2])
  self.assertTrue(all(len(c)==len(m) for c,m in zip(cs,maps)))
 def test_missing_internal_fact_character_fails(self):
  rc={1:dict(body='March 2023',title='T')};facts=[dict(title='T',fact='March 2023')]
  mask=[True]*10;mask[7]=False;self.assertEqual(fact_hits(facts,{1:mask},rc),[False])
  mask[7]=True;self.assertEqual(fact_hits(facts,{1:mask},rc),[True])
 def test_wrong_source_does_not_match(self):
  self.assertEqual(fact_hits([dict(title='Other',fact='Alpha')],{1:[True]*5},{1:dict(body='Alpha',title='T')}),[False])
 def test_gold_alternatives_do_not_bridge_gap(self):
  rc={1:dict(body='A X B',title='T')};self.assertEqual(fact_hits([dict(title='T',fact='A B')],{1:[True,True,False,True,True]},rc),[False])
if __name__=='__main__':unittest.main()
