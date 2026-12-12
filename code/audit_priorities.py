"""Replay three fixed inspection orders on the two issued rosters in Supplementary Data 1."""
import argparse
import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from itertools import groupby
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

@dataclass(frozen=True)
class SourceRecord:
    code: str
    group: str
    label: int
    distance: Fraction

def archived_rows(archive, filename):
    with archive.open(filename) as stream:
        return list(csv.DictReader(TextIOWrapper(stream, encoding="utf-8-sig")))

def inputs(archive):
    eu = archived_rows(archive, "published_results/revision_v6/results/region_categories.csv")
    eu = [r for r in eu if r["source"] == "2026" and r["target"] == "2019" and r["budget_percent"] == "0"]
    us = archived_rows(archive, "published_results/revision_261118_v4/primary/us_county_audit_ledger.csv")
    us = [r for r in us if r["comparison"] == "US_early_to_issued"]
    for roster, rows, columns in [
        ("EU_issued", eu, ("region","country","source_category","source_distance_exact","target_category")),
        ("US_issued_FY2022", us, ("code","group","source_label","distance_percent_points_exact","issued_label"))]:
        code, group, label, distance, target = columns
        source = [SourceRecord(r[code],r[group],int(r[label]),Fraction(r[distance])) for r in rows]
        issued = {r[code]:int(r[target]) for r in rows}
        if not source or len(source) != len(issued):
            raise ValueError("Empty or duplicated roster: " + roster)
        yield roster, source, issued

def blocks(records, key):
    ordered = sorted(records, key=lambda r:(key(r),r.code))
    return [list(batch) for _,batch in groupby(ordered,key)]

def make_priority(records, order):
    """Keys depend only on group, source category and exact threshold distance."""
    distance = blocks(records, lambda r:r.distance)
    if order == "distance":
        return [(1,b) for b in distance], 0
    switch = (len(records)+9)//10 if order == "distance10_then_mode_last" else 0
    cut, first = 0, []
    while cut < switch:
        b = distance[len(first)]
        first.append((1,b))
        cut += len(b)
    remaining = [r for batch in distance[len(first):] for r in batch]
    groups = defaultdict(Counter)
    for r in remaining:
        groups[r.group][r.label] += 1
    modes = {g:min(k for k,n in counts.items() if n == max(counts.values())) for g,counts in groups.items()}
    tail = blocks(remaining, lambda r:(r.label == modes[r.group],r.distance))
    return first+[(2 if r[0].label != modes[r[0].group] else 3,r) for r in tail],cut

def save_csv(path, rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        out.writeheader()
        out.writerows(rows)

def upper_bound(source,slots):
    n=source.total()
    excess=max((source[k]+slots[k]-n for k in source.keys()|slots.keys()), default=0)
    return n-max(excess,0)

def audit(roster, records, issued, order):
    priority, cut = make_priority(records, order)
    groups,slots = defaultdict(Counter),defaultdict(Counter)
    for r in records:
        groups[r.group][r.label]+=1
        slots[r.group][issued[r.code]]+=1
    disagreements=sum(r.label!=issued[r.code] for r in records)
    remaining=disagreements
    common=dict(roster=roster,priority=order)
    ledger, path=[],[]
    d, c, h, opened=0,None,None,0
    for phase,batch in [(0,[])]+priority:
        for r in batch:
            label=issued[r.code]
            remaining-=int(label!=r.label)
            groups[r.group][r.label]-=1
            slots[r.group][label]-=1
            ledger.append(dict(**common,position=len(ledger)+1,batch_end=opened+len(batch),phase=phase,
                               group=r.group,code=r.code,source_label=r.label,issued_label=label,
                               distance_exact=str(r.distance),discrepant=int(label!=r.label)))
        opened+=len(batch)
        upper=sum(upper_bound(s,slots[g]) for g,s in groups.items())
        mixed=sum(sum(n>0 for n in s.values())>1 for s in groups.values())
        path.append(dict(**common,checked=opened,batch_size=len(batch),phase=phase,
                         observed_remaining=remaining,sharp_max_remaining=upper,mixed_source_groups=mixed))
        if any(r.label!=issued[r.code] for r in batch):
            d=opened
        if c is None and upper==0:
            c=opened
        if h is None and mixed==0:
            h=opened
    if c!=max(d,h) or len(ledger)!=len(records) or remaining:
        raise ValueError("Stopping identity or accounting error")
    ud=next(r["sharp_max_remaining"] for r in path if r["checked"]==d)
    summary=dict(**common,places=len(records),groups=len(groups),observed_discrepancies=disagreements,
                 initial_distance_prefix=cut,last_discovery=d,upper_at_discovery=ud,homogeneity=h,
                 certification=c,gap=c-d,complete_prefixes=len(path))
    return summary, path, ledger

def run(data,out):
    out.mkdir(parents=True,exist_ok=True)
    summaries, paths, ledger=[],[],[]
    with ZipFile(data) as archive:
        for roster,records,issued in inputs(archive):
            for order in ("distance","mode_last","distance10_then_mode_last"):
                s,p,l=audit(roster,records,issued,order)
                summaries.append(s)
                paths.extend(p)
                ledger.extend(l)
    for s in summaries:
        baseline=next(r for r in summaries if r["roster"]==s["roster"] and r["priority"]=="distance")
        s["checks_saved_vs_distance"]=baseline["certification"]-s["certification"]
    for name,rows in [("priority_summary",summaries),("prefix_paths",paths),("opening_ledger",ledger)]:
        save_csv(out/(name+".csv"),rows)
    return summaries

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",required=True,type=Path,help="Supplementary Data 1 ZIP")
    p.add_argument("--out",required=True,type=Path,help="Output directory")
    a=p.parse_args()
    for row in run(a.data,a.out):
        print(row["roster"],row["priority"],row["last_discovery"],row["certification"])
