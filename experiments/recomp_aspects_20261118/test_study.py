"""Scientific invariants for changed selection, not implementation snapshots."""
import unittest
from common import *
from study import ordering, prefix
class SelectionTests(unittest.TestCase):
    def test_score_ties_do_not_get_different_percentiles(self):
        p=percentiles(np.array([4.,4.,1.,2.]));self.assertEqual(p[0],p[1]);self.assertGreater(p[0],p[3]);self.assertGreater(p[3],p[2])
    def test_diversity_can_represent_second_requirement(self):
        orig=np.array([1.,.95,.9,.85]);sub=np.array([[1.,0.],[.98,0.],[.96,0.],[0.,.9]])
        self.assertEqual(ordering(orig,sub,'B')[:2],[0,1])
        self.assertEqual(ordering(orig,sub,'C')[:2],[0,3])
    def test_budget_does_not_skip_expensive_prefix_item(self):
        self.assertEqual(prefix([4,8,1],10,sum),[4])
    def test_split_is_disjoint_and_balanced(self):
        c=cfg();self.assertEqual(len(c['dev_ids']),30);self.assertEqual(len(c['test_ids']),100)
        self.assertFalse(set(c['dev_ids'])&set(c['test_ids']))
        self.assertFalse((set(c['dev_ids'])|set(c['test_ids']))&set(c['excluded_ids']))
    def test_evidence_cannot_bridge_unselected_text(self):
        chunks={1:dict(body='Alpha. Missing. Beta.',title='T')}
        ss=[dict(chunk_id=1,start=0,end=6),dict(chunk_id=1,start=16,end=21)]
        self.assertEqual(evidence([dict(title='T',fact='Alpha Beta')],ss,chunks)['all_evidence'],0)
if __name__=='__main__':unittest.main()
