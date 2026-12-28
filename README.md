# Incident Intelligence

**[Engineering handbook: architecture, implementation, runbooks and diagnostics](docs/engineering-handbook.md)**

A collection of tools for incident correlation and evidence-driven investigation. The core correlator normalizes Alertmanager events and evaluates incident grouping; SentinelAI adds multi-evidence investigation and runbook retrieval. Correlation is not proof of causality.

## SentinelAI — incident investigation service

[SentinelAI](sentinelai/README.md) combines metrics, logs, human-confirmed incident history, LangGraph, PostgreSQL/pgvector and FastAPI. It ranks hypotheses, abstains when evidence is insufficient and retrieves relevant runbooks without executing remediation.

[Architecture and setup](sentinelai/PLATFORM.md) · [Integration CI](https://github.com/Mohan-Koruprolu/incident-intelligence/actions/runs/52279087405) · [Public log smoke test](https://github.com/Mohan-Koruprolu/incident-intelligence/actions/runs/52278589484)

## Alert correlation engine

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
