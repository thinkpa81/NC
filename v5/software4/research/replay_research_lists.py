"""Exploratory deterministic audit of fixed-size research lists. Python 3.10+, stdlib.
Usage: python replay_research_lists.py PATH_TO_DATA_1_PART_A_ZIP [OUTPUT_DIRECTORY]
"""
import csv
import gzip
import hashlib
import io
import json
from argparse import ArgumentParser
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile

UK, INC, POP, EAST, SOUTH = (
    'UK payroll', 'US personal income', 'US county population',
    'Eastern rainfall', 'Southern rainfall')
ORDERS = ('distance', 'modal_last', 'two_stage')
HASH = '486b9c237387f30290775758090ea59258dc9a844753c8c77ac48230edb466ef'


def require(test, details):
    if not test:
        raise ValueError(details)


def rows(archive, name):
    """Validate the extract before parsing it."""
    content = archive.read('core/input/' + name)
    manifest = json.loads(archive.read('core/input_sha256.json'))
    require(hashlib.sha256(content).hexdigest() == manifest['input/' + name], name)
    if name.endswith('.gz'):
        content = gzip.decompress(content)
    return csv.DictReader(io.StringIO(content.decode('utf-8-sig')))


def growth(now, prior):
    return 10000 * (Q(now) / Q(prior) - 1)


def panels(archive):
    """Check economic first and benchmark scores against archived levels."""
    levels = {}
    parent = {r['nuts3']: r['nuts2'] for r in rows(archive, 'uk_groups.csv')}
    for r in rows(archive, 'uk_cells.csv.gz'):
        if r['tier'] == '3' and r['area'] != 'UK' and r['stage'] in ('first', 'late'):
            levels[UK, r['date'], r['area'], r['stage']] = growth(r['current'], r['prior'])
    for r in rows(archive, 'bea_levels.csv'):
        date = r['target']
        if r['edition'] in (date, str(int(date[:4]) + 1) + date[4:]):
            stage = 'first' if r['edition'] == date else 'late'
            levels[INC, date, r['geo'], stage] = growth(r['current_million'], r['previous_million'])
    for r in rows(archive, 'census_levels.csv.gz'):
        lag = int(r['vintage']) - int(r['target'])
        if r['state_row'] == '0' and lag in (0, 2):
            stage = 'first' if lag == 0 else 'late'
            levels[POP, r['target'], r['geo_fips'], stage] = growth(r['current_pop'], r['prior_pop'])
    series = defaultdict(list)
    for r in rows(archive, 'economic_scores.csv.gz'):
        p, date, name, g = r['programme'], r['period'], r['item'], r['group']
        if p == UK:
            require(parent[name] == g, (p, date, name))
        if p == POP:
            require(name[:2] == g, (p, date, name))
        a, b = (levels[p, date, name, s] for s in ('first', 'late'))
        require(a == Q(r['first_bp']) and b == Q(r['benchmark_bp']), (p, date, name, a, b))
        check = int(r['first_observed_member']), int(r['benchmark_member'])
        series[p, date].append((name, g, a, b, check))
    for p, loc, idx, a, b in [(EAST, 'east', 'cell', 'prelim_exact', 'final_exact'),
                              (SOUTH, 'south', 'cell_id', 'preliminary_mm_exact', 'final_mm_exact')]:
        coords = {int(r[idx]): (int(r['south_deg']), int(r['west_deg']))
                  for r in rows(archive, 'rain_' + loc + '_coordinates.csv')}
        require(set(coords) == set(range(64)), p)
        for r in rows(archive, 'rain_' + loc + '.csv'):
            j = int(r[idx])
            require(coords[j] == (coords[0][0] - j // 8, coords[0][1] + j % 8), (p, j))
            # Non-overlapping 2 x 2 blocks on the archived row-major 8 x 8 grid.
            g = str(4 * (j // 16) + (j % 8) // 2)
            series[p, r['month']].append((str(j), g, Q(r[a]), Q(r[b]), None))
    return series


def classify(values, k):
    v = sorted(values)
    require(v[k-1] < v[k], 'Split list tie')
    threshold = (v[k-1] + v[k]) / 2
    return [int(x < threshold) for x in values], [abs(x-threshold) for x in values]


def priorities(order, group, first, distances):
    """Orders are computed without reading the benchmark labels."""
    n = len(first)
    if order == 'distance':
        return [(0, x) for x in distances]
    stop = sorted(distances)[(n-1)//10] if order == 'two_stage' else -1
    counts = Counter((g, a) for g, a, d in zip(group, first, distances) if d > stop)
    mode = {g: int(counts[g, 1] > counts[g, 0]) for g in set(group)}
    return [(0 if d <= stop else 1 + int(mode[g] == a), d)
            for g, a, d in zip(group, first, distances)]


def replay(group, first, target, keys):
    """Independent prefix check using the sharp maximum possible mismatch count."""
    s = Counter(zip(group, first))
    t = Counter(zip(group, target))
    groups = set(group)
    def residual(g):
        # For a binary group the largest number of cross-category pairings.
        return min(s[g, 0], t[g, 1]) + min(s[g, 1], t[g, 0])
    def mixed(count, g):
        return int(count[g, 0] > 0 and count[g, 1] > 0)

    possible = sum(residual(g) for g in groups)
    unknown = sum(mixed(t, g) for g in groups)
    heterogeneous = sum(mixed(s, g) for g in groups)
    I = None if unknown else 0
    H = None if heterogeneous else 0
    C = None if possible else 0
    opened = D = hits = 0
    n = len(first)
    budget = (n+9)//10
    ordered = sorted(range(n), key=keys.__getitem__)
    for _, batch in groupby(ordered, key=keys.__getitem__):
        before = opened
        detected = 0
        for j in batch:
            g = group[j]
            possible -= residual(g)
            unknown -= mixed(t, g)
            heterogeneous -= mixed(s, g)
            s[g, first[j]] -= 1
            t[g, target[j]] -= 1
            possible += residual(g)
            unknown += mixed(t, g)
            heterogeneous += mixed(s, g)
            opened += 1
            detected += int(first[j] != target[j])
        hits += detected
        if detected:
            D = opened
        if before < budget <= opened:
            inspected10, hits10 = opened, hits
        if before < (n+4)//5 <= opened:
            inspected20, hits20 = opened, hits
        if not unknown and I is None:
            I = opened
        if not heterogeneous and H is None:
            H = opened
        if possible == 0 and C is None:
            C = opened
    require(C == max(D, I) == max(D, H), (D, I, H, C))
    return dict(D=D, I=I, H=H, C=C, gap=C-D, changes=hits,
                inspected10=inspected10, hits10=hits10, inspected20=inspected20, hits20=hits20)


def calculate(archive):
    periods = panels(archive)
    baseline = csv.DictReader(io.StringIO(archive.read('core/published/primary_by_release.csv').decode()))
    old = {(r['programme'], r['period']): (int(r['n']), int(r['k']), int(r['first'])) for r in baseline}
    require(old.keys() == periods.keys() and len(periods) == 120, 'Coverage mismatch')
    records, sensitivity = [], []
    for (panel, date), items in periods.items():
        ids, groups, x, y, checks = zip(*items)
        n = len(ids)
        k = {UK: 18, INC: 5, POP: (n + 5)//10, EAST: 7, SOUTH: 7}[panel]
        require(n == len(set(ids)), (panel, date))
        a, dist = classify(x, k)
        b, _ = classify(y, k)
        require(all(c is None or c == pair for c, pair in zip(checks, zip(a, b))), (panel, date))
        overlap = sum(i*j for i, j in zip(a, b))
        require((n, k, overlap) == old[panel, date], (panel, date, overlap))
        for order in ORDERS:
            result = replay(groups, a, b, priorities(order, groups, a, dist))
            require(result['changes'] == 2*(k-overlap), (panel, date))
            records.append(dict(panel=panel, period=date, order=order, n=n, groups=len(set(groups)),
                                k=k, overlap=overlap, **result))
            if order == 'distance':
                # Only the total list size is known. Keeping priority keys fixed
                # isolates the effect of removing the subgroup constraints.
                pooled = replay([0]*n, a, b, priorities(order, groups, a, dist))
                require(result['D'] == pooled['D'] and result['I'] <= pooled['I']
                        and result['C'] <= pooled['C'], (panel, date, 'coarsening'))
                sensitivity.append(dict(panel=panel, period=date, n=n, changes=result['changes'],
                                        groups=len(set(groups)), D=result['D'], I_groups=result['I'],
                                        I_size=pooled['I'], C_groups=result['C'], C_size=pooled['C'],
                                        extra_openings=pooled['C']-result['C']))
    return records, sensitivity


def summarise_sensitivity(sensitivity):
    counts = []
    for panel in (UK, INC, POP, EAST, SOUTH):
        sub = [r for r in sensitivity if r['panel'] == panel]
        for scope in ['all', 'changed']:
            if scope == 'changed':
                sub = [r for r in sub if r['changes'] > 0]
            totals = {key: sum(r[key] for r in sub) for key in
                      ('n', 'changes', 'D', 'I_groups', 'I_size', 'C_groups', 'C_size', 'extra_openings')}
            counts.append(dict(panel=panel, scope=scope, periods=len(sub),
                               groups_C_gt_D=sum(r['C_groups'] > r['D'] for r in sub),
                               size_C_gt_D=sum(r['C_size'] > r['D'] for r in sub),
                               size_C_gt_groups_C=sum(r['C_size'] > r['C_groups'] for r in sub),
                               **totals))
    return counts


def summarise(records):
    summary = []
    for panel in (UK, INC, POP, EAST, SOUTH):
        for order in ORDERS:
            sub = [r for r in records if r['panel'] == panel and r['order'] == order]
            counts = {key: sum(r[key] for r in sub) for key in
                      ('n', 'k', 'overlap', 'changes', 'D', 'I', 'H', 'C', 'gap',
                       'inspected10', 'hits10', 'inspected20', 'hits20')}
            summary.append(dict(panel=panel, order=order, periods=len(sub),
                                changed_periods=sum(r['changes'] > 0 for r in sub),
                                C_gt_D=sum(r['C'] > r['D'] for r in sub),
                                C_gt_D_changed=sum(r['C'] > r['D'] > 0 for r in sub),
                                C_eq_n=sum(r['C'] == r['n'] for r in sub), **counts))
    return summary


def write_csv(path, data):
    with path.open('w', newline='', encoding='utf-8') as f:
        out = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(data)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('part_a', type=Path)
    parser.add_argument('out', nargs='?', default=Path('.'), type=Path)
    args = parser.parse_args()
    require(hashlib.sha256(args.part_a.read_bytes()).hexdigest() == HASH, 'Unexpected Part A archive')
    with ZipFile(args.part_a) as z:
        results, sensitivity = calculate(z)
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / 'research_lists_by_period.csv', results)
    write_csv(args.out / 'research_lists_summary.csv', summarise(results))
    write_csv(args.out / 'research_lists_counts_by_period.csv', sensitivity)
    write_csv(args.out / 'research_lists_counts_summary.csv', summarise_sensitivity(sensitivity))
    print('Checked 120 research lists, 360 order-specific replays and 120 list-size-only replays.')
