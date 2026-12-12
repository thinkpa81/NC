"""Recompute and verify all numerical outputs in Supplementary Data 3."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
DATA3 = '03c_NC_Supplementary_Data_3_261202_v3.zip'


def digest(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def extract_and_verify(archive_path, destination):
    with ZipFile(archive_path) as archive:
        for entry in archive.namelist():
            if not (destination / entry).resolve().is_relative_to(destination):
                raise ValueError(f'Unexpected archive member {entry}')
        archive.extractall(destination)
    listed = {}
    for line in (destination / 'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        wanted, name = line.split('  ', 1)
        listed[name] = wanted
    actual = {f.relative_to(destination).as_posix() for f in destination.rglob('*') if f.is_file()}
    if actual != set(listed) | {'SHA256SUMS.txt'}:
        raise ValueError('Supplementary Data 3 manifest and archive inventory differ.')
    for name, wanted in listed.items():
        if digest(destination / name) != wanted:
            raise ValueError(f'Invalid Data 3 member {name}')


def verify_reference(actual, reference):
    expected = {x.relative_to(reference).as_posix() for x in reference.rglob('*.csv')}
    computed = {x.relative_to(actual).as_posix() for x in actual.rglob('*.csv')}
    if computed != expected:
        raise ValueError(f'Numerical output inventory differs. Missing {sorted(expected-computed)}, extra {sorted(computed-expected)}')
    checksums = []
    for name in sorted(expected):
        result = digest(actual / name)
        if result != digest(reference / name):
            raise ValueError(f'Numeric output mismatch: {name}')
        checksums.append(f'{result}  {name}')
    (actual / 'VERIFIED_NUMERIC_SHA256SUMS.txt').write_text('\n'.join(checksums)+'\n', encoding='utf-8')
    return len(expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True, help='Directory holding the numbered release ZIP archives')
    parser.add_argument('--out', type=Path, required=True, help='New output directory')
    parser.add_argument('--plots', action='store_true', help='Also render the new figures')
    options = parser.parse_args()
    assets, output = options.assets.resolve(), options.out.resolve()
    if output.exists():
        parser.error(f'Output directory already exists. Choose a new path: {output}')
    recipe = json.loads((HERE / 'replay_plan.json').read_text(encoding='utf-8'))
    for name, promised in recipe['input_archives'].items():
        path = assets / name
        if not path.is_file() or digest(path) != promised:
            raise SystemExit(f'Missing or altered archive: {name}')
    output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='.eligibility-audit-',dir=output.parent) as temp:
        work = Path(temp)
        data = work / 'data'
        results = work / 'results'
        results.mkdir()
        extract_and_verify(assets / DATA3, data)
        locations = {'assets':str(assets), 'data':str(data), 'out':str(results), 'software':str(HERE)}
        for key, name in recipe.get('unpack_software', {}).items():
            prefix = work / key
            with ZipFile(assets / name) as archive:
                if any(not (prefix / entry).resolve().is_relative_to(prefix) for entry in archive.namelist()):
                    raise ValueError(f'Unexpected member in {name}')
                archive.extractall(prefix)
            locations[key] = str(prefix)
        env = dict(os.environ, MPLBACKEND='Agg', PYTHONUTF8='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
        env.pop('PYTHONOPTIMIZE', None)
        for step in recipe['steps']:
            args = step['arguments'] + step.get('plot_arguments' if options.plots else 'numeric_arguments', [])
            command = [sys.executable, str(HERE / step['script']), *[s.format_map(locations) for s in args]]
            print('Running '+step['script'],flush=True)
            subprocess.run(command,cwd=work,env=env,check=True)
        count = verify_reference(results, data / 'reference')
        results.rename(output)
    print(f'Verified {count} regenerated CSV files against Supplementary Data 3.',flush=True)


if __name__ == '__main__':
    main()
