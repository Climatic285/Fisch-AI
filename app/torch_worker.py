"""Optional isolated PyTorch trainer; same weights, loss and validation as CPU."""
import sys
import numpy as np
from neural import KEYS, N, A, REAL, IM, targets, score, check_weights

def fit(w,tr,va,device):
    import torch
    torch.manual_seed(59)
    if device=='cpu':torch.set_num_threads(2)
    d=torch.device(device);params=[torch.nn.Parameter(torch.tensor(a,device=d)) for a in w]
    opt=torch.optim.Adam(params,lr=.003);rng=np.random.default_rng(59)
    ty=targets(w,tr);vy=targets(w,va)
    train=torch.tensor(tr,device=d);target=torch.tensor(ty,device=d)
    best=tuple(a.copy() for a in w);best_score=score(w,va,vy)[0]
    for i in range(1,111):
        ids=torch.tensor(rng.integers(0,len(tr),size=min(192,len(tr))),device=d)
        b=train[ids];x=b[:,:N];a=b[:,A].long();y=target[ids]
        h1=torch.tanh(x@params[0]+params[1]);h2=torch.tanh(h1@params[2]+params[3]);pred=h2@params[4]+params[5]
        q=pred.gather(1,(a+1).unsqueeze(1)).squeeze(1)
        weight=torch.where(b[:,REAL]>.5,1.,.25);iw=b[:,IM]*weight
        loss=(weight*torch.nn.functional.smooth_l1_loss(q,y,reduction='none',beta=1.5)*3).mean()
        loss+=(iw*torch.nn.functional.binary_cross_entropy_with_logits(pred[:,0],a.float(),reduction='none')).sum()/iw.sum().clamp(min=1.)
        opt.zero_grad();loss.backward();torch.nn.utils.clip_grad_value_(params,2.);opt.step()
        if i%10==0:
            candidate=tuple(p.detach().cpu().numpy().copy() for p in params);s=score(candidate,va,vy)[0]
            if s<best_score and check_weights(candidate):best_score=s;best=candidate
    return best

def main():
    import torch
    device='cuda' if torch.cuda.is_available() else 'cpu'
    with np.load(sys.argv[1],allow_pickle=False) as d:
        w=tuple(d[k].copy() for k in KEYS);tr=d['train'];va=d['test']
    best=fit(w,tr,va,device)
    np.savez(sys.argv[2],**dict(zip(KEYS,best)),device=np.asarray('PyTorch CUDA' if device=='cuda' else 'PyTorch CPU'))

if __name__=='__main__':main()
