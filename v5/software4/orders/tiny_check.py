"""Independent finite enumeration of the certification comparisons.
Run beside possible_order_gains.py and compare_orders.py:
    python tiny_check.py [OUTPUT_DIRECTORY]
"""
from collections import Counter, defaultdict
from itertools import accumulate, groupby, product
from pathlib import Path
import argparse
from possible_order_gains import extremum, require, write_csv


def partitions(n):
    """All group partitions of n ordered names, up to group renaming."""
    if n == 1:
        yield (0,)
    else:
        for prev in partitions(n - 1):
            for label in range(2 + max(prev)):
                yield (*prev, label)


def schedule(s, group, distance, p):
    """Alternatives use each complete distance prefix, including both extremes."""
    n = len(s)
    freq = defaultdict(Counter)
    for i in range(p, n):
        freq[group[i]][s[i]] += 1
    mode = {g: min(k for k, v in f.items() if v == max(f.values()))
            for g, f in freq.items()}

    def key(i):
        phase = 0 if i < p else (2 if s[i] == mode[group[i]] else 1)
        return phase, distance[i]

    pos = {}
    for _, records in groupby(sorted(range(n), key=key), key):
        block = tuple(records)
        end = len(pos) + len(block)
        pos.update((i, end) for i in block)
    return pos


def literal(s, group, pos, targets):
    """Test every remaining assignment directly at every complete batch.
    No max identities or matching bounds enter the definitions below.
    """
    remaining = []
    h = None
    for t in sorted({0, *pos.values()}):
        unopened = [i for i in pos if pos[i] > t]
        opened = [i for i in pos if pos[i] <= t]
        if h is None and all(s[i] == s[j] for i in unopened for j in unopened
                             if group[i] == group[j]):
            h = t
        buckets = defaultdict(list)
        for y in targets:
            buckets[tuple(y[i] for i in opened)].append(y)
        remaining.append((t, opened, unopened, buckets))
    out = []
    for y in targets:
        d = max((pos[i] for i in pos if s[i] != y[i]), default=0)
        ident = cert = None
        for t, opened, unopened, buckets in remaining:
            rest = buckets[tuple(y[i] for i in opened)]
            if ident is None and len(rest) == 1:
                ident = t
            if all(z[i] == s[i] for z in rest for i in unopened):
                cert = t
                break
        require(cert == max(d, ident) == max(d, h), 'Endpoint identity fails')
        out.append((d, ident, h, cert))
    return out


def test_one(n, k):
    count = Counter()
    seq = list(product(range(k), repeat=n))
    for group in partitions(n):
        g = dict(enumerate(group))
        classes = defaultdict(list)
        for y in seq:
            classes[tuple(sorted(zip(group, y)))].append(y)
        for jumps in product([0, 1], repeat=n-1):
            dist = tuple(accumulate((0, *jumps)))
            pset = [0] + [i for i in range(1, n) if dist[i] > dist[i-1]] + [n]
            tenth = min(i for i in pset if i * 10 >= n)
            for source in seq:
                s = dict(enumerate(source))
                bound = n - sum(max(Counter(s[i] for i in g if g[i] == h).values())
                                for h in set(group))
                m = schedule(s, group, dist, 0)
                orders = {p: schedule(s, group, dist, p) for p in pset}
                for signature, targets in classes.items():
                    target = Counter(signature)
                    mvalues = literal(s, g, m, targets)
                    require(mvalues[0][2] == bound, 'Mode-last lower bound')
                    for p, t in orders.items():
                        tvalues = literal(s, g, t, targets)
                        require(tvalues[0][2] >= bound, 'Alternative beats H bound')
                        count['situations'] += 1
                        count['assignments'] += len(targets)
                        count['tied_distance'] += int(len(set(dist)) < n) * len(targets)
                        count['tenth'] += int(p == tenth) * len(targets)
                        for (dm, im, hm, cm), (dt, it, ht, ct) in zip(mvalues, tvalues):
                            require((ct < cm) == (dm > max(dt, ht)), 'Order corollary')
                            count['no_changes'] += int(dt == 0)
                            count['T_better'] += int(ct < cm)
                            count['tie'] += int(ct == cm)
                            count['M_better'] += int(cm < ct)
                        for a, b, av, bv in [(t, m, tvalues, mvalues), (m, t, mvalues, tvalues)]:
                            predicted, y = extremum(s, g, target, a, b)
                            gains = [vb[3] - va[3] for va, vb in zip(av, bv)]
                            win = min((va[3] for va, vb in zip(av, bv) if va[3] < vb[3]),
                                      default=None)
                            witness = targets.index(tuple(y[i] for i in range(n)))
                            require(predicted['max_gain'] == max(gains) == gains[witness],
                                    'Extremum or attaining witness')
                            require(predicted['earliest_win'] == win, 'Earliest win')
                            require(predicted['min_C'] == min(va[3] for va in av), 'Minimum C')
                            count['extrema'] += 1
    return dict(n=n, categories=k, **count)


def example():
    n = 11
    s = dict(enumerate(map(int, '00111110000')))
    y = tuple(map(int, '01111110000'))
    groups = dict.fromkeys(s, 0)
    dist = list(range(1, n+1))
    target = [z for z in product([0, 1], repeat=n) if sum(z) == sum(y)]
    idx = target.index(y)
    m, t = (schedule(s, groups, dist, p) for p in [0, 2])
    require(literal(s, groups, m, target)[idx] == (7, 7, 5, 7), 'Example M')
    require(literal(s, groups, t, target)[idx] == (2, 6, 6, 6), 'Example T')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', nargs='?', type=Path, default=Path('.'))
    output = parser.parse_args().out
    output.mkdir(parents=True, exist_ok=True)
    rows = [test_one(n, k) for k, maxn in [(2, 4), (3, 3)] for n in range(1, maxn+1)]
    rows.append(dict(n='all', categories='all',
                     **{key: sum(row[key] for row in rows)
                        for key in rows[0] if key not in ('n', 'categories')}))
    example()
    write_csv(output / 'tiny_check.csv', rows)
    print('All checks passed.', rows[-1])
