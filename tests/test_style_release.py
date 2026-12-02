"""核对冻结模型、留出分母、按整盘比较和镜像几何，不需要下载训练语料。"""
import hashlib
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/training'))
from train_style_v5 import mirror, load_model, V5


class ReleaseTests(unittest.TestCase):
    def test_mirror(self):
        k='rnbakabnr'+'.'*81+'b'
        key,m=mirror(k,'h9g7')
        self.assertEqual(m,'b9c7')
        self.assertEqual(mirror(key,m),(k,'h9g7'))

    def test_external(self):
        split=json.loads((V5/'models/split.json').read_text(encoding='utf8'))
        report=json.loads((V5/'external.json').read_text(encoding='utf8'))
        rows=report['rows']
        self.assertTrue(set(split['train']).isdisjoint(split['test']))
        self.assertEqual(set(split['test']),{r['sequence'] for r in rows})
        self.assertEqual(len(set(split['train'])),1027)
        self.assertEqual(len(rows),195)
        target=[r for r in rows if r['black_is_target']]
        self.assertEqual((len(target),sum(r['n'] for r in target)),(100,4904))
        for name in ('shared','opponent','target'):
            p=V5/'models'/(name+'.xqpolicy')
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),report['hashes'][name])
            par,rep=load_model(p)
            self.assertEqual((len(par),len(rep)),(1448,14242))
        self.assertGreater(report['target_gains']['shared']['ci95'][0],0)
        self.assertGreater(report['target_gains']['shared']['mean'], report['other_gain']['mean'])

if __name__=='__main__': unittest.main()
