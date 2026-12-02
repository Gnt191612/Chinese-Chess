"""学习黑方落点、棋子活动和局面应手；每盘只计一次，不搬运第三方全库。"""
import argparse
import hashlib
import math
from collections import defaultdict
from pathlib import Path
import numpy as np
from build_player_style import position_key
from convert_pgn import Probe, INITIAL, apply, convert
from style_v4_data import DATA, PROBE, OUT, extract, read
from style_v5_data import split, V5, CORPUS
from train_style_v4 import fit, matrices, put


def mirror(key,move):
    return (''.join(key[i:i+9][::-1] for i in range(0,90,9))+key[90],
            ''.join(chr(202-ord(c)) if c.isalpha() else c for c in move))


def all_moves(g,probe):
    if 'moves' in g: return g['moves']
    return [r['human_move'] for r in convert(DATA/g['file'],probe)]


def repertoire(train):
    counts=defaultdict(lambda:defaultdict(lambda:np.zeros(2)))
    probe=Probe(PROBE)
    try:
        for g in train:
            fen=INITIAL
            seen=set()
            for ply,m in enumerate(all_moves(g,probe)[:24]):
                if ply%2:
                    k=position_key(fen)
                    km,mm=mirror(k,m)
                    for key,move in ((k,m),(km,mm)):
                        if key not in seen:
                            counts[key][move][int(g['side']=='b')]+=g['time_weight']
                            seen.add(key)
                fen=apply(fen,m)
    finally: probe.close()
    books={k:{} for k in ('shared','target','opponent')}
    for k,by_move in counts.items():
        totals=sum(by_move.values())
        for m,c in by_move.items():
            total=float(c.sum())
            books['shared'][k+m]=math.log1p(6*total)
            for name,i in [('target',1),('opponent',0)]:
                # 以通用分布作一单位先验；本人记录少时自动退回通用棋谱。
                effective=(c[i]+total/totals.sum())*totals.sum()/(1+totals[i])
                books[name][k+m]=math.log1p(6*effective)
    return books


def train_model(root=V5, corpus=CORPUS):
    folder=root/'models'
    if folder.exists(): raise ValueError('不覆盖冻结模型')
    train,test=split(corpus)
    cache=list(extract(train,corpus.stem if corpus!=CORPUS else None))
    books=repertoire(train)
    shared=fit(matrices(cache,'both',True,12),np.zeros(1448),False)
    pars={'shared':shared}
    for name in ('target','opponent'):
        pars[name]=fit(matrices(cache,name,True,12),shared,True,shrink=12)
    folder.mkdir(parents=True)
    for name,theta in pars.items():
        book=books[name]
        if len(book)>32000: raise ValueError('谱表超过运行时上限')
        with (folder/(name+'.xqpolicy')).open('x',encoding='ascii',newline='\n') as f:
            f.write('XQPOLICY4\n'+' '.join(f'{v:.15g}' for v in theta)+f'\n{len(book)}\n')
            for key,bias in sorted(book.items()):
                f.write(f'{key} {bias:.7f}\n')
    put(folder/'split.json',dict(train=[g['sequence_sha256'] for g in train],
        test=[g['sequence_sha256'] for g in test],excluded=read(corpus)['excluded'],
        black_training_games=sum(g['side']=='b' for g in train), entries=len(books['target'])))


def load_model(p):
    lines=p.read_text(encoding='ascii').splitlines()
    return np.fromstring(lines[1],sep=' '),dict((k,float(v)) for k,v in (s.split() for s in lines[3:]))


def bootstrap(diff):
    diff=np.array(diff)
    idx=np.random.default_rng(191612).integers(len(diff),size=(10000,len(diff)))
    return dict(mean=float(diff.mean()),ci95=np.quantile(diff[idx].mean(1),[.025,.975]).tolist())


def evaluate(root=V5, corpus=CORPUS):
    train,test=split(corpus)
    files={k:root/'models'/(k+'.xqpolicy') for k in ('target','opponent','shared')}
    if root==V5: files['v3']=OUT.parent/'policy-v3/deployment/style.xqpolicy'
    pars={k:load_model(p) for k,p in files.items()}
    results=[]
    probe=Probe(PROBE)
    try:
        for g,cache in extract(test):
            with np.load(cache) as z:
                x,sq,starts,labels=z['x'],z['sq'],z['starts'],z['labels']
            fen=INITIAL
            metrics={name:[] for name in pars}
            plies=0
            for j,m in enumerate(g['moves']):
                if j%2:
                    plies+=1
                    start,end=starts[j:j+2]
                    if end-start>1:
                        key=position_key(fen)
                        moves=probe.query(fen)[2]
                        y=labels[j]
                        if len(moves)!=end-start or moves[y]!=m: raise ValueError('两次合法着顺序不符')
                        for name,(theta,book) in pars.items():
                            s=x[start:end]@theta[:48]
                            if len(theta)>48:
                                s+=theta[48:][sq[start:end]].sum(axis=1)
                                s+=np.array([book.get(key+mv,0) for mv in moves])
                            s-=s.max()
                            ranks=np.argsort(-s,kind='stable')
                            metrics[name].append((float(np.log(np.exp(s).sum())-s[y]),int(ranks[0]==y),int(y in ranks[:3]),j))
                fen=apply(fen,m)
            if not metrics['target']: raise ValueError('整盘没有可评价黑着')
            stats={}
            for name,rows in metrics.items():
                a=np.array(rows)
                stats[name]=dict(nll=float(a[:,0].mean()),top1=int(a[:,1].sum()),top3=int(a[:,2].sum()),
                    early_nll_sum=float(a[a[:,3]<24,0].sum()),later_nll_sum=float(a[a[:,3]>=24,0].sum()))
            results.append(dict(id=g['file'],date=g['date'],event=g['event'],sequence=g['sequence_sha256'],
                black_is_target=g['side']=='b',black_plies=plies, n=len(a), early=int(sum(a[:,3]<24)),metrics=stats))
    finally: probe.close()
    def gain(rows,name):
        return bootstrap([g['metrics'][name]['nll']-g['metrics']['target']['nll'] for g in rows])
    target=[r for r in results if r['black_is_target']]
    other=[r for r in results if not r['black_is_target']]
    gains={k:gain(target,k) for k in files if k!='target'}
    control=gain(other,'shared')
    passed=(len(target)>=20 and all(v['mean']>0 for v in gains.values()) and gains['shared']['ci95'][0]>0
            and gains['shared']['mean']>control['mean'])
    report=dict(training_games=len(train),rows=results, target_gains=gains, other_gain=control,offline_pass=bool(passed),
        hashes={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in files.items()})
    put(root/'external.json',report)
    print(len(target),len(other),gains,control,passed,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evaluate',action='store_true')
    p.add_argument('--player',choices=('wang','xu','zheng'),default='wang')
    a=p.parse_args()
    folders={'xu':'xu-yinchuan','zheng':'zheng-weitong'}
    root=V5 if a.player=='wang' else V5.parents[1]/folders[a.player]/'policy-v1'
    corpus=CORPUS if a.player=='wang' else CORPUS.with_name(a.player+'.json')
    if a.evaluate: evaluate(root,corpus)
    else: train_model(root,corpus)
