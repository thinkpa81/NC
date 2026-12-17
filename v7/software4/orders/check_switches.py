"""Summarise all archived tied-prefix schedules. Python 3.10+, standard library.
    python check_switches.py /path/to/zip_directory ./output
This is a retrospective comparison, not a rule for selecting a switch.
"""
import argparse
import csv
import io
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile


def main(folder, out):
    path, = folder.glob('*Supplementary_Data_3*.zip')
    data = defaultdict(list)
    with ZipFile(path) as z, z.open('reference/stopping/switch_sweep.csv') as f:
        for r in csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig',newline='')):
            s = {k:int(v) for k,v in r.items() if k != 'roster'}
            assert s['C'] == max(s['D'],s['H']) == max(s['D'],s['I'])
            data[r['roster']].append(s)
    summary = []
    for case, rows in data.items():
        rows.sort(key=lambda r:r['distance_prefix'])
        starts = [r['distance_prefix'] for r in rows]
        assert len(set(starts)) == len(starts)
        n = rows[0]['places']
        assert starts[0] == 0 and starts[-1] == n
        default = next(r for r in rows if 10*r['distance_prefix'] >= n)
        dmin = min(r['D'] for r in rows)
        cmin = min(r['C'] for r in rows)
        joint = [r['distance_prefix'] for r in rows if r['D']==dmin and r['C']==cmin]
        summary.append(dict(case=case,places=n,schedules=len(rows),
            min_D=dmin,min_C=cmin,joint_min_schedules=len(joint),
            first_joint_prefix=min(joint,default=''),last_joint_prefix=max(joint,default=''),
            default_prefix=default['distance_prefix'],default_D=default['D'],default_C=default['C'],
            mode_last_D=rows[0]['D'],mode_last_C=rows[0]['C'],
            distance_D=rows[-1]['D'],distance_C=rows[-1]['C']))
    out.mkdir(parents=True,exist_ok=True)
    with (out/'switch_minima.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=summary[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(summary)
    print(sum(len(v) for v in data.values()),'archived switch schedules summarised.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('out',type=Path,nargs='?',default=Path('.'))
    a=p.parse_args()
    main(a.folder,a.out)
