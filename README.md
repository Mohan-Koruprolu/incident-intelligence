# Incident Intelligence

AI-assisted deterministic alert grouping and evaluation. Temporal proximity does not establish causality.

```sh
python3 correlate.py alerts.json --window 60
python3 prometheus.py webhook.json
python3 benchmark.py --count 100000 --repeats 5
python3 evaluate.py labeled-events.json
python3 -m unittest discover -v
```

Raw alerts are a JSON array with service and numeric Unix timestamp in seconds. The webhook adapter accepts exported Alertmanager payloads. Evaluation input additionally requires unique id and independently supplied incident_id fields. Pairwise precision and recall quantify grouping quality, not root-cause accuracy.

[CI and synthetic benchmark artifacts](https://github.com/Mohan-Koruprolu/incident-intelligence/actions). Benchmark data is generated with a fixed seed; runner hardware and timings are recorded separately. Live alert ingestion and validation against real labeled incidents remain future work.
