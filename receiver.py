"""Local Alertmanager HTTP receiver with bounded input and durable deduplication."""
import argparse
import hashlib
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from prometheus import normalize
from correlate import correlate

MAX_BODY=1024*1024

def ingest(db_path,payload):
    events=normalize(payload)
    inserted=0
    with sqlite3.connect(db_path,timeout=5) as db:
        db.execute("CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
        for alert,event in zip(payload["alerts"],events):
            key=json.dumps([alert["labels"],event["timestamp"],event["status"]],sort_keys=True,separators=(",",":"))
            event_id=hashlib.sha256(key.encode()).hexdigest()
            event["id"]=event_id
            cur=db.execute("INSERT OR IGNORE INTO events VALUES (?,?)",(event_id,json.dumps(event)))
            inserted+=cur.rowcount
    return {"received":len(events),"inserted":inserted,"duplicates":len(events)-inserted}

def report(db_path,window=60):
    with sqlite3.connect(db_path,timeout=5) as db:
        db.execute("CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, body TEXT NOT NULL)")
        rows=db.execute("SELECT body FROM events ORDER BY id").fetchall()
    return correlate([json.loads(row[0]) for row in rows],window)

def handler_for(db_path):
    class Handler(BaseHTTPRequestHandler):
        def respond(self,status,data):
            body=json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if self.path!="/alerts":
                return self.respond(404,{"error":"unknown endpoint"})
            try:
                n=int(self.headers.get("Content-Length",""))
                if not 0<n<=MAX_BODY:
                    return self.respond(413,{"error":"invalid body size"})
                self.connection.settimeout(5)
                data=json.loads(self.rfile.read(n))
                if not isinstance(data,dict) or not isinstance(data.get("alerts"),list):
                    raise ValueError("alerts array required")
                self.respond(200,ingest(db_path,data))
            except (ValueError,KeyError,TypeError,AttributeError,OverflowError):
                self.respond(400,{"error":"invalid alert payload"})
            except (OSError,sqlite3.Error):
                self.respond(503,{"error":"temporary receiver failure"})

        def do_GET(self):
            if self.path!="/incidents":
                return self.respond(404,{"error":"unknown endpoint"})
            try:
                self.respond(200,report(db_path))
            except sqlite3.Error:
                self.respond(503,{"error":"temporary receiver failure"})
    return Handler

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",default="events.sqlite3")
    p.add_argument("--port",type=int,default=8080)
    a=p.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",a.port),handler_for(a.db)) as server:
        server.serve_forever()

if __name__=="__main__":
    main()
