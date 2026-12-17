from client import sql, json
from pathlib import Path
import csv
import sys
from statistics import median
from decimal import Decimal

out = Path("evidence")
fields = {
    "customer":"custkey, name, acctbal, nationkey, address, phone, comment",
    "orders":"custkey, orderkey, orderdate",
    "lineitem":"orderkey, linenumber, extendedprice, discount, returnflag",
    "nation":"nationkey, name"
}
def save(name, value):
    (out/name).write_text(json.dumps(value, default=str, indent=2))

def measure(table):
    rows = sql("SELECT count(*) FROM "+table)[0][0]
    schema, name = table.split(".")
    size, files = sql(f'SELECT sum(file_size_in_bytes), count(*) FROM {schema}."{name}$files"')[0]
    return dict(rows=rows, bytes=size, files=files)

def create(table, select, codec="ZSTD"):
    sql("DROP TABLE IF EXISTS "+table)
    sql(f"CREATE TABLE {table} WITH (format='PARQUET') AS "+select, codec)
    return dict(seconds=sql.seconds, query=sql.id, **measure(table))

def read(name):
    return Path(name+".sql").read_text().strip().rstrip(";")

for layer in ("bronze","silver","gold"):
    sql("CREATE SCHEMA IF NOT EXISTS ice."+layer)
q = read("q10")
source = q
for table in fields:
    source = source.replace(" "+table+" ", " tpch.sf1."+table+" ")
reference = sql(source)
assert len(reference)==20
print("Reference", reference[0][:5])
finish_only = "--finish-only" in sys.argv
runs = json.loads((out/"runs.json").read_text()) if finish_only else []
if finish_only:
    assert len(runs)==6 and runs[-1]["codec"]=="ZSTD"
    assert sql(q)==reference
for codec in (() if finish_only else ("GZIP","ZSTD","ZSTD","GZIP","GZIP","ZSTD")):
    tables = {}
    for table, columns in fields.items():
        tables[table] = create("bronze."+table, f"SELECT {columns} FROM tpch.sf1.{table}", codec)
    assert sql(q)==reference
    scans = []
    for _ in range(3):
        assert sql(q)==reference
        scans.append([sql.id,sql.seconds])
    run = dict(codec=codec, tables=tables, scans=scans,
               write=sum(t["seconds"] for t in tables.values()),
               bytes=sum(t["bytes"] for t in tables.values()))
    runs.append(run)
    save("runs.json",runs)
    print(codec,run["write"],run["bytes"],scans)

for codec in ("GZIP","ZSTD"):
    subset = [r for r in runs if r["codec"]==codec]
    times = [s for r in subset for _,s in r["scans"]]
    print(codec,median(r["write"] for r in subset),median(r["bytes"] for r in subset),
          median(times),min(times),max(times))

silver = create("silver.returns",read("silver"))
summary = sql("""SELECT count(*), count(distinct orderkey), count(distinct custkey),
                 sum(returned_value), count(*)-count(distinct row(orderkey,linenumber))
                 FROM silver.returns""")[0]
assert summary[-1]==0
gold = create("gold.top20",read("gold").replace("FROM silver","FROM silver.returns"))
check = "SELECT * FROM gold.top20 ORDER BY revenue DESC,custkey"
assert sql(check)==reference
sql("ALTER TABLE silver.returns ADD COLUMN audit_note varchar")
nulls = sql("SELECT count(*) FROM silver.returns WHERE audit_note IS NULL")[0][0]
assert nulls==summary[0]
sql("ALTER TABLE silver.returns DROP COLUMN audit_note")
snap = sql('SELECT snapshot_id FROM gold."top20$snapshots"')[0][0]
sql(f"DELETE FROM gold.top20 WHERE custkey={reference[0][0]}")
assert sql("SELECT count(*) FROM gold.top20")==[[19]]
assert sql(f"SELECT count(*) FROM gold.top20 FOR VERSION AS OF {snap}")==[[20]]
sql(f"ALTER TABLE gold.top20 EXECUTE rollback_to_snapshot({snap})")
assert sql(check)==reference
with (out/"gold.csv").open("w", newline="") as stream:
    writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
    writer.writerow("custkey name revenue acctbal nation address phone comment".split())
    writer.writerows(reference)
result = dict(silver=silver,gold=gold,summary=summary,top20=sum(Decimal(r[2]) for r in reference),
              nulls=nulls,snapshot=str(snap),counts=[20,19,20],
              history=sql('SELECT made_current_at,cast(snapshot_id as varchar) FROM gold."top20$history" ORDER BY 1'))
save("checks.json",result)
print(result)
