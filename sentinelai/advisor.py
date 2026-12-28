"""Advisory agent: retrieval and optional local LLM tool selection, never execution."""
import argparse
import json
import os
import re
import urllib.request
from pathlib import Path
from engine import fixture, RULES, investigate

RUNBOOKS = {
 "heap": ("Memory OOM heap growth leak", "Compare memory slope, heap profiles and restart history."),
 "cpu": ("CPU throttling saturation quota", "Compare CPU usage, throttling, load and per-process profiles."),
 "database": ("Database connection pool latency exhausted", "Inspect pool occupancy, slow queries and lock waits."),
 "storage": ("Disk full space filesystem retention", "Check free blocks, inodes and log retention policy."),
 "network": ("Network timeout packet loss routing", "Compare loss, DNS latency and upstream connectivity."),
 "deployment": ("Deployment regression release error", "Compare error rates before and after deployment; review changes."),
}
def retrieve_runbooks(report, k=3):
    terms=set(re.findall(r"[a-z]+", " ".join(
        x["cause"].replace("_"," ")+" "+" ".join(e["detail"] for e in x["evidence"])
        for x in report["candidates"]).lower()))
    scored=[]
    for key,(keywords,action) in RUNBOOKS.items():
        overlap=len(terms & set(keywords.lower().split()))
        if overlap:
            scored.append({"id":key,"score":overlap,"guidance":action})
    return sorted(scored,key=lambda x:(-x["score"],x["id"]))[:k]

def propose(report, model):
    # Model gets only candidate labels and evidence identifiers, not raw logs.
    allowed=list(RUNBOOKS)
    prompt=("You are an advisory incident planner. Select at most three investigation "
            "tool identifiers from "+json.dumps(allowed)+
            '. Return JSON {"tools":["id"]}. Do not diagnose or execute commands. Context: '+
            json.dumps({"status":report["status"],"candidates":[
                {"cause":x["cause"],"support":x["support"]} for x in report["candidates"]]}))
    payload=json.dumps({"model":model,"prompt":prompt,"format":"json","stream":False,
                        "options":{"temperature":0}}).encode()
    request=urllib.request.Request("http://127.0.0.1:11434/api/generate",data=payload,
                                    headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(request,timeout=30) as response:
        obj=json.loads(json.loads(response.read())["response"])
    selected=obj.get("tools",[])
    if not isinstance(selected,list):
        return []
    return list(dict.fromkeys(x for x in selected if isinstance(x,str) and x in allowed))[:3]

def advise(report,model=None):
    retrieved=retrieve_runbooks(report)
    chosen=[x["id"] for x in retrieved]
    mode="lexical"
    if model and report["candidates"]:
        try:
            suggested=propose(report,model)
            # Require retrieval support; a model cannot add an unsupported runbook.
            valid=[x for x in suggested if x in chosen]
            if valid:
                chosen=valid
                mode="local-llm"
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            pass
    return {"mode":mode,"guidance":[{"source":"runbook:"+key,"text":RUNBOOKS[key][1]} for key in chosen],
            "note":"Advisory only. The evidence-based diagnosis is unchanged."}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--scenario",choices=list(RULES),default="database_bottleneck")
    p.add_argument("--model",default=os.getenv("OLLAMA_MODEL"))
    p.add_argument("--event")
    args=p.parse_args()
    event=json.loads(Path(args.event).read_text()) if args.event else fixture(args.scenario)
    report=investigate(event)
    print(json.dumps({"report":report,"advisor":advise(report,args.model)},indent=2))
