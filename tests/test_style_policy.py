"""可泛化策略特征、颜色对称和拟合流程测试，不代替真实棋风评价。"""
import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/training'))
from train_style_policy import features, fit, evaluate, COUNT
from convert_pgn import INITIAL


class StylePolicyTests(unittest.TestCase):
    def test_features(self):
        red = features(INITIAL, 'b2e2')
        black = features(INITIAL.replace(' w ', ' b '), 'b7e7')
        np.testing.assert_array_equal(red, black)
        self.assertEqual(len(red), COUNT)
        self.assertEqual(red[5], 1)
        self.assertEqual(red[14], 1)
        self.assertEqual(red[18], 3 / 8)
        self.assertEqual(red[24], 1)

    def test_fit(self):
        sample = np.zeros((2, COUNT))
        sample[0, 0] = 1
        examples = [(sample, 0, 1.0)] * 4
        before = evaluate(examples, np.zeros(COUNT))['mean_nll']
        weights = fit(examples, np.zeros(COUNT))
        self.assertLess(evaluate(examples, weights)['mean_nll'], before)
        self.assertTrue(np.isfinite(weights).all())


if __name__ == '__main__':
    unittest.main()
