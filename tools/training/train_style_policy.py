"""拟合可泛化的历史着法先验；固定超参数，按既有时间分割评价。"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from convert_pgn import Probe, convert, coordinates, grid

COUNT = 28
TYPES = 'kabnrcp'


def features(fen, move):
    board = grid(fen)
    x, y, tx, ty = coordinates(move)
    piece, captured = board[y][x], board[ty][tx]
    own = piece.isupper()
    start, end = (9-y, 9-ty) if own else (y, ty)
    values = np.zeros(COUNT, dtype=np.float64)
    kind = TYPES.index(piece.lower())
    values[kind] = 1
    if captured != '.':
        values[7 + TYPES.index(captured.lower())] = 1
    values[14:] = [1-abs(tx-4)/4, start/9, end/9, (end-start)/9,
                   abs(tx-x)/8, abs(ty-y)/9, float(captured != '.'),
                   float(x == tx), float(kind == 6 and end >= 5),
                   float(kind in (3, 4, 5) and start <= 2 and end > start),
                   (1-abs(tx-4)/4) * float(kind == 5),
                   (end/9) * float(kind == 3), (end/9) * float(kind == 4),
                   float(kind == 0 and end > start)]
    return values


def pack(examples):
    maximum = max(len(x[0]) for x in examples)
    data = np.zeros((len(examples), maximum, len(examples[0][0][0])))
    mask = np.zeros((len(examples), maximum), dtype=bool)
    labels, weights = [], []
    for index, (choices, label, weight) in enumerate(examples):
        data[index, :len(choices)] = choices
        mask[index, :len(choices)] = True
        labels.append(label)
        weights.append(weight)
    return data, mask, np.array(labels), np.array(weights)


def probabilities(data, mask, weights):
    scores = np.einsum('nmd,d->nm', data, weights)
    scores[~mask] = -1e9
    scores -= scores.max(axis=1, keepdims=True)
    scores = np.exp(scores)
    return scores / scores.sum(axis=1, keepdims=True)


def fit(examples, baseline):
    data, mask, labels, importance = pack(examples)
    importance /= importance.sum()
    delta = np.zeros(len(baseline))
    momentum, variance = np.zeros(len(baseline)), np.zeros(len(baseline))
    # 参数在读测试集评价前固定，不以测试集决定轮数、正则或学习率。
    for epoch in range(1, 201):
        probs = probabilities(data, mask, baseline + delta)
        probs[np.arange(len(labels)), labels] -= 1
        gradient = np.einsum('nm,nmd,n->d', probs, data, importance) + .03 * delta
        momentum = .9 * momentum + .1 * gradient
        variance = .999 * variance + .001 * gradient * gradient
        delta -= .03 * (momentum / (1-.9**epoch)) / (np.sqrt(variance / (1-.999**epoch)) + 1e-8)
    return baseline + delta


def evaluate(examples, weights):
    data, mask, labels, _ = pack(examples)
    probs = probabilities(data, mask, weights)
    ranked = np.argsort(-probs, axis=1, kind='stable')
    return {'positions': len(labels), 'top1_correct': int((ranked[:, 0] == labels).sum()),
            'top3_correct': int((ranked[:, :3] == labels[:, None]).any(axis=1).sum()),
            'mean_nll': float(-np.log(probs[np.arange(len(labels)), labels]).mean()),
            'uniform_expected_top1': float((1 / mask.sum(axis=1)).mean())}


def train(folder, probe_path, output):
    if output.exists():
        raise ValueError('不覆盖已有训练批次')
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    target, opponents, test = [], [], []
    excluded = []
    probe = Probe(probe_path.resolve())
    try:
        for game in manifest['games']:
            records = convert(folder / game['file'], probe)
            counts = {side: sum(r['fen'].split()[1] == side for r in records) for side in ('w', 'b')}
            for row in records:
                _, _, legal = probe.query(row['fen'])
                if row['human_move'] not in legal:
                    raise ValueError('真实着不在合法候选中')
                if len(legal) < 2:
                    excluded.append(row['id'])
                    continue
                side = row['fen'].split()[1]
                sample = ([features(row['fen'], move) for move in legal], legal.index(row['human_move']),
                          game['time_weight'] / counts[side])
                if game['split'] == 'train':
                    (target if side == game['side'] else opponents).append(sample)
                elif side == game['side']:
                    test.append(sample)
    finally:
        probe.close()
    baseline = fit(opponents, np.zeros(COUNT))
    personalized = fit(target, baseline)
    report = {'schema': 'XQPOLICY1', 'feature_count': COUNT, 'reference_date': manifest['reference_date'],
              'half_life_years': manifest['half_life_years'], 'train_target_positions': len(target),
              'train_opponent_positions': len(opponents), 'forced_move_exclusions': excluded,
              'evaluation_target_games': sum(g['split'] == 'test' for g in manifest['games']),
              'opponent_baseline': evaluate(test, baseline), 'personalized': evaluate(test, personalized),
              'baseline_weights': baseline.tolist(), 'weights': personalized.tolist(),
              'limitations': '历史小样本；同盘对手基线不是独立同期大样本；未核实赛事日期真实性；未进行实战棋风盲测或棋力验证',
              'training': {'epochs': 200, 'learning_rate': .03, 'l2': .03, 'test_tuning': False},
              'data_manifest_sha256': hashlib.sha256((folder / 'manifest.json').read_bytes()).hexdigest()}
    output.mkdir(parents=True)
    (output / 'style.xqpolicy').write_text('XQPOLICY1\n' + ' '.join(f'{w:.17g}' for w in personalized) + '\n', encoding='ascii')
    (output / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return {k: report[k] for k in ('train_target_positions', 'opponent_baseline', 'personalized')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', required=True, type=Path)
    parser.add_argument('--probe', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(train(args.data, args.probe, args.output)))
