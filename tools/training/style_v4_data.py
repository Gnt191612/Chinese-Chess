"""复用原生合法着与上下文；每盘单独缓存，避免填充至最大分支数。"""
import hashlib
import json
import os
from pathlib import Path
import numpy as np
from convert_pgn import Probe, convert, INITIAL, apply
from import_dpxq_batch import decode
from train_style_context import ContextProbe

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'research/wang-tianyi/recent-2024-v3'
OUT = ROOT / 'research/wang-tianyi/policy-v4'
CACHE = ROOT / 'build/style-v4-cache'
PROBE = ROOT / 'build/training-probe/PositionProbe.exe'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def training_games():
    protocol = read(OUT.parent / 'policy-v3/protocol.json')
    return [g for g in read(DATA / 'manifest.json')['games']
            if g['sequence_sha256'] in protocol['split_by_sequence']]


def external(path):
    old = read(DATA / 'manifest.json')['games']
    seen = {g['sequence_sha256'] for g in old}
    events = {g['source'].get('event', g['source'].get('tags', {}).get('Event')) for g in old}
    games, exclusions = [], []
    for r in read(path)['records']:
        try:
            date, side, key, moves, factor = decode(r)
            if side != 'b' or not r.get('event') or key in seen:
                raise ValueError('非本人执黑、赛事缺失或重复盘')
            seen.add(key)
            if r['event'] in events or factor == .25 or '擂台' in r['event']:
                raise ValueError('赛事已见或为表演/擂台局')
            games.append(dict(file='dpxq-'+r['source_id'], sequence_sha256=key, side=side,
                              date=date, event=r['event'], moves=moves))
        except (ValueError, KeyError) as err:
            exclusions.append(dict(id=r.get('source_id'), reason=str(err)))
    return games, exclusions


def extract(games, sample_group=None):
    # 工具与提取代码任一变化都使缓存失效。
    version = hashlib.sha256(PROBE.read_bytes() + Path(__file__).read_bytes()).hexdigest()[:16]
    folder = CACHE / version
    if sample_group:
        folder = folder / sample_group
    folder.mkdir(parents=True, exist_ok=True)
    legal, ctx = Probe(PROBE), ContextProbe(PROBE)
    try:
        for i, game in enumerate(games):
            dest = folder / (game['sequence_sha256']+'.npz')
            if not dest.exists():
                if 'moves' in game:
                    fen, rows = INITIAL, []
                    for m in game['moves']:
                        rows.append(dict(fen=fen, human_move=m))
                        fen = apply(fen, m)
                else:
                    rows = convert(DATA / game['file'], legal)
                if sample_group:
                    black_rows=[r for r in rows if r['fen'].split()[1]=='b' and len(legal.query(r['fen'])[2])>1]
                    idx=np.linspace(0,len(black_rows)-1,min(12,len(black_rows)),dtype=int)
                    rows=[black_rows[j] for j in idx]
                all_x, squares, starts, labels, sides = [], [], [0], [], []
                for row in rows:
                    fen = row['fen']
                    black = fen.split()[1] == 'b'
                    choices = ctx.query(fen)
                    moves = [m for m, _ in choices]
                    labels.append(moves.index(row['human_move']))
                    sides.append(black)
                    for m, v in choices:
                        kind = int(np.argmax(v[:7]))
                        phase = int(v[42] < .45)
                        def square(j):
                            x = ord(m[j])-97
                            y = int(m[j+1])
                            return (9-y if black else y)*5 + min(x, 8-x)
                        k = (phase*7 + kind)*50
                        squares.append([k+square(0), 700+k+square(2)])
                        all_x.append(v)
                    starts.append(len(all_x))
                temporary=dest.with_suffix(f'.{os.getpid()}.partial')
                with temporary.open('wb') as f:
                    np.savez_compressed(f, x=np.asarray(all_x, dtype='f4'), sq=np.array(squares,'i2'),
                                        starts=np.array(starts), labels=np.array(labels), black=np.array(sides))
                temporary.replace(dest)
            yield game, dest
            if (i+1)%10 == 0:
                print(f'特征缓存：{i+1}/{len(games)}', flush=True)
    finally:
        legal.close()
        ctx.close()


if __name__ == '__main__':
    list(extract(training_games()))
