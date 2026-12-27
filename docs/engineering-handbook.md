# Incident Intelligence | Engineering handbook

[Repository](../README.md) · [Observed benchmark](observed-benchmark.md) · [CI](https://github.com/Mohan-Koruprolu/incident-intelligence/actions)

**Purpose:** turn alert streams into inspectable event groups, preserve events across local retries, quantify grouping errors and benchmark performance. AI-assisted deterministic engineering lab. It is not an LLM-based RCA engine, production alert manager or automated remediation system.

## 1. Beginner: understand alerts and incidents

A metric is a numeric observation, a log records an event, and a trace follows a request. Prometheus evaluates time-series alert rules; Alertmanager handles routing, grouping and notifications. An alert is a signal, an incident is an operational disruption, and root cause is an explanation supported by evidence. A database slowdown and API errors may occur together but correlation does not establish causation.

Example: three API alerts at times 0, 20 and 40 seconds might be one incident or two independent incidents. A worker alert at 45 seconds may share the underlying cause even if it belongs to a different service. Grouping by time/service is useful triage but imperfect.

| Level | Study goals |
|---|---|
| Beginner | Alerts, timestamps, services, incident timeline |
| Intermediate | JSON normalization, deterministic grouping, HTTP/SQLite |
| Advanced | Idempotency, evaluation, performance measurement, edge cases |
| Expert | False merges/splits, event-time semantics, durability, production design |

## 2. System architecture and code map

```mermaid
flowchart LR
    A["Exported Alertmanager JSON"] --> P["prometheus.py: normalize"]
    A --> H["receiver.py: POST /alerts"]
    H --> P
    P --> ID["Event identity and INSERT OR IGNORE"]
    ID --> DB[("SQLite events")]
    DB --> GET["GET /incidents"]
    GET --> C["correlate.py"]
    P --> C
    R["Raw events JSON"] --> C
    C --> O["Grouped incident JSON"]
    L["Labeled synthetic dataset"] --> E["evaluate.py"]
    C --> E
    E --> M["Pairwise precision and recall"]
    B["benchmark.py: seeded workload"] --> C
```

| Module | Responsibility |
|---|---|
| correlate.py | Sort by timestamp; group each service by maximum consecutive-event gap |
| prometheus.py | Parse startsAt with timezone, convert to Unix seconds, extract labels and status |
| receiver.py | Loopback HTTP server, bounded POST, SQLite persistence and retry deduplication |
| evaluate.py | Compare predicted clusters with independently assigned incident_id labels |
| benchmark.py | Fixed-seed event workload, median elapsed, count invariant |
| examples/labeled-events.json | Six synthetic labeled events illustrating errors |

Data flow is local. No external LLM, Prometheus API polling, Kafka, distributed storage or live production incident data is part of the current implementation.

### Event contract

| Field | Type / interpretation |
|---|---|
| timestamp | Numeric Unix time in seconds |
| service | Grouping key; normalization defaults missing label to unknown |
| alert | Alert name (optional in raw events) |
| severity / status | Normalized labels/status; default unknown |
| id | Stable receiver hash or unique evaluation identifier |
| incident_id | Independently supplied expected group; evaluation only |

The webhook expects an object containing an alerts array. Each alert requires labels and startsAt with timezone. Example save as webhook.json:

```json
{"alerts":[{"labels":{"service":"api","alertname":"Slow","severity":"warning"},"startsAt":"2026-01-01T00:00:00Z","status":"firing"}]}
```

Status is stored, not interpreted as a lifecycle transition. The normalizer does not implement endsAt-based resolution or Alertmanager silence behavior.

## 3. Intermediate: grouping and execution

```mermaid
flowchart TD
    A["Input events"] --> B["Sort by timestamp"]
    B --> C["For each event, look up last group by service"]
    C --> D{"No group or gap greater than window?"}
    D -->|Yes| E["Start group; update service index"]
    D -->|No| F["Append to current group"]
    E --> G["Set group end and append event"]
    F --> G
    G --> H{"More events?"}
    H -->|Yes| C
    H -->|No| I["Return groups"]
```

This is single-link temporal grouping: with a 60-second window, events 0, 50 and 100 form one group because each adjacent gap is 50. A gap exactly 60 is included. Different services never merge in this algorithm. The window is not a maximum total incident duration. Sorting is O(n log n), grouping is O(n) expected with a dictionary, memory O(n). Empty input returns an empty list and negative window is rejected.

```bash
python3 prometheus.py webhook.json
python3 evaluate.py examples/labeled-events.json
python3 benchmark.py --count 10000 --repeats 5
python3 -m unittest discover -v
```

### HTTP ingestion sequence

```mermaid
sequenceDiagram
    participant A as Local Alertmanager client
    participant H as Receiver
    participant N as Normalizer
    participant D as SQLite
    A->>H: POST /alerts JSON
    H->>H: Check path and body size
    H->>N: Normalize labels and event time
    N-->>H: Events
    H->>D: CREATE TABLE if needed; INSERT OR IGNORE
    D-->>H: Insert counts; commit
    H-->>A: 200 with received/inserted/duplicates
    A->>H: Retry same payload
    H->>D: Same primary keys
    H-->>A: 200; duplicates counted
    A->>H: GET /incidents
    H->>D: Read all events
    H->>H: Correlate
    H-->>A: JSON groups
```

Run in a disposable local directory:

```bash
python3 receiver.py --db events.sqlite3 --port 8080
# In a separate shell:
curl -H 'Content-Type: application/json' --data-binary @webhook.json http://127.0.0.1:8080/alerts
curl -H 'Content-Type: application/json' --data-binary @webhook.json http://127.0.0.1:8080/alerts
curl http://127.0.0.1:8080/incidents
```

Expected for one new alert: first response received=1, inserted=1, duplicates=0; retry inserted=0, duplicates=1. Stop server with Ctrl+C; database remains on disk. A restart using same database preserves events. Do not publish real alerts or database contents without redaction.

### Storage design

```mermaid
erDiagram
    EVENTS {
        string id PK "SHA-256 event identity"
        string body "Normalized JSON"
    }
```

Identity hashes canonical JSON of original labels, normalized timestamp and status. Sorted label keys make label ordering irrelevant. A status change creates a distinct identity; this is event deduplication, not incident lifecycle management. SQLite PRIMARY KEY enforces uniqueness; transaction context commits or rolls back writes. Multiple HTTP threads use separate connections and a five-second database timeout.

API behavior: 200 success; 400 invalid alert data; 404 unknown path; 413 body outside 1..1 MiB; 503 receiver/database errors. The loopback service is intentionally not exposed externally. It lacks TLS, authentication, retention, authorization and bounded total database size. GET reads all rows and groups them in memory. This is not a hardened API.

## 4. Advanced: evaluation and benchmarking

```mermaid
flowchart LR
    A["Independent incident labels"] --> P["All unordered event pairs"]
    B["Predicted group IDs"] --> P
    P --> T["Same in truth + predicted: TP"]
    P --> F["Different truth + same predicted: FP"]
    P --> N["Same truth + different predicted: FN"]
    T --> M["Precision and recall"]
    F --> M
    N --> M
```

Pairwise precision = TP/(TP+FP); recall = TP/(TP+FN). Undefined denominators return null, not 0 or 1. The evaluator requires unique IDs and caps input at 2,000 events because explicit pairs are O(n²).

For the supplied six-event fixture, predicted groups are {a,b,c}, {d}, {e,f}; truth groups are {a,b}, {c,d}, {e,f}. Therefore TP=2, FP=2, FN=1, precision=0.5, recall=2/3. This is a calculated result from the fixture, not observed production accuracy. Confirm it by running the evaluator. Narrowing the window may reduce false merges and increase false splits; service-based grouping cannot recover cross-service causes.

### Benchmark method and measured evidence

Fixed random seed 42; timestamps across one day, 100 services, 5 repeats; elapsed measured by perf_counter. Count invariant ensures no input disappears. The benchmark tests grouping only.

| Events | Observed median |
|---:|---:|
| 10,000 | 8.046 ms |
| 100,000 | 104.195 ms |

[Actual benchmark run](https://github.com/Mohan-Koruprolu/incident-intelligence/actions/runs/52084953674). The measured runtime increases by about 13x when event count increases 10x; this is consistent with increased sorting/work but two data points do not prove an asymptotic bound. Runner hardware, contention, Python version and input distribution affect results. See run artifacts for raw samples while retained. No ingestion throughput, end-to-end latency or memory benchmark is claimed. [HTTP integration and tests](https://github.com/Mohan-Koruprolu/incident-intelligence/actions/runs/52087978947) passed.

## 5. Troubleshooting and operations

| Symptom | First investigation |
|---|---|
| Timestamp rejected | Require ISO timestamp with explicit offset or Z |
| All services unknown | Inspect missing service labels in source payload |
| Unexpected giant incident | Adjacent-gap chaining; inspect window and timeline |
| Two genuine related alerts split | Different services or gap; current algorithm limitation |
| Retry produces duplicate | Compare labels, timestamp and status; identity differs when these differ |
| SQLite locked or 503 | Concurrent writers, filesystem permissions, database timeout |
| Memory increases with history | GET loads all rows; retention and paging not implemented |

Do not use correlation output as an automatic remediation trigger. Preserve independent labels for evaluation, record timezone and schema, and avoid leaking alert labels or internal hostnames.

## 6. Expert design questions

- **Why deterministic instead of ML?** Explainability, reproducibility and a simple baseline. Learn whether complexity is warranted using labeled data.
- **What is idempotency here?** Retrying a canonical event does not add a row. Different status/labels represent different identities. No distributed exactly-once guarantee.
- **What if events arrive out of order?** Batch grouping sorts event time. A streaming design would need watermarks, late-arrival policy and cluster revision semantics.
- **What if the API receives concurrent alerts?** SQLite serializes writers; separate connections and transactions protect unique inserts, but high write concurrency can cause contention. Benchmark before moving to a queue/database service.
- **How to improve RCA?** Add service dependency topology, temporal ordering, independent metrics/logs/traces and change events; rank hypotheses and show contradictory evidence. Do not confuse ranking with causation.
- **How to validate production use?** Replay privacy-safe labeled incidents with train/validation separation, compare precision/recall by incident type, load-test HTTP+storage, measure p95 latency and memory, then add authentication, retention, monitoring and backpressure. None is currently claimed.

### Interview demo

Send the same payload twice, query groups, explain the event hash and transaction; show the six-event false-merge/split case; open the benchmark and explain why timing alone cannot establish RCA accuracy. Propose a dependency-aware grouping test with known labels.

### References

- [Prometheus alerting](https://prometheus.io/docs/alerting/latest/overview/)
- [Alertmanager configuration](https://prometheus.io/docs/alerting/latest/configuration/)
- [Python sqlite3](https://docs.python.org/3/library/sqlite3.html)
- [SQLite transactions](https://www.sqlite.org/lang_transaction.html)
