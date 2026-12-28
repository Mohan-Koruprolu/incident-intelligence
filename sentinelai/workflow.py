"""LangGraph multi-evidence workflow with bounded advisory retrieval."""
import time
import uuid
from typing import TypedDict
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
import engine
import warehouse
import vector_store
import model_provider

@tool
def metrics(event:dict)->dict:
    """Collect current metric threshold evidence for supported hypotheses."""
    return engine.metric_agent(event)

@tool
def logs(event:dict)->dict:
    """Collect matching log evidence, independently of metrics."""
    return engine.log_agent(event)

@tool
def history(service:str)->dict:
    """Retrieve counts of previously human-confirmed causes."""
    return warehouse.history(service)

@tool
def runbooks(question:str)->list:
    """Retrieve persistent runbook evidence using hybrid search."""
    return vector_store.search(question,3)

class State(TypedDict,total=False):
    event:dict
    metric_evidence:dict
    log_evidence:dict
    prior:dict
    candidates:list
    top_cause:str|None
    guidance:list
    errors:list
    retries:int
    trace:list

def collect_metrics(s):
    return {"metric_evidence":metrics.invoke({"event":s["event"]}),"trace":["metrics"],"errors":[]}
def collect_logs(s):
    return {"log_evidence":logs.invoke({"event":s["event"]}),"trace":s["trace"]+["logs"]}
def collect_history(s):
    try:
        prior=history.invoke({"service":s["event"]["service"]})
        return {"prior":prior,"trace":s["trace"]+["history"]}
    except Exception as exc:
        return {"prior":{},"errors":s["errors"]+["history:"+type(exc).__name__],"trace":s["trace"]+["history_unavailable"]}

def rank(s):
    candidates=[]
    for cause,(_,_,_,action) in engine.RULES.items():
        evidence=[d[cause] for d in (s["metric_evidence"],s["log_evidence"]) if cause in d]
        if evidence:
            candidates.append({"cause":cause,"support":len(evidence),"prior_confirmations":s["prior"].get(cause,0),
                               "evidence":evidence,"suggested_action":action})
    candidates.sort(key=lambda r:(-r["support"],-r["prior_confirmations"],r["cause"]))
    top=candidates[0]["cause"] if candidates and candidates[0]["support"]==2 and (len(candidates)==1 or candidates[1]["support"]<2) else None
    return {"candidates":candidates,"top_cause":top,"retries":0,"guidance":[],"trace":s["trace"]+["rank"]}

def retrieve(s):
    question=" ".join(c["cause"].replace("_"," ")+" "+" ".join(e["detail"] for e in c["evidence"]) for c in s["candidates"])
    try:
        hits=runbooks.invoke({"question":question})
        allowed=[hit["source"] for hit in hits]
        selected=model_provider.select("Select relevant runbook identifiers from "+str(allowed)+
          '. Return JSON {"tools":[]}. Candidate labels: '+str([c["cause"] for c in s["candidates"]]),allowed,3)
        if selected:
            hits=[hit for hit in hits if hit["source"] in selected]
        return {"guidance":hits,"trace":s["trace"]+["retrieve"],"retries":2}
    except Exception as exc:
        n=s["retries"]+1
        return {"retries":n,"trace":s["trace"]+["retry_retrieval"],
                "errors":s["errors"]+([type(exc).__name__] if n>=2 else [])}

def build():
    g=StateGraph(State)
    for name,fn in [("metrics",collect_metrics),("logs",collect_logs),("history",collect_history),("rank",rank),("retrieve",retrieve)]:
        g.add_node(name,fn)
    g.add_edge(START,"metrics")
    for a,b in [("metrics","logs"),("logs","history"),("history","rank")]:
        g.add_edge(a,b)
    g.add_conditional_edges("rank",lambda s:"retrieve" if s["candidates"] else "end",{"retrieve":"retrieve","end":END})
    g.add_conditional_edges("retrieve",lambda s:"retrieve" if s["retries"]<2 else "end",{"retrieve":"retrieve","end":END})
    return g.compile(checkpointer=MemorySaver())

def investigate(event):
    engine.validate(event)
    start=time.perf_counter()
    result=build().invoke({"event":event},{"configurable":{"thread_id":str(uuid.uuid4())},"recursion_limit":12})
    return {"service":event["service"],"status":"hypothesis" if result["top_cause"] else "abstain",
            "top_cause":result["top_cause"],"candidates":result["candidates"],"guidance":result["guidance"],
            "trace":result["trace"],"errors":result["errors"],"approval_required":True,
            "warning":"Correlation is not causation. No remediation is executed.",
            "elapsed_ms":round((time.perf_counter()-start)*1000,3)}
