"""Verify and extract the study archives and reproduce the archived study and three inspection orders offline."""
from argparse import ArgumentParser
import hashlib
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

ARCHIVES = {'03_NC_Supplementary_Data_1_261119_v3.zip': '7b3abcb62987f88d0aea67a7c6854cb0da731c0fc05d3613f9bafd4f0a706a48', '04_NC_Supplementary_Software_1_261119_v3.zip': '24f5ab6aee47d3f76c17ee31a69eb7f3498a80952cd8d323ef465a8890d0d3da'}
AUTHOR_ARCHIVE = {'05b_NC_Author_Document_Sources_261119_v3.zip': 'c17a64d499b6b54cf9a0e10501430f08f749118cb67394db0d67957adb0f4abd'}

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='A new or empty output directory')
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--focus', action='store_true', help='Run recent and current comparisons')
    selection.add_argument('--new-only', action='store_true', help='Run the three inspection orders and their independent verification')
    parser.add_argument('--documents', action='store_true', help='Reassemble the final editable documents; requires the 05b archive')
    args = parser.parse_args()
    output = args.out.resolve()
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        parser.error('--out must be a new or empty directory')
    bundles = dict(ARCHIVES)
    if args.documents:
        bundles.update(AUTHOR_ARCHIVE)
    folder = Path(__file__).resolve().parent
    for name, expected in bundles.items():
        with (folder / name).open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
                raise ValueError(f'Archive digest mismatch: {name}')
    output.mkdir(parents=True, exist_ok=True)
    for name in bundles:
        with ZipFile(folder / name) as archive:
            for entry in archive.namelist():
                if not (output / entry).resolve().is_relative_to(output):
                    raise ValueError(f'Unexpected archive path: {entry}')
            archive.extractall(output)
    data_name = next(name for name in ARCHIVES if name.startswith('03_'))
    command = [sys.executable, 'reproduce_all.py', '--data-zip', str(folder/data_name)]
    if args.new_only:
        command.append('--new-only')
    if args.focus:
        command.append('--focus')
    if args.documents:
        command.append('--documents')
    subprocess.run(command, cwd=output, check=True)

if __name__ == '__main__':
    main()
