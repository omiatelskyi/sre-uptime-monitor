# SRE Uptime Monitor

A small production-engineering toolkit in Python: endpoint health checks
with retry and backoff, latency percentiles, uptime accounting over a
check history, and threshold alerting with a plain-text status report.

Built for reliability practice: every rule is a pure function over check
results, so the whole alerting logic is unit-tested without any network.

## Usage
```python
from monitor import CheckResult, uptime_percent, latency_percentile, evaluate_alerts, AlertRule
history = [CheckResult("api", True, 120.0), CheckResult("api", False, 0.0)]
print(uptime_percent(history))
print(latency_percentile(history, 0.95))
print(evaluate_alerts(history, [AlertRule("api", min_uptime=99.0, max_p95_ms=500.0)]))
```

Live check of one URL:
```bash
python monitor.py --url https://example.com --expect 200
```

## Tests
```bash
python -m unittest discover -v
```

## Author
Oleksii Miatelskyi — Systems & Reliability Engineer, Port Alberni, BC, Canada.
