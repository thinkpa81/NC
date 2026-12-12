"""Rebuild the European exposure comparison and the two US contextual statistics."""
import argparse
import csv
import io
import json
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import importlib.util


def read(archive, name):
    return list(csv.DictReader(io.StringIO(archive.read(name).decode("utf-8-sig"))))


def write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def archived_reader(software, directory):
    name = "revision_261118_v4/independent/verify_issued_stopping.py"
    path = directory / "issued_reader.py"
    path.write_bytes(software.read(name))
    spec = importlib.util.spec_from_file_location("issued_reader", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def european_rows(archive, reader):
    legal = reader.legal_eu(archive)
    links = read(archive, "published_results/policy/outputs/eu_regions.csv")
    names = {r["code_nuts2016"]: r["name"] for r in links}
    historical = reader.historical_accounts(archive, legal)
    later = reader.latest_accounts(archive, links)
    assert len(historical) == 240 and len(later) == 236
    assert all(reader.label(historical[code][0]) == category for code, category in legal.items())
    rows = []
    for code in sorted(later):
        score = later[code][0]
        initial = historical[code][0]
        target = legal[code] + 1
        reconstructed = reader.label(score) + 1
        rows.append(dict(code=code, name=names[code], issued_category=target,
                         category_feb2026=reconstructed, historical_score_exact=str(initial),
                         feb2026_score_exact=str(score), historical_score=float(initial),
                         feb2026_score=float(score), category_disagreement=int(target != reconstructed),
                         in_75_band_historical=int(abs(initial-75) <= 5),
                         in_75_band_feb2026=int(abs(score-75) <= 5)))
    return rows


def band_table(rows):
    result = []
    for field in ("historical_score_exact", "feb2026_score_exact"):
        for cutoff, category in ((75, 1), (100, 3)):
            for width in (5, 10):
                selected = [r for r in rows if abs(Fraction(r[field])-cutoff) <= width]
                false_excl = [r["code"] for r in selected if r["issued_category"] == category != r["category_feb2026"]]
                false_incl = [r["code"] for r in selected if r["category_feb2026"] == category != r["issued_category"]]
                result.append(dict(band_defined_on=field.removesuffix("_exact"),boundary=cutoff,
                                   half_width=width,regions=len(selected),false_exclusions=len(false_excl),
                                   false_inclusions=len(false_incl),disagreements=len(false_excl)+len(false_incl),
                                   false_exclusion_ids="|".join(false_excl),false_inclusion_ids="|".join(false_incl)))
    return result


def best_cut(counties, cutoff):
    by_state = defaultdict(list)
    for r in counties:
        if r["common"] != "1":
            continue
        feb_rate = Fraction(100 * int(r["feb_u"]), int(r["feb_lf"]))
        aug_flag = (100 * int(r["aug_u"]) >= cutoff * int(r["aug_lf"]))
        by_state[r["fips"][:2]].append((feb_rate, int(aug_flag)))
    total = 0
    for data in by_state.values():
        # At the lowest possible cut all counties qualify. Shift to every higher
        # threshold in turn, including the cut above all observations. Ties stay intact.
        errors = sum(1-y for _, y in data)
        best = errors
        for _, group in groupby(sorted(data), key=lambda row: row[0]):
            errors += sum(2*y-1 for _,y in group)
            best = min(best, errors)
        total += best
    return total


def us_context(archive):
    county = read(archive, "published_results/revision_261116/results/county_inputs.csv")
    cut = Fraction("7.03")
    discrepancy = [r for r in county if r["interval"]=="whole" and (Fraction(r["early_score_exact"])>=cut) != bool(int(r["target"]))]
    assert len(discrepancy)==133 and sum(int(r["residents_2019"]) for r in discrepancy)==6496792
    inputs = read(archive,"published_results/audit_v13/results/county_stage_inputs.csv")
    stages = read(archive,"published_results/audit_v13/results/stage_results.csv")
    result=[]
    for stage in stages:
        if stage["frame"]!="common" or stage["interval"]!="benchmark":
            continue
        rows=[r for r in inputs if r["fy"]==stage["fy"]]
        n=sum(r["common"]=="1" for r in rows)
        minimum=best_cut(rows,Fraction(stage["cutoff"]))
        assert minimum==int(stage["minimum"]) and n==int(stage["counties"])
        result.append(dict(fiscal_year=stage["fy"],counties=n,states=stage["states"],
                           updated_from=stage["start"],updated_to=stage["end"],minimum_disagreements=minimum))
    return discrepancy, result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--software",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    with ZipFile(args.data) as data, ZipFile(args.software) as software, TemporaryDirectory() as tmp:
        eu=european_rows(data, archived_reader(software,Path(tmp)))
        bands=band_table(eu)
        population,benchmarks=us_context(data)
    write(args.out/"eu_policy_exposure_by_id.csv",eu)
    write(args.out/"eu_boundary_band_checks.csv",bands)
    write(args.out/"us_fy2022_revision_population.csv",population)
    write(args.out/"us_benchmark_minimum_checks.csv",benchmarks)
    flags=[r["code"] for r in eu if r["category_disagreement"]]
    focal=next(b for b in bands if b["band_defined_on"]=="feb2026_score" and b["boundary"]==75 and b["half_width"]==5)
    subset=set((focal["false_exclusion_ids"]+"|"+focal["false_inclusion_ids"]).split("|"))
    assert len(flags)==11 and len(subset)==5 and subset <= set(flags) and focal["regions"]==28
    print("EU",len(eu), len(flags), sorted(subset), "US benchmark minima", [r["minimum_disagreements"] for r in benchmarks])
if __name__=="__main__":
    main()
