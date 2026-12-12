"""Compare name and printed state-code linkage for the one conflicting FY2023 record."""
import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path

from verify_transfer_endpoints import endpoints, read


def run(source,late,out):
    _,widths,flat = json.loads(source.read_text(encoding='utf-8').split('\n',1)[1])
    printed = list(zip(*(iter(flat),)*len(widths)))[231]
    if printed[:3] != ('45','South Dakota','Oglala Lakota County, SD'):
        raise ValueError('Expected the source geography conflict in sheet row 232.')
    places=[p for p in read(late/'late_lsa_county_panel.csv') if p['fiscal_year']=='2023']
    corrected=[p for p in places if p['fips']=='46102']
    if len(corrected)!=1 or corrected[0]['roster_target']!='1' or corrected[0]['target_page_or_sheet_row']!='232':
        raise ValueError('Primary FY2023 linkage does not reconcile the printed state name.')
    summaries=[]
    for variant in ('state_name_and_eligible_area','strict_printed_state_code'):
        for precision in ('rounded_2dp','exact'):
            cases=[]
            for p in places:
                rate=Fraction(100*int(p['unemployed']),int(p['labour_force']))
                cutoff=Fraction(p['threshold_pct'])
                score=Fraction((100*rate+Fraction(1,2))//1,100) if precision=='rounded_2dp' else rate
                target=int(p['roster_target'])
                if p['fips']=='46102' and variant=='strict_printed_state_code':
                    target=0
                cases.append((p['fips'],abs(rate-cutoff),int(score>=cutoff),target))
            for order in ('distance','mode_last','distance10_then_mode_last'):
                summaries.append((variant,precision,order,*endpoints(cases,order)))
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['linkage_variant','precision','order','places','issued','discrepancies','D','I','C'])
        w.writerows(summaries)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--late',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    run(a.source,a.late,a.out)
