"""Independently verify transfer outcomes by updating sharp binary bounds after each batch."""
import argparse
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import groupby
from pathlib import Path


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def schedule(rows, order):
    ranked = sorted(rows, key=lambda r: (r[1], r[0]))
    start = 0
    if order == 'distance':
        start = len(ranked)
    elif order == 'distance10_then_mode_last':
        start = (len(ranked)+9)//10
        while start < len(ranked) and ranked[start-1][1] == ranked[start][1]:
            start += 1
    elif order != 'mode_last':
        raise ValueError(f'Unknown order {order}')
    freq = Counter((code[:2], source) for code, _, source, _ in ranked[start:])
    ordering = []
    for index, row in enumerate(ranked):
        code, distance, source, _ = row
        state = code[:2]
        mode = int(freq[state, 1] > freq[state, 0])
        phase = 0 if index < start else 1 + int(mode == source)
        ordering.append((phase, distance, code, row))
    return sorted(ordering)


def endpoints(rows, order):
    # In binary data the sharp maximum error count equals the sum of the two
    # possible off-diagonal cell maxima, compatible under the 2-by-2 margins.
    by_state = defaultdict(lambda: [0,0,0,0])
    def status(margins):
        s0,s1,t0,t1 = margins
        return int(t0*t1>0), min(s0,t1)+min(s1,t0)
    for code,_,s,t in rows:
        m=by_state[code[:2]]
        m[s]+=1
        m[2+t]+=1
    undecided = sum(status(m)[0] for m in by_state.values())
    bound = sum(status(m)[1] for m in by_state.values())
    openings, misses, last = 0,0,0
    identify, certify = (None if undecided else 0),(None if bound else 0)
    for _,batch in groupby(schedule(rows,order),key=lambda record: record[:2]):
        new_errors = 0
        for _,_,code,(_,_,s,t) in batch:
            m=by_state[code[:2]]
            prior_i,prior_c = status(m)
            m[s]-=1
            m[2+t]-=1
            next_i,next_c = status(m)
            undecided += next_i-prior_i
            bound += next_c-prior_c
            new_errors += int(s!=t)
            openings += 1
        if new_errors:
            last = openings
            misses += new_errors
        if identify is None and not undecided:
            identify = openings
        if certify is None and not bound:
            certify = openings
    return (openings,sum(x[3] for x in rows),misses,last,identify,certify)


def check(early, late):
    checked = 0
    for directory,panel_name,table_name in [(early,'fy2017_2021_county_panel','fy2017_2021_transfer_summary'),
                                            (late,'late_lsa_county_panel','late_lsa_transfer_summary')]:
        panels = defaultdict(list)
        for row in read(directory/(panel_name+'.csv')):
            panels[row.get('fy',row.get('fiscal_year'))].append(row)
        for r in read(directory/(table_name+'.csv')):
            year = r.get('fy',r.get('fiscal_year'))
            precision = r.get('rate',r.get('precision'))
            target_type = r.get('target','whole')
            cases=[]
            for p in panels[year]:
                cutoff=Fraction(p.get('threshold',p.get('threshold_pct')))
                rate=Fraction(100*int(p['unemployed']),int(p['labour_force']))
                effective = Fraction((rate*100+Fraction(1,2))//1,100) if precision=='rounded_2dp' else rate
                target=int(p.get('reference_whole',p.get('roster_target')))
                if target_type=='whole_or_balance':
                    target = max(target,int(p['reference_balance']))
                cases.append((p['fips'],abs(rate-cutoff),int(effective>=cutoff),target))
            result = endpoints(cases,r['order'])
            archived = tuple(int(r.get(k,r.get('places'))) for k in ('n','issued','discrepancies','D','I','C'))
            if result!=archived:
                raise ValueError(f'Independent check failed in FY{year} {precision} {target_type} {r["order"]}: {result} vs {archived}')
            checked += 1
    print(f'Independent binary-margin implementation confirmed {checked} transfer schedules.',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--early',type=Path,required=True)
    p.add_argument('--late',type=Path,required=True)
    a=p.parse_args()
    check(a.early,a.late)
