"""Group timestamped alerts by service and temporal proximity."""
import argparse, json

def correlate(events, window=60):
    if window < 0:
        raise ValueError("window must be nonnegative")
    groups=[]
    last={}
    for event in sorted(events,key=lambda e:e["timestamp"]):
        service=event["service"]
        previous=last.get(service)
        if previous is None or event["timestamp"]-previous["end"] > window:
            previous={"service":service,"start":event["timestamp"],"end":event["timestamp"],"events":[]}
            groups.append(previous)
            last[service]=previous
        previous["end"]=event["timestamp"]
        previous["events"].append(event)
    return groups

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("input")
    p.add_argument("--window",type=int,default=60)
    a=p.parse_args()
    with open(a.input) as f:
        print(json.dumps(correlate(json.load(f),a.window),indent=2))
