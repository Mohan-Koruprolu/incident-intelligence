# Observed synthetic benchmark

Source: [successful GitHub Actions run 52084953674](https://github.com/Mohan-Koruprolu/incident-intelligence/actions/runs/52084953674), December 27, 2026. These medians were read from the job log, not extrapolated.

| Events | Repeats | Median elapsed |
|---:|---:|---:|
| 10,000 | 5 | 8.046 ms |
| 100,000 | 5 | 104.195 ms |

The workload uses a fixed seed and measures only the grouping algorithm. Hardware and raw samples are available in the run artifacts while retained. These are not production throughput or latency guarantees.

## Evaluation example

Run `python3 evaluate.py examples/labeled-events.json`. The six manually labeled synthetic alerts deliberately include overlapping incidents and a cross-service incident. The grouping heuristic merges some unrelated alerts and splits cross-service alerts. This fixture illustrates why temporal correlation cannot establish root cause.
