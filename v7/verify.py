"""Verify the public v7 files or reproduce results using the archived study inputs."""
import argparse
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
ARCHIVES = ROOT / 'archives'
BASE = '03a_NC_Source_Data_261202_v3.zip'


def require(ok, reason):
    if not ok:
        raise SystemExit('Check failed: ' + str(reason))


def manifest(data):
    hashes = {}
    for line in data.decode('ascii').splitlines():
        digest, name = line.split('  ', 1)
        require(re.fullmatch('[0-9a-f]{64}', digest), 'malformed digest')
        require(re.fullmatch('[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*', name)
                and '..' not in name and name not in hashes, 'invalid manifest entry')
        hashes[name] = digest
    return hashes


def digest_file(path):
    with path.open('rb') as stream:
        return sha256(stream.read()).hexdigest()


def verify_release():
    files = manifest((ROOT / 'ARCHIVE_SHA256SUMS.txt').read_bytes())
    packages = {}
    for code, folder in [('03a', 'source_data'), ('04d', 'software4'), ('06c', 'figure4'),
                         ('06d', 'supplementary_figure1')]:
        name, = [f for f in files if f.startswith(code + '_')]
        path = ARCHIVES / name
        require(path.is_file() and digest_file(path) == files[name], name)
        packages[code] = path
        with ZipFile(path) as z:
            require(z.testzip() is None, name + ' (ZIP CRC)')
            for member in z.namelist():
                local = ROOT / folder / member
                require(local.is_file() and local.read_bytes() == z.read(member),
                        'extracted file ' + member)
    with ZipFile(packages['04d']) as sw:
        inner = manifest(sw.read('SHA256SUMS.txt'))
        require(set(inner) == set(sw.namelist()) - {'SHA256SUMS.txt'}, 'Software 4 coverage')
        for name, digest in inner.items():
            require(sha256(sw.read(name)).hexdigest() == digest, 'Software 4 member ' + name)
        inputs = manifest(sw.read('INPUT_SHA256SUMS.txt'))
        require(len(inputs) == 8 and sha256(sw.read(BASE)).hexdigest() == inputs[BASE],
                'baseline input')
        require(all(files.get(key) == digest for key, digest in inputs.items() if key != BASE),
                'external input digests')
    reference = manifest((ROOT / 'FIGURES_SHA256SUMS.txt').read_bytes())
    for path in ['figure4/Figure_4.pdf', 'supplementary_figure1/Supplementary_Figure_1.pdf']:
        require(digest_file(ROOT / path) == reference[Path(path).name], path)
    print('Verified the four public archives, their extracted files and both PDFs.', flush=True)
    return packages


def rows(data):
    return list(csv.reader(StringIO(data.decode('utf-8-sig'), newline='')))


def records(data):
    head, *body = rows(data)
    return [dict(zip(head, r, strict=True)) for r in body]


def check_displays(packages, result_dir=None):
    """Crosswalk 16 frozen extracts, two relabelled tables and six computed displays."""
    with (ZipFile(packages['03a']) as source, ZipFile(packages['04d']) as sw,
          ZipFile(BytesIO(sw.read(BASE))) as base, ZipFile(packages['06c']) as plot,
          ZipFile(packages['06d']) as switches):
        def values(name):
            return records(sw.read(name) if result_dir is None else (result_dir / name).read_bytes())

        reuse = {f'Figure_{i}.csv': f'Figure_{i}.csv' for i in range(1, 4)}
        reuse.update({'Supplementary_Figure_1.csv': 'Supplementary_Figure_10.csv',
                      'Table_2.csv': 'Table_2.csv'})
        for i, j in enumerate((35, 6, 11, 19, 1, 2, 39, 40, 42, None, None, None, 41, 32, None, 16), 1):
            if j:
                reuse[f'Supplementary_Table_{i:02d}.csv'] = f'Supplementary_Table_{j:02d}.csv'
        rest = {'Supplementary_Table_12.csv', 'Supplementary_Table_11.csv', 'Table_1.csv','Table_3.csv','Figure_4.csv','Supplementary_Table_10.csv',
                'Supplementary_Table_15.csv'}
        require(len(reuse) == 17 and set(source.namelist()) == set(reuse) | rest | {'README.txt'},
                'display coverage')
        for current, historical in reuse.items():
            expected = base.read(historical)
            if current == 'Supplementary_Table_14.csv':
                old_heading = 'Possible further differences at 23\u00b9'.encode()
                require(expected.splitlines()[0].count(old_heading) == 1, current)
                expected = expected.replace(old_heading, b'Maximum further differences after check 23', 1)
            require(source.read(current) == expected, current)
        name = 'Supplementary_Figure_1.csv'
        sweep = source.read(name)
        require(sweep == switches.read(name),
                'Supplementary Figure 1 input differs across archives')
        if result_dir is not None:
            with ZipFile(packages['03c']) as data3:
                require(sweep == data3.read('reference/stopping/switch_sweep.csv'),
                        'Supplementary Figure 1 input differs from Supplementary Data 3')
        by_roster = {}
        for item in records(sweep):
            n, t, d, i, c, h = (int(item[k]) for k in ('places','distance_prefix','D','I','C','H'))
            require(0 <= min(d,i,c,h,t) <= max(d,i,c,h,t) <= n
                    and c == max(d, i) == max(d, h), 'invalid switch endpoints')
            values_seen = by_roster.setdefault(item['roster'],set())
            require(t not in values_seen, 'repeated prefix')
            values_seen.add(t)
        require({k:len(v) for k,v in by_roster.items()} == {
            'EU_issued':237, 'US_issued_FY2022':3131, 'FY2022_latest':3127, 'FY2016_rounded':3066},
            'switch-point coverage')
        print('Verified the 9,561 Supplementary Figure 1 rows in Source Data '
              'and the plotting input.', flush=True)
        table1 = rows(base.read('Table_1.csv'))
        table1[0][1], table1[1][0] = 'Places', 'EU July 2019 accounts'
        require(table1 == rows(source.read('Table_1.csv')), 'Table 1')
        ends = {(r['panel'],r['case'],r['order']):r for r in values('orders/order_endpoints.csv')}
        bounds = [r for r in values('orders/feasible_gains.csv')
                  if r['panel'] in ('anchor','additional')]
        require(len(ends)==84 and len(bounds)==13, 'order data coverage')
        fig, sup10 = [], []
        cases = {'EU_issued':'Europe','US_issued_FY2022':'FY2022 early',
                 'FY2022_latest':'FY2022 latest'}
        for r in bounds:
            k = r['panel'],r['case']
            m = ends[k+('mode_last',)]
            t = ends[k+('distance10_then_mode_last',)]
            require(all(m[i] == t[i] for i in ('n','discrepancies','opened_at_10pct')),
                    'matched budget '+str(k))
            g = str(int(t['C']) - int(m['C']))
            require(g == r['realised_C_T_minus_C_M'] and m['n']==r['n'], str(k))
            label = cases.get(k[1], k[1][:6])
            fig.append([*k,label,r['n'],r['min_C_T_minus_C_M'],r['max_C_T_minus_C_M'],
                        g,t['C'],m['C']])
            sup10.append(['EU' if label=='Europe' else label,m['discrepancies'],t['opened_at_10pct'],
                          m['found_at_10pct'],t['found_at_10pct'],m['C'],t['C'],g])
        require(fig == rows(source.read('Figure_4.csv'))[1:] and
                source.read('Figure_4.csv') == plot.read('Figure_4.csv'), 'Figure 4')
        require(sup10 == rows(source.read('Supplementary_Table_10.csv'))[1:], 'Supplementary Table 10')
        sep = values('paired_comparison/separate_and_paired.csv')
        require(sep == records(source.read('Supplementary_Table_11.csv')) and len(sep)==13,
                'Supplementary Table 11')
        for pair, r in zip(sep, bounds, strict=True):
            lo = int(pair['paired_lower'])
            hi = int(pair['paired_upper'])
            actual = int(r['realised_C_T_minus_C_M'])
            label = ('always_tied' if lo==hi==0 else 'M_never_later' if lo>=0 else
                     'T_never_later' if hi<=0 else 'either_can_finish_first')
            separate_min = int(pair['min_C_T']) - int(pair['max_C_M'])
            separate_max = int(pair['max_C_T']) - int(pair['min_C_M'])
            require(all(pair[k] == r[k] for k in ('panel','case','n','min_C_T','min_C_M'))
                    and separate_min == int(pair['separate_lower']) <= lo <= actual <= hi
                    and separate_max == int(pair['separate_upper']) >= hi
                    and lo == int(r['min_C_T_minus_C_M']) and hi == int(r['max_C_T_minus_C_M'])
                    and pair['paired_order'] == label, 'paired extrema '+r['case'])
        sensitivity = values('modal_ties/modal_ties.csv')
        require(sensitivity and sensitivity == records(source.read('Supplementary_Table_12.csv')),
                'Supplementary Table 12')
        changed_bounds = changed_observed = tied = 0
        for r, f in zip(sensitivity, fig, strict=True):
            require([r['panel'],r['case'],r['n'],r['lower_code_paired_lower'],
                     r['lower_code_paired_upper'],r['lower_code_observed'],
                     r['lower_code_C_T'],r['lower_code_C_M']] == f[:2] + f[3:],
                    'primary priority '+r['case'])
            suffixes = ['C_M','C_T','paired_lower','paired_upper','observed']
            lower, higher = [[int(r[prefix+k]) for k in suffixes]
                             for prefix in ['lower_code_','higher_code_']]
            for m, t, lo, hi, actual in (lower, higher):
                require(0 <= min(m,t) <= max(m,t) <= int(r['n'])
                        and lo <= actual == t - m <= hi, 'priority sensitivity '+r['case'])
            affected = int(r['tied_groups_M']) + int(r['tied_groups_T']) > 0
            require(affected or lower == higher, 'unaffected priorities '+r['case'])
            tied += affected
            changed_bounds += lower[2:4] != higher[2:4]
            changed_observed += lower[4] != higher[4]
        require((tied, changed_bounds, changed_observed)==(6,6,2),'modal tie sensitivity totals')
        summary = values('research/research_lists_counts_summary.csv')
        lookup = {(r['panel'],r['scope']):r for r in summary}
        require(len(lookup) == len(summary) == 10, 'panel coverage')
        for scope, display in [('changed', 'Table_3.csv'), ('all', 'Supplementary_Table_15.csv')]:
            expected = []
            for r in summary:
                if r['scope'] == scope:
                    panel = r['panel']
                    second = r['periods'] if scope == 'changed' else r['changes']
                    expected.append([panel.replace(' rainfall',' African rainfall'),
                                     lookup[panel,'all']['periods'],second,r['groups_C_gt_D'],
                                     r['size_C_gt_D'],r['D'],r['C_groups'],r['C_size']])
            require(expected == rows(source.read(display))[1:], display)
    origin = 'packaged outputs' if result_dir is None else 'recomputed outputs'
    print('Verified all 24 display CSVs against baseline extracts and '+origin+'.', flush=True)


def unpack(archive, destination):
    """Extract checked software only. Reject ambiguous names, symlinks and overwrites."""
    destination.mkdir()
    with ZipFile(archive) as z:
        require(sum(m.file_size for m in z.infolist()) < 4_000_000, 'unexpected software size')
        for m in z.infolist():
            name = m.filename
            parts = PurePosixPath(name).parts
            require(parts and all(re.fullmatch('[A-Za-z0-9_.-]+', part) and part not in ('.','..')
                                  for part in parts) and not stat.S_ISLNK(m.external_attr >> 16), name)
            if m.is_dir():
                continue
            target = destination.joinpath(*parts)
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as f:
                f.write(z.read(m))


def prepare(packages, source, target):
    source = source.resolve()
    required = manifest((ROOT / 'software4' / 'INPUT_SHA256SUMS.txt').read_bytes())
    del required[BASE]
    for name, digest in required.items():
        path = source / name
        require(path.is_file() and digest_file(path) == digest, 'missing or changed input ' + name)
    root = target.absolute()
    require(not root.exists() and not root.is_symlink(), 'choose a new output directory')
    root.mkdir(parents=True)
    inputs = root / 'inputs'
    inputs.mkdir()
    for name in required:
        shutil.copyfile(source / name, inputs / name)
        if name.startswith('03c_'):
            packages['03c'] = inputs / name
    for code, folder in [('04d','checks'), ('06c','plot'), ('06d','switches')]:
        unpack(packages[code], root / folder)
    shutil.copyfile(root / 'checks' / BASE, inputs / BASE)
    for code in ('03a','04d'):
        path = packages[code]
        shutil.copyfile(path, inputs / path.name)
    return root


def replay(packages, root):
    results, renders = root / 'results', root / 'figures'
    env = {k:v for k,v in os.environ.items() if not k.startswith('PYTHON')}
    env.update(MPLCONFIGDIR=str(root/'mplconfig'), MPLBACKEND='Agg', PYTHONUTF8='1')
    def run(folder, *args):
        subprocess.run([sys.executable,'-B',*args],cwd=root/folder,check=True,env=env)
    run('checks','run_checks.py',root/'inputs','--out',results)
    run('checks','paired_comparison/compare_bounds.py',root/'inputs',results/'paired_comparison')
    run('checks','modal_ties/check_ties.py',root/'inputs',results/'modal_ties')
    regenerated = [p for p in results.rglob('*') if p.is_file()]
    require(len(regenerated) == 13, 'count of all numerical outputs')
    with ZipFile(packages['04d']) as sw:
        for path in regenerated:
            item = path.relative_to(results).as_posix()
            require(sw.read(item).decode('utf-8').splitlines() ==
                    path.read_text(encoding='utf-8').splitlines(), 'result '+item)
    print('All 13 numerical outputs agree.',flush=True)
    check_displays(packages, results)
    run('switches','render_supplementary_figure_1.py','--out',renders)
    run('plot','render_figure_4.py','--build-from',results/'orders','--out',renders)
    with ZipFile(packages['03a']) as source:
        require((renders/'Figure_4.csv').read_bytes()==source.read('Figure_4.csv'),
                'regenerated Figure 4 plotting CSV')
    print('Rebuilt Figure 4 CSV matches current Source Data byte for byte.')
    images = manifest((ROOT/'FIGURES_SHA256SUMS.txt').read_bytes())
    require(set(images) == {name + ext for name in ('Figure_4','Supplementary_Figure_1')
                            for ext in ('.pdf','.png')}, 'rendering manifest')
    for file, digest in images.items():
        target = renders/file
        require(target.is_file() and target.stat().st_size>0, file+' missing')
        actual = digest_file(target)
        if actual == digest:
            print(file+': byte-identical to reference.')
        else:
            print(file+': rendering bytes differ. Inspect output and software versions. SHA-256 '+actual)


    run('checks', ROOT / 'verify_paired_v7.py', root / 'inputs', '--replay', results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, help='folder containing the seven archived study inputs')
    parser.add_argument('--replay', type=Path, help='new output directory for numerical replay')
    args = parser.parse_args()
    if (args.inputs is None) != (args.replay is None):
        parser.error('use --inputs and --replay together')
    packages = verify_release()
    check_displays(packages)
    if args.replay is not None:
        require(__debug__, 'use Python with assertions enabled')
        replay(packages, prepare(packages, args.inputs, args.replay))
