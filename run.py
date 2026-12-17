from pathlib import Path
from time import perf_counter
import json
import duckdb
import duckdb_extension_tpch
from deltalake import DeltaTable, WriterProperties, write_deltalake
from deltalake.schema import Field
import pyarrow.parquet as pq

root = Path("lake")
out = Path("results")
out.mkdir(exist_ok=True)
db = duckdb.connect(config={"threads": 4, "memory_limit": "2GB"})
sql = db.execute
db.load_extension(str(next(Path(duckdb_extension_tpch.__file__).parent.rglob("*.duckdb_extension"))))
sql("CALL dbgen(sf=1)")
columns = {
    "customer": "custkey name acctbal nationkey address phone comment",
    "orders": "custkey orderkey orderdate",
    "lineitem": "orderkey linenumber extendedprice discount returnflag",
    "nation": "nationkey name"
}
data = {}
for table, fields in columns.items():
    projection = ", ".join(f"{table[0]}_{f} AS {f}" for f in fields.split())
    data[table] = sql(f"SELECT {projection} FROM {table}").to_arrow_table()
    sql(f"DROP TABLE {table}")
    db.register(table, data[table])

def query(name):
    return Path(name + ".sql").read_text()

reference = sql(query("q10")).fetchall()
assert len(reference) == 20
stats = {}
runs = []

def save(name, batch, codec="ZSTD"):
    path = root / name
    start = perf_counter()
    write_deltalake(str(path), batch, mode="overwrite",
                    writer_properties=WriterProperties(compression=codec))
    elapsed = perf_counter() - start
    files = DeltaTable(str(path)).file_uris()
    for file in files:
        meta = pq.ParquetFile(file).metadata
        assert all(meta.row_group(i).column(j).compression == codec
                   for i in range(meta.num_row_groups) for j in range(meta.num_columns))
    count = sql("SELECT count(*) FROM read_parquet(?)", [files]).fetchall()[0][0]
    assert count == batch.num_rows
    stats[name] = [count, sum(Path(f).stat().st_size for f in files), len(files)]
    return elapsed

def attach(name, table):
    db.read_parquet(DeltaTable(str(root / name)).file_uris()).create_view(table, replace=True)

for t in data:
    db.unregister(t)
for i in range(3):
    for codec in (["GZIP", "ZSTD"] if i != 1 else ["ZSTD", "GZIP"]):
        prefix = "bronze/" + codec + "/"
        write = sum(save(prefix+t, batch, codec) for t, batch in data.items())
        for t in data:
            attach(prefix+t, t)
        q = query("q10")
        assert sql(q).fetchall() == reference
        times = []
        for _ in range(3):
            start = perf_counter()
            result = sql(q).fetchall()
            times.append(perf_counter()-start)
            assert result == reference
        runs.append([codec, write, sum(stats[prefix+t][1] for t in data), times])
        print(runs[-1], flush=True)
        (out/"runs.json").write_text(json.dumps(runs, indent=2))

fact = sql(query("silver")).to_arrow_table()
save("silver", fact)
attach("silver", "silver")
assert sql("SELECT count(*) - count(distinct (orderkey,linenumber)) FROM silver").fetchall()[0][0] == 0
save("gold", sql(query("gold")).to_arrow_table())
attach("gold", "gold")
assert sql("SELECT * FROM gold ORDER BY revenue DESC, custkey").fetchall() == reference
sql("COPY (SELECT * FROM gold ORDER BY revenue DESC, custkey) TO 'results/gold.csv' (HEADER)").fetchall()
summary = sql("SELECT count(*), count(distinct orderkey), count(distinct custkey), sum(returned_value) FROM silver").fetchall()[0]
dt = DeltaTable("lake/silver")
v = dt.version()
if "audit_note" not in [f.name for f in dt.schema().fields]:
    dt.alter.add_columns(Field("audit_note", "string", nullable=True))
assert dt.to_pyarrow_table(columns=["audit_note"]).column(0).null_count == fact.num_rows
dt.restore(v)
dt = DeltaTable("lake/gold")
before = dt.version()
dt.delete("custkey = " + str(reference[0][0]))
assert dt.count() == 19
dt.restore(before)
attach("gold", "gold")
assert sql("SELECT * FROM gold ORDER BY revenue DESC, custkey").fetchall() == reference
report = dict(stats=stats, summary=summary, top20=sum(r[2] for r in reference),
              silver_versions=[v,v+1,v+2], nulls=fact.num_rows,
              gold_versions=[before,before+1,dt.version()], counts=[20,19,20])
(out/"checks.json").write_text(json.dumps(report, indent=2, default=str))
print(report)

