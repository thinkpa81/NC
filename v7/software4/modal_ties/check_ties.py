"""Sensitivity of certification to the choice of the tied modal category."""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'orders'))
from compare_orders import cases, ORDERS
from possible_order_gains import endpoints, extremum, positions, require


def compare(rows):
    groups = {i:g for i,g,d,s,y in rows}
    source = {i:s for i,g,d,s,y in rows}
    counts = Counter((g,y) for i,g,d,s,y in rows)
    reference = {i:y for i,g,d,s,y in rows}
    require(len(groups)==len(rows),'Duplicate name')
    output = {}
    cutoff = sorted(d for i,g,d,s,y in rows)[(len(rows)-1)//10]
    for tag,boundary in [('M',-1),('T',cutoff)]:
        freq = defaultdict(Counter)
        for i,g,d,s,y in rows:
            if d>boundary:
                freq[g][s]+=1
        output['tied_groups_'+tag] = sum(list(v.values()).count(max(v.values()))>1
                                        for v in freq.values())
    for name,sign in [('lower_code',1),('higher_code',-1)]:
        # The original scheduler chooses the smallest label among modal ties.
        # Negate the labels only for ranking to choose the largest instead.
        # Keep all distances, frequency counts and actual classifications fixed.
        masked = [(i,g,d,sign*s,None) for i,g,d,s,y in rows]
        m,t = [positions(masked,v) for v in ORDERS[1:]]
        maximum,_ = extremum(source,groups,counts,m,t)
        reverse,_ = extremum(source,groups,counts,t,m)
        lo,hi = -reverse['max_gain'],maximum['max_gain']
        cm,ct = [endpoints(source,reference,groups,order)[3] for order in (m,t)]
        require(lo<=ct-cm<=hi,'Observed difference')
        for k,v in [('C_M',cm),('C_T',ct),('paired_lower',lo),('paired_upper',hi),('observed',ct-cm)]:
            output[name+'_'+k] = v
    return output


def run(data,output):
    rows = [dict(panel=panel,case=case,n=len(frame),**compare(frame))
            for panel,case,frame,_ in cases(data) if panel in ('anchor','additional')]
    require(len(rows)==len({r['case'] for r in rows})==13,'Comparison coverage')
    output.mkdir(exist_ok=True,parents=True)
    path = output/'modal_ties.csv'
    with path.open('x',encoding='utf8',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    require(path.read_text(encoding='utf8')==(HERE/path.name).read_text(encoding='utf8'),
            'Modal-tie results differ from reference')
    print('Checked 13 comparisons under both modal tie conventions.')
    print('Comparisons with at least one modal tie:',
          sum(bool(r['tied_groups_M'] or r['tied_groups_T']) for r in rows))
    print('Comparisons with changed paired endpoints:',
          sum(any(r['lower_code_paired_'+k]!=r['higher_code_paired_'+k]
              for k in ('lower','upper')) for r in rows))
    print('Changed observed differences:',sum(r['lower_code_observed']!=r['higher_code_observed']
                                              for r in rows))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    run(args.data,args.output)
