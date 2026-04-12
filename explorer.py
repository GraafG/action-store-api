"""Flask-based GraphQL Explorer for the Action API."""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, jsonify, request
from flask import session as flask_session

from action_api import ActionClient
from action_api import queries as q

app = Flask(__name__, static_folder="explorer_static")
app.secret_key = os.environ.get("FLASK_SECRET_KEY", os.urandom(24).hex())

SESSION_TIMEOUT = 3600  # 1 hour
_clients: dict[str, tuple[ActionClient, float]] = {}


def _get_client() -> ActionClient | None:
    sid = flask_session.get("sid")
    if not sid or sid not in _clients:
        return None
    client, created_at = _clients[sid]
    if time.time() - created_at > SESSION_TIMEOUT:
        del _clients[sid]
        return None
    return client


def _cleanup_sessions():
    now = time.time()
    expired = [sid for sid, (_, ts) in _clients.items() if now - ts > SESSION_TIMEOUT]
    for sid in expired:
        del _clients[sid]


EXPLORER_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ACTION // API EXPLORER</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=DM+Sans:wght@400;500;700&family=Bebas+Neue&display=swap" rel="stylesheet">
<style>
  :root {
    --red: #e63e11;
    --red-glow: #ff5a2e;
    --black: #0a0a0a;
    --dark: #111111;
    --panel: #161616;
    --panel-raised: #1c1c1c;
    --border: #2a2a2a;
    --border-hot: #3a1a14;
    --text: #d4d4d4;
    --text-dim: #666;
    --text-bright: #f0f0f0;
    --green: #22c55e;
    --green-dim: #15803d;
    --amber: #f59e0b;
    --blue: #60a5fa;
    --mono: 'JetBrains Mono', 'Cascadia Code', monospace;
    --sans: 'DM Sans', system-ui, sans-serif;
    --display: 'Bebas Neue', sans-serif;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: var(--sans); background: var(--black); color: var(--text);
    height: 100vh; display: flex; flex-direction: column; overflow: hidden;
  }
  /* Grain overlay */
  body::after {
    content: ''; position: fixed; inset: 0; pointer-events: none; z-index: 9999;
    opacity: 0.03;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  }

  /* ── HEADER ── */
  .header {
    background: var(--dark); padding: 0 24px; height: 52px;
    display: flex; align-items: center; gap: 16px;
    border-bottom: 1px solid var(--border);
    position: relative; z-index: 10;
  }
  .header::before {
    content: ''; position: absolute; bottom: 0; left: 0; right: 0;
    height: 2px; background: linear-gradient(90deg, var(--red) 0%, transparent 60%);
  }
  .logo {
    font-family: var(--display); font-size: 26px; letter-spacing: 3px;
    color: var(--red); line-height: 1;
  }
  .logo span { color: var(--text-dim); font-size: 14px; letter-spacing: 1px; margin-left: 8px; }
  .status-pill {
    margin-left: auto; font-family: var(--mono); font-size: 11px;
    padding: 4px 12px; border-radius: 2px; letter-spacing: 0.5px;
  }
  .status-pill.off { background: var(--border); color: var(--text-dim); }
  .status-pill.on { background: var(--green-dim); color: var(--green); }

  /* ── LOGIN BAR ── */
  .login-bar {
    background: var(--dark); padding: 8px 24px;
    display: flex; gap: 8px; align-items: center;
    border-bottom: 1px solid var(--border);
  }
  .login-bar input {
    background: var(--panel); border: 1px solid var(--border); color: var(--text);
    padding: 7px 14px; font-family: var(--mono); font-size: 12px;
    border-radius: 2px; outline: none; transition: border-color 0.2s;
  }
  .login-bar input:focus { border-color: var(--red); }
  .login-bar input::placeholder { color: var(--text-dim); }
  .login-bar input[type=email] { width: 260px; }
  .login-bar input[type=password] { width: 200px; }
  .btn-login {
    background: var(--red); color: white; border: none;
    padding: 7px 20px; font-family: var(--sans); font-size: 12px;
    font-weight: 700; letter-spacing: 0.5px; text-transform: uppercase;
    cursor: pointer; border-radius: 2px; transition: all 0.15s;
  }
  .btn-login:hover { background: var(--red-glow); transform: translateY(-1px); }
  .login-msg { font-family: var(--mono); font-size: 11px; color: var(--text-dim); margin-left: 8px; }

  /* ── MAIN LAYOUT ── */
  .main { display: flex; flex: 1; min-height: 0; }

  /* ── SIDEBAR ── */
  .sidebar {
    width: 240px; background: var(--dark); border-right: 1px solid var(--border);
    overflow-y: auto; flex-shrink: 0;
  }
  .sidebar::-webkit-scrollbar { width: 4px; }
  .sidebar::-webkit-scrollbar-thumb { background: var(--border); }
  .sidebar h3 {
    font-family: var(--display); font-size: 13px; letter-spacing: 2px;
    color: var(--text-dim); padding: 16px 16px 6px; text-transform: uppercase;
  }
  .qi {
    padding: 8px 16px; cursor: pointer; font-family: var(--mono); font-size: 12px;
    color: var(--text-dim); border-left: 2px solid transparent;
    transition: all 0.1s; display: flex; align-items: center; gap: 8px;
  }
  .qi:hover { background: var(--panel); color: var(--text); border-left-color: var(--border); }
  .qi.active { background: var(--panel-raised); color: var(--red); border-left-color: var(--red); }
  .badge {
    font-size: 9px; padding: 2px 5px; border-radius: 2px;
    font-weight: 700; letter-spacing: 0.5px; margin-left: auto; flex-shrink: 0;
  }
  .badge.q { background: #1a2332; color: var(--blue); }
  .badge.m { background: #2d1a0e; color: var(--amber); }

  /* ── EDITOR AREA ── */
  .editor-area { flex: 1; display: flex; flex-direction: column; min-width: 0; }
  .toolbar {
    background: var(--dark); padding: 8px 20px;
    display: flex; gap: 12px; align-items: center;
    border-bottom: 1px solid var(--border);
  }
  .op-label {
    font-family: var(--display); font-size: 18px; letter-spacing: 1px;
    color: var(--text-bright);
  }
  .btn-run {
    background: transparent; color: var(--green); border: 1px solid var(--green-dim);
    padding: 5px 18px; font-family: var(--mono); font-size: 12px; font-weight: 700;
    cursor: pointer; border-radius: 2px; letter-spacing: 0.5px;
    transition: all 0.15s; text-transform: uppercase;
  }
  .btn-run:hover:not(:disabled) { background: var(--green-dim); color: white; transform: translateY(-1px); }
  .btn-run:disabled { opacity: 0.3; cursor: not-allowed; }
  .timing { font-family: var(--mono); font-size: 11px; color: var(--text-dim); margin-left: auto; }

  /* ── PANES ── */
  .panes { display: flex; flex: 1; min-height: 0; }
  .pane { flex: 1; display: flex; flex-direction: column; min-width: 0; }
  .pane + .pane { border-left: 1px solid var(--border); }
  .pane-label {
    padding: 6px 16px; font-family: var(--display); font-size: 11px;
    letter-spacing: 2px; color: var(--text-dim); background: var(--dark);
    border-bottom: 1px solid var(--border); text-transform: uppercase;
  }

  textarea, .result-box {
    flex: 1; width: 100%; background: var(--panel); color: var(--text);
    border: none; font-family: var(--mono); font-size: 13px;
    padding: 16px 20px; resize: none; line-height: 1.7; tab-size: 2;
    outline: none;
  }
  textarea::placeholder { color: var(--text-dim); }
  .result-box { overflow: auto; white-space: pre-wrap; word-break: break-word; }
  .result-box.err { color: #ef4444; }
  .result-box.ok { color: var(--green); }

  .vars-section { border-top: 1px solid var(--border); flex-shrink: 0; }
  .vars-section textarea { height: 90px; min-height: 60px; background: var(--black); }

  /* ── ANIMATIONS ── */
  @keyframes slideIn { from { opacity: 0; transform: translateX(-8px); } to { opacity: 1; transform: none; } }
  .qi { animation: slideIn 0.2s ease both; }
  .sidebar h3:nth-child(1) ~ .qi { animation-delay: 0.02s; }

  @keyframes pulseGlow {
    0%, 100% { box-shadow: 0 0 0 0 rgba(230, 62, 17, 0); }
    50% { box-shadow: 0 0 12px 2px rgba(230, 62, 17, 0.15); }
  }
  .btn-login:hover { animation: pulseGlow 1.5s infinite; }

  @media (max-width: 900px) {
    .sidebar { display: none; }
    .panes { flex-direction: column; }
  }
</style>
</head>
<body>

<div class="header">
  <div class="logo">ACTION <span>// API EXPLORER</span></div>
  <div class="status-pill off" id="status">DISCONNECTED</div>
</div>

<div class="login-bar">
  <input type="email" id="email" placeholder="email" />
  <input type="password" id="password" placeholder="password" />
  <button class="btn-login" onclick="doLogin()">CONNECT</button>
  <span class="login-msg" id="loginMsg"></span>
</div>

<div class="main">
  <div class="sidebar" id="sidebar"></div>

  <div class="editor-area">
    <div class="toolbar">
      <span class="op-label" id="opName">SELECT QUERY</span>
      <button class="btn-run" id="btnRun" onclick="executeQuery()" disabled>&#9654; RUN</button>
      <span class="timing" id="timing"></span>
    </div>
    <div class="panes">
      <div class="pane">
        <div class="pane-label">QUERY</div>
        <textarea id="queryEditor" placeholder="Write your GraphQL query..." spellcheck="false"></textarea>
        <div class="vars-section">
          <div class="pane-label">VARIABLES</div>
          <textarea id="varsEditor" placeholder="{}" spellcheck="false">{}</textarea>
        </div>
      </div>
      <div class="pane">
        <div class="pane-label">RESPONSE</div>
        <div class="result-box" id="result">Connect and run a query to see results.</div>
      </div>
    </div>
  </div>
</div>

<script>
let QUERIES = {};

fetch("/api/queries").then(r => r.json()).then(catalog => {
  QUERIES = catalog;
  buildSidebar();
});

function buildSidebar() {
  const sidebar = document.getElementById("sidebar");
  sidebar.innerHTML = "";
  for (const [group, queries] of Object.entries(QUERIES)) {
    const h3 = document.createElement("h3");
    h3.textContent = group;
    sidebar.appendChild(h3);
    for (const [name, cfg] of Object.entries(queries)) {
      const div = document.createElement("div");
      div.className = "qi";
      div.innerHTML = `${name}<span class="badge ${cfg.type}">${cfg.type === "q" ? "QUERY" : "MUTATE"}</span>`;
      div.onclick = () => selectQuery(name, cfg, div);
      sidebar.appendChild(div);
    }
  }
}

let activeItem = null;
function selectQuery(name, cfg, el) {
  if (activeItem) activeItem.classList.remove("active");
  el.classList.add("active");
  activeItem = el;
  document.getElementById("queryEditor").value = cfg.query;
  document.getElementById("varsEditor").value = JSON.stringify(cfg.vars, null, 2);
  document.getElementById("opName").textContent = name.toUpperCase();
  document.getElementById("result").textContent = "Press RUN or Ctrl+Enter.";
  document.getElementById("result").className = "result-box";
  document.getElementById("timing").textContent = "";
}

async function doLogin() {
  const email = document.getElementById("email").value;
  const password = document.getElementById("password").value;
  if (!email || !password) return;
  document.getElementById("loginMsg").textContent = "Connecting...";

  try {
    const resp = await fetch("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    const data = await resp.json();
    if (data.ok) {
      document.getElementById("status").textContent = "CONNECTED";
      document.getElementById("status").className = "status-pill on";
      document.getElementById("loginMsg").textContent = email;
      document.getElementById("btnRun").disabled = false;
    } else {
      document.getElementById("status").textContent = "FAILED";
      document.getElementById("status").className = "status-pill off";
      document.getElementById("loginMsg").textContent = data.error || "Unknown error";
    }
  } catch (e) {
    document.getElementById("loginMsg").textContent = e.message;
  }
}

async function executeQuery() {
  const query = document.getElementById("queryEditor").value;
  let vars = {};
  try { vars = JSON.parse(document.getElementById("varsEditor").value || "{}"); } catch(e) {
    document.getElementById("result").textContent = "Invalid JSON in variables:\n" + e.message;
    document.getElementById("result").className = "result-box err";
    return;
  }
  document.getElementById("result").textContent = "Loading...";
  document.getElementById("result").className = "result-box";
  document.getElementById("timing").textContent = "";
  const t0 = performance.now();

  try {
    const resp = await fetch("/api/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, variables: vars }),
    });
    const elapsed = Math.round(performance.now() - t0);
    const data = await resp.json();
    document.getElementById("timing").textContent = elapsed + "ms";
    if (data.errors) {
      document.getElementById("result").textContent = JSON.stringify(data, null, 2);
      document.getElementById("result").className = "result-box err";
    } else {
      document.getElementById("result").textContent = JSON.stringify(data, null, 2);
      document.getElementById("result").className = "result-box ok";
    }
  } catch (e) {
    document.getElementById("result").textContent = "Request failed:\n" + e.message;
    document.getElementById("result").className = "result-box err";
  }
}

document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    e.preventDefault();
    if (!document.getElementById("btnRun").disabled) executeQuery();
  }
});
for (const id of ["queryEditor", "varsEditor"]) {
  document.getElementById(id).addEventListener("keydown", (e) => {
    if (e.key === "Tab") {
      e.preventDefault();
      const el = e.target, s = el.selectionStart;
      el.value = el.value.substring(0, s) + "  " + el.value.substring(el.selectionEnd);
      el.selectionStart = el.selectionEnd = s + 2;
    }
  });
}
</script>
</body>
</html>"""


@app.route("/")
def index():
    return EXPLORER_HTML


@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json()
    if not data or "email" not in data or "password" not in data:
        return jsonify({"ok": False, "error": "Missing email or password"}), 400
    try:
        c = ActionClient()
        c.login(data["email"], data["password"])
        sid = os.urandom(16).hex()
        flask_session["sid"] = sid
        _cleanup_sessions()
        _clients[sid] = (c, time.time())
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})


@app.route("/api/queries")
def api_queries():
    """Serve query catalog from the queries module."""
    catalog = {
        "Auth": {
            "Login": {
                "type": "m",
                "query": q.LOGIN,
                "vars": {"input": {"email": "", "password": ""}},
            },
            "RefreshToken": {
                "type": "m",
                "query": q.REFRESH_TOKEN,
                "vars": {"input": {"refreshToken": ""}},
            },
            "ForgotPassword": {
                "type": "m",
                "query": q.FORGOT_PASSWORD,
                "vars": {"email": ""},
            },
            "ChangePassword": {
                "type": "m",
                "query": q.CHANGE_PASSWORD,
                "vars": {"currentPassword": "", "newPassword": ""},
            },
        },
        "Account": {
            "GetCurrentUser": {"type": "q", "query": q.GET_CURRENT_USER, "vars": {}},
            "GetPreferences": {
                "type": "q",
                "query": q.GET_FULL_ACCOUNT_PREFERENCES,
                "vars": {},
            },
            "GetCustomerInterests": {
                "type": "q",
                "query": q.GET_CUSTOMER_INTERESTS,
                "vars": {},
            },
        },
        "Receipts": {
            "GetReceipts": {"type": "q", "query": q.GET_RECEIPTS, "vars": {}},
            "GetSingleReceipt": {
                "type": "q",
                "query": q.GET_SINGLE_RECEIPT,
                "vars": {"receiptId": ""},
            },
        },
        "Products": {
            "ProductSearch": {
                "type": "q",
                "query": q.PRODUCT_SEARCH,
                "vars": {"input": {"searchTerm": "*", "sortBy": "PRICE_DESC"}},
            },
            "GetProductByCode": {
                "type": "q",
                "query": q.GET_PRODUCT_BY_CODE,
                "vars": {"code": ""},
            },
            "GetProductByEAN": {
                "type": "q",
                "query": q.GET_PRODUCT_BY_EAN,
                "vars": {"ean": ""},
            },
            "GetProductsByCodes": {
                "type": "q",
                "query": q.GET_PRODUCTS_BY_CODES,
                "vars": {"codes": []},
            },
        },
        "Favorites": {
            "GetFavoriteLists": {
                "type": "q",
                "query": q.GET_FAVORITE_LISTS,
                "vars": {},
            },
            "GetFavoriteListItems": {
                "type": "q",
                "query": q.GET_ITEMS_ON_FAVORITE_LIST,
                "vars": {"listId": ""},
            },
            "ShareFavoriteList": {
                "type": "m",
                "query": q.SHARE_FAVORITE_LIST,
                "vars": {"listId": ""},
            },
        },
        "Stores": {
            "GetStores": {
                "type": "q",
                "query": q.GET_STORES,
                "vars": {"input": {"query": "Assen"}},
            },
            "GetStoreDetails": {
                "type": "q",
                "query": q.GET_STORE_DETAILS,
                "vars": {"id": ""},
            },
            "GetPlaceSuggestions": {
                "type": "q",
                "query": q.GET_PLACE_SUGGESTIONS,
                "vars": {"query": ""},
            },
        },
        "Content": {
            "GetWeekdeals": {
                "type": "q",
                "query": q.GET_WEEKDEALS,
                "vars": {"weekOffset": 0},
            },
            "GetLeafletUrls": {"type": "q", "query": q.GET_LEAFLET_URLS, "vars": {}},
            "GetCategoryMenu": {"type": "q", "query": q.GET_CATEGORY_MENU, "vars": {}},
        },
        "Loyalty": {
            "GetTickets": {
                "type": "q",
                "query": q.GET_TICKETS,
                "vars": {"gameType": ""},
            },
        },
    }
    return jsonify(catalog)


@app.route("/api/query", methods=["POST"])
def api_query():
    c = _get_client()
    if not c:
        return jsonify({"errors": [{"message": "Not logged in"}]}), 401
    data = request.get_json()
    if not data or "query" not in data:
        return jsonify({"errors": [{"message": "Missing query"}]}), 400
    try:
        result = c.execute_raw(
            data["query"],
            data.get("variables"),
            data.get("operationName"),
        )
        return jsonify(result)
    except Exception as e:
        return jsonify({"errors": [{"message": str(e)}]})


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Action API GraphQL Explorer")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()

    print("\n  Action API GraphQL Explorer")
    print(f"  -> http://{args.host}:{args.port}\n")
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
