"""SentinelAI: independent evidence agents, ranked hypotheses and abstention."""
import argparse
import json
import math
import sqlite3
import time
from contextlib import closing
from pathlib import Path

RULES = {
 "memory_leak": ("memory_pct", 85, "oom", "inspect heap growth and restart policy"),
 "cpu_saturation": ("cpu_pct", 90, "cpu throttled", "profile hot processes and quotas"),
 "database_bottleneck": ("db_latency_ms", 500, "connection pool exhausted", "inspect slow queries and pool sizing"),
 "disk_exhaustion": ("disk_pct", 95, "no space left", "inspect filesystem utilization and retention"),
 "network_failure": ("packet_loss_pct", 10, "connection timeout", "check routing and upstream reachability"),
 "deployment_regression": ("error_pct", 10, "new release", "compare deployment diff and rollback criteria"),
}
def fixture(cause=None, variant=0):
    metrics = {r[0]: 0 for r in RULES.values()}
    metrics.update({"memory_pct":45,"cpu_pct":30,"disk_pct":40,"db_latency_ms":45})
    logs = [{"id":"l0","message":"service request started"}]
    if cause:
        metric, threshold, phrase, _ = RULES[cause]
        metrics[metric] = threshold + 5 + variant
        logs.append({"id":"l1","message":f"api: {phrase}; request failed"})
    return {"service":"checkout","metrics":metrics,"logs":logs}

def metric_agent(event):
    out = {}
    for cause,(name,threshold,_,_) in RULES.items():
        value = event["metrics"].get(name)
        if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>=threshold:
            out[cause] = {"id":"metric:"+name,"detail":f"{value} >= {threshold}"}
    return out

def log_agent(event):
    out = {}
    for cause,(_,_,phrase,_) in RULES.items():
        for log in event["logs"]:
            if phrase in log["message"].lower():
                out[cause] = {"id":"log:"+log["id"],"detail":log["message"]}
                break
    return out

def memory_agent(path,service):
    if not Path(path).exists():
        return {}
    with closing(sqlite3.connect(path)) as db:
        rows = db.execute("SELECT cause,count(*) FROM confirmed WHERE service=? GROUP BY cause",
                          (service,)).fetchall()
    return dict(rows)

def confirm(path,service,cause):
    if cause not in RULES:
        raise ValueError("Only known hypotheses can be confirmed")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS confirmed(service TEXT,cause TEXT,at REAL)")
        db.execute("INSERT INTO confirmed VALUES(?,?,?)",(service,cause,time.time()))

def validate(event):
    if not isinstance(event,dict) or not isinstance(event.get("service"),str):
        raise ValueError("service is required")
    if not isinstance(event.get("metrics"),dict) or not isinstance(event.get("logs"),list):
        raise ValueError("metrics object and logs array required")
    if len(event["logs"])>1000:
        raise ValueError("max 1000 log entries")
    for log in event["logs"]:
        if not isinstance(log,dict) or not isinstance(log.get("id"),str) or not isinstance(log.get("message"),str):
            raise ValueError("each log requires string id and message")

def investigate(event, memory_path="memory.sqlite3"):
    validate(event)
    started = time.perf_counter()
    metrics,logs = metric_agent(event),log_agent(event)
    history = memory_agent(memory_path,event["service"])
    candidates = []
    for cause,(_,_,_,remediation) in RULES.items():
        evidence = [agent[cause] for agent in (metrics,logs) if cause in agent]
        if evidence:
            candidates.append({"cause":cause,"support":len(evidence),
                               "prior_confirmations":history.get(cause,0),
                               "evidence":evidence,"suggested_action":remediation})
    candidates.sort(key=lambda r:(-r["support"],-r["prior_confirmations"],r["cause"]))
    unique = candidates and (len(candidates)==1 or candidates[0]["support"]>candidates[1]["support"])
    top = candidates[0]["cause"] if unique and candidates[0]["support"]==2 else None
    return {"service":event["service"],"status":"hypothesis" if top else "abstain",
            "top_cause":top,"candidates":candidates,"approval_required":True,
            "warning":"Correlation is not causation. No remediation is executed.",
            "elapsed_ms":round((time.perf_counter()-started)*1000,3)}

def baseline(event):
    """Single metrics-only agent; ties abstain."""
    found = metric_agent(event)
    return next(iter(found)) if len(found)==1 else None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario",choices=list(RULES)+["healthy"],default="database_bottleneck")
    parser.add_argument("--event",help="JSON telemetry input")
    parser.add_argument("--memory",default="memory.sqlite3")
    parser.add_argument("--confirm",choices=list(RULES),help="record human-confirmed cause")
    args = parser.parse_args()
    event = json.loads(Path(args.event).read_text()) if args.event else fixture(None if args.scenario=="healthy" else args.scenario)
    validate(event)
    if args.confirm:
        confirm(args.memory,event["service"],args.confirm)
    print(json.dumps(investigate(event,args.memory),indent=2))
if __name__=="__main__":
    main()
