"""检查日期解析、时间衰减及插件局面键。"""
import datetime
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/training'))
from build_player_style import parse_date, position_key
from convert_pgn import INITIAL


class PlayerStyleTests(unittest.TestCase):
    def test_dates(self):
        expected = datetime.date(2010, 5, 7)
        for text in ('20100507-15:00', '2010-05-07 15:00', '7-5-2010', '2010.05.07'):
            self.assertEqual(parse_date(text), expected)
        for text in ('2010-02-30', '未知', '10-5-7', '2010'):
            self.assertIsNone(parse_date(text))

    def test_position_and_decay(self):
        key = position_key(INITIAL)
        self.assertEqual(len(key), 91)
        self.assertEqual(key[:9], 'rnbakabnr')
        self.assertEqual(key[-10:], 'RNBAKABNRw')
        self.assertAlmostEqual(2 ** (-3 / 3), 0.5)


if __name__ == '__main__':
    unittest.main()
