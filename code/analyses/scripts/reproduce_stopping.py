"""Check all attainable switch points and a one-stage finite-population audit design.

Inputs are archived audited opening ledgers in Supplementary Data 1 and 2.
Python 3.12, NumPy 2.3.5. Use --plot to render the supplementary figure.
"""
import argparse
import csv
import io
import math
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile

import numpy as np

CASES = {
    'EU_issued': 'EU cohesion regions',
    'US_issued_FY2022': 'US FY2022, early statistics',
    'FY2022_latest': 'US FY2022, later statistics',
    'FY2016_rounded': 'US FY2016, rounded statistics',
}
DATAFILE = 'published_results/revision_261119_v1/opening_ledger.csv'
TRANSFERFILE = 'reference/transfer_openings.csv'


def read_csv(archive, name):
    with archive.open(name) as stream:
        return list(csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8-sig', newline='')))


def write_csv(path, records):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)


def margins(groups, labels, n_groups, n_labels):
    flat = groups * n_labels + labels
    return np.bincount(flat, minlength=n_groups*n_labels).reshape(n_groups, n_labels)


def uniformity_step(groups, labels, order, batch_ends, n_groups, n_labels):
    # A group is pure as soon as its second-to-last distinct remaining class disappears.
    last = np.zeros((n_groups, n_labels), dtype=int)
    np.maximum.at(last, (groups[order], labels[order]), batch_ends)
    if n_labels < 2:
        return 0
    return int(np.sort(last, axis=1)[:, -2].max())


def exact_check(groups, source, target, order, ends, n_groups, n_classes):
    """Direct residual bounds for independent anchor checks."""
    s = margins(groups, source, n_groups, n_classes)
    t = margins(groups, target, n_groups, n_classes)
    mismatches = 0
    prior = 0
    D, I, C, H = 0, None, None, None
    for end in [0, *np.unique(ends).tolist()]:
        rows = order[prior:end]
        for i in rows:
            s[groups[i], source[i]] -= 1
            t[groups[i], target[i]] -= 1
        mismatches += int((source[rows] != target[rows]).sum())
        if np.any(source[rows] != target[rows]):
            D = end
        if H is None and np.all((s > 0).sum(axis=1) <= 1): H = end
        if I is None and np.all((t > 0).sum(axis=1) <= 1): I = end
        n = s.sum(axis=1)
        forced = np.maximum((s + t - n[:, None]).max(axis=1), 0)
        if C is None and (n - forced).sum() == 0: C = end
        prior = end
    assert mismatches == int((source != target).sum())
    return D, I, C, H


def audit_risk(case, groups, source, target, distance_ends, n_groups, n_classes, cut10, distance_c):
    """A single prospective randomized test conditional on information at the trigger."""
    n = len(groups)
    s = margins(groups, source, n_groups, n_classes)
    t = margins(groups, target, n_groups, n_classes)
    # In the simulated inspection only the current opened label and the fixed
    # group totals enter this trigger. Outcomes in the unread pool are hidden.
    prior = 0
    for end in distance_ends:
        for i in range(prior, end):
            s[groups[i], source[i]] -= 1
            t[groups[i], target[i]] -= 1
        prior = end
        if end >= cut10 and np.array_equal(s, t):
            break
    modes = np.argmax(s, axis=1)
    pool = np.arange(prior, n)[source[prior:] != modes[groups[prior:]]]
    M = len(pool)
    sample = (19 * M + 19) // 20  # smallest n with 1 - n/M <= 0.05
    m = int((source[pool] != target[pool]).sum())
    actual_unopened = int((source[prior:] != target[prior:]).sum())
    assert (m == 0) == (actual_unopened == 0)
    p_clean = Fraction(1) if m == 0 else Fraction(math.comb(M-sample, m), math.comb(M, m))
    false_cert = p_clean if m else Fraction(0)
    bound = Fraction(M-sample, M) if M else Fraction(0)
    assert false_cert <= bound <= Fraction(1,20)
    return dict(roster=case, places=n, prefix10=cut10, balance_trigger=prior,
                pool_M=M, sample_n=sample, trigger_plus_sample=prior+sample,
                trigger_plus_full_pool=prior+M, deterministic_distance_C=distance_c,
                errors_among_all_unopened=actual_unopened, errors_in_pool=m,
                worst_false_certificate=str(bound), probability_clean_sample=str(p_clean),
                actual_false_certificate=str(false_cert))


def process(case, records, reference):
    records = sorted(records, key=lambda r:(Fraction(r['distance_exact']), r['code']))
    n = len(records)
    assert len({r['code'] for r in records}) == n
    groups = np.unique([r['group'] for r in records], return_inverse=True)[1]
    source = np.array([int(r['source_label']) for r in records])
    target = np.array([int(r['issued_label']) for r in records])
    n_groups, n_labels = int(max(groups)+1), int(max(max(source), max(target))+1)
    distances = [Fraction(r['distance_exact']) for r in records]
    dist_id = np.cumsum([0, *[a != b for a, b in zip(distances, distances[1:])]])
    boundaries = np.r_[np.flatnonzero(np.diff(dist_id))+1, n]
    cut10 = int(boundaries[np.searchsorted(boundaries, (n+9)//10)])
    positions = np.arange(n)
    counts = margins(groups, source, n_groups, n_labels)
    previous = 0
    rows = []
    for k in [0, *boundaries.tolist()]:
        # Recompute the modal source category from the remaining distance tail.
        np.add.at(counts, (groups[previous:k], source[previous:k]), -1)
        modes = np.argmax(counts, axis=1)
        has_mode = source[k:] == modes[groups[k:]]
        tail = positions[k:]
        order = np.concatenate([positions[:k], tail[~has_mode], tail[has_mode]])
        tier = np.concatenate([np.zeros(k,dtype=np.int8), np.ones((~has_mode).sum(),dtype=np.int8),
                               np.full(has_mode.sum(),2,dtype=np.int8)])
        breaks = np.flatnonzero((np.diff(tier) != 0) | (np.diff(dist_id[order]) != 0)) + 1
        batch_edges = np.r_[0, breaks, n]
        end_by_position = np.repeat(batch_edges[1:], np.diff(batch_edges))
        discrepancies = source[order] != target[order]
        D = int(np.max(end_by_position[discrepancies], initial=0))
        H = uniformity_step(groups, source, order, end_by_position, n_groups, n_labels)
        I = uniformity_step(groups, target, order, end_by_position, n_groups, n_labels)
        C = max(D, H)
        if C != max(D, I):
            raise ValueError(f'Stopping identity failed for {case} at prefix {k}.')
        if k in [0, cut10, n]:
            assert (D,I,C,H) == exact_check(groups,source,target,order,end_by_position,n_groups,n_labels)
            key = 'mode_last' if k == 0 else ('distance' if k == n else 'distance10_then_mode_last')
            r = reference[(case,key)]
            assert [D,I,C] == [int(r[x]) for x in ['last_discovery','identified','certification']]
        rows.append(dict(roster=case,places=n,distance_prefix=k,D=D,I=I,C=C,H=H))
        previous = k
    risk = audit_risk(case,groups,source,target,boundaries,n_groups,n_labels,cut10,rows[-1]['C'])
    return rows, risk


def make_plot(rows, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import PercentFormatter
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.3,'pdf.fonttype':42})
    fig, axes = plt.subplots(2,2,figsize=(7.05,4.45),sharex=True,sharey=True)
    fig.subplots_adjust(left=.105,right=.985,top=.89,bottom=.145,wspace=.13,hspace=.33)
    for letter,(case,title),ax in zip('abcd',CASES.items(),axes.flat):
        rs=[r for r in rows if r['roster']==case]; n=rs[0]['places']
        x=np.array([r['distance_prefix'] for r in rs])*100/n
        for field,color,style in [('D','#b45920','-'),('C','#224f7f','--')]:
            ax.step(x,[100*r[field]/n for r in rs],where='pre',color=color,ls=style,lw=1.25)
        k=np.searchsorted(x,10)
        ax.axvline(x[k],color='#6c6f74',lw=.8,ls=':')
        for field,color in [('D','#b45920'),('C','#224f7f')]:
            ax.scatter(x[k],100*rs[k][field]/n,s=15,facecolors='white',edgecolors=color,zorder=4,linewidths=.8)
        ax.set_title(letter+'   '+title,loc='left',fontweight='bold',fontsize=9.2)
        ax.grid(axis='y',color='#e6e9ed',linewidth=.7);ax.set_axisbelow(True)
        ax.set_xlim(0,100);ax.set_ylim(-3,104)
        ax.set_xticks([0,25,50,75,100]);ax.set_yticks([0,25,50,75,100])
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=100,decimals=0))
        ax.xaxis.set_major_formatter(PercentFormatter(xmax=100,decimals=0))
        ax.spines[['right','top']].set_visible(False)
    fig.text(.535,.035,'Initial share inspected in threshold-distance order',ha='center',fontsize=9)
    fig.text(.016,.48,'Cumulative openings / roster size',rotation=90,ha='center',va='center',fontsize=9)
    handles=[Line2D([0],[0],ls='-',color='#b45920',label='Last physical discovery (D)'),
             Line2D([0],[0],ls='--',color='#224f7f',label='Certain agreement (C)'),
             Line2D([0],[0],ls=':',color='#6c6f74',label='Original 10% switch')]
    fig.legend(handles=handles,loc='upper center',ncol=3,frameon=False,fontsize=8)
    fig.savefig(path,metadata={'CreationDate':None,'ModDate':None});plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,required=True,help='Original Supplementary Data 1 ZIP')
    parser.add_argument('--data2',type=Path,required=True,help='Supplementary Data 2 ZIP')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--plot',action='store_true')
    args=parser.parse_args()
    with ZipFile(args.data) as z, ZipFile(args.data2) as z2:
        candidates=read_csv(z,DATAFILE)+read_csv(z2,TRANSFERFILE)
        reference={(r['roster'],r['priority']):r for r in read_csv(z2,'reference/identification_summary.csv')}
    all_rows=[];risks=[]
    for case in CASES:
        records=[r for r in candidates if r['roster']==case and r['priority']=='distance']
        rows,risk=process(case,records,reference)
        all_rows.extend(rows);risks.append(risk)
    args.out.mkdir(parents=True,exist_ok=True)
    write_csv(args.out/'switch_sweep.csv',all_rows)
    write_csv(args.out/'randomized_audit.csv',risks)
    labels = {'EU_issued':'EU, 2026 source', 'US_issued_FY2022':'FY2022, early',
              'FY2022_latest':'FY2022, latest', 'FY2016_rounded':'FY2016, rounded'}
    display = []
    for r in risks:
        row = {'Roster and edition': labels[r['roster']]}
        for col,key in [('T','balance_trigger'),('M','pool_M'),('n','sample_n'),
                        ('T + n','trigger_plus_sample'),('T + M','trigger_plus_full_pool'),
                        ('Distance C','deterministic_distance_C')]:
            row[col] = format(r[key], ',d')
        row['Risk bound'] = r['worst_false_certificate']
        display.append(row)
    write_csv(args.out/'Supplementary_Table_41.csv', display)
    if args.plot:
        make_plot(all_rows,args.out/'switch_sweep.pdf')


if __name__=='__main__':
    main()
