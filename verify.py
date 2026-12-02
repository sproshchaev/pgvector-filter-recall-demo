"""Check the expected behavior of the controlled corpus."""

import json
from pathlib import Path
import sys


def verify(report):
    k = report["k"]
    rows = {(row["collection"], row["mode"]): row for row in report["rows"]}
    for collection, eligible in {"all": 12000, "common": 10800, "regular": 1080, "rare": 120}.items():
        exact = rows[collection, "exact"]
        if len(exact["ids"]) != k:
            raise ValueError(f"The exact baseline must return k neighbors for {collection}")
        for mode in ("exact", "hnsw", "strict", "strict_limited"):
            row = rows[collection, mode]
            ids = row["ids"]
            hits = len(set(ids).intersection(exact["ids"]))
            if not (
                row["eligible"] == eligible
                and row["returned"] == len(ids) == len(set(ids)) <= k
                and row["exact_hits"] == hits
                and row["recall"] == hits / k
            ):
                raise ValueError(f"Inconsistent results for {collection}/{mode}")

    if rows["all", "hnsw"]["exact_hits"] != k:
        raise ValueError("The unfiltered control must recover all k neighbors")
    if rows["rare", "hnsw"]["returned"] >= k:
        raise ValueError("The rare collection must underfill with iterative scans off")
    if rows["rare", "strict"]["exact_hits"] <= rows["rare", "hnsw"]["exact_hits"]:
        raise ValueError("Iterative scanning must improve recall in the rare collection")


if __name__ == "__main__":
    verify(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    print("Measurement checks passed")
