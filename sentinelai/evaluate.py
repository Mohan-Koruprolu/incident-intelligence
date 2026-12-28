"""Synthetic labeled benchmark with conflicting and missing evidence."""
import json
import statistics
import tempfile
from pathlib import Path
from engine import RULES, fixture, investigate, baseline
def evaluate():
    cases=[]
    for cause in RULES:
        for i in range(8):
            cases.append((cause,fixture(cause,i)))
        # A noisy threshold alone does not establish a cause.
        event=fixture(cause)
        event["logs"]=[]
        cases.append((None,event))
    cases.append((None,fixture()))
    event=fixture("cpu_saturation")
    event["metrics"]["memory_pct"]=98
    event["logs"].append({"id":"l2","message":"oom"})
    cases.append((None,event))
    rows=[]
    with tempfile.TemporaryDirectory() as directory:
        db=Path(directory)/"memory.db"
        for expected,event in cases:
            result=investigate(event,db)
            rows.append({"expected":expected,"multi":result["top_cause"],"baseline":baseline(event),
                         "elapsed_ms":result["elapsed_ms"]})
    summary={}
    for method in ("multi","baseline"):
        summary[method]={"accuracy":sum(x[method]==x["expected"] for x in rows)/len(rows),
                         "false_positive_count":sum(x["expected"] is None and x[method] is not None for x in rows),
                         "abstentions":sum(x[method] is None for x in rows)}
    return {"count":len(rows),"summary":summary,"median_multi_ms":statistics.median(x["elapsed_ms"] for x in rows),"cases":rows}
if __name__=="__main__":
    print(json.dumps(evaluate(),indent=2))
