"""时间留出评价：未命中同样进入完整分母，不用于调参。"""
import argparse
import json
from pathlib import Path
from convert_pgn import Probe, convert
from build_player_style import position_key


def evaluate(folder, probe_path):
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    table = {}
    for line in (folder / 'style.xqstyle').read_text(encoding='ascii').splitlines()[1:]:
        key, move, weight = line.split()
        table.setdefault(key, {})[move] = int(weight)
    total = covered = correct = games = 0
    probe = Probe(probe_path.resolve())
    try:
        for game in manifest['games']:
            if game['split'] != 'test':
                continue
            games += 1
            for row in convert(folder / game['file'], probe):
                if row['fen'].split()[1] != game['side']:
                    continue
                total += 1
                choices = table.get(position_key(row['fen']), {})
                covered += bool(choices)
                correct += bool(choices) and row['human_move'] == max(choices, key=choices.get)
    finally:
        probe.close()
    return {'test_games': games, 'target_moves': total, 'covered_positions': covered,
            'top1_correct_all': correct, 'coverage': covered / total if total else None,
            'top1_all': correct / total if total else None}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--probe', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.data, args.probe), ensure_ascii=True))
