"""验证近期导入的坐标转换、拒绝条件和固定文件清单。"""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/training'))
from import_dpxq_batch import decode, INITIAL_BINIT


class ImportTests(unittest.TestCase):
    def record(self):
        return dict(binit=INITIAL_BINIT, firstnum='0', date='2024-04-06',
                    redname='王天一', blackname='对手', movelist='7774', length='1')

    def test_coordinates(self):
        self.assertEqual(decode(self.record())[3], ['h2h5'])

    def test_reject(self):
        for key, value in [('binit', ''), ('firstnum', '1'), ('date', '2024'),
                           ('redname', '其他'), ('length', '2'), ('movelist', '9999')]:
            row = self.record()
            row[key] = value
            with self.assertRaises(ValueError):
                decode(row)

    def test_manifest(self):
        folder = ROOT / 'research/wang-tianyi/recent-2024-v3'
        manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(len(manifest['games']), 80)
        self.assertEqual(manifest['accepted_recent_records'], 40)
        self.assertEqual(manifest['excluded_recent_records'], [])
        for game in manifest['games']:
            if game['data_source'] == 'DPXQ':
                raw = (folder / game['file']).read_bytes()
                normalized = (folder / game['file']).read_text(encoding='utf-8').encode('utf-8')
                self.assertEqual(hashlib.sha256(normalized).hexdigest(), game['normalized_sha256'])
                self.assertIn(b'Third-party-terms-user-reported-training-permission', raw)


if __name__ == '__main__':
    unittest.main()
