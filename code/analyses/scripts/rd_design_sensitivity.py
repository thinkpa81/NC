"""Compare reconstructed and decision-era bandwidth membership in 2021–2027.

The side contrast is a descriptive difference in issued-category proportions.
No model, payment variable or economic outcome enters this calculation.
"""
import argparse
import csv
from fractions import Fraction
from pathlib import Path


def summarize(rows, cutoff, width):
    category = 1 if cutoff == 75 else 3
    official = {r["code"] for r in rows if int(r["issued_category"]) == category}
    old = {r["code"]: Fraction(r["historical_score_exact"]) for r in rows}
    new = {r["code"]: Fraction(r["feb2026_score_exact"]) for r in rows}
    in_old = {code for code, x in old.items() if abs(x - cutoff) <= width}
    in_new = {code for code, x in new.items() if abs(x - cutoff) <= width}
    by_reconstructed = {r["code"] for r in rows if int(r["category_feb2026"]) == category}
    discordant = official ^ by_reconstructed
    result = []
    for vintage, score, band in (("july_2019", old, in_old), ("february_2026", new, in_new)):
        # The issued EU categories are less developed below 75 and
        # more developed above 100. Equality belongs to transition.
        qualifies = {code for code, x in score.items() if (x < 75 if cutoff == 75 else x > 100)}
        side = band & qualifies
        opposite = band - qualifies
        if vintage == "july_2019":
            assert official == qualifies
        else:
            assert by_reconstructed == qualifies
        gap = ""
        if side and opposite:
            gap = float(Fraction(len(side & official), len(side)) -
                        Fraction(len(opposite & official), len(opposite)))
        result.append(dict(boundary=cutoff, half_width=float(width), band_and_side_score=vintage,
                           n_band=len(band), n_in_both_vintage_bands=len(in_new & in_old),
                           n_exited_old_band=len(in_old - in_new), n_entered_new_band=len(in_new - in_old),
                           n_issued_vs_feb2026_binary_disagreements=len(band & discordant),
                           n_on_qualifying_side=len(side),
                           n_issued_qualifying_on_qualifying_side=len(side & official),
                           n_on_opposite_side=len(opposite),
                           n_issued_qualifying_on_opposite_side=len(opposite & official),
                           issued_proportion_difference_qualifying_minus_opposite=gap,
                           entered_ids="|".join(sorted(in_new - in_old)),
                           exited_ids="|".join(sorted(in_old - in_new))))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--eu", type=Path, required=True, help="eu_policy_exposure_by_id.csv")
    p.add_argument("--out", type=Path, required=True, help="CSV output path")
    args = p.parse_args()
    with args.eu.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    assert len({r["code"] for r in rows}) == len(rows) == 236
    output = []
    for cutoff in (75, 100):
        for width in [1, 2, 3, 4, 5, Fraction(15, 2), 10]:
            output.extend(summarize(rows, cutoff, width))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=output[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)


if __name__ == "__main__":
    main()
