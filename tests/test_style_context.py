"""共享特征、身份别名和数据隔离测试。先构建新版PositionProbe。"""
import json
import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/training'))
from convert_pgn import INITIAL
from train_style_context import ContextProbe
from train_style_policy import features
from inventory_player import matches_player


class StyleContextTests(unittest.TestCase):
    def test_identity(self):
        self.assertTrue(matches_player('北京 王天一', '王天一'))
        for name in ('王天一的粉丝', '王天', '北京 王天一测试', '王天一 ' + '他人'):
            self.assertFalse(matches_player(name, '王天一'))

    def test_shared_features(self):
        probe = ContextProbe(Path(__file__).resolve().parents[1] / 'build/training-probe/PositionProbe.exe')
        try:
            red = dict(probe.query(INITIAL))
            black = dict(probe.query(INITIAL.replace(' w ', ' b ')))
            for move, vector in red.items():
                np.testing.assert_allclose(vector[:28], features(INITIAL, move), atol=1e-12)
                mirror = move[0] + str(9-int(move[1])) + move[2] + str(9-int(move[3]))
                np.testing.assert_allclose(vector, black[mirror], atol=1e-12)
        finally:
            probe.close()

    def test_protocol(self):
        root = Path(__file__).resolve().parents[1]
        protocol = json.loads((root / 'research/wang-tianyi/policy-v2/protocol.json').read_text(encoding='utf-8'))
        self.assertTrue(set(protocol['old_test_games_excluded']).isdisjoint(protocol['split_by_sequence']))
        self.assertEqual(set(protocol['split_by_sequence'].values()), {'train', 'validation'})
        report = json.loads((root / 'research/wang-tianyi/policy-v2/report.json').read_text(encoding='utf-8'))
        self.assertEqual(report['metrics']['28']['personalized']['positions'], report['metrics']['48']['personalized']['positions'])


if __name__ == '__main__':
    unittest.main()
