import polars as pl
from client import sql

def read(name):
    layer, table = name.split(".")
    paths = [r[0] for r in sql(f'SELECT file_path FROM {layer}."{table}$files"')]
    return pl.scan_parquet(paths,storage_options={
        "aws_access_key_id":"labadmin","aws_secret_access_key":"localexample",
        "aws_region":"us-east-1","aws_endpoint_url":"http://minio:9000",
        "aws_allow_http":"true"})

def bronze(table):
    frame = read("bronze." + table)
    print(table, frame.select(pl.len()).collect().item())
    return frame

l = bronze("lineitem").filter(pl.col("returnflag") == "R")
o = bronze("orders").filter(pl.col("orderdate").is_between(
    pl.date(1993, 10, 1), pl.date(1994, 1, 1), closed="left"))
c = bronze("customer")
n = bronze("nation").rename({"name":"nation"})
# Multiply cents by whole discount percentage points to keep 4 decimals.
def scaled(col):
    return (pl.col(col).cast(pl.Float64)*100).round().cast(pl.Int64)

top = (l.join(o, on="orderkey").join(c, on="custkey").join(n, on="nationkey")
       .group_by("custkey","name","nation")
       .agg((scaled("extendedprice")*(100-scaled("discount"))).sum().alias("units"))
       .sort(["units","custkey"], descending=[True,False]).head(20).collect())
gold = read("gold.top20").sort(["revenue","custkey"],descending=[True,False]).collect()
from decimal import Decimal
assert top.rows() == [(r["custkey"],r["name"],r["nation"],int(Decimal(r["revenue"])*10000))
                      for r in gold.iter_rows(named=True)]
print(top.head(5))
print("Verified 20 customers, names, nations and revenues against Gold.")
