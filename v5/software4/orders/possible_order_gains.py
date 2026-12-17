"""Sharp ex ante extrema of certification differences under exact group counts.
Usage: python possible_order_gains.py DIRECTORY_CONTAINING_ZIPS [OUTPUT_DIRECTORY]
Run beside compare_orders.py. Requires only the Python 3.10+ standard library.
"""
import argparse
import csv
from collections import Counter, defaultdict
from itertools import groupby
from pathlib import Path

from compare_orders import ORDERS, cases, schedule


def require(condition, message):
    if not condition:
        raise ValueError(message)


def positions(masked, order):
    """Physical opening indices at complete batch ends, including all ties."""
    out = {}
    for _, group in groupby(schedule(masked, order), key=lambda r: r[:2]):
        block = [r[2] for r in group]
        stop = len(out) + len(block)
        out.update({item: stop for item in block})
    return out


def homogeneous_time(labels, groups, pos):
    """Last deletion of all but one nonempty class per group."""
    last = defaultdict(dict)
    for i, s in labels.items():
        g = groups[i]
        last[g][s] = max(last[g].get(s, 0), pos[i])
    return max(sorted([0, *d.values()])[-2] for d in last.values())


def endpoints(s, y, groups, pos):
    d = max((pos[i] for i in s if s[i] != y[i]), default=0)
    h = homogeneous_time(s, groups, pos)
    identified = homogeneous_time(y, groups, pos)
    c = max(d, h)
    require(c == max(d, identified), 'Endpoint identity')
    return d, identified, h, c


def witness(s, groups, target, a, stop, item, label):
    """Fill a prefix using its surplus labels after reserving source labels outside."""
    y = {i: s[i] for i in s if a[i] > stop}
    if item is not None:
        y[item] = label
    slots = Counter(target)
    slots.subtract((groups[i], y[i]) for i in y)
    pool = defaultdict(list)
    for (g, k), count in sorted(slots.items()):
        require(count >= 0, 'Negative surplus')
        pool[g].extend([k] * count)
    for i in sorted(s):
        if i not in y:
            y[i] = pool[groups[i]].pop()
    require(Counter((groups[i], y[i]) for i in s) == target, 'Witness counts')
    return y


def extremum(s, groups, target, a, b):
    """Maximise C_B minus C_A over all reference labels with counts target.
    Positions a,b are complete batch endpoints indexed by record. No individual
    target label enters this function. All names may take any slot in their group.
    """
    ha, hb = (homogeneous_time(s, groups, order) for order in (a, b))
    blocks = defaultdict(list)
    blocks[0] = []
    for i in s:
        blocks[a[i]].append(i)
    # q(g,k) = total target count - uninspected source count at the A prefix.
    q = Counter(target)
    q.subtract((groups[i], s[i]) for i in s)
    missing = sum(v < 0 for v in q.values())
    # Every surplus component is nondecreasing. For a source class, retain
    # only the already opened name with the latest B position. Once a new
    # surplus appears, names of all other classes in that group become eligible.
    last = defaultdict(dict)
    positive = defaultdict(set)
    for (g, k), count in q.items():
        if count > 0:
            positive[g].add(k)
    latest, item, label = 0, None, None
    best = None
    first = None
    gain_start = None
    for t in sorted(blocks):
        for i in sorted(blocks[t]):
            g, k = groups[i], s[i]
            q[g, k] += 1
            if q[g, k] == 0:
                missing -= 1
            elif q[g, k] == 1:
                positive[g].add(k)
                for cls, prior in last[g].items():
                    if cls != k and b[prior] > latest:
                        latest, item, label = b[prior], prior, k
            if k not in last[g] or b[i] > b[last[g][k]]:
                last[g][k] = i
            alternatives = positive[g] - {k}
            if alternatives and b[i] > latest:
                latest, item, label = b[i], i, min(alternatives)
        if missing or t < ha:
            continue
        if first is None:
            first = t
        value = max(hb, latest) - t
        if gain_start is None and value > 0:
            gain_start = t
        if best is None or value > best[0]:
            best = (value, t, latest, item, label)
    require(best is not None, 'Full prefix must be feasible')
    gain, stop, latest, item, label = best
    y = witness(s, groups, target, a, stop, item, label)
    da, ia, _, ca = endpoints(s, y, groups, a)
    db, ib, _, cb = endpoints(s, y, groups, b)
    require((ca, db, cb - ca) == (stop, latest, gain), 'Nonattaining completion')
    return dict(max_gain=gain, min_C=first, earliest_win=gain_start, prefix=stop,
                latest_B=latest, item=item, alt_label=label, D_A=da, I_A=ia,
                H_A=ha, C_A=ca, D_B=db, I_B=ib, H_B=hb, C_B=cb), y


def write_csv(path, records):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=records[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)


def run(folder, output):
    results, examples = [], []
    for panel, case, rows, _ in cases(folder):
        # Exact group counts are formed once. Remove target labels before
        # generating either priority. The archived outcomes are used below
        # solely for the separate realised difference check.
        target = Counter((g, y) for i, g, d, k, y in rows)
        masked = [(i, g, d, k, 0) for i, g, d, k, y in rows]
        s = {i: k for i, g, d, k, _ in masked}
        groups = {i: g for i, g, d, k, _ in masked}
        require(len(s) == len(rows), 'Nonunique identifiers')
        m, t = (positions(masked, order) for order in ORDERS[1:])
        tm, ylo = extremum(s, groups, target, t, m)
        mt, yhi = extremum(s, groups, target, m, t)
        lo, hi = -tm['max_gain'], mt['max_gain']
        actual = {i: y for i, g, d, k, y in rows}
        observed = endpoints(s, actual, groups, t)[3] - endpoints(s, actual, groups, m)[3]
        require(lo <= observed <= hi, 'Realised difference outside bounds')
        results.append(dict(panel=panel, case=case, n=len(rows),
                            H_M=mt['H_A'], H_T=tm['H_A'],
                            min_C_M=mt['min_C'], min_C_T=tm['min_C'],
                            min_C_T_minus_C_M=lo, max_C_T_minus_C_M=hi,
                            realised_C_T_minus_C_M=observed,
                            earliest_C_T_if_T_wins=tm['earliest_win'],
                            earliest_C_M_if_M_wins=mt['earliest_win']))
        # Store a compact witness for each endpoint. The deterministic
        # witness() function regenerates every label from these fields.
        for direction, r in [('minimum', tm), ('maximum', mt)]:
            examples.append(dict(panel=panel, case=case, endpoint=direction,
                                 A='T' if direction == 'minimum' else 'M',
                                 B='M' if direction == 'minimum' else 'T',
                                 **r))
    output.mkdir(exist_ok=True, parents=True)
    write_csv(output / 'feasible_gains.csv', results)
    write_csv(output / 'feasible_witnesses.csv', examples)
    print(f'Verified {len(examples)} attaining completions in {len(results)} comparisons.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('out', nargs='?', type=Path, default=Path('.'))
    args = parser.parse_args()
    run(args.folder, args.out)
