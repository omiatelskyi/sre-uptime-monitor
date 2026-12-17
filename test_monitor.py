import unittest, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from monitor import CheckResult, uptime_percent, latency_percentile, evaluate_alerts, AlertRule, load_targets, status_report, error_budget
H=[CheckResult("api",True,100.0,200),CheckResult("api",True,200.0,200),CheckResult("api",True,300.0,200),CheckResult("api",False,0.0,0,"down")]
class TestMonitor(unittest.TestCase):
    def test_uptime(self): self.assertEqual(uptime_percent(H), 75.0)
    def test_p95(self): self.assertGreaterEqual(latency_percentile(H,0.95), 290.0)
    def test_alert_uptime(self): self.assertTrue(evaluate_alerts(H,[AlertRule("api",min_uptime=99.0)]))
    def test_no_alert_when_healthy(self):
        good=[CheckResult("api",True,50.0,200)]*20
        self.assertEqual(evaluate_alerts(good,[AlertRule("api")]), [])
if __name__=="__main__": unittest.main()

class TestMonitorAdvanced(unittest.TestCase):
    def test_load_targets(self):
        self.assertEqual(len(load_targets({"targets":[{"name":"a","url":"https://x"}]})),1)
        with self.assertRaises(ValueError): load_targets({"targets":[{"name":"a"}]})
    def test_status_report(self):
        rep=status_report({"api": H}, [AlertRule("api", min_uptime=99.0)])
        self.assertEqual(rep["api"]["checks"],4); self.assertGreaterEqual(rep["overall_alerts"],1)
    def test_error_budget(self):
        b=error_budget(99.95, 99.9); self.assertFalse(b["breached"]); self.assertGreater(b["budget_remaining_pct"],0)
        self.assertTrue(error_budget(99.0, 99.9)["breached"])
