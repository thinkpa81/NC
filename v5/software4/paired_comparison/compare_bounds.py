"""Compare separate certification ranges with the common-list extrema in Fig. 4."""
import argparse
import csv
import sys
from collections import Counter, defaultdict
from itertools import groupby
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'orders'))
from compare_orders import ORDERS, cases, schedule


def check(condition, message):
    if not condition:
        raise ValueError(message)


def bounds(masked, counts, order):
    """Find and construct both endpoints without using the paired optimiser."""
    batches = [list(block) for _, block in groupby(schedule(masked, order),
                                                   key=lambda r: r[:2])]
    group = {i: g for i, g, _, _, _ in masked}
    source = {i: s for i, _, _, s, _ in masked}
    classes = defaultdict(set)
    for g, k in counts:
        classes[g].add(k)

    # Grow the unread suffix backwards. Once mixed or over quota, every
    # longer suffix also fails. A whole tie has to be accepted or rejected.
    remaining = Counter()
    suffix = {}
    earliest = len(masked)
    for block in reversed(batches):
        remaining.update((g, s) for _, _, i, g, s, _ in block)
        if (len(remaining) > len({g for g, _ in remaining}) or
                any(n > counts[gk] for gk, n in remaining.items())):
            break
        suffix.update((i, s) for _, _, i, g, s, _ in block)
        earliest -= len(block)

    # Locate H and the last batch with any possible mismatch, separately.
    seen = {}
    h = last = 0
    forced = {}
    pos = len(masked)
    for block in reversed(batches):
        for _, _, i, g, s, _ in block:
            if seen.setdefault(g, s) != s:
                h = max(h, pos)
            other = classes[g] - {s}
            if other and not forced:
                last = pos
                forced[i] = min(other)
        pos -= len(block)
    latest = max(h, last)

    # Complete each assignment and locate C directly. In a certifiable
    # suffix all source and target labels within each group must coincide.
    for fixed, expected in ((suffix, earliest), (forced, latest)):
        y = dict(fixed)
        pool = counts.copy()
        pool.subtract((group[i], k) for i, k in y.items())
        slots = defaultdict(list)
        for (g, k), n in sorted(pool.items()):
            check(n >= 0, 'Insufficient slots')
            slots[g].extend([k] * n)
        for i in sorted(source):
            if i not in y:
                y[i] = slots[group[i]].pop()
        check(Counter((group[i], k) for i, k in y.items()) == counts, 'Wrong margins')
        labels = defaultdict(set)
        observed = len(masked)
        for block in reversed(batches):
            for _, _, i, g, s, _ in block:
                labels[g].update((s, y[i]))
            if any(len(a) > 1 for a in labels.values()):
                break
            observed -= len(block)
        check(observed == expected, 'Endpoint not attained')
    return earliest, latest


def run(data, output):
    with (HERE.parent / 'orders' / 'feasible_gains.csv').open(encoding='utf8', newline='') as f:
        paired = {r['case']: r for r in csv.DictReader(f)}
    records = []
    for panel, case, rows, _ in cases(data):
        if panel not in ('anchor', 'additional'):
            continue
        counts = Counter((g, y) for _, g, _, _, y in rows)
        masked = [(i, g, d, s, None) for i, g, d, s, _ in rows]
        m, t = (bounds(masked, counts, order) for order in ORDERS[1:])
        r = paired[case]
        check((m[0], t[0]) == (int(r['min_C_M']), int(r['min_C_T'])), case)
        lo, hi = (int(r[key + '_C_T_minus_C_M']) for key in ('min', 'max'))
        left, right = t[0] - m[1], t[1] - m[0]
        check(left <= lo <= hi <= right, case)
        decision = ('always_tied' if lo == hi == 0 else 'M_never_later' if lo >= 0
                    else 'T_never_later' if hi <= 0 else 'either_can_finish_first')
        records.append(dict(panel=panel, case=case, n=len(rows), min_C_M=m[0], max_C_M=m[1],
                            min_C_T=t[0], max_C_T=t[1], separate_lower=left, separate_upper=right,
                            paired_lower=lo, paired_upper=hi, paired_order=decision))
    check(len(records) == 13 and len({r['case'] for r in records}) == 13, 'Fig. 4 panels')
    output.mkdir(parents=True, exist_ok=True)
    dest = output / 'separate_and_paired.csv'
    with dest.open('x', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=records[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    check(dest.read_text(encoding='utf8') == (HERE / dest.name).read_text(encoding='utf8'),
          'Reference comparison differs')
    print('Verified 13 comparisons and 52 separate endpoint constructions.')
    print('Separate bounds straddling zero:',
          sum(r['separate_lower'] < 0 < r['separate_upper'] for r in records))
    print('Same-list comparisons:', dict(Counter(r['paired_order'] for r in records)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    run(args.data, args.output)
