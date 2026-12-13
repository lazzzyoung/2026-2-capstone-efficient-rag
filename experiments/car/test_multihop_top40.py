import unittest

from multihop_top40 import selection_metrics, normalized


class MultiHopTop40Tests(unittest.TestCase):
    def test_gold_fact_is_preserved_when_any_matching_chunk_is_kept(self):
        result = selection_metrics([[3], [5, 7], [9]], [1, 5, 9])
        self.assertEqual(result, {'fact_recall': 2 / 3, 'all_evidence': 0})

    def test_normalization_ignores_case_and_punctuation(self):
        self.assertEqual(normalized('Sam Bankman-Fried!'), normalized('sam bankman fried'))


if __name__ == '__main__':
    unittest.main()
