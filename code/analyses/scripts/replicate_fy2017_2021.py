"""Replay the retained schedules on five DOL rosters and extract the underlying geography."""
import argparse
import csv
import hashlib
import io
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile

import fitz  # PyMuPDF

# Each row specifies the left edge of the name column and of the type column, the page
# count, the printed cutoff, the preserved statistical vintage and typed-row totals.
SETTINGS = {
    2017:(270,195,56,'6.93','2017-09-30',{'County':808,'City':599,'B/County':86}),
    2018:(240,175,60,'6.1453','2017-09-30',{'County':821,'City':366,'B/County':100,'Municipo':76}),
    2019:(198,None,44,'6','2018-08-31',None),
    2020:(228,170,26,'6','2019-08-31',{'County':396,'City':171,'B/County':33}),
    2021:(284,189,18,'6','2020-08-31',{'County':299,'City':107,'B/County':25})}
HASHES = {2017:'577d525af3981d236d3023f1c78324e308659f7df05e20c0869c5d3f4b1e2529',2018:'ee9d2e9af6eadfeba58a93de91d917a0f62b287fc9cbbb7f41cba2349582d817',2019:'3228e10447f37410eb952d217c28669e9958dd2349b8be66c5b487ea3865b3d0',2020:'6e60c95e83f4078e701081c92aef0be97115ee1949bb9e6882f29d395c147a2a',2021:'9351148f8af19fcb0b5b3e5d751f196e7e7ccbd843a33c99edcf7b3f2cd1a6ed'}
STATE_FIPS = dict(pair.split('=') for pair in ('AL=01 AK=02 AZ=04 AR=05 CA=06 CO=08 CT=09 DE=10 DC=11 FL=12 GA=13 HI=15 ID=16 IL=17 IN=18 IA=19 KS=20 KY=21 LA=22 ME=23 MD=24 MA=25 MI=26 MN=27 MS=28 MO=29 MT=30 NE=31 NV=32 NH=33 NJ=34 NM=35 NY=36 NC=37 ND=38 OH=39 OK=40 OR=41 PA=42 RI=44 SC=45 SD=46 TN=47 TX=48 UT=49 VT=50 VA=51 WA=53 WV=54 WI=55 WY=56 PR=72').split())
EXCLUDED_STATES = {'AK','DC','HI','PR'}
COUNTY_SUFFIX = (' county',' parish',' county/city')


def canonical(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s).lower() if c.isascii() and c.isalnum())


def read_csv(archive, name, encoding='utf-8-sig'):
    return list(csv.DictReader(io.TextIOWrapper(archive.open(name),encoding=encoding)))


def name_records(doc, year):
    left, type_left, pages, _, _, expected = SETTINGS[year]
    if len(doc) != pages:
        raise ValueError(f'Unexpected FY{year} pagination')
    typed = Counter()
    # Even-numbered PDF indices contain eligible areas. Odd indices display the companion
    # civil jurisdiction column. Only the eligible-area name and type define a designation.
    for i in range(0,len(doc),2):
        words = doc[i].get_text('words',flags=0)
        lines = defaultdict(list)
        for w in words:
            if w[0]>=left and (i or w[1]>=69):
                lines[round(w[1],1)].append(w[4])
        pending, groups = [], []
        for y, pieces in sorted(lines.items()):
            line=' '.join(pieces)
            pending.append((y,line))
            if re.search(r',\s*[A-Za-z]{2}\.?$',line) or re.fullmatch('[A-Z]{2}',line) or line=='District of Columbia':
                groups.append((pending[0][0],y,' '.join(value for _,value in pending)))
                pending=[]
        if pending:
            raise ValueError(f'Incomplete area name, FY{year} p.{i+1}: {pending}')
        for j,(lo,hi,name) in enumerate(groups):
            abbreviation=''
            if year==2019:
                kind = 'Name only'
            else:
                prior=groups[j-1][1] if j else 0
                following=groups[j+1][0] if j+1<len(groups) else 1000
                lo_y,hi_y=(prior+lo)/2,(hi+following)/2
                codes=[w[4] for w in words if type_left<=w[0]<left and w[4] in expected and lo_y<w[1]<hi_y]
                if len(codes)!=1:
                    raise ValueError(f'Ambiguous area type, FY{year} p.{i+1}: {name}, {codes}')
                kind=codes[0]
                typed[kind]+=1
                if year==2021:
                    area_codes=[w[4] for w in words if w[0]<60 and lo_y<w[1]<hi_y and w[4] in {'CN','CT','BC'}]
                    if len(area_codes)!=1:
                        raise ValueError(f'Missing geography abbreviation: {name}')
                    abbreviation=area_codes[0]
                    expected_abbreviation={'County':'CN','City':'CT','B/County':'BC'}[kind]
                    if abbreviation!=expected_abbreviation and (name,kind,abbreviation)!=('Balance of San Juan County, NM','B/County','CN'):
                        raise ValueError(f'Unexpected geography disagreement: {name}, {kind}, {abbreviation}')
            yield i+1,kind,name,abbreviation
    if expected is not None and expected!=typed:
        raise ValueError(f'Unexpected type totals in FY{year}: {typed}')


def extract(args):
    with ZipFile(args.data_one) as data:
        census=read_csv(data,'uslsa/package/input/census_counties_v2020.csv','latin-1')
        fiscal=read_csv(data,'published_results/audit_v11/results/fiscal_location_inputs.csv')
    units={r['STATE']+r['COUNTY']:r for r in census if r['SUMLEV']=='050'}
    frame={f for f,r in units.items() if r['STATE'] not in {STATE_FIPS[a] for a in EXCLUDED_STATES} and r['CTYNAME'].lower().endswith((' county',' parish'))}
    lookup={(r['STATE'],canonical(r['CTYNAME'])):f for f,r in units.items()}
    if len(frame)!=3066:
        raise ValueError('Unexpected contiguous county/parish frame')
    panel,source_rows=[],[]
    for year in SETTINGS:
        rosters=defaultdict(list)
        path=args.rosters/f'DOL_{year}_rendered.pdf'
        if hashlib.sha256(path.read_bytes()).hexdigest()!=HASHES[year]:
            raise ValueError(f'Unexpected roster digest for FY{year}')
        with fitz.open(path) as doc:
            for page,kind,name,abbreviation in name_records(doc,year):
                if name=='District of Columbia':
                    state,unit='DC',name
                else:
                    unit,state=(s.strip() for s in name.rsplit(',',1))
                    state=state.upper().rstrip('.')
                label='other'
                if kind=='County' or (kind=='Name only' and unit.lower().endswith(COUNTY_SUFFIX) and not unit.startswith('Balance of ')):
                    label='whole'
                if kind=='B/County' or (kind=='Name only' and unit.startswith('Balance of ')):
                    label='balance'
                code=''
                if label in {'whole','balance'} and state not in EXCLUDED_STATES:
                    key=unit.removeprefix('Balance of ')
                    if (state,key)==('PA','Philadelphia County/city'):
                        key='Philadelphia County'
                    if year==2018 and state=='TX' and not key.endswith(' County'):
                        key += ' County'
                    code=lookup[(STATE_FIPS[state],canonical(key))]
                    if code in frame:
                        rosters[code,label].append((page,name))
                source_rows.append(dict(fy=year,page=page,printed_type=kind,printed_abbreviation=abbreviation,eligible_area_name=name,state=state,reference_class=label,fips=code,common_frame=int(code in frame)))
        if year==2019 and sum(r['fy']==2019 for r in source_rows)!=1005:
            raise ValueError('Incomplete FY2019 eligible-area column')
        src={r['fips']:r for r in fiscal if r['fy']==str(year) and r['fips'] in frame}
        if set(code for code,_ in rosters)-src.keys():
            raise ValueError('Unmatched listed unit in the geographic frame')
        for code,r in sorted(src.items()):
            if Fraction(r['threshold'])!=Fraction(SETTINGS[year][3]) or r['early_date']!=SETTINGS[year][4]:
                raise ValueError('Unexpected statistical vintage or cutoff')
            panel.append(dict(fy=year,fips=code,state=units[code]['STNAME'],census_name=units[code]['CTYNAME'],reference_whole=int(bool(rosters.get((code,'whole')))),reference_balance=int(bool(rosters.get((code,'balance')))),edition=r['early_date'],threshold=r['threshold'],unemployed=int(r['early_u']),labour_force=int(r['early_lf'])))
    return panel,source_rows


def run(args):
    sys.path[:0]=[str(args.software_one.resolve())+'/revision_261119_v1',str(args.software_two.resolve())]
    import audit_priorities as audit
    from replay_transfer import ORDERS,confirm_schedule,independent_check,identification
    panel,source_rows=extract(args)
    args.out.mkdir(parents=True,exist_ok=True)
    audit.save_csv(args.out/'fy2017_2021_county_panel.csv',panel)
    audit.save_csv(args.out/'fy2017_2021_issued_area_linkage.csv',source_rows)
    summaries=[]
    for year in SETTINGS:
        subset=[r for r in panel if r['fy']==year]
        cutoff=Fraction(SETTINGS[year][3])
        for target_definition,precision in [('whole','exact'),('whole','rounded_2dp'),('whole_or_balance','exact')]:
            inputs,target=[],{}
            for r in subset:
                code=r['fips']
                rate=Fraction(100*r['unemployed'],r['labour_force'])
                score=rate if precision=='exact' else Fraction((rate*100+Fraction(1,2))//1,100)
                inputs.append(audit.SourceRecord(code,code[:2],int(score>=cutoff),abs(rate-cutoff)))
                target[code]=int(r['reference_whole'] or (target_definition=='whole_or_balance' and r['reference_balance']))
            for order in ORDERS:
                result,course,ledger=audit.audit(f'FY{year}_{target_definition}_{precision}',inputs,target,order)
                confirm_schedule(inputs,ledger,order)
                independent_check(ledger,course)
                identify=identification(ledger)
                if result['certification']!=max(result['last_discovery'],identify):
                    raise ValueError('Stopping identity failed')
                summaries.append(dict(fy=year,target=target_definition,rate=precision,order=order,n=len(inputs),issued=sum(target.values()),discrepancies=result['observed_discrepancies'],D=result['last_discovery'],I=identify,C=result['certification']))
    audit.save_csv(args.out/'fy2017_2021_transfer_summary.csv',summaries)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('data-one','software-one','software-two','rosters','out'):
        parser.add_argument('--'+key,type=Path,required=True)
    run(parser.parse_args())
