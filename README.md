# Incident Intelligence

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

Live alert ingestion and validation against real labeled production incidents remain outside the current evidence.

[CI and benchmark artifacts](https://github.com/Mohan-Koruprolu/incident-intelligence/actions)
