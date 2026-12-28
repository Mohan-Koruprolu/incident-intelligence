"""Persistent runbook index and historical incident store."""
import argparse
import json
import time
import vector_store as vs
from advisor import RUNBOOKS
from engine import RULES

def initialize():
    vs.init()
    with vs.connection() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS confirmed_incidents(
            id text PRIMARY KEY, service text NOT NULL, cause text NOT NULL, at double precision NOT NULL)""")
    for key,(keywords,guidance) in RUNBOOKS.items():
        vs.index("runbook:"+key,keywords+". "+guidance)

def history(service):
    with vs.connection() as db:
        db.execute("SET TRANSACTION READ ONLY")
        return {r["cause"]:r["n"] for r in db.execute(
            "SELECT cause,count(*) AS n FROM confirmed_incidents WHERE service=%s GROUP BY cause",(service,)).fetchall()}

def confirm(incident_id,service,cause):
    if cause not in RULES:
        raise ValueError("unknown cause")
    with vs.connection() as db:
        row=db.execute("INSERT INTO confirmed_incidents VALUES(%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id",
                       (incident_id,service,cause,time.time())).fetchone()
    return bool(row)

if __name__=="__main__":
    initialize()
    print(json.dumps({"runbooks":len(RUNBOOKS)}))
