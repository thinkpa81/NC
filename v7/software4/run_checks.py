"""Reproduce the additional checks with the supplied archives, without network access."""
import argparse
import csv
from decimal import Decimal
import hashlib
from io import StringIO
import itertools
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BASE = '03a_NC_Source_Data_261202_v3.zip'
INPUTS = {name: digest for digest, name in (line.split('  ', 1) for line in
          (HERE / 'INPUT_SHA256SUMS.txt').read_text(encoding='ascii').splitlines())}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def check_input(path):
    require(path.is_file(), f'Missing archive: {path}')
    require(hashlib.sha256(path.read_bytes()).hexdigest() == INPUTS[path.name],
            f'Archive differs from reference: {path.name}')


def baseline_rows(z, member):
    return list(csv.DictReader(StringIO(z.read(member).decode('utf-8-sig'))))


def demo():
    """Enumerate the full compatible assignments in the eight-place example."""
    check_input(HERE / BASE)
    with ZipFile(HERE / BASE) as z:
        example = [r for r in baseline_rows(z, 'Figure_1.csv') if r['panel'] == 'c']
    print('order,D,I,C')
    for order in ('1', '2'):
        steps = sorted((r for r in example if r['order'] == order),
                       key=lambda r: int(r['opening']))
        names = [r['region'] for r in steps[1:]]
        issued = {r['region'] for r in steps[1:] if int(r['official_label'])}
        initial = {r['region'] for r in steps[1:] if int(r['reconstructed_label'])}
        allowed = [{a, b} for a, b in itertools.product(
            [x for x in names if x.startswith('A')], [x for x in names if x.startswith('B')])]
        require(len(set(names)) == 8 and len(allowed) == 16 and issued in allowed, 'Example frame')
        I = C = None
        D = max((names.index(x)+1 for x in issued ^ initial), default=0)
        for j, row in enumerate(steps):
            opened = set(names[:j])
            possible = [s for s in allowed if s & opened == issued & opened]
            bound = max(len((s ^ initial) - opened) for s in possible)
            require((len(possible), bound, len((issued ^ initial) - opened)) ==
                    tuple(int(row[k]) for k in ('possible_completions', 'maximum_unopened_discrepancies',
                                                 'actual_unopened_discrepancies')), (order, j))
            if len(possible) == 1 and I is None:
                I = j
            if bound == 0 and C is None:
                C = j
        require(C == max(D, I), 'Demo identity')
        print(order, D, I, C, sep=',', flush=True)


def matching_baseline(folder, out):
    """Compare the independent outputs with values in the original sealed input."""
    with (out / 'orders/order_endpoints.csv').open(encoding='utf-8', newline='') as f:
        ends = list(csv.DictReader(f))
    with ZipFile(folder / BASE) as z:
        # The member names below refer to the input archive, not the current paper.
        old = baseline_rows(z, 'Supplementary_Table_35.csv')
        annual = baseline_rows(z, 'Supplementary_Table_42.csv')
        screens = (baseline_rows(z, 'Supplementary_Table_01.csv') +
                   baseline_rows(z, 'Supplementary_Table_02.csv'))
        plans = baseline_rows(z, 'Supplementary_Table_19.csv')
    cases = {'EU, 2026 source':'EU_issued', 'FY2022, early':'US_issued_FY2022',
             'FY2022, latest':'FY2022_latest', 'FY2016, rounded':'FY2016_rounded',
             'FY2016, exact':'FY2016_unrounded'}
    labels = {'Distance':'distance', 'Mode last':'mode_last', '10% then mode last':'distance10_then_mode_last'}
    endpoints = {(r['case'],r['order']):tuple(int(r[k]) for k in 'DIC') for r in ends}
    require(len(endpoints) == len(ends) == 84 and len(old) == 15 and len(annual) == 9, 'Coverage')
    for r in old:
        key = (cases[r['Roster and source']], labels[r['Order']])
        require(endpoints[key] == tuple(int(r[k].replace(',', '')) for k in 'DIC'), key)
    for r in annual:
        cases_year = {e['case'] for e in ends if e['panel'] == 'additional' and
                      e['case'].startswith('FY' + r['FY'] + '_')}
        case, = cases_year
        for name, order in zip(['Distance', 'Mode last', 'Two-stage'], labels.values()):
            check = tuple(int(v) for v in r[name + ' D/I/C'].split('/'))
            require(endpoints[case, order] == check, (case, order))
    policy = json.loads((out / 'policy/policy_checks.json').read_text(encoding='utf-8'))
    stages = {(str(s['fy']), s['frame'], s['interval']):s for s in policy['US_county_screens']}
    require(len(screens) == len(stages) == 30 and len(plans) == 2, 'Policy coverage')
    for row in screens:
        key = (row['fy'], row['frame'], row['interval'])
        for item, value in stages[key].items():
            if item not in ('fy','frame','interval'):
                require(int(row[item]) == value, (key, item))
    for row in plans:
        rebuilt = policy['Spain']['EDIL_2026'][row['code']]
        require(Decimal(rebuilt['fixed_investment_change_eur']) == Decimal(row['fixed_plan_delta_eur']),
                row['code'])
    print('Original archive agrees for 42 order endpoints, 30 US comparisons and two Spanish regions.')


def run(folder, out):
    require(folder.is_dir(), f'Missing input directory: {folder}')
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise SystemExit('Choose an empty or new output directory.')
    start = perf_counter()
    checked = 0
    for name in INPUTS:
        if name.startswith('03') or (folder / name).exists():
            check_input(folder / name)
            checked += 1
    print(f'Input SHA-256 checks passed for {checked} archives.', flush=True)
    demo()
    part_a, = [folder / n for n in INPUTS if 'Part_A' in n]
    part_b, = [folder / n for n in INPUTS if 'Part_B' in n]
    jobs = [
        ('orders/compare_orders.py', folder, out / 'orders'),
        ('orders/check_switches.py', folder, out / 'orders'),
        ('orders/possible_order_gains.py', folder, out / 'orders'),
        ('orders/tiny_check.py', out / 'orders'),
        ('policy/check_policy.py', part_b, '--output', out / 'policy/policy_checks.json'),
        ('research/replay_research_lists.py', part_a, out / 'research')]
    for script, *args in jobs:
        (out / Path(script).parent).mkdir(parents=True, exist_ok=True)
        tick = perf_counter()
        subprocess.run([sys.executable, '-B', str(HERE / script), *map(str, args)], check=True)
        print(f'{script} finished in {perf_counter()-tick:.2f} s.', flush=True)
    matching_baseline(folder, out)
    saved = {x.relative_to(HERE) for d in ('orders', 'policy', 'research')
             for x in (HERE / d).iterdir() if x.suffix in ('.csv','.json')}
    created = {p.relative_to(out) for p in out.rglob('*') if p.is_file()}
    require(saved == created, ('Unexpected output set', sorted(saved ^ created)))
    for name in saved:
        # Normalise line endings only to make the JSON comparison portable.
        require((HERE / name).read_text(encoding='utf-8') == (out / name).read_text(encoding='utf-8'),
                f'Disagreement with reference output: {name}')
    print(f'All {len(saved)} output files agree. Elapsed time {perf_counter()-start:.2f} s.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', nargs='?', type=Path, default=HERE.parent, help='original ZIP directory')
    parser.add_argument('--out', type=Path, default=Path('replay'), help='new or empty directory')
    parser.add_argument('--demo', action='store_true', help='eight-area enumeration only, no extra inputs')
    options = parser.parse_args()
    if not __debug__:
        raise SystemExit('Run Python with its default assertion checks, without -O or PYTHONOPTIMIZE.')
    if options.demo:
        demo()
    else:
        run(options.inputs.resolve(), options.out.resolve())
