import json
from statistics import median
from pathlib import Path

runs = json.loads(Path("results/runs.json").read_text())
for codec in ("GZIP", "ZSTD"):
    rows = [r for r in runs if r[0] == codec]
    seconds = [x for r in rows for x in r[3]]
    assert len(rows) == 3 and len(seconds) == 9
    print(codec, "MB", median(r[2] for r in rows)/1e6,
          "write seconds", median(r[1] for r in rows),
          "Q10 seconds", median(seconds), "range", min(seconds), max(seconds))
