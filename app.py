"""
Docker Practice Dashboard
-------------------------
A small Flask application with a browser-based dashboard and JSON API endpoints.

Docker concepts demonstrated:
- Port mapping: PORT environment variable; bind to 0.0.0.0
- Environment variables: APP_ENV, APP_MESSAGE
- Volumes: /visits persists a counter in DATA_DIR
- Health checks: /health
- Container identity: /info
- Logs: requests are written to stdout (docker logs)
- In-memory data: /items is intentionally reset when the container restarts
"""

import logging
import os
import socket
import sys
from datetime import datetime, timezone

from flask import Flask, jsonify, request, render_template_string

app = Flask(__name__)

PORT = int(os.getenv("PORT", "5000"))
APP_ENV = os.getenv("APP_ENV", "development")
APP_MESSAGE = os.getenv("APP_MESSAGE", "Hello from Docker!")
DATA_DIR = os.getenv("DATA_DIR", "./data")
VISITS_FILE = os.path.join(DATA_DIR, "visits.txt")

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

items = []

DASHBOARD_HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#101827">
  <title>Docker Practice Dashboard</title>
  <style>
    :root {
      --bg:#0b1220; --panel:#121d30; --panel2:#17243a; --text:#edf4ff;
      --muted:#9aabc4; --blue:#62a7ff; --cyan:#54d6d0; --green:#3dd598;
      --border:rgba(173,196,230,.13); --shadow:0 18px 45px rgba(0,0,0,.22);
    }
    * { box-sizing:border-box }
    body {
      margin:0; min-height:100vh; color:var(--text);
      background:radial-gradient(ellipse at 15% 0%,#17345a 0,transparent 38%),
                 radial-gradient(ellipse at 100% 10%,#123b45 0,transparent 30%),var(--bg);
      font:15px/1.5 Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;
    }
    .wrap { max-width:1180px; margin:auto; padding:28px 22px 48px }
    header { display:flex; align-items:center; justify-content:space-between; gap:18px; margin-bottom:30px }
    .brand { display:flex; align-items:center; gap:13px }
    .logo { width:45px;height:45px;border-radius:14px;display:grid;place-items:center;
      background:linear-gradient(135deg,#168bd2,#54d6d0);font-size:24px;box-shadow:0 8px 24px #168bd244 }
    h1 { font-size:20px; margin:0; letter-spacing:-.4px }
    .sub { color:var(--muted);font-size:13px;margin-top:2px }
    .pill { border:1px solid var(--border);background:#12243a;padding:8px 12px;border-radius:99px;color:#c8d8ed;font-size:12px }
    .pill b { color:var(--green);font-weight:700 }
    .hero { display:flex;justify-content:space-between;align-items:center;gap:24px;padding:30px;
      border:1px solid var(--border);border-radius:22px;background:linear-gradient(115deg,#172d49,#14283a 70%,#12383e);
      box-shadow:var(--shadow); margin-bottom:22px;overflow:hidden;position:relative }
    .hero:after { content:"";position:absolute;width:250px;height:250px;border:1px solid #65c5d533;border-radius:50%;right:5%;top:-115px;box-shadow:0 0 0 28px #65c5d511,0 0 0 58px #65c5d508 }
    .eyebrow { color:var(--cyan);font-size:12px;font-weight:800;letter-spacing:1.7px;text-transform:uppercase }
    .hero h2 { font-size:clamp(26px,4vw,38px);line-height:1.15;letter-spacing:-1px;margin:10px 0 }
    .hero p { color:#b5c7dc;max-width:600px;margin:0 }
    .hero-mark { z-index:1;font-size:76px;filter:drop-shadow(0 12px 18px #0005);padding:0 20px }
    .grid { display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin:18px 0 }
    .card { background:linear-gradient(145deg,var(--panel),#101a2b);border:1px solid var(--border);border-radius:18px;padding:19px;box-shadow:var(--shadow);min-width:0 }
    .metric-top { display:flex;justify-content:space-between;align-items:center;color:var(--muted);font-size:13px }
    .metric-icon { width:34px;height:34px;display:grid;place-items:center;border-radius:11px;background:#203b58;font-size:17px }
    .metric { font-size:27px;font-weight:750;letter-spacing:-.7px;margin-top:12px;overflow-wrap:anywhere }
    .hint { color:var(--muted);font-size:12px;margin-top:3px }
    .section-grid { display:grid;grid-template-columns:1.15fr .85fr;gap:16px;margin-top:16px }
    h3 { margin:0 0 5px;font-size:17px }
    .desc { color:var(--muted);font-size:13px;margin:0 0 18px }
    .status-row { display:flex;align-items:center;justify-content:space-between;padding:12px 0;border-top:1px solid var(--border);gap:12px }
    .status-row:first-of-type { border-top:0 }
    .status-label { color:#c8d6e8;font-size:13px }
    .status-value { color:var(--muted);font-size:12px;text-align:right;overflow-wrap:anywhere }
    .ok { color:var(--green)!important }
    .items { display:flex;flex-direction:column;gap:9px;margin:14px 0 }
    .item { display:flex;align-items:center;gap:10px;padding:10px 12px;background:var(--panel2);border:1px solid var(--border);border-radius:12px }
    .item-num { width:28px;height:28px;border-radius:9px;background:#244565;color:#a9d7ff;display:grid;place-items:center;font-size:12px;font-weight:700 }
    .empty { color:var(--muted);font-size:13px;padding:14px;border:1px dashed var(--border);border-radius:12px;text-align:center }
    form { display:flex;gap:8px }
    input { min-width:0;flex:1;background:#0c1727;border:1px solid #2b405d;color:var(--text);border-radius:10px;padding:11px 12px;outline:none }
    input:focus { border-color:var(--blue);box-shadow:0 0 0 3px #62a7ff22 }
    button { border:0;border-radius:10px;padding:11px 15px;background:linear-gradient(135deg,#278fe0,#26b8b0);color:white;font-weight:700;cursor:pointer }
    button:hover { filter:brightness(1.1) }
    .api-links { display:flex;flex-wrap:wrap;gap:8px;margin-top:15px }
    .api-links a { color:#a9d4ff;text-decoration:none;font-size:12px;padding:7px 10px;border:1px solid var(--border);border-radius:9px;background:#15243a }
    .api-links a:hover { border-color:#62a7ff88 }
    .foot { text-align:center;color:#71839c;font-size:12px;margin-top:24px }
    #notice { color:var(--cyan);font-size:12px;margin-top:9px;min-height:18px }
    @media(max-width:850px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.section-grid{grid-template-columns:1fr}}
    @media(max-width:520px){.wrap{padding:18px 14px 32px}header{align-items:flex-start}.hero{padding:23px}.hero-mark{display:none}.grid{gap:10px}.card{padding:15px}.metric{font-size:23px}.pill{font-size:11px}}
  </style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="brand">
      <div class="logo">🐳</div>
      <div><h1>Docker Practice Lab</h1><div class="sub">Container application dashboard</div></div>
    </div>
    <div class="pill">● <b id="top-status">Checking status</b></div>
  </header>

  <section class="hero">
    <div>
      <div class="eyebrow">Your container is running</div>
      <h2>Welcome to your<br>Docker dashboard.</h2>
      <p id="welcome-message">Loading application details…</p>
    </div>
    <div class="hero-mark">🚀</div>
  </section>

  <section class="grid">
    <article class="card">
      <div class="metric-top"><span>Application health</span><span class="metric-icon">♥</span></div>
      <div class="metric ok" id="health-value">Checking…</div><div class="hint">Live health endpoint</div>
    </article>
    <article class="card">
      <div class="metric-top"><span>Total visits</span><span class="metric-icon">↗</span></div>
      <div class="metric" id="visits-value">—</div><div class="hint">Persisted in the data directory</div>
    </article>
    <article class="card">
      <div class="metric-top"><span>Environment</span><span class="metric-icon">⚙</span></div>
      <div class="metric" id="environment-value">—</div><div class="hint">APP_ENV configuration</div>
    </article>
    <article class="card">
      <div class="metric-top"><span>Container ID</span><span class="metric-icon">▣</span></div>
      <div class="metric" id="container-value" style="font-size:17px">—</div><div class="hint">Container hostname</div>
    </article>
  </section>

  <section class="section-grid">
    <article class="card">
      <h3>Container information</h3><p class="desc">Runtime details returned by the /info endpoint.</p>
      <div class="status-row"><span class="status-label">Python version</span><span class="status-value" id="python-value">Loading…</span></div>
      <div class="status-row"><span class="status-label">Application port</span><span class="status-value" id="port-value">Loading…</span></div>
      <div class="status-row"><span class="status-label">UTC server time</span><span class="status-value" id="time-value">Loading…</span></div>
      <div class="api-links">
        <a href="/health" target="_blank">Health API ↗</a><a href="/info" target="_blank">Info API ↗</a>
        <a href="/visits" target="_blank">Visits API ↗</a><a href="/items" target="_blank">Items API ↗</a>
      </div>
    </article>
    <article class="card">
      <h3>Items manager</h3><p class="desc">Add an item to the container's in-memory list.</p>
      <form id="item-form"><input id="item-name" name="name" placeholder="Enter an item name…" maxlength="100" required><button type="submit">Add item</button></form>
      <div id="notice" aria-live="polite"></div>
      <div class="items" id="items-list"><div class="empty">Loading items…</div></div>
      <div class="hint">Note: items reset when the container restarts.</div>
    </article>
  </section>
  <div class="foot">Docker Practice Lab · Flask-powered · Built for learning</div>
</div>
<script>
  const $ = (id) => document.getElementById(id);
  async function getJSON(url) {
    const response = await fetch(url, {cache:"no-store"});
    if (!response.ok) throw new Error(`${url} returned ${response.status}`);
    return response.json();
  }
  async function loadDashboard() {
    try {
      const [health, info, visits, itemData] = await Promise.all([
        getJSON("/health"), getJSON("/info"), getJSON("/visits"), getJSON("/items")
      ]);
      $("top-status").textContent = "All systems operational";
      $("health-value").textContent = health.status || "Healthy";
      $("welcome-message").textContent = document.body.dataset.message || "Your Flask application and Docker container are responding normally.";
      $("visits-value").textContent = visits.visits;
      $("environment-value").textContent = info.environment;
      $("container-value").textContent = info.hostname;
      $("python-value").textContent = info.python_version;
      $("port-value").textContent = info.port;
      $("time-value").textContent = new Date(info.time_utc).toLocaleString();
      renderItems(itemData.items || []);
    } catch (error) {
      $("top-status").textContent = "Connection issue";
      $("health-value").textContent = "Unavailable";
      $("health-value").classList.remove("ok");
      $("welcome-message").textContent = "The dashboard could not reach one or more API endpoints. Check the application logs and try refreshing.";
      $("notice").textContent = error.message;
    }
  }
  function renderItems(items) {
    const list = $("items-list");
    list.replaceChildren();
    if (!items.length) {
      const empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "No items yet. Add your first item above.";
      list.appendChild(empty);
      return;
    }
    items.forEach(item => {
      const row = document.createElement("div"); row.className = "item";
      const number = document.createElement("span"); number.className = "item-num"; number.textContent = item.id;
      const name = document.createElement("span"); name.textContent = item.name;
      row.append(number, name); list.appendChild(row);
    });
  }
  $("item-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const input = $("item-name");
    const name = input.value.trim();
    if (!name) return;
    try {
      const response = await fetch("/items", {
        method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({name})
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Could not add item");
      input.value = "";
      $("notice").textContent = `Added "${result.name}" successfully.`;
      renderItems(await getJSON("/items").then(data => data.items || []));
    } catch (error) { $("notice").textContent = error.message; }
  });
  loadDashboard();
</script>
</body>
</html>"""


@app.before_request
def log_request():
    app.logger.info("%s %s from %s", request.method, request.path, request.remote_addr)


@app.route("/")
def home():
    """Serve the dashboard UI."""
    return render_template_string(
        DASHBOARD_HTML,
        message=APP_MESSAGE,
    ).replace(
        '<body>',
        '<body data-message="' + APP_MESSAGE.replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;').replace('>', '&gt;') + '">'
    )


@app.route("/api")
def api_summary():
    """JSON summary endpoint; the root URL is now the browser dashboard."""
    return jsonify(
        message=APP_MESSAGE,
        environment=APP_ENV,
        endpoints=["/", "/health", "/info", "/visits", "/items", "/api"],
    )


@app.route("/health")
def health():
    """Use this for Docker HEALTHCHECK or Kubernetes liveness/readiness probes."""
    return jsonify(status="healthy"), 200


@app.route("/info")
def info():
    """Shows which container is answering (hostname = container ID by default)."""
    return jsonify(
        hostname=socket.gethostname(),
        environment=APP_ENV,
        python_version=sys.version.split()[0],
        time_utc=datetime.now(timezone.utc).isoformat(),
        port=PORT,
    )


@app.route("/visits")
def visits():
    """Counter stored on disk. Mount a volume at DATA_DIR to retain it."""
    os.makedirs(DATA_DIR, exist_ok=True)
    count = 0
    try:
        if os.path.exists(VISITS_FILE):
            with open(VISITS_FILE, encoding="utf-8") as file:
                count = int(file.read().strip() or 0)
    except (ValueError, OSError) as error:
        app.logger.warning("Could not read visits file: %s", error)
    count += 1
    with open(VISITS_FILE, "w", encoding="utf-8") as file:
        file.write(str(count))
    return jsonify(visits=count, stored_in=VISITS_FILE)


@app.route("/items", methods=["GET", "POST"])
def manage_items():
    """In-memory list. Data disappears when the container restarts."""
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            return jsonify(error="JSON body with a non-empty 'name' is required"), 400
        item = {"id": len(items) + 1, "name": name.strip()}
        items.append(item)
        return jsonify(item), 201
    return jsonify(items=items)


if __name__ == "__main__":
    # 0.0.0.0 is required for access from outside the Docker container.
    app.run(host="0.0.0.0", port=PORT)
