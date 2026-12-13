import unittest
import numpy as np
from variant import full_window,from_trace,evt_truncation
class VariantTests(unittest.TestCase):
 def test_exact_official_full_range_and_trace(self):
  scores=np.sort(np.random.default_rng(42).uniform(.1,.9,12))[::-1].tolist()
  result=full_window(scores,trace=True)
  self.assertEqual(result['cutoff'],evt_truncation(scores,1,len(scores),1))
  self.assertEqual(result['cutoff'],from_trace(result['trace'],1,len(scores),len(scores)))
  self.assertEqual(evt_truncation(scores,2,5,1),from_trace(result['trace'],2,5,len(scores)))
  self.assertEqual([r['k'] for r in result['trace']],list(range(1,8)))
 def test_strict_ties_and_failed_fits(self):
  trace=[dict(k=1,error='fail'),dict(k=2,statistic=.3),dict(k=3,statistic=.3)]
  self.assertEqual(from_trace(trace,1,3),2)
  self.assertEqual(from_trace([dict(k=1,statistic=None)],1,3),1)
if __name__=='__main__':unittest.main()
