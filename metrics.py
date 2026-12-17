"""Check row counts and reproduce the report without rerunning the cluster."""
from statistics import median
import csv
import json
from decimal import Decimal
from pathlib import Path

root = Path("evidence")
runs = json.loads((root/"runs.json").read_text())
assert len(runs) == 6
for run in runs:
    assert [t["rows"] for t in run["tables"].values()] == [150000,1500000,6001215,25]
    assert sum(t["bytes"] for t in run["tables"].values()) == run["bytes"]

values = []
for codec in ("GZIP","ZSTD"):
    subset = [r for r in runs if r["codec"] == codec]
    scans = [s for r in subset for _,s in r["scans"]]
    writes = [r["write"] for r in subset]
    assert len(scans)==9 and len(writes)==3
    row = [median(r["bytes"] for r in subset)/1e6, median(writes), median(scans)]
    values.append(row)
    print(codec, "MB/write/Q10", row, "writes", writes, "Q10 range", min(scans), max(scans))
print("Reduction, %", [round((1-b/a)*100,2) for a,b in zip(*values)])
checks = json.loads((root/"checks.json").read_text())
with (root/"gold.csv").open(newline="") as file:
    rows = list(csv.DictReader(file))
total = sum(Decimal(r["revenue"]) for r in rows)
assert total==Decimal(checks["top20"]) and len({r["custkey"] for r in rows})==20
assert checks["summary"][4]==0 and checks["counts"]==[20,19,20]
print("Top 20 share, %", total*100/Decimal(checks["summary"][3]))
