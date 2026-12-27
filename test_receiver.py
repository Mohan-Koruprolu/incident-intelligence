import json
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer
from receiver import handler_for

class ReceiverTests(unittest.TestCase):
    def test_http_ingestion_and_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"events.db"
            server=ThreadingHTTPServer(("127.0.0.1",0),handler_for(db))
            thread=threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                base=f"http://127.0.0.1:{server.server_port}"
                event={"labels":{"service":"api","alertname":"Slow"},"startsAt":"2026-01-01T00:00:00Z","status":"firing"}
                data=json.dumps({"alerts":[event]}).encode()
                def post(payload):
                    request=urllib.request.Request(base+"/alerts",data=payload,headers={"Content-Type":"application/json"})
                    with urllib.request.urlopen(request,timeout=3) as response:
                        return json.load(response)
                self.assertEqual(post(data)["inserted"],1)
                self.assertEqual(post(data)["duplicates"],1)
                with urllib.request.urlopen(base+"/incidents",timeout=3) as response:
                    groups=json.load(response)
                self.assertEqual(len(groups),1)
                self.assertEqual(len(groups[0]["events"]),1)
                with self.assertRaises(urllib.error.HTTPError) as e:
                    post(b'{"alerts":null}')
                self.assertEqual(e.exception.code,400)
            finally:
                server.shutdown()
                thread.join()
                server.server_close()
