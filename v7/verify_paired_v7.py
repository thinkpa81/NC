"""Author audit of the paired certificate calculations. Standard library only.
Use Python 3.12 with assertions enabled. Input and output paths are explicit.
Run after Supplementary Software 4. See --help. This checker does not import
the release algorithms. It starts from the archived linked rows, shares their
archive definitions and data assumptions, and implements a different formula.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from csv import DictReader
from fractions import Fraction
from hashlib import sha256
from io import StringIO, BytesIO
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile


D, M, T = 'distance', 'mode_last', 'distance10_then_mode_last'


def read(raw):
    return list(DictReader(StringIO(raw.decode('utf-8-sig'))))


def file_rows(path):
    return read(path.read_bytes())


def one(folder, pat):
    result, = folder.glob(pat)
    return result


def panels(root):
    """Read source labels, groups and distances directly from the linkage archives."""
    frames = defaultdict(dict)
    for pat, member in [
        ('03_NC*Part_B*.zip','published_results/revision_261119_v1/opening_ledger.csv'),
        ('03b_NC*.zip','reference/transfer_openings.csv')]:
        with ZipFile(one(root,pat)) as z:
            for r in read(z.read(member)):
                if r['priority'] == 'distance' and r['roster'] != 'FY2016_without_Imperial':
                    f = frames[r['roster']]
                    assert r['code'] not in f
                    f[r['code']] = (r['group'], Fraction(r['distance_exact']),
                                    int(r['source_label']), int(r['issued_label']))
    with ZipFile(one(root,'03c_NC*.zip')) as z:
        for block, fn in [('transfer','fy2017_2021'), ('late','late_lsa')]:
            for r in read(z.read('reference/'+block+'/'+fn+'_county_panel.csv')):
                year = r.get('fy') or r['fiscal_year']
                fid = r['fips']
                a = 100*int(r['unemployed'])
                b = int(r['labour_force'])
                score = Fraction(a,b)
                cents = Fraction((200*a+b)//(2*b),100)
                cut = Fraction(r.get('threshold') or r['threshold_pct'])
                issued = int(r.get('reference_whole') or r['roster_target'])
                variants = [('whole_exact',score,issued),('whole_rounded_2dp',cents,issued)]
                if 'reference_balance' in r:
                    variants += [('whole_or_balance_exact',score,issued|int(r['reference_balance']))]
                for kind, x, target in variants:
                    f = frames['FY'+year+'_'+kind]
                    assert fid not in f
                    f[fid] = (fid[:2], abs(score-cut), int(x>=cut), target)
    return frames


def ranks(g, d, s, variant, higher=False):
    """Priority ties share the greatest occupied rank. Never read the target."""
    n = len(d)
    if variant == D:
        key = d
    else:
        threshold = -1 if variant==M else sorted(d.values())[(n-1)//10]
        counts = defaultdict(Counter)
        for i in d:
            if d[i] > threshold:
                counts[g[i]][s[i]] += 1
        modal = {k:max(vals, key=lambda j:(vals[j],j if higher else -j)) for k,vals in counts.items()}
        key = {i:(0 if d[i]<=threshold else 2 if s[i]==modal[g[i]] else 1, d[i]) for i in d}
    finish = {v:j for j,v in enumerate(sorted(key.values()),1)}
    return {i:finish[key[i]] for i in d}


def homogeneity(groups, labels, pos):
    """A group cannot be mixed after dropping every exception to its final class."""
    last, mark = {}, 0
    for i in sorted(pos,key=pos.get,reverse=True):
        if labels[i] != last.setdefault(groups[i],labels[i]):
            mark = max(mark,pos[i])
    return mark


def observed(g,s,y,pos):
    bad = [pos[i] for i in pos if s[i]!=y[i]]
    h = homogeneity(g,s,pos)
    identification = homogeneity(g,y,pos)
    last = max(bad,default=0)
    cert = max(last,h)
    assert cert == max(last,identification)
    budget = min(v for v in pos.values() if v*10>=len(pos))
    return dict(n=len(pos),discrepancies=len(bad),H=h,D=last,I=identification,C=cert,
                opened_at_10pct=budget,found_at_10pct=sum(v<=budget for v in bad))


def witness_times(g,s,target,a,b):
    """Return min CA, max CA and max(CB-CA), without scanning each feasible prefix.

    For group g, class k, residual target slots are initially target minus
    source count. Each opening in this class adds one slot. The order statistic
    of the opening times at rank source minus target plus j is the first time
    with at least j residual slots. Ties use the last rank of the batch.

    E is the first time at which all slot counts are nonnegative and every
    unread group is homogeneous. For each name i compute the first time Wi
    at which it can disagree while A has certified. This is the latest of E,
    its own opening in A, and the first positive slot in another class in its
    group. If no such slot ever exists then i cannot disagree. Free allocation
    of the remaining slots makes every finite Wi attainable.

    Since CB is the maximum of HB and the B-times of all discrepancies,
    max(CB-CA) = max(HB-E, max_i[b_i-Wi]). Only attainable i enter the max.
    """
    grouped = defaultdict(list)
    for i in a:
        grouped[g[i],s[i]].append(a[i])
    ha = homogeneity(g,s,a)
    hb = homogeneity(g,s,b)
    e = ha
    first_slot = defaultdict(dict)
    for group,k in set(grouped)|set(target):
        seq = sorted(grouped[group,k])
        j = len(seq) - target[group,k]
        e = max(e,seq[j-1] if j>=1 else 0)
        if target[group,k]:
            first_slot[group][k] = seq[j] if j>=0 else 0
    l = ha
    gain = hb-e
    for i in a:
        first = min((v for k,v in first_slot[g[i]].items() if s[i]!=k), default=None)
        if first is None:
            continue
        l = max(l, a[i])
        gain = max(gain, b[i]-max(e,a[i],first))
    return e,l,gain


def audit_orders(root,output):
    frames = panels(root)
    reported = {(r['case'],r['order']):r for r in file_rows(output/'orders/order_endpoints.csv')}
    paired = {r['case']:r for r in file_rows(output/'orders/feasible_gains.csv')}
    assert len(frames)==len(paired)==28 and len(reported)==84
    values, controls = {}, {}
    for case,f in frames.items():
        g,d,s,y = [{i:r[j] for i,r in f.items()} for j in range(4)]
        totals = Counter((g[i],y[i]) for i in f)
        a = {k:ranks(g,d,s,k) for k in (D,M,T)}
        o = {k:observed(g,s,y,a[k]) for k in a}
        for k in a:
            assert all(v==int(reported[case,k][col]) for col,v in o[k].items()),(case,k)
        assert o[M]['H']<=o[T]['H']
        assert (o[T]['C']<o[M]['C'])==(o[M]['D']>max(o[T]['D'],o[T]['H']))
        em,lm,hi = witness_times(g,s,totals,a[M],a[T])
        et,lt,opposite = witness_times(g,s,totals,a[T],a[M])
        lo = -opposite
        actual = o[T]['C']-o[M]['C']
        assert et-lm<=lo<=actual<=hi<=lt-em
        v = paired[case]
        assert [em,et,lo,hi,actual]==[int(v[j]) for j in (
          'min_C_M','min_C_T','min_C_T_minus_C_M','max_C_T_minus_C_M','realised_C_T_minus_C_M')],case
        values[case] = dict(E_M=em,L_M=lm,E_T=et,L_T=lt,lower_separate=et-lm,
                            upper_separate=lt-em,lower_paired=lo,upper_paired=hi,observed=actual)
        controls[case] = o
    return values,controls


def tiny():
    """All 462 reference lists in the 11-record worked example."""
    f = list(range(1,12))
    s = {i:int(3<=i<=7) for i in f}
    g = dict.fromkeys(f,1)
    d = {i:i for i in f}
    a,b = [ranks(g,d,s,v) for v in (M,T)]
    lists = [set(v) for v in combinations(f,6)]

    def literal(order,actual):
        names = sorted(f,key=order.get)
        active = lists
        for n in range(12):
            prefix = set(names[:n])
            active = [u for u in active if u&prefix==actual&prefix]
            if all((u-prefix)==(set(range(3,8))-prefix) for u in active):
                return n

    results = []
    for chosen in lists:
        y = {i:int(i in chosen) for i in f}
        r,m = [observed(g,s,y,k) for k in (a,b)]
        values = (literal(a,chosen),literal(b,chosen))
        assert values==(r['C'],m['C'])
        results.append(values)
        if chosen==set(range(2,8)):
            assert (r['D'],r['H'],r['C'],m['D'],m['H'],m['C'])==(7,5,7,2,6,6)
    totals = Counter({(1,1):6,(1,0):5})
    assert len(results)==462
    for j,k in ((0,1),(1,0)):
        assert witness_times(g,s,totals,(a,b)[j],(a,b)[k]) == (
              min(v[j] for v in results),max(v[j] for v in results),max(v[k]-v[j] for v in results))
    return Counter(y-x for x,y in results)


def verify_modal_ties(root,source,output):
    """Choose the greatest modal label directly, without recoding the source."""
    fn = 'Supplementary_Table_12.csv'
    frames = panels(root)
    sensitivity = read(source.read(fn))
    assert len(sensitivity)==13
    assert sensitivity==file_rows(output/'modal_ties/modal_ties.csv')
    assert [r['case'] for r in sensitivity]==[r['case'] for r in read(source.read('Figure_4.csv'))]
    ties,delta_bounds,delta_observed=0,0,0
    for row in sensitivity:
        f=frames[row['case']]
        g,d,s,y = [{i:r[j] for i,r in f.items()} for j in range(4)]
        target = Counter((g[i],y[i]) for i in f)
        kth = sorted(d.values())[(len(d)-1)//10]
        n = []
        for boundary in (-1,kth):
            freqs=Counter((g[i],s[i]) for i in f if d[i]>boundary)
            by_group=defaultdict(list)
            for (group,k),cnt in freqs.items():
                by_group[group].append(cnt)
            n.append(sum(len(v)>1 and sorted(v)[-1]==sorted(v)[-2] for v in by_group.values()))
        assert n==[int(row['tied_groups_M']),int(row['tied_groups_T'])]
        ties+=int(any(n))
        both=[]
        for prefer in ['lower_code','higher_code']:
            m,t=[ranks(g,d,s,mode,higher=prefer=='higher_code') for mode in (M,T)]
            em,lm,hi=witness_times(g,s,target,m,t)
            et,lt,reverse=witness_times(g,s,target,t,m)
            cm,ct=[observed(g,s,y,times)['C'] for times in (m,t)]
            assert et-lm<=-reverse<=ct-cm<=hi<=lt-em
            assert [cm,ct,-reverse,hi,ct-cm]==[int(row[prefer+'_'+k])
                           for k in ('C_M','C_T','paired_lower','paired_upper','observed')]
            both.append((-reverse,hi,ct-cm))
        delta_bounds+=int(both[0][:2]!=both[1][:2])
        delta_observed+=int(both[0][2]!=both[1][2])
    assert (ties,delta_bounds,delta_observed)==(6,6,2)
    print('Both mode tie rules verified on all 13 cases. Bounds changed in 6, observed differences in 2.')


def verify_displays(sw,source,output,values,controls):
    """Check the display data separately from the release verifier."""
    read_csv = lambda name: read(source.read(name+'.csv'))
    original = '03a_NC_Source_Data_261202_v3.zip'
    copies = {f'Figure_{j}':f'Figure_{j}' for j in [1,2,3]}
    copies.update({'Supplementary_Figure_1':'Supplementary_Figure_10', 'Table_2':'Table_2'})
    # Current Tables 10, 11, 12 and 15 are recomputed below and in verify_modal_ties.
    ref = [35,6,11,19,1,2,39,40,42,None,None,None,41,32,None,16]
    copies.update({f'Supplementary_Table_{j:02d}':f'Supplementary_Table_{k:02d}'
                   for j,k in enumerate(ref,1) if k})
    assert len(copies)==17
    with ZipFile(BytesIO(sw.read(original))) as base:
        for name,prev in copies.items():
            expected = base.read(prev+'.csv')
            if name == 'Supplementary_Table_14':
                old_heading = 'Possible further differences at 23\u00b9'.encode()
                assert expected.splitlines()[0].split(b',')[3] == old_heading
                expected = expected.replace(old_heading, b'Maximum further differences after check 23', 1)
            assert source.read(name+'.csv')==expected,name
        a = base.read('Table_1.csv').replace(b'Matched places',b'Places')
        a = a.replace(b'EU decision-date accounts',b'EU July 2019 accounts')
        assert read(a)==read_csv('Table_1')
    fig=read_csv('Figure_4')
    budget=read_csv('Supplementary_Table_10')
    assert len(fig)==len(budget)==13
    displayed = set()
    for r,b in zip(fig,budget):
        c=r['case']
        x=values[c]
        m,t=controls[c][M],controls[c][T]
        assert c not in displayed
        displayed.add(c)
        assert [int(r[k]) for k in ['n','minimum','maximum','observed','C_T','C_M']] == [
           m['n'],x['lower_paired'],x['upper_paired'],x['observed'],t['C'],m['C']]
        assert m['opened_at_10pct']==t['opened_at_10pct']
        assert [int(v) for k,v in b.items() if k!='Roster'] == [
           t['discrepancies'],t['opened_at_10pct'],m['found_at_10pct'],t['found_at_10pct'],
           m['C'],t['C'],t['C']-m['C']]
    sums=defaultdict(list)
    periods=file_rows(output/'research/research_lists_counts_by_period.csv')
    by_order=file_rows(output/'research/research_lists_by_period.csv')
    assert len(periods)==120 and len(by_order)==360
    for r in by_order:
        assert max(int(r['D']),int(r['I']))==int(r['C'])==max(int(r['D']),int(r['H']))
    for r in periods:
        s={k:int(v) for k,v in r.items() if k not in ('panel','period')}
        assert s['C_groups']==max(s['D'],s['I_groups'])<=s['C_size']==max(s['D'],s['I_size'])
        sums[r['panel'].replace(' rainfall',' African rainfall')].append(s)
    for name in ['Table_3','Supplementary_Table_15']:
        for r in read_csv(name):
            panel=sums[r['Panel']]
            rows = [x for x in panel if x['changes']] if name=='Table_3' else panel
            start=len(rows) if name=='Table_3' else sum(x['changes'] for x in rows)
            assert [int(v) for k,v in r.items() if k!='Panel']==[
                len(panel),start,sum(x['C_groups']>x['D'] for x in rows),
                sum(x['C_size']>x['D'] for x in rows),
                *(sum(x[k] for x in rows) for k in ['D','C_groups','C_size'])]
    u = read_csv('Supplementary_Figure_1')
    assert len(u)==9561
    mlist=file_rows(output/'orders/switch_minima.csv')
    assert len(mlist)==4
    for r in mlist:
        rows=[v for v in u if v['roster']==r['case']]
        assert int(r['schedules'])==len(rows)
        for v in rows:
            assert int(v['C'])==max(int(v['D']),int(v['H']))==max(int(v['D']),int(v['I']))
        d,c=(min(int(v[k]) for v in rows) for k in ('D','C'))
        assert int(r['joint_min_schedules'])==sum((int(v['D']),int(v['C']))==(d,c) for v in rows)>0
    path=output/'paired_comparison/separate_and_paired.csv'
    assert read_csv('Supplementary_Table_11')==file_rows(path)
    rows=file_rows(path)
    assert len(rows)==13 and {r['case'] for r in rows}==displayed
    modes=Counter()
    for r in rows:
        x=values[r['case']]
        lo,hi=x['lower_paired'],x['upper_paired']
        assert x['lower_separate']<0<x['upper_separate']
        assert [int(r[k]) for k in ('min_C_M','max_C_M','min_C_T','max_C_T',
                 'separate_lower','separate_upper','paired_lower','paired_upper')]==[
                 x[k] for k in ('E_M','L_M','E_T','L_T','lower_separate','upper_separate',
                                'lower_paired','upper_paired')]
        key=('always_tied' if hi==lo==0 else 'M_never_later' if lo>=0 else
             'T_never_later' if hi<=0 else 'either_can_finish_first')
        assert key==r['paired_order']
        modes[key]+=1
    assert modes=={'always_tied':1,'M_never_later':6,'T_never_later':1,'either_can_finish_first':5}
    print('Separate extrema and paired classifications verified in 13 cases.')
    print('Universal tie 1. M never later 6. T never later 1. Either can finish first 5.')
    n_csv=24
    expected={f'Supplementary_Table_{j:02d}.csv' for j in range(1,17)}
    expected.update(f'Figure_{j}.csv' for j in range(1,5))
    expected.update(f'Table_{j}.csv' for j in range(1,4))
    expected.add('Supplementary_Figure_1.csv')
    assert len(expected)==n_csv
    assert len(source.namelist())==n_csv+1
    assert set(source.namelist())==expected|{'README.txt'}
    mapping=source.read('README.txt').decode('utf-8-sig').split('Current file')[1].splitlines()[1:]
    assert [row.split(None,1)[0] for row in mapping if row.strip()]==sorted(expected)
    print(f'{n_csv} display CSVs checked against the frozen inputs or calculations.')


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path,help='Directory of the intact data and software ZIPs. '
             'Use the archives folder in the extracted reproducibility package.')
    parser.add_argument('--replay',type=Path,help='Optional directory of freshly recomputed outputs. '
             'Include both paired_comparison and modal_ties subdirectories for v7. Otherwise use packaged results.')
    args=parser.parse_args()
    root=args.archives
    if not __debug__:
        raise SystemExit('Run without -O and without PYTHONOPTIMIZE.')
    source_file=root/'03a_NC_Source_Data_261217_v7.zip'
    code_file=root/'04d_NC_Supplementary_Software_4_261217_v6.zip'
    # These hashes identify the exact two revised archives under audit.
    assert sha256(source_file.read_bytes()).hexdigest()=='a316d30b0a6754258a33a4636490e89cae076a5438662537180609979fb3943d',source_file
    assert sha256(code_file.read_bytes()).hexdigest()=='ddba2f67267ff9f45e6dee1c9c72d57867bf3e0965f1b98cfc1bd0614e716099',code_file
    line_endings=0
    with TemporaryDirectory() as folder,ZipFile(code_file) as sw,ZipFile(source_file) as source:
        results=args.replay or Path(folder)
        digests=sw.read('INPUT_SHA256SUMS.txt').decode('ascii').splitlines()
        assert len(digests)==8
        for row in digests:
            digest,name=row.split('  ')
            data=sw.read(name) if name.startswith('03a') else (root/name).read_bytes()
            assert sha256(data).hexdigest()==digest,name
        names=[name for name in sw.namelist() if name.endswith(('.csv','.json'))]
        assert len(names)==13
        contents=sw.read('SHA256SUMS.txt').decode('ascii').splitlines()
        digests_by_name={name:dig for dig,name in (line.split('  ') for line in contents)}
        assert len(sw.namelist())==len(contents)+1==len(digests_by_name)+1
        assert set(digests_by_name)==set(sw.namelist())-{'SHA256SUMS.txt'}
        for name,dig in digests_by_name.items():
            assert sha256(sw.read(name)).hexdigest()==dig,name
        print('Source Data v7, Software 4 v6 and all Software 4 member digests verified.')
        for name in names:
            assert name.count('/')==1 and name.split('/')[0] in ('orders','research','policy','paired_comparison','modal_ties')
            assert name.split('/')[1].replace('_','').replace('.','').isalnum()
            target=results/name
            if args.replay is None:
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(sw.read(name))
            if sw.read(name)!=target.read_bytes():
                assert sw.read(name).replace(b'\r\n',b'\n')==target.read_bytes().replace(b'\r\n',b'\n'),name
                line_endings+=1
        which='recomputed files match byte for byte' if args.replay else 'reference files loaded'
        if line_endings:
            which=f'recomputed files match after normalising line endings in {line_endings} file(s)'
        print(f'8 input digests verified. {len(names)} {which}.')
        tiny()
        print('11-record example checked over all 462 allocations of six positives.')
        v,o=audit_orders(root,results)
        print('84 schedules reconstructed from linked records. All D, I, H, C and budget results agree.')
        print('56 paired endpoints in 28 cases independently verified by earliest witness times.')
        verify_modal_ties(root,source,results)
        verify_displays(sw,source,results,v,o)
        print('PASS')


if __name__=='__main__':
    main()
