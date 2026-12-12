"""Reproduce county geography sensitivities and discrepancy evidence, FY2016 and FY2022."""
import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import importlib
import io
from pathlib import Path
import re
import sys
import unicodedata
from zipfile import ZipFile

from openpyxl import load_workbook

ORDERS = ('distance', 'mode_last', 'distance10_then_mode_last')
THRESHOLDS = {'FY2016': Fraction('8.18'), 'FY2022': Fraction('7.03')}


def save(path, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def norm(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text).casefold() if c.isascii() and c.isalnum())


def datafile(path, prefix):
    matches = sorted(path.glob(prefix + '*.zip'))
    if len(matches) != 1:
        raise ValueError(f'Expected one {prefix} archive in {path}, found {len(matches)}')
    return matches[0]


def lookup_2016(registry, whole, transcribed):
    ids = {(v['STNAME'].upper(), norm(v['CTYNAME'])): k for k, v in registry.items()}
    excluded = {'ALASKA', 'HAWAII', 'DISTRICT OF COLUMBIA', 'PUERTO RICO'}
    def lookup(state, name):
        name = {('SOUTH DAKOTA','Shannon County'):'Oglala Lakota County', ('PENNSYLVANIA','Philadelphia County/city'):'Philadelphia County'}.get((state,name), name)
        return ids.get((state, norm(name)))
    evidence = defaultdict(lambda: defaultdict(list))
    with transcribed.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            state, left, right = (row[n] for n in ('state', 'eligible_area', 'civil_jurisdiction'))
            if state in excluded:
                continue
            page = row['page']
            if left.lower().startswith('balance of '):
                code = lookup(state, left[11:])
                if not code: raise ValueError(f'Unlinked balance {state} {left}')
                evidence[code]['balance'].append(f'p{page}: {left}')
            elif code := lookup(state, left):
                evidence[code]['whole'].append(f'p{page}: {left}')
            else:
                # Explicit right-column county evidence only. City-only state conventions
                # do not supply a parent county and are not spatially inferred.
                for unit in re.split(r'\s+(?:and|&)\s+|;', right, flags=re.I):
                    code = lookup(state, re.sub(r'^Balance of\s+', '', unit.strip(), flags=re.I))
                    if code:
                        evidence[code]['local'].append(f'p{page}: {left}')
    if {c for c,v in evidence.items() if v.get('whole')} != whole:
        raise ValueError(sorted(whole.symmetric_difference({c for c,v in evidence.items() if v.get("whole")})))
    return evidence


def lookup_2022(workbook, ledger):
    by_name = {norm(row['name']): code for code,row in ledger.items()}
    evidence = defaultdict(lambda: defaultdict(list))
    book = load_workbook(io.BytesIO(workbook), read_only=True, data_only=True)
    try:
        for number, (typ, area, jurisdiction) in enumerate(book.active.values, 1):
            if typ == 'CN':
                candidates = [area]; category = 'whole'
            elif typ == 'BC':
                candidates = [re.sub(r'^Balance of\s+', '', area.strip(), flags=re.I)]; category = 'balance'
            elif typ in ('CT', 'CS'):
                # Keep only explicit, unambiguous right-column matches. No spatial inference.
                candidates = re.split(r';|\s+and\s+', str(jurisdiction).strip(), flags=re.I); category = 'local'
            else:
                continue
            for name in candidates:
                code = by_name.get(norm(name))
                if code: evidence[code][category].append(f'row {number}: {area.strip()}')
                elif category == 'balance': raise ValueError(f'Unmatched FY2022 balance {area}')
    finally:
        book.close()
    if {code for code,d in evidence.items() if d.get('whole')} != {code for code,r in ledger.items() if r['issued_label']=='1'}:
        raise ValueError('Corrected area-type CN rows differ from the audited frame')
    return evidence


def main(args):
    orig_data = datafile(args.supplementary, '03_NC_')
    orig_soft = datafile(args.supplementary, '04_NC_')
    sw2 = datafile(args.supplementary, '04b_')
    sd2 = datafile(args.supplementary, '03b_')
    sys.path[:0] = [str(sw2.resolve()), str(orig_soft.resolve()) + '/revision_261119_v1']
    ext = importlib.import_module('replay_transfer')
    audit = importlib.import_module('audit_priorities')
    with ext.checked_archive(orig_data, ext.DATA_DIGEST) as z, ZipFile(sd2) as sd:
        reg = ext.csv_in(z, 'uslsa/package/input/census_counties_v2020.csv','latin-1')
        registry = {r['STATE']+r['COUNTY']:r for r in reg if r['SUMLEV']=='050' and r['CTYNAME'].lower().endswith((' county',' parish')) and r['STATE'] not in ('02','15','11','72')}
        whole16 = {row['fips'] for row in ext.csv_in(sd, 'fy2016_issued_counties.csv')}
        geo16 = lookup_2016(registry, whole16, args.rows)
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            entries = Path(tmp)/'fy2016_issued_counties.csv'
            entries.write_bytes(sd.read(entries.name))
            rates16 = ext.historical_frame(z,entries)
        all22 = ext.csv_in(z,'published_results/revision_261118_v4/primary/us_county_audit_ledger.csv')
        early = {r['code']: r for r in all22 if r['comparison']=='US_early_to_issued'}
        latest = {r['code']: r for r in all22 if r['comparison']=='US_latest_to_issued'}
        geo22 = lookup_2022(z.read('uslsa/package/input/dol_corrected_2022.xlsx'),early)
    def positive(rate,year):
        if year=='FY2016':
            rate = Fraction((100*rate+Fraction(1,2))//1,100)
        return int(rate>=THRESHOLDS[year])
    def rates22(ledger):
        return {c:Fraction(100*int(r['source_numerator']),int(r['source_denominator'])) for c,r in ledger.items()}
    e = rates22(early)
    scenarios = [
        ('FY2016','2017 reconstruction',{c:s for c,(s,t) in rates16.items()},geo16),
        ('FY2022','early',e,geo22),('FY2022','latest',rates22(latest),geo22)
    ]
    aggregate, endpoints, records, cross = [], [], [], []
    for year, vintage, rates, geo in scenarios:
        labels = {c:positive(v,year) for c,v in rates.items()}
        whole = {c:int(bool(geo[c].get('whole'))) for c in rates}
        union = {c:int(bool(whole[c] or geo[c].get('balance'))) for c in rates}
        attribution=Counter()
        for c in sorted(rates):
            l,t = labels[c],whole[c]
            if l==t: continue
            d=geo[c]
            if year=='FY2022' and vintage=='latest' and positive(e[c],year)==t:
                category='Later rate changed the screen relative to the early edition'
            elif l and not t and d.get('balance'):
                category='Balance entry changes the geography target'
            elif l and not t and d.get('local'):
                category='Local designation with an explicitly named parent county'
            else:
                category='Administrative reason unresolved in the linked evidence'
            attribution[(('screen only' if l else 'issued only'),category)]+=1
            records.append(dict(fiscal_year=year,source=vintage,fips=c,name=registry[c]['CTYNAME'] if year=='FY2016' else early[c]['name'],rate_pct=f'{float(rates[c]):.6f}',screen=l,whole=t,whole_or_balance=union[c],category=category,whole_reference=' | '.join(d.get('whole',[])),balance_reference=' | '.join(d.get('balance',[])),explicit_local_reference=' | '.join(d.get('local',[]))))
        for (direction,category),n in sorted(attribution.items()):
            aggregate.append(dict(fiscal_year=year,source=vintage,direction=direction,evidence=category,discrepancies=n))
        for geography,target in [('whole',whole),('whole or balance',union)]:
            source = [audit.SourceRecord(c,c[:2],labels[c],abs(rate-THRESHOLDS[year])) for c,rate in sorted(rates.items())]
            screened_only = sum(labels[c] and not target[c] for c in rates)
            issued_only = sum(not labels[c] and target[c] for c in rates)
            cross.append(dict(fiscal_year=year,source=vintage,geography=geography,places=len(rates),issued=sum(target.values()),screen_only=screened_only,issued_only=issued_only,discrepancies=screened_only+issued_only))
            for o in ORDERS:
                result,path,ledger = audit.audit(year,source,target,o)
                ext.confirm_schedule(source,ledger,o)
                ext.independent_check(ledger,path)
                identified=ext.identification(ledger)
                assert result['certification']==max(identified,result['last_discovery'])
                endpoints.append(dict(fiscal_year=year,source=vintage,geography=geography,order=o,discrepancies=result['observed_discrepancies'],D=result['last_discovery'],I=identified,C=result['certification']))
    args.out.mkdir(parents=True,exist_ok=True)
    for n,rows in [('geography_discrepancy_evidence',aggregate),('geography_county_comparison',cross),('geography_audit_endpoints',endpoints),('geography_named_discrepancies',records)]:
        save(args.out/(n+'.csv'),rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--supplementary',type=Path,required=True,help='Directory with the numbered 03, 03b, 04, 04b study archives')
    parser.add_argument('--rows',type=Path,default=Path(__file__).with_name('inputs')/'fy2016_official_rows.csv')
    parser.add_argument('--out',type=Path,required=True)
    main(parser.parse_args())
