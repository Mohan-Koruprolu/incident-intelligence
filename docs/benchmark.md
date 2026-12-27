# Synthetic workload benchmark

```sh
python3 benchmark.py --count 10000 --repeats 5
python3 benchmark.py --count 100000 --repeats 5
```

Report Python version, CPU, memory, input count, median and all raw timing samples. Seed 42 makes input deterministic. The benchmark measures grouping only, not ingestion latency, memory consumption or production throughput.

An invariant checks that all input events appear in the output groups. Temporal grouping is not causal inference. Validate against independently labeled incidents before making accuracy claims.
