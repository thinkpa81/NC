"""Independent small-case check of the known cost extension in Note 1.
Run with Python 3.12. Uses the standard library only. No study inputs required.
The generator samples configurations. It enumerates every admissible assignment
within each one, including all alternatives consistent with each observed prefix.
"""
import itertools as it
import random
from collections import Counter, defaultdict

rng = random.Random(261217)
def make_schedule(n):
    ids = rng.sample(range(n),n)
    endpoints = [0]+[j for j in range(1,n) if rng.randrange(3)]+[n]
    cost = [0]* (n+1)
    for left,right in zip(endpoints,endpoints[1:]):
        cost[right]=cost[left]+rng.randrange(6)
    return ids, endpoints, cost

def direct(X,Ys,schedule):
    ids,ends,cost = schedule
    # Determine whether the observations actually rule out any mismatch on unread names.
    result = {}
    for t in ends:
        by_obs = defaultdict(list)
        for y in Ys:
            by_obs[tuple(y[i] for i in ids[:t])].append(y)
        for pool in by_obs.values():
            if all(y[i]==X[i] for y in pool for i in ids[t:]):
                for y in pool: result.setdefault(y,cost[t])
    assert len(result)==len(Ys)
    return result

def bound(X,G,margins,A,B):
    def H(order):
        idx,points,_ = order
        return next(t for t in points if all(len({X[i] for i in idx[t:] if G[i]==g})<=1 for g in set(G)))
    a,ea,wa=A
    b,eb,wb=B
    ha,hb=H(A),H(B)
    batch={i:next(t for t in eb if j<t) for j,i in enumerate(b)}
    candidates=[]
    for t in ea:
        if t<ha:continue
        q=margins.copy()
        q.subtract((G[i],X[i]) for i in a[t:])
        if min(q.values())<0:continue
        p=max((batch[i] for i in a[:t] if any(q[g,k]>0 and g==G[i] and k!=X[i] for g,k in q)),default=0)
        candidates.append(wb[max(hb,p)]-wa[t])
    return max(candidates)

def run():
    assignments=ties=zero=0
    trials=1500
    for _ in range(trials):
        n=rng.randint(1,7)
        q=rng.randint(2,3)
        groups=rng.randint(1,3)
        G=tuple(rng.randrange(groups) for _ in range(n))
        X=tuple(rng.randrange(q) for _ in range(n))
        Y=tuple(rng.randrange(q) for _ in range(n))
        counts=Counter(zip(G,Y))
        Ys=[y for y in it.product(range(q),repeat=n) if Counter(zip(G,y))==counts]
        A,B=make_schedule(n),make_schedule(n)
        ties+=int(min(len(A[1]),len(B[1]))<n+1)
        zero+=int(any(len(set(w[t] for t in ends))<len(ends) for _,ends,w in (A,B)))
        assignments+=len(Ys)
        ca,cb=direct(X,Ys,A),direct(X,Ys,B)
        diffs=[cb[y]-ca[y] for y in Ys]
        assert min(diffs)==-bound(X,G,counts,B,A)
        assert max(diffs)==bound(X,G,counts,A,B)
    print('Known cumulative retrieval costs, Supplementary Note 1')
    print('Seed 261217. Configurations sampled:',trials,' All compatible assignments checked:',assignments)
    print('Configurations with tied batches:',ties,' With a zero-cost step:',zero)
    print('Two endpoints per configuration:',2*trials,'verified. No failures.')
    print('Simulated implementation checks only. No measured retrieval costs.')
if __name__=='__main__':
    run()
