from client import http, sql, json, time

base = "http://lakekeeper:8181/management/v1/"
def post(path, body):
    return http(base+path, json.dumps(body).encode(), {"Content-Type":"application/json"})

for _ in range(90):
    try:
        http("http://minio:9000/minio/health/ready")
        info = http(base+"info")
        break
    except Exception:
        time.sleep(2)
else:
    raise RuntimeError("Lakekeeper unavailable")
if not info["bootstrapped"]:
    post("bootstrap", {"accept-terms-of-use":True})
if not any(w.get("name",w.get("warehouse-name")) == "lab" for w in http(base+"warehouse")["warehouses"]):
    post("warehouse", {"warehouse-name":"lab", "storage-profile":{
        "type":"s3", "bucket":"q10data", "region":"us-east-1",
        "endpoint":"http://minio:9000", "path-style-access":True, "sts-enabled":False},
        "storage-credential":{"type":"s3", "credential-type":"access-key",
        "aws-access-key-id":"labadmin", "aws-secret-access-key":"localexample"}})
for i in range(90):
    try:
        print(sql("SHOW SCHEMAS FROM ice"))
        break
    except Exception:
        if i == 89:
            raise
        time.sleep(2)
print(sql("SHOW SESSION LIKE 'ice.compression_codec'"))
print(sql("SELECT extendedprice,discount FROM tpch.sf1.lineitem LIMIT 1"))
