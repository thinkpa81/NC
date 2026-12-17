"""Check the Spanish financing sensitivities and US state-shift minima.

Run: python check_policy.py /path/to/03_NC_Supplementary_Data_1_Part_B_261213.zip
An input directory containing the archive also works. Output is policy_checks.json
in the current directory unless --output is supplied. Requires lxml and openpyxl.
No network access or execution of software from the archive is needed.

The inputs are the ministry transcriptions, the archived Gazette and INE
directories, the regional scores and the county and state stage inputs.
The calculations do not use administrative payment records or model selection.
"""
import argparse
import csv
import io
import json
import re
import unicodedata
from collections import defaultdict
from decimal import Decimal as D
from fractions import Fraction as F
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile

import openpyxl
from lxml import html


def rows(z, path, delimiter=','):
    return list(csv.DictReader(io.StringIO(z.read(path).decode('utf-8-sig')), delimiter=delimiter))


def table(z, path, idx=0):
    source = html.fromstring(z.read(path)).xpath('//table')[idx]
    for tr in source.xpath('.//tr'):
        yield [' '.join(td.text_content().split()) for td in tr.xpath('./td|./th')]


def number(value):
    return D(value.rstrip(' €%').replace('.', '').replace(',', '.'))


def alias(name):
    return ' '.join(re.findall('[a-z0-9]+', unicodedata.normalize('NFKD', name.casefold())))


def spain(z):
    # The EDIL transcriptions represent two copies of a single decision.
    eu = rows(z, 'published_results/policy/outputs/eu_regions.csv')
    es = {r['code_nuts2016']: r for r in eu if r['member_state'] == 'ES'}
    legal = {k: int(v['official_category']) for k, v in es.items()}
    revised = {}
    for k, v in es.items():
        x = D(v['revised_gdp_index'])
        revised[k] = 1 if x < 75 else (2 if x <= 100 else 3)
        assert revised[k] == D(v['revised_category']) and x not in (75, 100)
    changed = {k for k in es if legal[k] != revised[k]}
    assert len(es) == 19 and changed == {'ES24', 'ES53', 'ES70'}
    plans = rows(z, 'revision_v2/raw/edil_ministry.tsv', '\t')
    assert plans == rows(z, 'revision_v2/raw/edil_municipal_mirror.tsv', '\t')
    assert len(plans) == len(set(p['dossier'] for p in plans)) == 5
    assert all(p['status'] == 'Seleccionado' for p in plans)
    result = {}
    paired_rates = {p['region_code']: number(p['rate_printed']) / 100 for p in plans}
    assert paired_rates == {'ES24': D('.4'), 'ES53': D('.6')}
    for k, other in [('ES24', 'ES53'), ('ES53', 'ES24')]:
        assert revised[k] == legal[other]
        group = [p for p in plans if p['region_code'] == k]
        r, alt = paired_rates[k], paired_rates[other]
        assert all(number(p['rate_printed']) == r * 100 for p in group)
        costs = [number(p['public_investment_printed']) for p in group]
        published = [number(p['scheduled_erdf_printed']) for p in group]
        rounding = max(abs(a - r * b) for a, b in zip(published, costs))
        assert rounding <= D('.20')
        delta = (alt - r) * sum(costs)
        result[k] = dict(plans=len(group), scheduled_eur=f'{sum(published):.2f}',
                         public_investment_eur=f'{sum(costs):.2f}', published_rate=str(r),
                         exchanged_rate=str(alt), max_plan_rounding_eur=f'{rounding:.2f}',
                         fixed_investment_change_eur=f'{delta:.2f}')
    assert [result[k]['fixed_investment_change_eur'] for k in ('ES24', 'ES53')] == ['6907429.80', '-4990200.00']

    # The separate 2024 training call used the 2023 Gazette's category schedule.
    categories = {'Más desarrolladas': 3, 'Transición': 2, 'Menos desarrolladas': 1}
    rates = {}
    for description, pct in list(table(z, 'decision/raw/efeso_order_2023.html', 1))[1:]:
        rates[categories[description.split(':')[0]]] = D(pct) / 100
    assert rates == {3: D('.4'), 2: D('.6'), 1: D('.85')}
    # INE autonomous-community codes 01 to 19, in order.
    nuts = 'ES61 ES24 ES12 ES53 ES70 ES13 ES41 ES42 ES51 ES52 ES43 ES11 ES30 ES62 ES22 ES21 ES23 ES63 ES64'.split()
    lookup = defaultdict(set)
    provinces = {}
    for row in table(z, 'designation/raw/ine_provinces_to_regions.html'):
        if len(row) == 4 and row[0].isdigit():
            key = nuts[int(row[0]) - 1]
            provinces[row[2]] = key
            for name in row[3].split('/'):
                lookup['province', alias(name)].add(key)
    xls = openpyxl.load_workbook(io.BytesIO(z.read('designation/raw/ine_municipalities_2024.xlsx')), read_only=True)
    assert len(provinces) == 52 and set(xls.sheetnames) == set(provinces)
    for sheet in xls:
        for code, _, _, place in sheet.iter_rows(min_row=4, values_only=True):
            if str(code).isdigit():
                assert code == sheet.title
                for name in place.split('/'):
                    lookup['city', alias(name)].add(provinces[code])
    xls.close()
    # Public agencies whose authority is embedded in a longer name.
    named = {31: 'Fuenlabrada', 163: 'Getafe', 182: 'Alicante', 65: 'Jaén',
             25: 'Málaga', 17: 'Cádiz', 98: 'Ciudad Real'}
    awards = {}
    category = None
    for row in table(z, 'decision/raw/efeso_awards_2024.html', 2):
        if len(row) == 1:
            category = categories[row[0].rstrip('.')]
        if not row or not row[0].isdigit():
            continue
        project, beneficiary = int(row[0]), row[1].rstrip('.')
        assert project not in awards
        if beneficiary == 'Comunidad de Madrid':
            region = 'ES30'
        else:
            province = beneficiary.startswith('Diputación Provincial de ') or project == 17
            name = named.get(project, beneficiary.removeprefix('Diputación Provincial de ').removeprefix('Ayuntamiento de '))
            assert alias(name) in alias(beneficiary)
            # The Gazette category distinguishes Torrent in Valencia from Torrent in Girona.
            candidates = lookup['province' if province else 'city', alias(name)]
            region, = (code for code in candidates if legal[code] == category)
        grant, cost = number(row[3]), number(row[5])
        assert legal[region] == category and abs(grant - cost * rates[category]) <= D('.01')
        awards[project] = region, grant, cost * (rates[revised[region]] - rates[category])
    total = sum(g for _, g, _ in awards.values())
    exposed = sum(k in changed for k, _, _ in awards.values())
    shift = sum(d for _, _, d in awards.values())
    assert len(awards) == 45 and total == D('133501325.55') and exposed == 0 and shift == 0
    return dict(EDIL_2026=result, EFESO_2024=dict(awards=len(awards), awards_eur=str(total),
                regions_with_rate_changes=sorted(changed), awards_in_those_regions=exposed,
                fixed_awards_and_costs_funding_change_eur=f'{shift:.2f}'))


def minimum(scores):
    # Start with all positive predictions. Move the cut past one score block at a time.
    loss = sum(not target for _, target in scores)
    best = loss
    for _, block in groupby(sorted(scores), key=lambda x: x[0]):
        loss += sum(1 if target else -1 for _, target in block)
        best = min(best, loss)
    return best


def usa(z):
    base = 'published_results/audit_v13/results/'
    cases = {('first', 'primary'): ('early', 'next'), ('whole', 'primary'): ('early', 'terminal'),
             ('first', 'common'): ('early', 'next'), ('pre', 'common'): ('next', 'feb'),
             ('benchmark', 'common'): ('feb', 'aug'), ('post', 'common'): ('aug', 'terminal')}
    cutoffs = {'2018': F('6.1453'), '2019': F(6), '2020': F(6), '2021': F(6), '2022': F('7.03')}
    county = defaultdict(dict)
    for r in rows(z, base + 'county_stage_inputs.csv'):
        assert r['fips'] not in county[r['fy']]
        county[r['fy']][r['fips']] = r
    pairs = defaultdict(list)
    for r in rows(z, base + 'stage_certificates.csv'):
        pairs[r['fy'], r['interval'], r['frame'], r['state']].append((r['later_positive'], r['later_negative']))
    state = {(r['edition'], r['reference_year'], r['state']): (int(r['unemployed']), int(r['labour_force']))
             for r in rows(z, base + 'state_published_inputs.csv')}
    out = []
    for r in rows(z, base + 'stage_results.csv'):
        fy, interval, frame = r['fy'], r['interval'], r['frame']
        if (interval, frame) not in cases:
            continue
        a, b = cases[interval, frame]
        t = cutoffs[fy]
        assert t == F(r['cutoff'])
        data = defaultdict(dict)
        for fips, c in county[fy].items():
            if frame == 'common' and c['common'] != '1':
                continue
            x, y = [F(100 * int(c[s + '_u']), int(c[s + '_lf'])) for s in (a, b)]
            data[fips[:2]][fips] = x, y >= t
        initial = fixed = new = n = least = 0
        for st, group in data.items():
            def rate(date):
                numer = denom = 0
                for year in (int(fy) - 3, int(fy) - 2):
                    edition = date if date != 'terminal' else ('2025-04-18' if year <= 2015 else '2026-05-19')
                    u, lf = state[edition, str(year), st]
                    numer += u
                    denom += lf
                return F(100 * numer, denom)
            delta = rate(r['end']) - rate(r['start'])
            n += len(group)
            for x, target in group.values():
                before = (x >= t) != target
                after = (x + delta >= t) != target
                initial += before
                fixed += before and not after
                new += after and not before
            opt = minimum(group.values())
            certificate = pairs[fy, interval, frame, st]
            seen = set()
            for pos, neg in certificate:
                assert pos not in seen and neg not in seen
                assert group[pos][1] and not group[neg][1] and group[pos][0] <= group[neg][0]
                seen.update([pos, neg])
            # A feasible cut and disjoint conflicting pairs give matching upper and lower bounds.
            assert len(certificate) == opt
            least += opt
        totals = dict(counties=n, states=len(data), initial=initial, published_fixed=fixed, published_new=new,
                      published_remaining=initial-fixed+new, minimum=least)
        assert all(value == int(r[k]) for k, value in totals.items())
        out.append(dict(fy=int(fy), frame=frame, interval=interval, **totals))
    assert len(out) == 30
    assert [s['minimum'] for s in out if s['interval'] == 'benchmark'] == [66, 128, 73, 49, 82]
    assert [s['minimum'] for s in out if s['interval'] == 'whole'] == [70, 131, 74, 48, 81]
    return out


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled. Run Python without -O.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, help='Part B ZIP file or its containing folder')
    parser.add_argument('--output', type=Path, default=Path('policy_checks.json'))
    args = parser.parse_args()
    archive = args.archive
    if archive.is_dir():
        archive, = archive.glob('*Supplementary_Data_1_Part_B*.zip')
    with ZipFile(archive) as source:
        results = dict(Spain=spain(source), US_county_screens=usa(source))
    args.output.write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')
    print('Spain and all 30 US screen comparisons verified.')
