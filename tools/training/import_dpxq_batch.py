"""把官方导出区的事实着法规范化；不采集账号、不复制评注、不冒标第三方许可。"""
import argparse
import datetime
import hashlib
import json
import re
from pathlib import Path
from convert_pgn import INITIAL, Probe, apply

INITIAL_BINIT = '8979695949392919097717866646260600102030405060708012720323436383'
RIGHTS = 'Third-party-terms-user-reported-training-permission'


def decode(record):
    if record.get('binit') != INITIAL_BINIT or str(record.get('firstnum')) != '0':
        raise ValueError('非标准初始局面或非完整主线，拒绝猜测')
    date_text = record.get('date', '')
    match = re.match(r'^(\d{4}-\d{2}-\d{2})(?:\s|$)', date_text)
    if not match:
        raise ValueError('日期不完整')
    date = datetime.date.fromisoformat(match.group(1)).isoformat()
    red, black = record.get('redname', ''), record.get('blackname', '')
    if (red == '王天一') == (black == '王天一'):
        raise ValueError('本人身份字段缺失或双方同名')
    encoded = record.get('movelist', '')
    if not encoded or not encoded.isdigit() or len(encoded) % 4 or int(record['length']) != len(encoded) // 4:
        raise ValueError('着法串长度错误')
    moves = []
    for offset in range(0, len(encoded), 4):
        x, y, tx, ty = map(int, encoded[offset:offset+4])
        if max(x, tx) > 8 or max(y, ty) > 9 or (x, y) == (tx, ty):
            raise ValueError('坐标越界或原地移动')
        moves.append(f'{chr(97+x)}{9-y}{chr(97+tx)}{9-ty}')
    identity = INITIAL.split()[:2] + moves
    sequence = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
    special = '表演' in record.get('class', '') or '盲棋' in record.get('class', '') or '约战' in record.get('event', '')
    factor = .25 if special else .6 if '快棋' in record.get('gametype', '') else 1.0
    return date, 'w' if red == '王天一' else 'b', sequence, moves, factor


def import_batch(source, old_data, probe_path, output):
    if output.exists():
        raise ValueError('拒绝覆盖已有数据批次')
    batch = json.loads(source.read_text(encoding='utf-8'))
    old = json.loads((old_data / 'manifest.json').read_text(encoding='utf-8'))
    output.mkdir(parents=True)
    games, excluded = [], []
    seen = set()
    # 旧研究数据不改动许可，逐盘拷贝自己的既有公开档案并保留完整来源元数据。
    for game in old['games']:
        (output / game['file']).write_bytes((old_data / game['file']).read_bytes())
        entry = dict(game)
        entry['data_source'] = 'CCPD'
        entry['format_weight'] = 1.0
        games.append(entry)
        seen.add(entry['sequence_sha256'])
    probe = Probe(probe_path.resolve())
    try:
        for record in batch['records']:
            try:
                date, side, sequence, moves, factor = decode(record)
                if sequence in seen:
                    raise ValueError('重复完整着法序列')
                fen = INITIAL
                for ply, move in enumerate(moves):
                    _, _, legal = probe.query(fen)
                    if move not in legal:
                        raise ValueError(f'第{ply+1}步非法，整盘拒绝')
                    fen = apply(fen, move)
                source_id = str(record['source_id'])
                if not source_id.isdigit():
                    raise ValueError('来源编号无效')
                filename = f'dpxq-{source_id}.pgn'
                tags = {'Game': 'Chinese Chess', 'Date': date, 'Red': record['redname'],
                        'Black': record['blackname'], 'Event': record.get('event', ''),
                        'Result': {'红胜': '1-0', '黑胜': '0-1', '和棋': '1/2-1/2'}.get(record.get('result'), '*'),
                        'FEN': INITIAL, 'Source': 'https://www.dpxq.com/', 'SourceID': source_id,
                        'SourceLicense': RIGHTS}
                text = '\n'.join(f'[{key} "{value.replace(chr(34), chr(39)).replace(chr(10), " ")}"]' for key, value in tags.items())
                text += '\n\n' + ' '.join(moves) + ' ' + tags['Result'] + '\n'
                (output / filename).write_text(text, encoding='utf-8')
                games.append({'file': filename, 'date': date, 'side': side, 'sequence_sha256': sequence,
                              'data_source': 'DPXQ', 'format_weight': factor,
                              'plies': len(moves), 'normalized_sha256': hashlib.sha256(text.encode()).hexdigest(),
                              'source': {'site': 'https://www.dpxq.com/', 'id': source_id,
                                         'navigation': record.get('source_navigation'),
                                         'event': record.get('event'), 'class': record.get('class'),
                                         'gametype': record.get('gametype'), 'rights': RIGHTS,
                                         'permission_evidence': '项目维护者在本次对话说明网站允许用于棋风训练；未声称取得站方书面开放许可'}})
                seen.add(sequence)
            except (ValueError, KeyError) as error:
                excluded.append({'id': record.get('source_id'), 'reason': str(error)})
    finally:
        probe.close()
    reference = max(datetime.date.fromisoformat(g['date']) for g in games)
    for game in games:
        age = (reference - datetime.date.fromisoformat(game['date'])).days / 365.2425
        game['time_weight'] = 2 ** (-age/3) * game['format_weight']
    manifest = {'player': '王天一', 'games': sorted(games, key=lambda g:(g['date'],g['sequence_sha256'])),
                'reference_date': reference.isoformat(), 'half_life_years': 3,
                'input_recent_records': len(batch['records']),
                'accepted_recent_records': sum(g['data_source'] == 'DPXQ' for g in games),
                'excluded_recent_records': excluded, 'source_batch_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                'rights': 'CCPD保持CC BY 4.0；东萍部分仅事实着法和必要元数据，按第三方条款及维护者提供的训练许可说明，不改标MIT/CC BY',
                'raw_source_export_in_git': False, 'training_not_yet_run': True}
    (output / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    for name in ('CCPD-LICENSE', 'CCPD-README.md'):
        (output / name).write_bytes((old_data / name).read_bytes())
    print(json.dumps({key: manifest[key] for key in ('input_recent_records','accepted_recent_records','reference_date','excluded_recent_records')}, ensure_ascii=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--old-data', type=Path, required=True)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    import_batch(args.input, args.old_data, args.probe, args.output)
