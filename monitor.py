"""Endpoint health checks, uptime accounting and threshold alerting."""
from dataclasses import dataclass
import argparse, json, math, time, urllib.request, urllib.error

@dataclass
class CheckResult:
    name: str; ok: bool; latency_ms: float; status: int = 0; error: str = ""

@dataclass
class AlertRule:
    name: str; min_uptime: float = 99.0; max_p95_ms: float = 1000.0

def uptime_percent(history) -> float:
    if not history: return 0.0
    return round(100.0 * sum(1 for h in history if h.ok) / len(history), 3)

def latency_percentile(history, p: float) -> float:
    vals = sorted(h.latency_ms for h in history if h.ok)
    if not vals: return 0.0
    k = (len(vals)-1) * p; f = int(k); c = min(f+1, len(vals)-1)
    return round(vals[f] + (vals[c]-vals[f]) * (k-f), 2)

def evaluate_alerts(history, rules) -> list:
    alerts = []
    for rule in rules:
        mine = [h for h in history if h.name == rule.name]
        if not mine: continue
        up = uptime_percent(mine); p95 = latency_percentile(mine, 0.95)
        if up < rule.min_uptime: alerts.append(f"{rule.name}: uptime {up}% below {rule.min_uptime}%")
        if p95 > rule.max_p95_ms: alerts.append(f"{rule.name}: p95 latency {p95} ms above {rule.max_p95_ms} ms")
    return alerts

def check_url(name: str, url: str, expect: int = 200, retries: int = 2, timeout: float = 5.0) -> CheckResult:
    last = CheckResult(name, False, 0.0)
    for attempt in range(retries + 1):
        start = time.time()
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                ms = (time.time()-start)*1000.0
                return CheckResult(name, resp.status == expect, round(ms,2), resp.status)
        except Exception as e:
            last = CheckResult(name, False, round((time.time()-start)*1000.0,2), 0, str(e))
            if attempt < retries: time.sleep(min(2**attempt, 4))
    return last

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--url", required=True); ap.add_argument("--expect", type=int, default=200)
    a = ap.parse_args(); r = check_url("cli", a.url, a.expect)
    print(json.dumps(r.__dict__, indent=2)); raise SystemExit(0 if r.ok else 1)
if __name__ == "__main__": main()

def load_targets(config: dict) -> list:
    """Config: {"targets": [{"name":..., "url":..., "expect":200}]} -> validated list."""
    targets=config.get("targets", [])
    for t in targets:
        if not t.get("name") or not t.get("url"): raise ValueError("each target needs name and url")
    return targets
def status_report(histories: dict, rules) -> dict:
    report={}
    for name, hist in histories.items():
        mine=[r for r in rules if r.name==name]
        report[name]={"checks": len(hist), "uptime_pct": uptime_percent(hist),
                      "p50_ms": latency_percentile(hist,0.50), "p95_ms": latency_percentile(hist,0.95),
                      "alerts": evaluate_alerts(hist, mine)}
    report["overall_alerts"]=sum(len(v["alerts"]) for v in report.values())
    return report
def error_budget(uptime_pct: float, slo_pct: float = 99.9) -> dict:
    allowed=100.0-slo_pct; consumed=max(0.0, allowed-(uptime_pct-(100.0-allowed)) ) if False else max(0.0, (100.0-uptime_pct)-0) 
    # budget consumed = downtime beyond zero, compared against allowed downtime
    downtime=100.0-uptime_pct
    return {"slo_pct": slo_pct, "downtime_pct": round(downtime,3), "allowed_downtime_pct": round(allowed,3),
            "budget_remaining_pct": round(max(0.0, 100*(allowed-downtime)/allowed),2) if allowed else 0.0,
            "breached": downtime > allowed}
