import unittest
import numpy as np
from car import select, boundary_cut
from run import evidence, prompt
from generate import answer_metrics

class CarTests(unittest.TestCase):
    def test_degenerate_preserves_everything(self):
        for d in [[], [1], [1,2], [2]*10]:
            self.assertEqual(select(d)['cutoff'], len(d))

    def test_bad_distances_rejected(self):
        for d in [[2,1], [np.nan], [np.inf], [[1,2]]]:
            with self.assertRaises(ValueError):
                select(d)

    def test_boundary_uses_one_based_rank_and_prefix(self):
        cut, info = boundary_cut([0,.1,.5,.6,1], [0,0,1,1,2])
        self.assertEqual(cut, 4)
        self.assertAlmostEqual(info[0]['score'], 1.6)
        self.assertAlmostEqual(info[1]['score'], 2.0)

    def test_no_boundary(self):
        self.assertEqual(boundary_cut([0,.5,1], [0,0,0])[0], 3)

    def test_affine_distance_invariance_and_determinism(self):
        d = np.array([0,.01,.02,.03,.04,.6,.7,.8,.9,1])
        for scale_rank in [False,True]:
            a = select(d, scale_rank)
            b = select(d*10+5, scale_rank)
            self.assertEqual(a['cutoff'], b['cutoff'])
            self.assertEqual(a, select(d, scale_rank))
            self.assertTrue(1 <= a['cutoff'] <= len(d))

    def test_evidence_is_not_answer_accuracy(self):
        row = {'supporting_facts':{'title':['A','A','B'], 'sent_id':[0,1,0]}}
        self.assertEqual(evidence(row, ['A'])['fact_recall'], 2/3)
        self.assertEqual(evidence(row, ['A'])['all_evidence'], 0)
        self.assertEqual(evidence(row, ['A','B'])['all_evidence'], 1)

    def test_prompt_contains_only_supplied_data(self):
        text = prompt('Where?', [('title','body')])
        self.assertIn('body', text)
        self.assertNotIn('supporting_facts', text)

    def test_hotpot_answer_normalization(self):
        self.assertEqual(answer_metrics('The Beatles.', 'beatles'), (1.,1.))
        self.assertEqual(answer_metrics('yes indeed', 'yes'), (0.,0.))
        self.assertEqual(answer_metrics('New York', 'York'), (0.,2/3))

if __name__ == '__main__':
    unittest.main()
