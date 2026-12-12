"""Reproduce the eligibility-roster audits from the archived release files."""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
DATA1 = '03_NC_Supplementary_Data_1_261119_v3.zip'
DATA2 = '03b_NC_Supplementary_Data_2_261202.zip'
SOFTWARE1 = '04_NC_Supplementary_Software_1_261119_v3.zip'
SOFTWARE2 = '04b_NC_Supplementary_Software_2_261202.zip'
LAUNCHER = '08_NC_Reproduce_261119_v3.py'
DATA3 = '03c_NC_Supplementary_Data_3_261202_v3.zip'
SOFTWARE3 = '04c_NC_Supplementary_Software_3_261202_v3.zip'
ESSENTIAL = (DATA1, DATA2, SOFTWARE1, SOFTWARE2, DATA3, SOFTWARE3)
EXTENSION_SCRIPTS = ('replay_transfer.py', 'compare_reference.py')


def check_assets(directory, all_assets=False):
    lines = (ROOT / 'RELEASE_SHA256SUMS.txt').read_text(encoding='utf-8').splitlines()
    hashes = {name: digest for digest, name in (line.split('  ', 1) for line in lines)}
    for name in (hashes if all_assets else ESSENTIAL):
        path = directory / name
        if not path.is_file():
            raise SystemExit(f'Missing release asset: {path}')
        with path.open('rb') as source:
            digest = hashlib.file_digest(source, 'sha256').hexdigest()
        if digest != hashes[name]:
            raise SystemExit(f'SHA-256 mismatch for {name}. Restore the archived copy.')
        print(f'Verified {name}', flush=True)


def run(script, *args):
    env = dict(os.environ, PYTHONUTF8='1', MPLBACKEND='Agg', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
    env.pop('PYTHONOPTIMIZE', None)  # The original independent checks use assertions.
    subprocess.run([sys.executable, str(script), *map(str, args)], check=True, env=env)


def original_replay(assets, work, results, full):
    # The archived launcher locates the two immutable input ZIPs beside its own file.
    staging = work / 'original_inputs'
    staging.mkdir()
    for name in (DATA1, SOFTWARE1):
        try:
            os.link(assets / name, staging / name)
        except OSError:
            shutil.copyfile(assets / name, staging / name)
    shutil.copyfile(ROOT / 'code' / LAUNCHER, staging / LAUNCHER)
    archive_work = (results if full else work) / 'historical_work'
    flags = [] if full else ['--new-only']
    run(staging / LAUNCHER, '--out', archive_work, *flags)
    shutil.copytree(archive_work / 'replayed_261119_v1', results / 'development')


def extended_replay(assets, work, results):
    # Checking a normalized text copy supports Windows checkouts with CRLF line endings.
    with ZipFile(assets / SOFTWARE2) as archive:
        for name in EXTENSION_SCRIPTS:
            local = (ROOT / 'code' / name).read_bytes().replace(b'\r\n', b'\n')
            if local != archive.read(name).replace(b'\r\n', b'\n'):
                raise SystemExit(f'Browsable code differs from Supplementary Software 2: {name}')
    dataset = work / 'data2'
    with ZipFile(assets / DATA2) as archive:
        archive.extractall(dataset)  # The exact archive has already passed SHA-256 verification.
    extension = results / 'extension'
    run(ROOT / 'code' / 'replay_transfer.py', '--data', assets / DATA1,
        '--software', assets / SOFTWARE1, '--issued', dataset / 'fy2016_issued_counties.csv', '--out', extension)
    run(ROOT / 'code' / 'compare_reference.py', '--reference', dataset / 'reference', '--results', extension)
    with (extension / 'identification_summary.csv').open(encoding='utf-8-sig', newline='') as f:
        scenarios = list(csv.DictReader(f))
    print(f'Confirmed {len(scenarios)} inspection paths across the two analyses.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, default=ROOT / 'assets', help='Directory holding the downloaded release ZIPs')
    parser.add_argument('--out', type=Path, default=Path('replay_results'), help='New directory for verified outputs')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--verify-only', action='store_true', help='Check all nine release archives and exit')
    modes.add_argument('--full', action='store_true', help='Also run and retain the original historical analysis workflow')
    args = parser.parse_args()
    assets = args.assets.resolve()
    check_assets(assets, args.verify_only)
    if args.verify_only:
        return
    output = args.out.resolve()
    if output.exists():
        parser.error(f'Choose a new output directory; the path already exists: {output}')
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.nc-replay-', dir=output.parent) as tmp:
        work = Path(tmp)
        results = work / 'ready'
        results.mkdir()
        original_replay(assets, work, results, args.full)
        extended_replay(assets, work, results)
        run(ROOT / 'code' / '09_NC_Reproduce_Extensions_v3.py',
            '--assets', assets, '--out', results / 'revised')
        results.rename(output)
    print(f'Wrote verified results to {output}', flush=True)


if __name__ == '__main__':
    main()
