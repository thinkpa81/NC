"""Recover the eligible area and civil jurisdiction from the FY2016 DOL PDF table."""
import argparse
import csv
import hashlib
import io
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

import fitz


def run(data_one, roster, out):
    with ZipFile(data_one) as archive:
        with archive.open('uslsa/package/input/census_counties_v2020.csv') as f:
            states = {r['STNAME'].upper() for r in csv.DictReader(io.TextIOWrapper(f, encoding='latin-1'))}
    states.update({'PUERTO RICO', 'DISTRICT OF COLUMBIA'})
    with roster.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest() != '51a0faac464d991d0bbad32103a8868f05523d44fe03e25727fb93988ac30308':
            raise ValueError('The fiscal-year 2016 source PDF has changed.')
    entries = []
    state = None
    with fitz.open(roster) as document:
        for page in document:
            lines = defaultdict(list)
            for word in page.get_text('words'):
                lines[round(word[1])].append(word)
            for _, words in sorted(lines.items()):
                words.sort(key=lambda word: word[0])
                # The right-hand column starts near x=332 points throughout the PDF.
                left = ' '.join(w[4] for w in words if w[0] < 290)
                right = ' '.join(w[4] for w in words if w[0] >= 290)
                if left in states and not right:
                    state = left
                elif (state and left and right and not left.upper().startswith(
                        ('ELIGIBLE', 'LABOR SURPLUS', 'OCTOBER 1,'))):
                    entries.append((state, left, right, page.number+1))
    number_balance = sum(r[1].lower().startswith('balance of ') for r in entries)
    if len(entries) != 1214 or number_balance != 83:
        raise ValueError(f'Unexpected number of records or printed balances: {len(entries)}, {number_balance}')
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', newline='',encoding='utf-8') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['state','eligible_area','civil_jurisdiction','page'])
        writer.writerows(entries)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data-one',type=Path,required=True)
    p.add_argument('--roster',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a = p.parse_args()
    run(a.data_one,a.roster,a.out)
