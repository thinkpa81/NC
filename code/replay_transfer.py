"""Replay the unchanged three inspection orders on FY2016 and the revised FY2022 screen."""
import argparse
import csv
import hashlib
import io
import importlib
import sys
import unicodedata
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile

import xlrd
from openpyxl import load_workbook

DATA_DIGEST = "7b3abcb62987f88d0aea67a7c6854cb0da731c0fc05d3613f9bafd4f0a706a48"
SOFTWARE_DIGEST = "24f5ab6aee47d3f76c17ee31a69eb7f3498a80952cd8d323ef465a8890d0d3da"
ORDERS = ("distance", "mode_last", "distance10_then_mode_last")


def checked_archive(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Archive checksum mismatch: {path.name}")
    return ZipFile(path)


def csv_in(archive, path, encoding="utf-8-sig"):
    with archive.open(path) as raw:
        return list(csv.DictReader(io.TextIOWrapper(raw, encoding=encoding, newline="")))


def historical_frame(data, issued_file):
    registry = csv_in(data, "uslsa/package/input/census_counties_v2020.csv", "latin-1")
    counties = {r["STATE"] + r["COUNTY"]: r for r in registry
                if r["SUMLEV"] == "050" and r["STATE"] not in {"02", "15", "11", "72"}
                and r["CTYNAME"].lower().endswith((" county", " parish"))}
    with issued_file.open(encoding="utf-8", newline="") as stream:
        names = list(csv.DictReader(stream))
    designated = {r["fips"] for r in names}
    if len(designated) != len(names) or designated - counties.keys():
        raise ValueError("Duplicate or unlinked issued name")
    def canonical(text):
        return "".join(c for c in unicodedata.normalize("NFKD",text).lower() if c.isascii() and c.isalnum())
    aliases = {("SOUTH DAKOTA","Shannon County"): "Oglala Lakota County",
               ("PENNSYLVANIA","Philadelphia County/city"): "Philadelphia County"}
    for r in names:
        unit = counties[r["fips"]]
        printed = r["name_as_listed"]
        matched_name = aliases.get((r["state"],printed),printed)
        if unit["STNAME"].upper() != r["state"] or canonical(unit["CTYNAME"]) != canonical(matched_name):
            raise ValueError(f"State or name mismatch for issued entry {r['fips']}")
    book = xlrd.open_workbook(file_contents=data.read("audit_v12/raw/USDA_ERS_2017.xls"))
    sheet = book.sheet_by_name("Unemployment Med HH Inc")
    header = next(k for k in range(20) if sheet.cell_value(k, 0) == "FIPStxt")
    columns = sheet.row_values(header)
    records = {}
    for i in range(header + 1, sheet.nrows):
        row = sheet.row_values(i)
        fips = row[0]
        if fips not in counties:
            continue
        labour = [row[columns.index(f"Civilian_labor_force_{y}")] for y in (2013, 2014)]
        unemployed = [row[columns.index(f"Unemployed_{y}")] for y in (2013, 2014)]
        if not all(isinstance(n, (float, int)) and int(n) == n for n in labour + unemployed):
            continue
        if min(labour) <= 0 or fips in records:
            raise ValueError(f"Invalid or duplicated county {fips}")
        records[fips] = (Fraction(100 * int(sum(unemployed)), int(sum(labour))), int(fips in designated))
    if set(records) != set(counties):
        raise ValueError(f"Unmatched statistical frame: {sorted(counties.keys() - records.keys())}")
    return records


def verify_latest_workbooks(archive, ledger):
    def workbook(name):
        book = load_workbook(io.BytesIO(archive.read("uslsa/package/input/" + name)), read_only=True, data_only=True)
        try:
            return list(book.active.values)
        finally:
            book.close()
    official = {r[1].strip() for r in workbook("dol_corrected_2022.xlsx") if r[0] == "CN"}
    if len(official) != 508:
        raise ValueError("Unexpected corrected whole-county list")
    estimates = {}
    for year in (2019,2020):
        rows = workbook(f"bls_{year}_edition2026.xlsx")
        estimates[year] = {r[0][2:7]:(r[3].strip(),r[5],r[7]) for r in rows
                           if str(r[0]).startswith("CN") and str(r[4])==str(year)
                           and isinstance(r[5],(int,float)) and isinstance(r[7],(int,float))}
    for code,(score,designation) in ledger.items():
        a, b = (estimates[year][code] for year in (2019,2020))
        if a[0] != b[0] or Fraction(100*int(a[2]+b[2]), int(a[1]+b[1])) != score:
            raise ValueError(f"Rate or name mismatch in county workbooks for {code}")
        if int(a[0] in official) != designation:
            raise ValueError(f"Unmatched designation for {code}")


def independent_check(ledger, paths):
    """Independently compute the binary mismatch maximum on every complete batch."""
    records = sorted(ledger, key=lambda r: int(r["position"]))
    state = defaultdict(lambda: Counter())
    for r in records:
        state[r["group"]][r["source_label"], r["issued_label"]] += 1
    observed = sum(v for tab in state.values() for (a,b),v in tab.items() if a != b)
    by_step = {row["checked"]: row for row in paths}
    seen = set()
    def verify(k):
        maximum = 0
        for tab in state.values():
            s0 = tab[0,0] + tab[0,1]
            s1 = tab[1,0] + tab[1,1]
            t0 = tab[0,0] + tab[1,0]
            t1 = tab[0,1] + tab[1,1]
            maximum += min(s0,t1) + min(s1,t0)
        row = by_step[k]
        if (maximum, observed) != (row["sharp_max_remaining"], row["observed_remaining"]):
            raise ValueError(f"Independent binary bound differs at opening {k}")
        seen.add(k)
    verify(0)
    for batch_end, group in groupby(records, key=lambda r: r["batch_end"]):
        for r in group:
            a, b = r["source_label"], r["issued_label"]
            state[r["group"]][a,b] -= 1
            observed -= int(a != b)
        verify(batch_end)
    if seen != set(by_step):
        raise ValueError("Missing batch endpoint")


def identification(ledger):
    """First complete batch after which every residual target category is forced."""
    slots = defaultdict(Counter)
    for r in ledger:
        slots[r["group"]][int(r["issued_label"])] += 1
    mixed = {g for g, counts in slots.items() if len(counts) > 1}
    if not mixed:
        return 0
    for end, rows in groupby(ledger, key=lambda r: int(r["batch_end"])):
        for r in rows:
            g, t = r["group"], int(r["issued_label"])
            slots[g][t] -= 1
            if slots[g][t] == 0:
                del slots[g][t]
                if len(slots[g]) < 2:
                    mixed.discard(g)
        if not mixed:
            return end
    raise ValueError("Nonempty slots after the last opening")


def confirm_schedule(inputs, ledger, order):
    """Build the fixed priority keys from source information, independently of outcomes."""
    cutoff = sorted(r.distance for r in inputs)[(len(inputs)-1)//10]
    kept = {r.code for r in inputs if order == "distance10_then_mode_last" and r.distance <= cutoff}
    counts = defaultdict(Counter)
    for r in inputs:
        if r.code not in kept:
            counts[r.group][r.label] += 1
    modes = {g: min(count, key=lambda k: (-count[k],k)) for g,count in counts.items()}
    def key(r):
        if r.code in kept or order == "distance":
            return (0, r.distance)
        return (1 + int(r.label == modes[r.group]), r.distance)
    sorted_rows = sorted(inputs, key=lambda r:(key(r), r.code))
    start = 0
    for _, batch in groupby(sorted_rows,key=key):
        codes = [r.code for r in batch]
        end = start + len(codes)
        if [r["code"] for r in ledger[start:end]] != codes or any(r["batch_end"] != end for r in ledger[start:end]):
            raise ValueError(f"Source-only order or tied-batch mismatch at {end}")
        start = end


def analyse(args):
    with checked_archive(args.software, SOFTWARE_DIGEST) as archive:
        if "revision_261119_v1/audit_priorities.py" not in archive.namelist():
            raise ValueError("Missing archived priority implementation")
    sys.path.insert(0, str(args.software.resolve()) + "/revision_261119_v1")
    try:
        module = importlib.import_module("audit_priorities")
    finally:
        sys.path.pop(0)
    with checked_archive(args.data, DATA_DIGEST) as data:
        history = historical_frame(data, args.issued)
        original_ledgers = csv_in(data, "published_results/revision_261119_v1/opening_ledger.csv")
        original_summaries = csv_in(data, "published_results/revision_261119_v1/priority_summary.csv")
        revised = csv_in(data, "published_results/revision_261118_v4/primary/us_county_audit_ledger.csv")
        latest = {r["code"]: (Fraction(100 * int(r["source_numerator"]), int(r["source_denominator"])), int(r["issued_label"]))
                  for r in revised if r["comparison"] == "US_latest_to_issued"}
        verify_latest_workbooks(data, latest)
    if len(latest) != 3132 or sum(t for s,t in latest.values()) != 438:
        raise ValueError("Latest FY2022 target frame differs from the archived roster")
    # FY2016 uses the printed rounded cutoff. Exact comparison is reported as a sensitivity.
    configs = [("FY2016_rounded", history, Fraction("8.18"), True),
               ("FY2016_unrounded", history, Fraction("8.18"), False),
               ("FY2016_without_Imperial", {c:v for c,v in history.items() if c != "06025"}, Fraction("8.18"), True),
               ("FY2022_latest", latest, Fraction("7.03"), False)]
    summaries, paths, records = [], [], []
    for key, source, threshold, round_source in configs:
        inputs, target = [], {}
        for code, (rate, issued) in sorted(source.items()):
            classification_rate = Fraction((rate*100 + Fraction(1,2))//1, 100) if round_source else rate
            inputs.append(module.SourceRecord(code, code[:2], int(classification_rate >= threshold), abs(rate-threshold)))
            target[code] = issued
        prefix_distance = sorted(r.distance for r in inputs)[(len(inputs)-1)//10]
        near = [r for r in inputs if r.distance <= prefix_distance]
        for order in ORDERS:
            summary, stages, ledger = module.audit(key, inputs, target, order)
            confirm_schedule(inputs, ledger, order)
            independent_check(ledger, stages)
            summary["identified"] = identification(ledger)
            if summary["certification"] != max(summary["last_discovery"], summary["identified"]):
                raise ValueError("Agreement certificate and roster identification are inconsistent")
            summary.update(issued_positive=sum(target.values()), first_tenth_n=len(near),
                           first_tenth_discrepancies=sum(r.label != target[r.code] for r in near))
            summaries.append(summary)
            paths.extend(stages)
            records.extend(ledger)
    for s in summaries:
        base = next(r for r in summaries if r["roster"]==s["roster"] and r["priority"]=="distance")
        s["certification_saved_vs_distance"] = base["certification"] - s["certification"]
        s["discovery_delay_vs_distance"] = s["last_discovery"] - base["last_discovery"]
    args.out.mkdir(parents=True, exist_ok=True)
    milestones = []
    for s in original_summaries:
        listed = [r for r in original_ledgers if (r["roster"],r["priority"]) == (s["roster"],s["priority"])]
        s["identified"] = identification(listed)
    for s in original_summaries + summaries:
        if int(s["certification"]) != max(int(s["last_discovery"]), int(s["identified"])):
            raise ValueError("Stopping identity failed")
        milestones.append({col: s[col] for col in ("roster","priority","places","observed_discrepancies","last_discovery","identified","certification")})
    module.save_csv(args.out / "identification_summary.csv", milestones)
    for name, rows in [("transfer_summary",summaries), ("transfer_prefixes",paths), ("transfer_openings",records)]:
        module.save_csv(args.out / f"{name}.csv", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="Original Supplementary Data 1 ZIP")
    parser.add_argument("--software", type=Path, required=True, help="Original Supplementary Software 1 ZIP")
    parser.add_argument("--issued", type=Path, default=Path(__file__).with_name("fy2016_issued_counties.csv"))
    parser.add_argument("--out", type=Path, required=True)
    analyse(parser.parse_args())
