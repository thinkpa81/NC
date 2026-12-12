"""Check all four new output files against the reference CSV files."""
import argparse
from hashlib import file_digest
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--reference", type=Path, required=True)
parser.add_argument("--results", type=Path, required=True)
args = parser.parse_args()
names = ("identification_summary", "transfer_summary", "transfer_openings", "transfer_prefixes")
for name in names:
    filename = name + ".csv"
    with (args.reference / filename).open("rb") as ref, (args.results / filename).open("rb") as actual:
        if file_digest(ref, "sha256").digest() != file_digest(actual, "sha256").digest():
            raise SystemExit("Reference comparison failed: " + filename)
    print("Matched " + filename)
