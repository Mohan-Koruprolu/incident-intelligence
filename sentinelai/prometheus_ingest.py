"""Fetch an explicit snapshot of exported Prometheus metrics, not arbitrary model PromQL."""
import argparse
import json
import math
import os
import urllib.parse
import urllib.request
from pathlib import Path

def snapshot(service,queries,logs):
    base=os.environ["PROMETHEUS_URL"].rstrip("/")
    if not base.startswith(("http://","https://")):
        raise ValueError("Invalid configured Prometheus URL")
    values={}
    for metric,query in queries.items():
        url=base+"/api/v1/query?"+urllib.parse.urlencode({"query":query})
        with urllib.request.urlopen(url,timeout=10) as response:
            data=json.load(response)
        result=data["data"]["result"]
        if data["status"]!="success" or len(result)!=1:
            continue
        value=float(result[0]["value"][1])
        if math.isfinite(value):
            values[metric]=value
    return {"service":service,"metrics":values,"logs":logs}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--service",required=True)
    p.add_argument("--queries",type=Path,required=True,help="Operator-authored JSON metric name to PromQL map")
    p.add_argument("--logs",type=Path,required=True,help="JSON list of id/message records")
    args=p.parse_args()
    print(json.dumps(snapshot(args.service,json.loads(args.queries.read_text()),json.loads(args.logs.read_text())),indent=2))
