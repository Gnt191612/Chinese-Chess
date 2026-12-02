"""固定赛事隔离清单；预提取特征不计算验收指标。"""
import re
from style_v4_data import ROOT, DATA, PROBE, read, training_games, extract
from convert_pgn import Probe, convert

V5=ROOT/'research/wang-tianyi/policy-v5'
CORPUS=ROOT/'build/style-v5-cache/corpus.json'


def event(g):
    s=g.get('source',{})
    return re.sub(r'[\W_]+','',g.get('event') or s.get('event') or s.get('tags',{}).get('Event',''))


def split(corpus=CORPUS):
    rows=read(corpus)['games']
    test=[g for g in rows if g['date'][:4] in ('2019','2020')]
    events={event(g) for g in test}
    extra=training_games() if corpus==CORPUS else []
    train=[g for g in extra+rows if g['date'][:4] not in ('2019','2020') and event(g) not in events]
    # 同一主线可能在另一年份录成截断局；保留测试盘，保守移除前32步相同的训练盘。
    def prefix(moves):
        return min(tuple(moves[:32]),tuple(m.translate(str.maketrans('abcdefghi','ihgfedcba')) for m in moves[:32]))
    blocked={prefix(g['moves']) for g in test if len(g['moves'])>=32}
    checked=[]
    p=Probe(PROBE)
    try:
        for g in train:
            moves=g['moves'] if 'moves' in g else [r['human_move'] for r in convert(DATA/g['file'],p)]
            if prefix(moves) not in blocked: checked.append(g)
    finally: p.close()
    train=checked
    assert not ({g['sequence_sha256'] for g in train}&{g['sequence_sha256'] for g in test})
    return train,test


if __name__=='__main__':
    train,test=split()
    print(f'拟合{len(train)}盘，封存{len(test)}盘',flush=True)
    list(extract(train))
