"""流式核验固定东萍历史合集，仅输出本人事实记录到本地缓存。"""
import argparse
import collections
import datetime
import hashlib
import json
import re
from pathlib import Path
from convert_pgn import INITIAL, Probe, apply
from style_v4_data import DATA, PROBE, read


def blocks(f):
    tags, lines = {}, []
    for line in f:
        if line.startswith('[Game ') and tags:
            yield tags, lines
            tags, lines = {}, []
        m=re.fullmatch(r'\[(\w+) "(.*)"\]',line.strip())
        if m: tags[m[1]]=m[2]
        elif line.strip(): lines.append(line.strip())
    if tags: yield tags, lines


def import_games(path, out, player='王天一'):
    if out.exists(): raise ValueError('输出已存在')
    blob=hashlib.sha1(f'blob {path.stat().st_size}\0'.encode())
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''): blob.update(chunk)
    if blob.hexdigest()!='fc7b814d7efd81f54b3cf332e04107eb053db765': raise ValueError('档案版本不符')
    seen={g['sequence_sha256'] for g in read(DATA/'manifest.json')['games']} if player=='王天一' else set()
    games, excluded=[],[]
    probe=Probe(PROBE)
    try:
        with path.open(encoding='utf-8-sig') as f:
            for index,(t,lines) in enumerate(blocks(f)):
                names=[t.get(k,'').strip().split() for k in ('Red','Black')]
                if not any(n and n[-1]==player for n in names): continue
                try:
                    if not all(names) or names[0][-1]==names[1][-1]: raise ValueError('身份不明')
                    side='b' if names[1][-1]==player else 'w'
                    date=datetime.date.fromisoformat(t['Date'][:10]).isoformat()
                    event=t['Event']
                    if not event.strip('- ') or any(s in event for s in ('车轮','表演','盲棋','让子','约战','人机','网络','擂台')): raise ValueError('非正式或未知赛事')
                    if t.get('Format')!='ICCS' or t.get('FEN', '').split()[:2]!=INITIAL.split()[:2]: raise ValueError('非标准完整开局')
                    raw=re.sub(r'\b\d+\.', ' ', ' '.join(lines)).split()
                    moves=[]
                    for word in raw:
                        if word in ('1-0','0-1','1/2-1/2','*'): continue
                        if not re.fullmatch('[A-I][0-9]-[A-I][0-9]',word): raise ValueError('格式不符')
                        moves.append(word.replace('-','').lower())
                    if not moves: raise ValueError('空谱')
                    key=hashlib.sha256(json.dumps(INITIAL.split()[:2]+moves).encode()).hexdigest()
                    if key in seen: raise ValueError('重复')
                    fen=INITIAL
                    for j,m in enumerate(moves):
                        if m not in probe.query(fen)[2]: raise ValueError(f'非法着:{j+1}')
                        fen=apply(fen,m)
                    seen.add(key)
                    games.append(dict(file=f'corpus-{index}',sequence_sha256=key,side=side,date=date,event=event,moves=moves,
                        time_weight=2**(-((datetime.date(2024,4,6)-datetime.date.fromisoformat(date)).days/365.2425)/3)*(.6 if '快棋' in event else 1)))
                except (ValueError,KeyError) as err:
                    excluded.append(dict(index=index,reason=str(err)))
    finally: probe.close()
    out.parent.mkdir(exist_ok=True,parents=True)
    if player!='王天一':
        last=max(datetime.date.fromisoformat(g['date']) for g in games)
        for g in games:
            g['time_weight']=2**(-((last-datetime.date.fromisoformat(g['date'])).days/365.2425)/3)*(.6 if '快棋' in g['event'] else 1)
    with out.open('x',encoding='utf-8') as f: json.dump(dict(player=player,games=games,excluded=excluded),f,ensure_ascii=False)
    print(len(games),len(excluded),collections.Counter(g['date'][:4] for g in games),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path); p.add_argument('out',type=Path)
    p.add_argument('--player',choices=('王天一','许银川','郑惟桐'),default='王天一')
    a=p.parse_args(); import_games(a.source,a.out,a.player)
