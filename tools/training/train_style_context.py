"""共享原生局面特征的对照实验；排除此前已报告的测试盘，不反复挑选测试高分。"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
import numpy as np
from convert_pgn import Probe, convert
from train_style_policy import fit, evaluate


class ContextProbe:
    def __init__(self, path):
        self.process = subprocess.Popen([str(path.resolve()), '--context'], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, text=True, encoding='ascii')

    def query(self, fen):
        self.process.stdin.write(fen + '\n')
        self.process.stdin.flush()
        line = self.process.stdout.readline().strip()
        if not line or line == 'ERROR':
            raise ValueError('原生特征工具拒绝局面')
        choices = []
        for item in line.rstrip(';').split(';'):
            move, vector = item.split(':')
            values = np.array([float(v) for v in vector.rstrip(',').split(',')])
            if len(values) != 48 or not np.isfinite(values).all():
                raise ValueError('上下文特征长度或数值不正确')
            choices.append((move, values))
        return choices

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=10)
        self.process.stdout.close()


def train(data, old_data, probe_path, output):
    if output.exists():
        raise ValueError('拒绝覆盖已有实验')
    manifest = json.loads((data / 'manifest.json').read_text(encoding='utf-8'))
    old_manifest = json.loads((old_data / 'manifest.json').read_text(encoding='utf-8'))
    old_tests = {g['sequence_sha256'] for g in old_manifest['games'] if g['split'] == 'test'}
    eligible = sorted((g for g in manifest['games'] if g['sequence_sha256'] not in old_tests),
                      key=lambda g: (g['date'], g['sequence_sha256']))
    cutoff = int(len(eligible) * .8)
    # 同一比赛日期的盘不跨训练和验证，避免靠同日分布泄漏获得有利结果。
    boundary = eligible[cutoff]['date']
    plan = {g['sequence_sha256']: ('train' if g['date'] < boundary else 'validation') for g in eligible}
    output.mkdir(parents=True)
    protocol = {'schema': 'XQPOLICY2', 'hyperparameters': {'epochs': 200, 'l2': .03, 'lr': .03},
                'old_test_games_excluded': sorted(old_tests), 'boundary_date': boundary,
                'split_by_sequence': plan, 'selection': '固定模型对照，不循环搜索或根据旧测试调参',
                'warning': '这是内部验证，不是新的盲测集；原v1曾训练过其中部分棋局。'}
    (output / 'protocol.json').write_text(json.dumps(protocol, ensure_ascii=False, indent=2), encoding='utf-8')
    groups = {'target': [], 'opponent': [], 'validation': []}
    forced = {'train': 0, 'validation': 0}
    probe, context = Probe(probe_path.resolve()), ContextProbe(probe_path)
    try:
        for index, game in enumerate(eligible):
            split = plan[game['sequence_sha256']]
            records = convert(data / game['file'], probe)
            counts = {side: sum(r['fen'].split()[1] == side for r in records) for side in ('w', 'b')}
            for row in records:
                side = row['fen'].split()[1]
                if split == 'validation' and side != game['side']:
                    continue
                choices = context.query(row['fen'])
                moves = [move for move, _ in choices]
                if row['human_move'] not in moves:
                    raise ValueError('真实着不在合法候选中')
                if len(choices) < 2:
                    forced[split] += 1
                    continue
                sample = ([vector for _, vector in choices], moves.index(row['human_move']),
                          game['time_weight'] / counts[side])
                group = 'validation' if split == 'validation' else ('target' if side == game['side'] else 'opponent')
                groups[group].append(sample)
            print(f'共享特征提取 {index+1}/{len(eligible)}', flush=True)
    finally:
        probe.close()
        context.close()
    results, models = {}, {}
    for dimension in (28, 48):
        sliced = {key: [([v[:dimension] for v in vectors], label, weight) for vectors, label, weight in values]
                  for key, values in groups.items()}
        baseline = fit(sliced['opponent'], np.zeros(dimension))
        model = fit(sliced['target'], baseline)
        results[str(dimension)] = {'opponent_baseline': evaluate(sliced['validation'], baseline),
                                   'personalized': evaluate(sliced['validation'], model)}
        models[str(dimension)] = model.tolist()
    model = models['48']
    report = {'schema': 'XQPOLICY2', 'reference_date': manifest['reference_date'], 'half_life_years': manifest['half_life_years'],
              'train_games': sum(v == 'train' for v in plan.values()), 'validation_games': sum(v == 'validation' for v in plan.values()),
              'target_positions': len(groups['target']), 'opponent_positions': len(groups['opponent']),
              'forced_move_exclusions': forced, 'metrics': results, 'weights': model,
              'source_manifest_sha256': hashlib.sha256((data / 'manifest.json').read_bytes()).hexdigest(),
              'evaluation_status': '内部验证；未开展近期数据独立盲测或实战棋风验收，不宣称当前棋手风格已复现'}
    (output / 'style.xqpolicy').write_text('XQPOLICY2\n' + ' '.join(f'{v:.17g}' for v in model) + '\n', encoding='ascii')
    (output / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(results))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--old-data', type=Path, required=True)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    train(args.data, args.old_data, args.probe, args.output)
