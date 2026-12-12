"""Rebuild retrospective LSA county panels and replay fixed audit schedules."""
import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import gzip
import io
import json
from pathlib import Path
import re
import sys
import unicodedata
from zipfile import ZipFile

import fitz
from openpyxl import load_workbook

YEARS = {
    2023: ('2022-04-30', '8.05'),
    2024: ('2025-02-15', '6.00'),
    2025: ('2025-02-15', '6.00'),
    2026: ('2026-05-19', '6.00'),
}
EXCLUDED = {'02', '11', '15', '72'}


def normalized(s):
    return ''.join(x for x in unicodedata.normalize('NFKD', s).casefold() if x.isascii() and x.isalnum())


def export(path, rows):
    with path.open('w', encoding='utf-8', newline='') as handle:
        w = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def county_registry(data):
    with data.open('uslsa/package/input/census_counties_v2020.csv') as stream:
        rows = list(csv.DictReader(io.TextIOWrapper(stream, encoding='latin-1')))
    return {r['STATE'] + r['COUNTY']: r for r in rows if r['SUMLEV'] == '050'
            and r['STATE'] not in EXCLUDED and r['CTYNAME'].lower().endswith((' county',' parish'))}


def pooled_rates(data, vintage, year, registry):
    archive_path = f'audit_v12/raw/BLS_{vintage}_CurrentU20-24.tsv.gz'
    counts = defaultdict(dict)
    with gzip.open(io.BytesIO(data.read(archive_path)), 'rt', encoding='utf-8-sig', newline='') as fh:
        for row in csv.reader(fh,delimiter='\t'):
            series = re.fullmatch(r'LAUCN([0-9]{5})000000000([46])',row[0].strip())
            if not series or row[2].strip() != 'M13' or row[1].strip() not in {str(year-3), str(year-2)}:
                continue
            code, kind = series.groups()
            if code in registry:
                key = row[1].strip(), kind
                if key in counts[code]:
                    raise ValueError(f'Duplicate annual observation for {code}, {key}')
                counts[code][key] = int(row[3].strip())
    return {c: (sum(v[(str(i),'4')] for i in (year-3,year-2)), sum(v[(str(i),'6')] for i in (year-3,year-2)))
            for c,v in counts.items() if len(v) == 4}


def workbook_rates(data, resources, registry):
    combined = defaultdict(dict)
    books = {2023: (resources/'BLS_2023_edition2026.xlsx').read_bytes(),
             2024: data.read('core/external/laucnty24.xlsx')}
    for year, content in books.items():
        book = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        try:
            rows = list(book.active.values)
        finally:
            book.close()
        if not any(row[0]=='May 19, 2026' for row in rows):
            raise ValueError(f'Unexpected BLS release for {year}')
        for row in rows:
            if row[4]!=str(year):
                continue
            code = str(row[1])+str(row[2])
            if code in registry and isinstance(row[5],int) and isinstance(row[7],int):
                combined[code][year] = (row[7],row[5])
    return {code: (sum(v[y][0] for y in books),sum(v[y][1] for y in books))
            for code,v in combined.items() if len(v)==len(books)}


def same_row(words, y):
    return [w for w in words if abs(w[1] - y) < 1.1]


def corrected_2023(source, registry):
    content = source.read_text(encoding='utf-8').split('\n',1)[1]
    heights,widths,flat = json.loads(content)
    if len(widths)!=6 or len(flat)!=len(heights)*len(widths):
        raise ValueError('Unexpected FY2023 sheet rendering')
    rows = list(zip(*(iter(flat),)*len(widths)))
    if rows[0][:4] != ('FIPS','State','Labor Surplus Area Name','Civil Jurisdiciton'):
        raise ValueError('Unexpected FY2023 corrected sheet header')
    by_name = {(r['STATE'],normalized(r['CTYNAME'])):c for c,r in registry.items()}
    state_codes = {r['STNAME'].strip().upper():r['STATE'] for r in registry.values()}
    positive = {}
    areas = []
    for n,(state,state_name,label,parent,printed_rate,unused) in enumerate(rows[1:],2):
        if not any((state,state_name,label,parent,printed_rate,unused)):
            continue
        named_state = state_codes.get(state_name.strip().upper(), state)
        if named_state!=state and (state,state_name.strip(),label)!=('45','South Dakota','Oglala Lakota County, SD'):
            raise ValueError(f'Unknown state code conflict at sheet row {n}')
        state = named_state
        name = label.rsplit(',',1)[0].strip()
        lookup_name = 'Philadelphia County' if (state,name)==('42','Philadelphia County/city') else name
        code = by_name.get((state,normalized(lookup_name)))
        if not code and state not in EXCLUDED and not name.lower().startswith('balance') and name.lower().endswith((' county',' parish')):
            raise ValueError(f'Unlinked explicit county at FY2023 row {n}: {name}')
        if code:
            if code in positive:
                raise ValueError(f'Repeated FY2023 county {code}')
            positive[code]=(name,n)
        if Fraction(printed_rate)<Fraction('8.05'):
            raise ValueError('Unexpected printed rate below the FY2023 cutoff')
        areas.append(dict(fiscal_year=2023,page_or_sheet_row=n,type_page_or_row=n,type='whole name' if code else 'other area',state=state,area_name=label,whole_in_frame_fips=code or ''))
    if len(areas)!=305 or areas[-1]['area_name']!='Yabucoa Municipio, PR':
        raise ValueError('Unexpected FY2023 national list extent')
    return positive,areas


def extract_names(pdf, year, registry):
    lookup = {(r['STATE'], normalized(r['CTYNAME'])):c for c,r in registry.items()}
    positive = {}
    areas = []
    with fitz.open(pdf) as doc:
        for i in range(0,len(doc),2):
            first, second = (doc[k].get_text('words') for k in (i,i+1))
            for anchor in (second if year==2025 else first):
                kind = anchor[4]
                valid = re.fullmatch(r'[A-Z]{2}',kind) if year==2026 else kind in {'CN','BC','CS','CT','PT'}
                if not (52 < anchor[0] < 54 and valid):
                    continue
                line = same_row(first,anchor[1]); start = 242 if year==2024 else 153
                num = [w[4] for w in line if 90 < w[0] < 150 and w[4].isdigit()]
                if len(num)!=1:
                    raise ValueError(f'Cannot identify state at FY{year} page {i+1}, {anchor[1]}')
                st = num[0].zfill(2)
                label = ' '.join(w[4] for w in line if w[0] >= start)
                name = label.rsplit(',',1)[0].strip()
                lookup_name = {('25', 'Nantucket County/town'): 'Nantucket County', ('42','Philadelphia County/city'): 'Philadelphia County'}.get((st, name), name)
                code = lookup.get((st,normalized(lookup_name)))
                if year==2026:
                    kind = 'whole name' if code else 'other area'
                whole = kind in {'CN','whole name'}
                if whole and st not in EXCLUDED and not code:
                    raise ValueError(f'Unlinked full-county designation FY{year}: {st} {name}')
                if whole and code:
                    if code in positive:
                        raise ValueError(f'Repeated county {code} in FY{year}')
                    positive[code] = (name,i+1)
                areas.append(dict(fiscal_year=year,page_or_sheet_row=i+1,type_page_or_row=(i+2 if year==2025 else i+1),type=kind,state=st,area_name=label,whole_in_frame_fips=(code if whole and code else '')))
    expected_rows = {2024:785, 2025:332, 2026:336}
    if len(areas)!=expected_rows[year]:
        raise ValueError(f'Unexpected total number of printed area rows in FY{year}')
    return positive,areas


def run(args):
    sys.path[:0] = [str(args.software_one.resolve()) + '/revision_261119_v1',str(args.software_two.resolve())]
    import audit_priorities as audit
    from replay_transfer import ORDERS, confirm_schedule, independent_check, identification
    all_panels, summaries, all_areas = [], [], []
    with ZipFile(args.data_one) as data:
        registry = county_registry(data)
        for year, (vintage,threshold) in sorted(YEARS.items()):
            cutoff = Fraction(threshold)
            rates = workbook_rates(data,args.rosters,registry) if year==2026 else pooled_rates(data,vintage,year,registry)
            if year==2023:
                pos, areas = corrected_2023(args.rosters/'FY2023_corrected_sheet_cells.json.txt',registry)
            else:
                pos, areas = extract_names(args.rosters/f'FY{year}_roster.pdf',year,registry)
            if not rates or set(pos) - set(rates):
                raise ValueError(f'Incomplete score coverage for FY{year}: {sorted(set(pos)-set(rates))}')
            all_areas.extend(areas)
            panel = [dict(fiscal_year=year,fips=c,census_name=registry[c]['CTYNAME'],roster_target=int(c in pos),
                          target_name=pos[c][0] if c in pos else '',target_page_or_sheet_row=pos[c][1] if c in pos else '',
                          statistical_vintage=vintage,unemployed=u,labour_force=lf,threshold_pct=threshold)
                     for c,(u,lf) in sorted(rates.items())]
            all_panels.extend(panel)
            for precision in ('rounded_2dp','exact'):
                source,target = [],{}
                for row in panel:
                    c = row['fips']; rate = Fraction(100*row['unemployed'],row['labour_force'])
                    value = rate if precision=='exact' else Fraction((100*rate+Fraction(1,2))//1,100)
                    source.append(audit.SourceRecord(c,c[:2],int(value>=cutoff),abs(rate-cutoff)))
                    target[c] = row['roster_target']
                for order in ORDERS:
                    result,path,ledger = audit.audit(f'FY{year}_{precision}',source,target,order)
                    confirm_schedule(source,ledger,order)
                    independent_check(ledger,path)
                    ident = identification(ledger)
                    if result['certification']!=max(ident,result['last_discovery']):
                        raise ValueError('Certification identity failed')
                    summaries.append(dict(fiscal_year=year,statistical_vintage=vintage,threshold_pct=threshold,
                                          precision=precision,order=order,places=len(source),issued=sum(target.values()),
                                          discrepancies=result['observed_discrepancies'],D=result['last_discovery'],I=ident,C=result['certification']))
    args.out.mkdir(parents=True,exist_ok=True)
    for f,rows in [('late_lsa_roster_rows',all_areas),('late_lsa_county_panel',all_panels),('late_lsa_transfer_summary',summaries)]:
        export(args.out/(f+'.csv'),rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ('data-one','software-one','software-two','rosters','out'):
        p.add_argument('--'+flag,type=Path,required=True)
    run(p.parse_args())
