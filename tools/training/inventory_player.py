"""检查固定CCPD档案中的棋手身份和时间覆盖，不训练或猜测缺失日期。"""
import argparse
import collections
import hashlib
import json
import re
import zipfile
from pathlib import Path


def matches_player(value, player):
    # 仅接受经本次档案检查发现的明确“地区 空格 姓名”，不做模糊姓名匹配。
    return value.strip() in (player, '北京 ' + player)


def inventory(archive, player):
    games = {}
    unknown = 0
    with zipfile.ZipFile(archive) as source:
        if source.testzip() is not None:
            raise ValueError('档案完整性检查失败')
        for name in source.namelist():
            if not name.lower().endswith('.pgn'):
                continue
            raw = source.read(name)
            try:
                text = raw.decode('utf-8-sig')
            except UnicodeDecodeError:
                try:
                    text = raw.decode('big5')
                except UnicodeDecodeError:
                    continue
            tags = dict(re.findall(r'^\[(\w+) "(.*?)"\]\s*$', text, re.M))
            if not any(matches_player(tags.get(key, ''), player) for key in ('Red', 'Black', 'White')):
                continue
            digest = hashlib.sha256(raw).hexdigest()
            if digest in games:
                continue
            date = tags.get('Date', '')
            if not re.fullmatch(r'\d{4}[.\-/]\d{2}[.\-/]\d{2}', date):
                unknown += 1
            games[digest] = {'source_path': name, 'sha256': digest, 'tags': tags}
    return {'player': player, 'unique_raw_files': len(games),
            'years': dict(sorted(collections.Counter(g['tags'].get('Date', '未知')[:4] for g in games.values()).items())),
            'unverified_date_count': unknown, 'games': list(games.values()),
            'warning': '原始文件去重不等于着法序列去重；未验证日期真实性或棋谱合法性，不可直接视作已训练插件'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', required=True, type=Path)
    parser.add_argument('--player', default='王天一')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = inventory(args.archive, args.player)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
    print(json.dumps({key: value for key, value in result.items() if key != 'games'}, ensure_ascii=True))
