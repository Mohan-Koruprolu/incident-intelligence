"""Pairwise clustering metrics against independently labeled synthetic events."""
import argparse
import json
from itertools import combinations
from correlate import correlate

def evaluate(events,window=60):
    if len(events)>2000:
        raise ValueError("evaluation is quadratic; maximum 2000 events")
    if len({e["id"] for e in events})!=len(events):
        raise ValueError("unique event IDs required")
    predicted={e["id"]:i for i,g in enumerate(correlate(events,window)) for e in g["events"]}
    tp=fp=fn=0
    for a,b in combinations(events,2):
        actual=a["incident_id"]==b["incident_id"]
        same=predicted[a["id"]]==predicted[b["id"]]
        tp+=actual and same
        fp+=not actual and same
        fn+=actual and not same
    precision=tp/(tp+fp) if tp+fp else None
    recall=tp/(tp+fn) if tp+fn else None
    return {"tp":tp,"fp":fp,"fn":fn,"precision":precision,"recall":recall}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("events")
    p.add_argument("--window",type=int,default=60)
    args=p.parse_args()
    with open(args.events) as f:
        print(json.dumps(evaluate(json.load(f),args.window),indent=2))
