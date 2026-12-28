# Incident Intelligence

**[Engineering handbook: beginner to expert, architecture diagrams, runbooks and interview guide](docs/engineering-handbook.md)**

AI-assisted deterministic alert correlation, Alertmanager JSON normalization and evaluation. Correlation is not proof of causality.

```sh
python3 evaluate.py examples/labeled-events.json
python3 benchmark.py --count 100000 --repeats 5
python3 -m unittest discover -v
```

Input events require service and a numeric Unix timestamp. The Alertmanager adapter normalizes exported webhook data. Evaluation additionally requires unique IDs and independent incident labels; pairwise precision and recall reveal false merges and splits.

## Measured synthetic performance

| Events | Median of 5 runs |
|---:|---:|
| 10,000 | 8.046 ms |
| 100,000 | 104.195 ms |

Source: [GitHub Actions run 52084953674](https://github.com/Mohan-Koruprolu/incident-intelligence/actions/runs/52084953674). These timings measure grouping on a fixed-seed synthetic input on that runner, not production throughput or end-to-end ingestion latency. [Method and limitations](docs/observed-benchmark.md).

## Local webhook receiver

Run `python3 receiver.py --db events.sqlite3 --port 8080`. It accepts Alertmanager JSON at `POST /alerts`, persists normalized events in SQLite and deduplicates retries using a stable event identity. `GET /incidents` reports correlated groups. The [HTTP integration tests](https://github.com/Mohan-Koruprolu/incident-intelligence/actions/runs/52087978947) passed, including retry and malformed-input behavior. The receiver binds only to loopback and has no authentication, TLS, retention or production scaling controls. Validation against real labeled production incidents remains outside the current evidence.

[CI and benchmark artifacts](https://github.com/Mohan-Koruprolu/incident-intelligence/actions)


## Flagship applied AI project

[SentinelAI — evidence-driven incident investigations](sentinelai/README.md) — runnable local demo, architecture, automated regression tests and evaluation.
