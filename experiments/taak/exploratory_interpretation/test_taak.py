import unittest
import numpy as np
from taak import select,geometry,cvm_integral
class Tests(unittest.TestCase):
 def test_literal_paper_knee_degenerates(self):
  for seed in range(10):
   scores=np.sort(np.random.default_rng(seed).uniform(size=40))[::-1]
   self.assertEqual(geometry(scores,True)[1],1)
   self.assertEqual(max(geometry(scores,True)[2]),14)
 def test_known_elbow(self):
  scores=np.array([1,.8,.6,.4,.39,.38,.37,.36,.35,.34])
  self.assertEqual(geometry(scores)[1],4)
 def test_affine_invariance(self):
  s=np.array([1,.8,.6,.4,.39,.38,.37,.36,.35,.34])
  a=select(s);b=select(5*s+10)
  self.assertEqual(a['cutoff'],b['cutoff'])
  self.assertAlmostEqual(a['cvm'],b['cvm'],places=5)
 def test_integral_scaling(self):
  self.assertAlmostEqual(cvm_integral([.25,.75]),1/48)
 def test_bad_input(self):
  for x in [[1,np.nan],[.1,.5],[[1,.5]]]:
   with self.assertRaises(ValueError):select(x)
 def test_degenerate(self):
  for x in [[],[1],[1]*40,[1,.5,.2]]:self.assertEqual(select(x)['cutoff'],len(x))
 def test_bounds(self):
  r=select(np.linspace(1,.1,15));self.assertTrue(1<=r['cutoff']<=10)
  self.assertTrue(all(f.get('tail_size',5)>=5 for f in r['fits']))
if __name__=='__main__':unittest.main()
