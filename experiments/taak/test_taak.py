import ast,unittest
from pathlib import Path
import numpy as np
from taak import select,knee_detection,evt_truncation,ROOT
class Tests(unittest.TestCase):
 def test_published_window_on_40(self):
  r=select(np.linspace(1,0,40));self.assertEqual(r['window_radius'],8)
  self.assertTrue(1<=r['cutoff']<=35)
 def test_source_pipeline_parity(self):
  # Execute the original processOneQuestion's selector block, unchanged,
  # independently of adapter window construction.
  tree=ast.parse((ROOT/'sources/official/TAA-k.py').read_text())
  fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='processOneQuestion')
  source=(ROOT/'sources/official/TAA-k.py').read_text()
  block=source[source.index('    kneedleTopn = _knee_detection'):source.index('    selected = passagesWithEmb[:topn]')]
  block='\n'.join(l[4:] for l in block.splitlines() if 'algoTimeS' not in l)
  for seed in [3,17,42]:
   s=np.sort(np.random.default_rng(seed).uniform(size=40))[::-1].tolist()
   ns=dict(np=np,scoreList=s,passagesWithEmb=[None]*40,MIN_TOPN=0,WINDOW_STEP=1,
      _knee_detection=knee_detection,evtCvmWindowTruncation=evt_truncation)
   exec(block,ns);r=select(s)
   self.assertEqual(r['cutoff'],ns['topn']);self.assertEqual(r['knee'],ns['kneedleTopn'])
 def test_bad_inputs(self):
  for s in [[1,np.nan],[.1,.5],[[1,.5]]]:
   with self.assertRaises(ValueError):select(s)
 def test_empty_single(self):
  self.assertEqual(select([])['cutoff'],0);self.assertEqual(select([.5])['cutoff'],1)
 def test_knee_flat(self):self.assertEqual(knee_detection([.5]*40,min_topn=0),1)
 def test_min_tail_guard(self):
  self.assertEqual(evt_truncation([1,.9,.8],1,3,1),1)
if __name__=='__main__':unittest.main()
