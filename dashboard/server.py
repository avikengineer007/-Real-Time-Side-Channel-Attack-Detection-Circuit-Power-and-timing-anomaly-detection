"""
Live Telemetry Dashboard Server (SIMULATED).

Serves a self-contained HTML dashboard on http://127.0.0.1:8080 and streams
simulated AES-128 power/timing windows and Two-Tier Detector decisions via /api/tick.
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import numpy as np

from sim.trace_generator import (
    ATTACK_GENERATORS,
    _generate_normal_window,
    generate_dataset,
)
from sim.features import extract_dataset_features
from detection.detector import TwoTierDetector

RNG = np.random.default_rng(2026)
TRAIN_WINDOWS = generate_dataset(n_normal=400, n_per_attack=80, seed=42)
X_TRAIN, Y_TRAIN = extract_dataset_features(TRAIN_WINDOWS)
DETECTOR = TwoTierDetector(tier2_threshold=0.5)
DETECTOR.fit(X_TRAIN, Y_TRAIN)

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>AES-128 Side-Channel Monitor (SIMULATED)</title>
<style>
  body { font-family: system-ui, sans-serif; background: #0f172a; color: #e2e8f0; margin: 24px; }
  .badge { padding: 4px 10px; border-radius: 6px; font-weight: 600; font-size: 12px; }
  .sim { background: #1e3a8a; color: #93c5fd; }
  .ok { background: #064e3b; color: #6ee7b7; }
  .alert { background: #7f1d1d; color: #fca5a5; }
  .grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 16px 0; }
  .card { background: #1e293b; padding: 14px; border-radius: 8px; }
  table { width: 100%; border-collapse: collapse; margin-top: 12px; }
  th, td { text-align: left; padding: 8px; border-bottom: 1px solid #334155; font-size: 13px; }
</style>
</head>
<body>
  <h2>Real-Time Side-Channel Attack Detection <span class="badge sim">SIMULATED</span></h2>
  <div class="grid">
    <div class="card"><div>Status</div><h3 id="status">--</h3></div>
    <div class="card"><div>Last Action</div><h3 id="action">--</h3></div>
    <div class="card"><div>Cycle Count</div><h3 id="cycles">--</h3></div>
    <div class="card"><div>Latency (us)</div><h3 id="latency">--</h3></div>
  </div>
  <table>
    <thead><tr><th>Time</th><th>Ground Truth</th><th>Detected</th><th>Tier</th><th>Action</th><th>Reason</th></tr></thead>
    <tbody id="log"></tbody>
  </table>
<script>
async function tick() {
  const res = await fetch('/api/tick');
  const d = await res.json();
  document.getElementById('status').innerHTML = d.is_attack
    ? '<span class="badge alert">ATTACK FLAGGED</span>'
    : '<span class="badge ok">NORMAL</span>';
  document.getElementById('action').textContent = d.action;
  document.getElementById('cycles').textContent = d.cycle_count;
  document.getElementById('latency').textContent = d.latency_us.toFixed(2);
  const tbody = document.getElementById('log');
  const row = `<tr><td>${new Date().toLocaleTimeString()}</td><td>${d.label}</td><td>${d.is_attack}</td><td>${d.tier}</td><td>${d.action}</td><td>${d.reason}</td></tr>`;
  tbody.innerHTML = row + tbody.innerHTML.slice(0, 4000);
}
setInterval(tick, 1000);
tick();
</script>
</body>
</html>
"""


class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/tick":
            if RNG.random() < 0.75:
                w = _generate_normal_window(RNG)
            else:
                atk = RNG.choice(list(ATTACK_GENERATORS.keys()))
                w = ATTACK_GENERATORS[atk](RNG)
            res = DETECTOR.predict_window(w)
            payload = {
                "status": "SIMULATED",
                "label": w.label,
                "cycle_count": w.cycle_count,
                "is_attack": res.is_attack,
                "tier": res.tier,
                "action": res.action,
                "reason": res.reason,
                "latency_us": res.latency_us,
            }
            body = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
        else:
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8080), DashboardHandler)
    print("Dashboard running at http://127.0.0.1:8080 (SIMULATED)")
    server.serve_forever()
