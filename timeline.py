"""Read Trino TIMELINE lines from stdin and retain the measured operations."""
import sys
import re
import csv
import json
from pathlib import Path
from statistics import median

folder = Path("evidence")
events = {}
for line in sys.stdin:
    match = re.search(r"TIMELINE: Query (\w+) :: FINISHED :: (.*)", line)
    if match:
        events[match[1]] = dict(re.findall(r"(\w+) (\d+)ms", match[2]))
rows = []
for r in json.loads((folder/"runs.json").read_text()):
    for table, stats in r["tables"].items():
        rows.append([r["codec"],table,stats["query"]])
    for qid, _ in r["scans"]:
        rows.append([r["codec"],"Q10",qid])
assert len(rows)==42 and all(r[2] in events for r in rows)
keys = ["elapsed","planning","waiting","scheduling","running","finishing"]
with (folder/"timeline.csv").open("w",newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(["codec","operation","query_id"]+[k+"_ms" for k in keys])
    for row in rows:
        writer.writerow(row+[events[row[2]][key] for key in keys])
for codec in ("GZIP","ZSTD"):
    for key in ("elapsed","waiting","running"):
        values = [int(events[i][key]) for c,t,i in rows if c==codec and t=="Q10"]
        print(codec,key,median(values),values)
