"""固定训练方案与单次外部验证；不将验证盘用于拟合。"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.optimize import minimize
from style_v4_data import OUT, extract, training_games, external, read


def put(path, obj):
    with path.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def matrices(cache, mode, black_only=False, limit=None):
    blocks, counts, labels, weights = [], [], [], []
    for game, path in cache:
        with np.load(path) as z:
            lens = np.diff(z['starts'])
            if not len(lens): continue
            own = z['black'] == (game['side']=='b')
            keep = lens > 1
            if black_only:
                keep &= z['black']
            if mode != 'both':
                keep &= own if mode == 'target' else ~own
            if not keep.any():
                continue
            if limit and keep.sum()>limit:
                idx=np.flatnonzero(keep)[np.linspace(0,keep.sum()-1,limit,dtype=int)]
                keep[:]=False
                keep[idx]=True
            rep = np.repeat(keep, lens)
            v, sq = z['x'][rep], z['sq'][rep]
            hot = sparse.csr_matrix((np.ones(sq.size), (np.arange(len(sq)).repeat(2), sq.ravel())),
                                    shape=(len(sq),1400))
            blocks.append(sparse.hstack([sparse.csr_matrix(v), hot], format='csr'))
            counts.extend(lens[keep])
            labels.extend(z['labels'][keep])
            # 每方每盘等总权，执黑对局权重是执红的两倍。
            black = z['black']
            for j in np.flatnonzero(keep):
                weights.append(game.get('time_weight', 1) * (1 if black[j] else .5) /
                               max(1, np.sum(keep & (black == black[j]))))
    n = np.asarray(counts)
    offsets = np.r_[0, n.cumsum()[:-1]]
    return sparse.vstack(blocks,format='csr'), n, offsets, offsets+labels, np.array(weights)


def fit(dataset, prior, residual, shrink=1):
    x,n,start,labels,w = dataset
    w /= w.sum()
    xt = x.T.tocsr()
    # 格点本就稀疏，正则与连续特征分开；个人偏移比共同底座更强地收缩。
    reg = np.r_[np.repeat(.009 if residual else .001,48), np.repeat(.001 if residual else .00015,1400)]
    reg *= shrink
    def objective(theta):
        scores = x @ theta
        scores -= np.repeat(np.maximum.reduceat(scores,start),n)
        e = np.exp(scores)
        s = np.add.reduceat(e,start)
        loss = np.dot(w,np.log(s)-scores[labels])
        grad = e*np.repeat(w/s,n)
        grad[labels] -= w
        delta = theta-prior
        return loss + .5*np.dot(reg,delta**2), xt @ grad + reg*delta
    result = minimize(objective,prior,jac=True,method='L-BFGS-B',bounds=[(-16.,16.)]*len(prior),
                      options={'maxiter':180,'ftol':1e-9})
    if not result.success:
        raise ValueError(result.message)
    return result.x


def train():
    directory = OUT/'models'
    if directory.exists():
        raise ValueError('不覆盖已经冻结的模型')
    cache=list(extract(training_games()))
    shared=fit(matrices(cache,'both'),np.zeros(1448),False)
    models={'shared':shared}
    for name in ('opponent','target'):
        models[name]=fit(matrices(cache,name),shared,True)
    directory.mkdir()
    for name,theta in models.items():
        with (directory/(name+'.xqpolicy')).open('x',encoding='ascii',newline='\n') as f:
            f.write('XQPOLICY3\n'+' '.join(f'{v:.15g}' for v in theta)+'\n')
    put(directory/'training.json',dict(games=[g['sequence_sha256'] for g,_ in cache],
        method='先共同拟合，再分别拟合本人和对手的正则化偏移，不读取外部检验棋谱'))


def evaluate(path, output):
    directory=OUT/'models'
    files={k:directory/(k+'.xqpolicy') for k in ('shared','opponent','target')}
    files['v3']=OUT.parent/'policy-v3/deployment/style.xqpolicy'
    theta={k:np.fromstring(p.read_text().split('\n',1)[1],sep=' ') for k,p in files.items()}
    games,excluded=external(path)
    per_game=[]
    for g,c in extract(games):
        with np.load(c) as z:
            plies=int(z['black'].sum())
        x,n,starts,labels,_=matrices([(g,c)],'target')
        metrics={}
        for name,par in theta.items():
            s=x[:,:len(par)]@par
            s-=np.repeat(np.maximum.reduceat(s,starts),n)
            ranks=[np.argsort(-s[i:i+j],kind='stable') for i,j in zip(starts,n)]
            metrics[name]=dict(nll=float(np.mean(np.log(np.add.reduceat(np.exp(s),starts))-s[labels])),
                top1=int(sum(r[0]==y for r,y in zip(ranks,labels-starts))),
                top3=int(sum(y in r[:3] for r,y in zip(ranks,labels-starts))))
        per_game.append(dict(id=g['file'],date=g['date'],event=g['event'],sequence=g['sequence_sha256'],
                             plies=plies, nonforced=len(n), metrics=metrics))
    rng=np.random.default_rng(191612)
    draws=rng.integers(len(per_game),size=(10000,len(per_game)))
    gains={}
    for name in ('v3','opponent','shared'):
        diff=np.array([r['metrics'][name]['nll']-r['metrics']['target']['nll'] for r in per_game])
        gains[name]=dict(mean=float(diff.mean()),ci95=np.quantile(diff[draws].mean(1),[.025,.975]).tolist())
    passed=len(games)>=20 and min(a['mean'] for a in gains.values())>0 and gains['shared']['ci95'][0]>0
    put(output,dict(model_sha256={k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in files.items()},
        excluded=excluded, games=per_game, paired_gain=gains, offline_pass=bool(passed)))
    print(json.dumps({'games':len(games),'gains':gains,'offline_pass':bool(passed)}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--external',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.external:
        evaluate(args.external,args.output)
    else:
        train()
