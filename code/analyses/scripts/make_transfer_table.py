"""Render Supplementary Table 42 from annual panel vintage data and both score definitions."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

COLUMNS = ['FY','Edition','N','Listed','M (E/R)','Distance D/I/C','Mode last D/I/C','Two-stage D/I/C']
ORDERS = ('distance','mode_last','distance10_then_mode_last')


def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def run(early,late,output):
    editions = {}
    for r in rows(early/'fy2017_2021_county_panel.csv'):
        if editions.setdefault(r['fy'],r['edition']) != r['edition']:
            raise ValueError('More than one statistical edition in a single FY cohort')
    by_year = defaultdict(dict)
    for r in rows(early/'fy2017_2021_transfer_summary.csv'):
        if r['target']=='whole':
            by_year[r['fy']][r['rate'],r['order']]=r
    for r in rows(late/'late_lsa_transfer_summary.csv'):
        r['n']=r['places']
        editions[r['fiscal_year']]=r['statistical_vintage']
        by_year[r['fiscal_year']][r['precision'],r['order']]=r
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(COLUMNS)
        for year,entries in sorted(by_year.items()):
            precision='rounded_2dp' if year=='2017' or int(year)>=2023 else 'exact'
            first=entries[precision,'distance']
            mismatches='/'.join(entries[prec,'distance']['discrepancies'] for prec in ('exact','rounded_2dp'))
            milestones=['/'.join(entries[precision,order][field] for field in ('D','I','C')) for order in ORDERS]
            w.writerow([year,editions[year],first['n'],first['issued'],mismatches,*milestones])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--early',type=Path,required=True)
    p.add_argument('--late',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    run(a.early,a.late,a.out)
