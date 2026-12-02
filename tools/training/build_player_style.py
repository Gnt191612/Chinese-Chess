"""构建按时间衰减的历史局面偏好原型，不代表泛化棋风模型。"""
import argparse
import collections
import datetime
import hashlib
import json
import math
import re
import zipfile
from pathlib import Path
from convert_pgn import Probe, convert, grid
from inventory_player import inventory, matches_player


def parse_date(value):
    for pattern, order in ((r'^(\d{4})[-./](\d{1,2})[-./](\d{1,2})(?:\s|$)', (1, 2, 3)),
                           (r'^(\d{4})(\d{2})(\d{2})(?:-|$)', (1, 2, 3)),
                           (r'^(\d{1,2})-(\d{1,2})-(\d{4})$', (3, 2, 1))):
        match = re.match(pattern, value)
        if match:
            try:
                return datetime.date(*(int(match.group(i)) for i in order))
            except ValueError:
                return None
    return None


def position_key(fen):
    return ''.join(''.join(row) for row in grid(fen)) + fen.split()[1]


def build(archive, probe_path, output, half_life=3.0):
    if not math.isfinite(half_life) or half_life <= 0:
        raise ValueError('半衰期必须为正的有限年数')
    if output.exists():
        raise ValueError('拒绝覆盖已有研究批次')
    found = inventory(archive, '王天一')
    output.mkdir(parents=True)
    games, rejected, seen = [], [], set()
    probe = Probe(probe_path.resolve())
    try:
        with zipfile.ZipFile(archive) as source:
            for candidate in found['games']:
                raw = source.read(candidate['source_path'])
                name = candidate['sha256'] + '.pgn'
                path = output / name
                path.write_bytes(raw)
                tags = candidate['tags']
                try:
                    records = convert(path, probe)
                    if not records:
                        raise ValueError('空棋谱')
                    # 以起始局面和完整着法序列去重，不依赖头部、文件名或结果。
                    identity = records[0]['fen'].split()[:2] + [r['human_move'] for r in records]
                    sequence = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
                    if sequence in seen:
                        raise ValueError('重复着法序列')
                    seen.add(sequence)
                    date = parse_date(tags.get('Date', ''))
                    if date is None:
                        raise ValueError('日期无法可靠解析；不从赛事名猜测')
                    side = 'w' if matches_player(tags.get('Red', tags.get('White', '')), '王天一') else 'b'
                    games.append({'file': name, 'date': date.isoformat(), 'side': side,
                                  'sequence_sha256': sequence, 'records': records, 'source': candidate})
                except ValueError as error:
                    rejected.append({'file': name, 'reason': str(error), 'source': candidate})
    finally:
        probe.close()
    if not games:
        raise ValueError('无合格棋谱，未生成插件；原始文件保留供审查')
    reference = max(datetime.date.fromisoformat(g['date']) for g in games)
    weighted = collections.defaultdict(float)
    # 按时间留出最新20%整盘作测试，不使用测试盘拟合或调参。
    ordered = sorted(games, key=lambda g: (g['date'], g['sequence_sha256']))
    cutoff = max(1, int(len(ordered) * 0.8))
    for index, game in enumerate(ordered):
        game['split'] = 'train' if index < cutoff else 'test'
        weight = 2 ** (-((reference - datetime.date.fromisoformat(game['date'])).days / 365.2425) / half_life)
        game['time_weight'] = weight
        if game['split'] != 'train':
            continue
        for row in game['records']:
            if row['fen'].split()[1] == game['side']:
                weighted[(position_key(row['fen']), row['human_move'])] += weight
    plugin = output / 'style.xqstyle'
    with plugin.open('x', encoding='ascii') as stream:
        stream.write('XQSTYLE1\n')
        for (key, move), weight in sorted(weighted.items()):
            stream.write(f'{key} {move} {min(100, max(1, round(weight * 10)))}\n')
    manifest = {'player': '王天一', 'prototype': '历史同局面偏好，不是泛化棋风或本人模拟',
                'source': 'https://github.com/Yvonne761/Chinese-Chess-Practical-Dataset',
                'authors': 'Yu-Han Tseng and Bo-Nian Chen (2026)', 'license': 'CC-BY-4.0',
                'source_commit': '368a47a947773dd8692c026e286dd19b6277b993',
                'archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
                'reference_date': reference.isoformat(), 'half_life_years': half_life,
                'input_raw_unique': found['unique_raw_files'], 'accepted': len(games), 'rejected': rejected,
                'games': [{k: v for k, v in game.items() if k != 'records'} for game in ordered],
                'plugin_records': len(weighted), 'plugin_sha256': hashlib.sha256(plugin.read_bytes()).hexdigest(),
                'validation': '最新20%整盘留出；尚未进行棋风预测准确率或对弈棋力验收；无同期棋手基线'}
    (output / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    with zipfile.ZipFile(archive) as source:
        for filename in ('LICENSE', 'README.md'):
            member = next(n for n in source.namelist() if n.count('/') == 1 and n.endswith('/' + filename))
            (output / ('CCPD-' + filename)).write_bytes(source.read(member))
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', required=True, type=Path)
    parser.add_argument('--probe', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--half-life', type=float, default=3.0)
    args = parser.parse_args()
    report = build(args.archive, args.probe, args.output, args.half_life)
    print(json.dumps({k: report[k] for k in ('accepted', 'reference_date', 'plugin_records')}, ensure_ascii=True))
