"""Replay fixed inspection orders using linked records in Supplementary Data 1B, 2 and 3.
Run with Python 3.10+ and no third-party packages:
    python compare_orders.py DIRECTORY_CONTAINING_ZIPS [OUTPUT_DIRECTORY]
"""
import argparse
import csv
import io
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile

ORDERS = ('distance', 'mode_last', 'distance10_then_mode_last')


def read(folder, pattern, member):
    path, = sorted(folder.glob(pattern))
    with ZipFile(path) as z, z.open(member) as f:
        return list(csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig', newline='')))


def cases(folder):
    # Use each record once, ignoring archived inspection positions. Rank on exact distances.
    data1 = '*Data_1_Part_B*.zip'
    data2 = '*Supplementary_Data_2*.zip'
    data3 = '*Supplementary_Data_3*.zip'
    anchors = read(folder, data2, 'reference/identification_summary.csv')
    for pattern, member, rosters in [
        (data1, 'published_results/revision_261119_v1/opening_ledger.csv',
         ['EU_issued', 'US_issued_FY2022']),
        (data2, 'reference/transfer_openings.csv',
         ['FY2022_latest', 'FY2016_rounded', 'FY2016_unrounded'])]:
        data = read(folder, pattern, member)
        for roster in rosters:
            rows = [(r['code'], r['group'], Fraction(r['distance_exact']),
                     int(r['source_label']), int(r['issued_label']))
                    for r in data if r['priority']=='distance' and r['roster']==roster]
            reference = {r['priority']: tuple(int(r[k]) for k in
                         ('places','observed_discrepancies','last_discovery','identified','certification'))
                         for r in anchors if r['roster']==roster}
            panel = {'FY2016_rounded':'additional', 'FY2016_unrounded':'precision'}.get(roster,'anchor')
            yield panel, roster, rows, reference
    for path, stem in [('transfer','fy2017_2021'),('late','late_lsa')]:
        base = f'reference/{path}/{stem}'
        panel = read(folder, data3, base+'_county_panel.csv')
        ref = read(folder, data3, base+'_transfer_summary.csv')
        for fy in sorted({r.get('fy',r.get('fiscal_year')) for r in panel}):
            for target, precision in [('whole','exact'), ('whole','rounded_2dp')] + (
                    [('whole_or_balance','exact')] if path=='transfer' else []):
                rows = []
                for r in panel:
                    if r.get('fy',r.get('fiscal_year')) != fy:
                        continue
                    cutoff = Fraction(r.get('threshold',r.get('threshold_pct')))
                    rate = Fraction(100*int(r['unemployed']),int(r['labour_force']))
                    screen = (Fraction((rate*100+Fraction(1,2))//1,100)
                              if precision == 'rounded_2dp' else rate)
                    issued = int(r.get('reference_whole',r.get('roster_target')))
                    if target == 'whole_or_balance':
                        issued = max(issued,int(r['reference_balance']))
                    code = r['fips']
                    rows.append((code,code[:2],abs(rate-cutoff),int(screen>=cutoff),issued))
                reference = {r['order']: tuple(int(r.get(k,r.get('places')))
                             for k in ('n','discrepancies','D','I','C')) for r in ref
                             if r.get('fy',r.get('fiscal_year')) == fy and r.get('target','whole') == target
                             and r.get('rate',r.get('precision')) == precision}
                display = 'exact' if 2018 <= int(fy) <= 2021 else 'rounded_2dp'
                kind = ('balance_sensitivity' if target != 'whole' else
                        'additional' if precision == display else 'precision')
                yield kind, f'FY{fy}_{target}_{precision}', rows, reference


def schedule(rows, order):
    # Only the place identifier, group, distance and statistical label enter the priority.
    ranked = sorted(rows, key=lambda r:(r[2],r[0]))
    n = len(ranked)
    p = {ORDERS[0]:n, ORDERS[1]:0, ORDERS[2]:(n+9)//10}[order]
    while 0 < p < n and ranked[p-1][2] == ranked[p][2]:
        p += 1
    freq = defaultdict(Counter)
    for _, g, _, s, _ in ranked[p:]:
        freq[g][s] += 1
    mode = {g:min(counts, key=lambda k:(-counts[k],k)) for g,counts in freq.items()}
    phases = [(0 if i < p else 1+int(mode[g]==s), d, code, g, s, t)
              for i,(code,g,d,s,t) in enumerate(ranked)]
    return sorted(phases)


def evaluate(rows, order):
    n = len(rows)
    assert len({r[0] for r in rows}) == n
    source, issued = defaultdict(Counter), defaultdict(Counter)
    for _,g,_,s,t in rows:
        source[g][s] += 1
        issued[g][t] += 1
    lower = n-sum(max(c.values()) for c in source.values())
    # A non-empty group is certain to agree exactly if the two residual supports
    # are the same singleton. Count groups failing each condition (H, I and C).
    def flags(g):
        a = {x for x in source[g] if source[g][x]}
        b = {x for x in issued[g] if issued[g][x]}
        return int(len(a)>1), int(len(b)>1), int(len(a|b)>1)
    mixed = list(map(sum,zip(*(flags(g) for g in source))))
    first = [None if v else 0 for v in mixed]
    k = D = found = 0
    at10 = None
    for _,batch in groupby(schedule(rows,order),key=lambda r:r[:2]):
        earlier = found
        for _,_,_,g,s,t in batch:
            old = flags(g)
            source[g][s] -= 1
            issued[g][t] -= 1
            for j,new in enumerate(flags(g)):
                mixed[j] += new-old[j]
            found += int(s!=t)
            k += 1
        if found > earlier:
            D = k
        if at10 is None and 10*k >= n:
            at10 = (k,found)
        for j in range(3):
            if first[j] is None and not mixed[j]:
                first[j] = k
    H,I,C = first
    assert k == n and C == max(D,H) == max(D,I) and H >= lower
    assert order != ORDERS[1] or H == lower
    return dict(n=n,discrepancies=found,D=D,I=I,C=C,H=H,H_min=lower,
                opened_at_10pct=at10[0],found_at_10pct=at10[1])


def main(folder, out):
    summary, comparisons = [], []
    for panel, case, rows, ref in cases(folder):
        measures = []
        for order in ORDERS:
            result = evaluate(rows,order)
            if tuple(result[k] for k in ('n','discrepancies','D','I','C')) != ref[order]:
                raise ValueError(f'Archived endpoints disagree: {case}, {order}, {result}, {ref[order]}')
            measures.append(result)
            summary.append(dict(panel=panel,case=case,order=order,**result))
        d,m,t = measures
        assert d['opened_at_10pct'] == t['opened_at_10pct']
        assert d['found_at_10pct'] == t['found_at_10pct']
        assert (t['C']<m['C']) == (m['D']>max(t['D'],t['H']))
        pairs = dict(panel=panel,case=case,n=t['n'],discrepancies=t['discrepancies'])
        for code, other in [('mode_last',m),('distance',d)]:
            for k in ('D','I','C','H','opened_at_10pct','found_at_10pct'):
                pairs[f'two_stage_minus_{code}_{k}'] = t[k]-other[k]
        comparisons.append(pairs)
    out.mkdir(exist_ok=True,parents=True)
    for name,table in [('order_endpoints',summary),('order_contrasts',comparisons)]:
        with (out/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
            writer = csv.DictWriter(f,fieldnames=table[0],lineterminator='\n')
            writer.writeheader()
            writer.writerows(table)
    print(f'Validated {len(summary)} schedules in {len(comparisons)} comparisons.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('out', nargs='?', type=Path, default=Path('.'))
    args = parser.parse_args()
    main(args.folder,args.out)
