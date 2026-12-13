import unittest
import numpy as np
from common import evidence_metrics
from selector import rank,budget_prefix
class SelectionTests(unittest.TestCase):
 def test_adjacent_and_gap(self):
  chunks={1:dict(body='Alpha. Beta. Gamma.',title='T')}
  ss=[dict(chunk_id=1,start=0,end=7),dict(chunk_id=1,start=7,end=13),dict(chunk_id=1,start=13,end=19)]
  ev=[dict(title='T',fact='Alpha. Beta.')]
  self.assertEqual(evidence_metrics(ev,ss[:2],chunks)['all_evidence'],1)
  self.assertEqual(evidence_metrics(ev,[ss[0],ss[2]],chunks)['all_evidence'],0)
  self.assertEqual(evidence_metrics([dict(title='wrong',fact='Alpha.')],ss,chunks)['all_evidence'],0)
 def test_raw_dot_and_duplicates(self):
  candidates=[dict(sid=0,text_id=0),dict(sid=1,text_id=1),dict(sid=2,text_id=0)]
  ranked,scores=rank(np.array([1.,0.]),candidates,np.array([[2.,100.],[1.,0.]]))
  self.assertEqual([s['sid'] for s in ranked],[0,2,1])
  self.assertEqual(scores.tolist(),[2,2,1])
 def test_budget_prefix_not_knapsack(self):
  self.assertEqual(budget_prefix([3,8,1],9,sum),[3])
  self.assertEqual(budget_prefix([3,8,1],12,sum),[3,8,1])
if __name__=='__main__':unittest.main()
