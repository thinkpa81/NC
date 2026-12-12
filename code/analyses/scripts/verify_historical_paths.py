"""Identify last mismatches and their threshold distances on ten separate annual rosters."""
import argparse
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile
import io


def csv_read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def archived_rows(zip_path,name):
    with ZipFile(zip_path) as archive, archive.open(name) as member:
        return list(csv.DictReader(io.TextIOWrapper(member,encoding='utf-8-sig')))


def historical_cases(data1,data2,early,late):
    register = {}
    with ZipFile(data1) as archive, archive.open('uslsa/package/input/census_counties_v2020.csv') as member:
        for r in csv.DictReader(io.TextIOWrapper(member,encoding='latin-1')):
            if r['SUMLEV']=='050':
                register[r['STATE']+r['COUNTY']]=r['CTYNAME']+', '+r['STNAME']
    cases=defaultdict(list)
    for r in archived_rows(data2,'reference/transfer_openings.csv'):
        if r['priority']=='distance' and r['roster'] in ('FY2016_rounded','FY2016_unrounded'):
            key=(2016,'rounded_2dp' if r['roster'].endswith('_rounded') else 'exact')
            cases[key].append((r['code'],Fraction(r['distance_exact']),int(r['source_label']),int(r['issued_label'])))
    for record in csv_read(early/'fy2017_2021_county_panel.csv')+csv_read(late/'late_lsa_county_panel.csv'):
        y=int(record.get('fy',record.get('fiscal_year')))
        code=record['fips']
        cutoff=Fraction(record.get('threshold',record.get('threshold_pct')))
        rate=Fraction(100*int(record['unemployed']),int(record['labour_force']))
        target=int(record.get('reference_whole',record.get('roster_target')))
        for name,score in [('exact',rate),('rounded_2dp',Fraction((rate*100+Fraction(1,2))//1,100))]:
            cases[y,name].append((code,abs(rate-cutoff),int(score>=cutoff),target))
    return cases,register


def ranks(records,two_stage):
    sorted_rows=sorted(records,key=lambda it:(it[1],it[0]))
    start=len(sorted_rows)
    if two_stage:
        start=(len(sorted_rows)+9)//10
        while start<len(sorted_rows) and sorted_rows[start][1]==sorted_rows[start-1][1]:
            start+=1
    freq=Counter((code[:2],s) for code,_,s,_ in sorted_rows[start:])
    order=[]
    for index,(code,d,s,t) in enumerate(sorted_rows):
        modal=int(freq[code[:2],1]>freq[code[:2],0])
        tier=0 if index<start else 1+int(s==modal)
        order.append((tier,d,code,s,t))
    out={}
    pos=0
    for _,batch_iter in groupby(sorted(order),key=lambda it:it[:2]):
        batch=list(batch_iter)
        pos+=len(batch)
        for tier,d,code,s,t in batch:
            out[code]=(pos,tier,d,s,t)
    return out


def main(args):
    cases,register=historical_cases(args.data1,args.data2,args.early,args.late)
    results=[]
    for (year,precision),records in sorted(cases.items()):
        distance=ranks(records,False)
        hybrid=ranks(records,True)
        max_dist=max(r[1] for r in records)
        largest={c for c,(_,_,d,_,_) in distance.items() if d==max_dist}
        errors={c for c,(_,_,_,s,t) in distance.items() if s!=t}
        for label,orders in [('distance',distance),('two_stage',hybrid)]:
            D=max((orders[c][0] for c in errors),default=0)
            last=sorted(c for c in errors if orders[c][0]==D)
            fmt=lambda values: '|'.join(map(str,values))
            results.append(dict(fiscal_year=year,precision=precision,order=label,n=len(records),errors=len(errors),
                                maximum_distance_exact=str(max_dist),farthest_ids=fmt(sorted(largest)),
                                last_discovery=D, last_ids=fmt(last),last_names=fmt([register[c] for c in last]),
                                last_distance_exact=fmt([orders[c][2] for c in last]),last_is_farthest=(int(all(c in largest for c in last)) if last else ''),
                                farthest_mismatch_two_stage_positions=fmt([hybrid[c][0] for c in sorted(errors&largest)])))
    args.out.parent.mkdir(exist_ok=True,parents=True)
    with args.out.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=results[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('data1','data2','early','late','out'):
        p.add_argument('--'+n,type=Path,required=True)
    main(p.parse_args())
