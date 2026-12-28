# SentinelAI

**Evidence-driven incident investigation with explicit uncertainty.**

SentinelAI correlates metrics, logs, runbook knowledge and human-confirmed history to surface actionable incident hypotheses. When evidence is incomplete or conflicting, it abstains. It recommends follow-up checks rather than executing remediation commands.

[Platform guide](PLATFORM.md) · [AWS deployment reference](deploy/README.md) · [Integration tests](https://github.com/Mohan-Koruprolu/incident-intelligence/actions/runs/52279087405) · [Public-log validation](https://github.com/Mohan-Koruprolu/incident-intelligence/actions/runs/52278589484)

## What it does

- Collects independent metric and log evidence for six supported fault families.
- Ranks hypotheses using current evidence and human-confirmed incident history.
- Requires two corroborating signals and a unique leading hypothesis before proposing a cause.
- Retrieves relevant runbook chunks from a persistent PostgreSQL/pgvector index; optional model selection is restricted to retrieved runbooks.
- Records independently verified incident labels idempotently, exposes an API execution trace and supports bounded retrieval retries.

## Architecture

```mermaid
flowchart TD
    I[Telemetry snapshot / Streamlit] --> A[Authenticated FastAPI]
    A --> G[LangGraph investigation]
    G --> M[Metrics tool]
    G --> L[Log tool]
    G --> H[History tool]
    H --> DB[(PostgreSQL)]
    M --> R[Rank hypotheses]
    L --> R
    H --> R
    R --> K[Hybrid runbook retrieval]
    K --> V[(pgvector)]
    K -. optional selection .-> P[Ollama / Bedrock]
    K --> O[Evidence-linked report / abstain]
    O --> U[Human verification]
    U --> DB
    A --> T[Prometheus / Grafana / OTLP]
```

Historical evidence cannot substitute for missing current observations. Correlation is not proof of causality, and a suggested action is advisory text only.

## Run locally

From the `sentinelai` directory, with Docker and the Compose plugin:

```bash
python -c 'import secrets; print("DB_PASSWORD="+secrets.token_hex(24)); print("APP_API_KEY="+secrets.token_hex(24)); print("GRAFANA_PASSWORD="+secrets.token_hex(24))' > .env
chmod 600 .env
docker compose up --build -d
curl -f http://127.0.0.1:8000/ready
```

Open the investigation UI at http://127.0.0.1:8501 or the API reference at http://127.0.0.1:8000/docs. Choose a synthetic scenario or provide a custom telemetry JSON snapshot. See the [platform guide](PLATFORM.md) for observability endpoints and configuration.

The dependency-free baseline can be run directly:

```bash
python engine.py --scenario database_bottleneck
python engine.py --scenario healthy
python -m unittest discover -v
python evaluate.py
```

## Example telemetry

```json
{
  "service": "checkout",
  "metrics": {"db_latency_ms": 700},
  "logs": [
    {"id": "l1", "message": "connection pool exhausted"}
  ]
}
```

Supported scenarios:

| Hypothesis | Metric signal | Log signal |
|---|---|---|
| Memory leak | Memory utilization | OOM |
| CPU saturation | CPU utilization | Throttling |
| Database bottleneck | DB latency | Pool exhaustion |
| Disk exhaustion | Disk utilization | No space left |
| Network failure | Packet loss | Connection timeout |
| Deployment regression | Error rate | New release |

These are diagnostic signals, not definitive causal labels.

## Verification

| Check | Evidence |
|---|---|
| Graph execution, PostgreSQL history, vector retrieval, retry and API authentication | [Passing integration CI](https://github.com/Mohan-Koruprolu/incident-intelligence/actions/runs/52279087405) |
| Idempotent human confirmation, dashboard startup, Compose configuration | [Passing integration CI](https://github.com/Mohan-Koruprolu/incident-intelligence/actions/runs/52279087405) |
| Public Loghub Linux sample: abstention without paired metrics | [Passing public-log CI](https://github.com/Mohan-Koruprolu/incident-intelligence/actions/runs/52278589484) |
| Synthetic fault families and a metrics-only baseline | `python evaluate.py` |

Synthetic scenarios share the diagnosis vocabulary, so their scores are regression evidence rather than real-world RCA accuracy. The [Loghub](https://github.com/logpai/loghub) check tests abstention on real log text, not causal correctness.

## Source layout

| File | Purpose |
|---|---|
| `workflow.py` | LangGraph evidence workflow |
| `engine.py` | Independent evidence collectors and offline baseline |
| `warehouse.py` | Confirmed incident history and runbook indexing |
| `vector_store.py` | Persistent hybrid retrieval |
| `model_provider.py` | Optional model-backed runbook selection |
| `prometheus_ingest.py` | Operator-configured telemetry snapshot adapter |
| `api.py`, `platform_dashboard.py` | HTTP service and UI |
| `integration/`, `public_data_eval.py` | Verification |
| `compose.yaml`, `deploy/` | Local stack and cloud reference |

## Scope and next steps

Live model inference, neural retrieval quality, live external telemetry ingestion and AWS deployment are not yet verified. The default vector representation is lexical feature hashing. Future work includes independently labeled paired telemetry, durable graph checkpoints, security review, authenticated TLS ingress and load testing. The full Compose stack has not been exercised end to end.

Developed with AI assistance. No proprietary infrastructure data is used.
