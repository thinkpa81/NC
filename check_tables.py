"""Recompute the manuscript comparisons from the released, display-level source data."""
import csv
import hashlib
import io
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source_data/03a_NC_Source_Data_261202_v3.zip"


def check(test, context):
    if not test:
        raise ValueError(context)


def rows(z, name):
    with z.open(name + ".csv") as fp:
        return list(csv.DictReader(io.TextIOWrapper(fp, encoding="utf-8-sig")))


def ints(text, separator):
    return tuple(int(v.replace(",", "")) for v in text.split(separator))


def comparisons(z):
    tab = rows(z, "Table_2")
    timings = {}
    for row in tab:
        roster, _, distance, modal, staged = row.values()
        timings[roster] = [ints(x, "→") for x in (distance, modal, staged)]
    early = timings["US FY2022, early"]
    latest = timings["US FY2022, latest"]
    check(early == [(36, 3121), (432, 432), (36, 584)], "early FY2022 comparison")
    delta = tuple(s - d for s, d in zip(latest[2], latest[0]))
    check(delta == (25, -421), "within-edition change in discovery and certification")
    print("FY2022 latest, two-stage minus distance (D, C):", delta)
    annual = {}
    for record in rows(z, "Supplementary_Table_42"):
        year = int(record["FY"])
        annual[year] = tuple(ints(record[k], "/")[2] for k in
                             ("Distance D/I/C", "Mode last D/I/C", "Two-stage D/I/C"))
    annual[2016] = tuple(v[1] for v in timings["US FY2016, June 2017 update"])
    check(set(annual) == set(range(2016, 2027)) - {2022}, "ten comparison years")
    saved = [a - c for a, b, c in annual.values() if a > c]
    check(len(saved) == 5 and min(saved) == 2528 and max(saved) == 2701, "savings")
    check(sum(a == c for a, b, c in annual.values()) == 5, "ties")
    check(all(b < c for a, b, c in annual.values() if a > c), "mode last vs two-stage")
    print("Year, distance C, mode-last C, two-stage C")
    for y in sorted(annual):
        print(y, *annual[y], sep=", ")
    for r in rows(z, "Supplementary_Table_19"):
        amt = Decimal(r["public_investment_eur"])
        change = Decimal(r["paired_rate_pct"]) - Decimal(r["printed_rate_pct"])
        check(amt * change / 100 == Decimal(r["fixed_plan_delta_eur"]), r["region"])
        print("Fixed-investment scenario (EUR):", r["region"], amt * change / 100)


def panels(z):
    pairs = defaultdict(dict)
    for r in rows(z, "Supplementary_Table_14"):
        key = "raw" if r["method"].startswith("raw") else "scaled"
        pairs[r["programme"]][key] = tuple(int(r[k]) for k in
                                          ("dates", "eligible", "flagged", "changed", "captured"))
    check(len(pairs) == 5, "number of panels")
    for name, values in sorted(pairs.items()):
        raw, scaled = values["raw"], values["scaled"]
        check(raw[:-1] == scaled[:-1], name + " matched inspection counts")
        print(name, "changes captured (raw, scaled):", raw[-1], scaled[-1])
    for r in rows(z, "Supplementary_Table_15"):
        scores = {k: Decimal(r[k]) for k in ("brier_rank", "brier_replay", "brier_first", "brier_uniform")}
        print(r["programme"], "lowest Brier score:", min(scores, key=scores.get), "origins:", r["dates"])


def main():
    manifest = (ROOT / "RELEASE_SHA256SUMS.txt").read_text().splitlines()
    sha = next(line.split()[0] for line in manifest if line.split()[1] == SOURCE.name)
    check(hashlib.sha256(SOURCE.read_bytes()).hexdigest() == sha, "Source Data SHA-256")
    with ZipFile(SOURCE) as z:
        check(z.testzip() is None and len(z.namelist()) == 57, "57 source tables")
        for name in z.namelist():
            p = ROOT / "tables" / name
            if p.is_file():
                check(p.read_bytes() == z.read(name), name)
        comparisons(z)
        panels(z)
    print("Display-level checks passed.")


if __name__ == "__main__":
    main()
