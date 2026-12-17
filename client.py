import json
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from decimal import Decimal


def http(url, data=None, headers=None):
    try:
        with urlopen(Request(url, data, headers or {}), timeout=180) as r:
            return json.loads(r.read() or b"{}", parse_float=Decimal)
    except HTTPError as e:
        raise RuntimeError(e.read().decode()[:1500]) from e


def sql(statement, codec="ZSTD"):
    headers = {"X-Trino-User": "student", "X-Trino-Catalog": "ice",
               "X-Trino-Schema": "bronze", "X-Trino-Session": "ice.compression_codec="+codec}
    start = time.perf_counter()
    page = http("http://trino:8080/v1/statement", statement.strip().rstrip(";").encode(), headers)
    rows = []
    while True:
        if "error" in page:
            raise RuntimeError(page["error"]["message"], statement)
        rows.extend(page.get("data", []))
        if "nextUri" not in page:
            break
        page = http(page["nextUri"], headers=headers)
    sql.seconds = round(time.perf_counter()-start, 5)
    sql.id = page["id"]
    return rows
