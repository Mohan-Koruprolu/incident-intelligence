"""Public Loghub smoke evaluation: real logs without paired metric/causal labels."""
import argparse
import hashlib
import json
import statistics
import tempfile
import time
from pathlib import Path
from engine import investigate

def evaluate(path):
    raw=path.read_bytes()
    lines=[line for line in raw.decode("utf-8",errors="replace").splitlines() if line.strip()]
    if not lines:
        raise ValueError("empty dataset")
    windows=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(0,len(lines),100):
            batch=lines[i:i+100]
            event={"service":"loghub-sample","metrics":{},"logs":[
              {"id":str(i+j),"message":line[:4000]} for j,line in enumerate(batch)]}
            started=time.perf_counter()
            report=investigate(event,Path(tmp)/"memory.db")
            windows.append({"status":report["status"],"candidates":len(report["candidates"]),
                            "elapsed_ms":(time.perf_counter()-started)*1000})
    return {"source":"Loghub sample, Jieming Zhu et al., ISSRE 2023",
            "sha256":hashlib.sha256(raw).hexdigest(),"lines":len(lines),"windows":len(windows),
            "abstentions":sum(x["status"]=="abstain" for x in windows),
            "median_ms":round(statistics.median(x["elapsed_ms"] for x in windows),3),
            "notes":"No matched metrics or causal labels: abstention check only. This is not real-world RCA accuracy."}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("logfile",type=Path)
    args=p.parse_args()
    report=evaluate(args.logfile)
    print(json.dumps(report,indent=2))
    if report["abstentions"]!=report["windows"]:
        raise SystemExit(1)
