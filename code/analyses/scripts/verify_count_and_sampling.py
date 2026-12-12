"""Check robustness to one imprecise state count and the single-draw sampling comparisons."""
import argparse
import csv
from collections import Counter,defaultdict
from fractions import Fraction
from itertools import groupby
from pathlib import Path
import io
from zipfile import ZipFile


def csv_member(path,member):
    with ZipFile(path) as z, z.open(member) as f:
        return list(csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig')))


def save(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def max_mismatches(n,source_positive,residual_positive):
    return min(source_positive,n-residual_positive)+min(n-source_positive,residual_positive)


def count_sensitivity(rows,order):
    # Enumerate feasible target counts in each single perturbed group after every complete
    # batch. Every other group's count remains exact. The reference realized count is
    # at the centre of an interval clipped at the endpoints of the state's size.
    openings=sorted((r for r in rows if r['roster']=='US_issued_FY2022' and r['priority']==order),
                    key=lambda r:int(r['position']))
    state=defaultdict(lambda:[0,0,0])
    for r in openings:
        m=state[r['group']]
        m[0]+=1
        m[1]+=int(r['source_label'])
        m[2]+=int(r['issued_label'])
    exact_C=None
    attained={}
    last=Counter()
    def evaluate(pos):
        nonlocal exact_C
        exact={g:max_mismatches(*m) for g,m in state.items()}
        total=sum(exact.values())
        if exact_C is None and total==0:
            exact_C=pos
        for g,(n,s,t) in state.items():
            if g in attained:
                continue
            bound=max(max_mismatches(n,s,j) for j in range(max(0,t-1),min(n,t+1)+1))
            if total-exact[g]+bound==0:
                attained[g]=pos
    evaluate(0)
    for end,batch in groupby(openings,key=lambda r:int(r['batch_end'])):
        for r in batch:
            m=state[r['group']]
            m[0]-=1
            m[1]-=int(r['source_label'])
            m[2]-=int(r['issued_label'])
            last[r['group']]=end
        evaluate(end)
    results=[]
    for g in sorted(attained):
        if attained[g]!=max(exact_C,last[g]):
            raise ValueError(f'Count sensitivity identity failed in {g}')
        results.append(dict(order=order,state_code=g,places=len(openings),exact_C=exact_C,
                            last_opening_in_state=last[g],C_one_state_plus_or_minus_one=attained[g],
                            additional_openings=attained[g]-exact_C))
    return results


def sampling_comparison(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        archived=list(csv.DictReader(f))
    results=[]
    for r in archived:
        T,M,n=map(int,[r['balance_trigger'],r['pool_M'],r['sample_n']])
        if n!=(19*M+19)//20 or T+n!=int(r['trigger_plus_sample']) or T+M!=int(r['trigger_plus_full_pool']):
            raise ValueError('Incorrect clean-sample comparison')
        if M-n!=M//20 or int(r['errors_among_all_unopened']) or int(r['errors_in_pool']):
            raise ValueError('Inconsistent archived pool')
        bound = Fraction(M-n,M) if M else Fraction(0)
        if bound!=Fraction(r['worst_false_certificate']):
            raise ValueError('Incorrect design-based risk bound')
        results.append(dict(roster=r['roster'],T=T,M=M,n=n,conditional_exact_checks=T+M,
                            clean_sample_checks=T+n,individual_checks_saved=M-n,
                            risk_bound=str(bound),pure_distance_C=r['deterministic_distance_C']))
    return results


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for a in ('data1','risk','out'):
        p.add_argument('--'+a,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    rows=csv_member(a.data1,'published_results/revision_261119_v1/opening_ledger.csv')
    cases=[]
    for order in ('distance','mode_last','distance10_then_mode_last'):
        cases.extend(count_sensitivity(rows,order))
    save(a.out/'single_state_count_uncertainty.csv',cases)
    save(a.out/'conditional_sample_comparison.csv',sampling_comparison(a.risk))
