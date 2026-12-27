"""Translate exported Prometheus Alertmanager webhook alerts into events."""
import argparse
import datetime
import json
from correlate import correlate

def normalize(payload):
    events=[]
    for alert in payload["alerts"]:
        labels=alert["labels"]
        stamp=alert["startsAt"]
        when=datetime.datetime.fromisoformat(stamp.replace("Z","+00:00"))
        if when.tzinfo is None:
            raise ValueError("timestamp must include timezone")
        events.append({"timestamp":when.timestamp(),"service":labels.get("service","unknown"),
                       "alert":labels.get("alertname","unknown"),
                       "status":alert.get("status","unknown"),
                       "severity":labels.get("severity","unknown")})
    return events

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("webhook_json")
    p.add_argument("--window",type=int,default=60)
    a=p.parse_args()
    with open(a.webhook_json) as f:
        print(json.dumps(correlate(normalize(json.load(f)),a.window),indent=2))
