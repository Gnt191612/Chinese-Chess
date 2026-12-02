"""逐盘重放真实前缀，在生产搜索预算下记录最终选择集合和未命中。"""
import argparse
import subprocess
import hashlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from train_style_v4 import put
from style_v4_data import external


def run(games, exe, out, workers=1):
    if out.exists():
        raise ValueError('不覆盖已有结果')
    def replay(g):
        rows=[]
        for ply in (1,21):
            if len(g['moves'])<=ply:
                rows.append(dict(id=g['file'],ply=ply, skipped='短局'))
                continue
            raw=subprocess.run([str(exe.resolve()),'--style-audit'],input=' '.join(g['moves'][:ply])+'\n',
                               text=True,capture_output=True,timeout=30,check=True).stdout.strip().split()
            ms,depth,chosen,legal=raw[:4]
            candidates=defaultdict(lambda:[0,0])
            for token in raw[4:]:
                m,base,styled=token.split(':')
                candidates[m][0]+=int(base)
                candidates[m][1]+=int(styled)
            if not candidates:
                candidates[chosen]=[1,1]
            sums=[sum(v[i] for v in candidates.values()) for i in (0,1)]
            changed=any(v[0]*sums[1] != v[1]*sums[0] for v in candidates.values())
            rows.append(dict(id=g['file'],ply=ply,ms=int(ms),depth=int(depth),chosen=chosen,legal=legal=='1',
                             actual=g['moves'][ply],candidates=dict(candidates),distribution_changed=changed))
            print(f"{g['file']} {ply}: {ms} ms",flush=True)
        return rows
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows=[r for game_rows in pool.map(replay,games) for r in game_rows]
    put(out,dict(model_sha256=hashlib.sha256((exe.parent/'style.xqpolicy').read_bytes()).hexdigest(),workers=workers,rows=rows))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--batch',type=Path)
    p.add_argument('--v5',action='store_true')
    p.add_argument('--player', choices=('wang','xu','zheng'),default='wang')
    for arg in ('exe','out'):
        p.add_argument('--'+arg,type=Path,required=True)
    a=p.parse_args()
    if a.v5:
        from style_v5_data import split, CORPUS
        corpus=CORPUS if a.player=='wang' else CORPUS.with_name(a.player+'.json')
        run([g for g in split(corpus)[1] if g['side']=='b'],a.exe,a.out,3)
    else:
        run(external(a.batch)[0],a.exe,a.out)
