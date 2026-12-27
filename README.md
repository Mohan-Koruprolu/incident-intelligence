# incident-intelligence

**Initial AI-assisted prototype. Not production-ready.**

Groups alerts by service and timestamp proximity. Input is a JSON array containing service and numeric Unix timestamp fields. Correlation does not establish causality.

## Run

```bash
python3 correlate.py alerts.json --window 60
```

Live environment validation is pending.
