# SentinelAI — evidence-driven incident intelligence

**[V2 platform: LangGraph, PostgreSQL/pgvector, FastAPI, Docker, observability and AWS reference](PLATFORM.md)**

The sections below document the original offline baseline; the V2 guide describes the upgraded platform and its verification boundaries.

**A portfolio prototype for root-cause investigation across metrics, logs and human-confirmed incident memory.** Designed to surface plausible hypotheses and explicitly abstain rather than invent certainty. No connection to proprietary infrastructure.

## Quick start

Python 3.10+; no dependencies for the CLI, test suite or evaluation.

```bash
cd sentinelai
python engine.py --scenario database_bottleneck
python engine.py --scenario healthy
python -m unittest discover -v
python evaluate.py
```

Interactive demo:

```bash
python -m venv .venv
source .venv/bin/activate
pip install "streamlit>=1.40,<2"
streamlit run dashboard.py --server.address 127.0.0.1
```

## Architecture

```mermaid
flowchart TD
    I[Telemetry JSON / synthetic scenarios] --> V[Input validation]
    V --> M[Metrics evidence agent]
    V --> L[Log evidence agent]
    V --> H[Historical evidence agent]
    H --> DB[(SQLite confirmed incident memory)]
    M --> R[Hypothesis ranking]
    L --> R
    H --> R
    R --> A{Two independent signals and unique leader?}
    A -->|Yes| P[Evidence-linked hypothesis]
    A -->|No| N[Abstain]
    P --> U[Human verification]
    U --> DB
```

## Supported investigations

| Scenario | Metric signal | Log signal |
|---|---|---|
| Memory leak hypothesis | memory utilization | OOM |
| CPU saturation | CPU utilization | CPU throttling |
| Database bottleneck | DB latency | connection pool exhaustion |
| Disk exhaustion | disk utilization | no space left |
| Network failure | packet loss | connection timeout |
| Deployment regression | error rate | new release |

These are synthetic evidence combinations; a high memory reading and OOM do not prove a leak. No action is executed. A confirmed history can rank otherwise similar candidates but cannot turn missing current evidence into a diagnosis.

## Input contract

```json
{"service":"checkout","metrics":{"db_latency_ms":700},"logs":[{"id":"l1","message":"connection pool exhausted"}]}
```

Save to `event.json` and run `python engine.py --event event.json`. The dashboard accepts custom JSON and exports the evidence report. Record a known ground truth only after human verification; the CLI has an explicit `--confirm` option.

## Benchmark design

`python evaluate.py` compares a metrics-only baseline to the multi-evidence workflow across six labeled fault families, healthy, one-signal and ambiguous cases. It reports accuracy, false positives, abstentions and median elapsed time. Fixtures are generated from the same rules as the diagnosis system, so this is a controlled regression benchmark, not proof of real-world diagnostic accuracy. No production throughput or accuracy is claimed.

## Optional local LLM advisor

`python advisor.py --scenario database_bottleneck` retrieves relevant runbooks. Set `OLLAMA_MODEL=qwen2.5:3b` with a running local Ollama service to enable model-assisted follow-up selection. The model receives only candidate labels and support counts; any selected tool must match a retrieved runbook. It does not execute commands, change diagnoses or inspect live infrastructure. The default offline behavior is lexical retrieval.

## Engineering design choices

- Agents are deterministic evidence collectors, not autonomous LLM agents.
- The supervisor requires both a metric and log signal and abstains on equally supported hypotheses.
- Historical confirmations are persisted separately from current observations.
- Suggested actions are text, never shell commands.
- The project is isolated from the existing incident correlation/webhook receiver at the repository root.

## Roadmap to production

Integrate exported Prometheus/Alertmanager telemetry, trace IDs and runbook retrieval; build independent labeled incidents with fault injection; extend the bounded LLM advisor into a tool-based live investigation planner; measure false positives and missed incidents; secure the ingestion endpoint and implement retention, access controls and deployment observability.

## Interview discussion

When is correlation not causation? Why require multiple evidence sources? What is the precision/recall trade-off of abstention? How could a network failure masquerade as a database bottleneck? How would you test on unseen faults? How would you prevent an LLM from executing unapproved remediation?

This is an AI-assisted portfolio implementation; review and extend it before representing it as independently authored work.
