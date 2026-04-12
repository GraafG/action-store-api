"""Flask-based GraphQL Explorer for the Action API."""

import json
import os
import sys

# Add parent dir so action_api is importable when run directly
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, request, jsonify, send_from_directory
from action_api import ActionClient

app = Flask(__name__, static_folder="explorer_static")
app.secret_key = os.urandom(24)

# Per-session client storage (single-user local tool)
_clients: dict[str, ActionClient] = {}


def _get_client() -> ActionClient | None:
    from flask import session
    sid = session.get("sid")
    return _clients.get(sid) if sid else None

EXPLORER_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Action API — GraphQL Explorer</title>
<style>
  :root {
    --action-red: #e63e11;
    --action-dark: #1a1a2e;
    --bg: #0f0f1a;
    --surface: #1a1a2e;
    --surface2: #252540;
    --border: #333355;
    --text: #e0e0f0;
    --text-dim: #8888aa;
    --green: #4ec9b0;
    --blue: #569cd6;
    --yellow: #dcdcaa;
    --orange: #ce9178;
    --purple: #c586c0;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); height: 100vh; display: flex; flex-direction: column; }

  /* Header */
  .header { background: var(--surface); border-bottom: 2px solid var(--action-red); padding: 10px 20px; display: flex; align-items: center; gap: 16px; flex-shrink: 0; }
  .header h1 { font-size: 18px; color: var(--action-red); font-weight: 700; }
  .header .subtitle { color: var(--text-dim); font-size: 13px; }
  .header .status { margin-left: auto; font-size: 12px; padding: 4px 10px; border-radius: 12px; }
  .header .status.ok { background: #1a3a2a; color: var(--green); }
  .header .status.err { background: #3a1a1a; color: #ff6666; }

  /* Login bar */
  .login-bar { background: var(--surface); padding: 10px 20px; display: flex; gap: 10px; align-items: center; border-bottom: 1px solid var(--border); flex-shrink: 0; }
  .login-bar input { background: var(--surface2); border: 1px solid var(--border); color: var(--text); padding: 6px 12px; border-radius: 6px; font-size: 13px; }
  .login-bar input[type=email] { width: 240px; }
  .login-bar input[type=password] { width: 180px; }
  .login-bar button { background: var(--action-red); color: white; border: none; padding: 6px 16px; border-radius: 6px; cursor: pointer; font-size: 13px; font-weight: 600; }
  .login-bar button:hover { filter: brightness(1.15); }
  .login-bar .token-info { color: var(--text-dim); font-size: 12px; margin-left: 8px; }

  /* Main layout */
  .main { display: flex; flex: 1; min-height: 0; }

  /* Sidebar */
  .sidebar { width: 260px; background: var(--surface); border-right: 1px solid var(--border); overflow-y: auto; flex-shrink: 0; }
  .sidebar h3 { padding: 12px 16px 6px; font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: var(--text-dim); }
  .sidebar .query-item { padding: 7px 16px; cursor: pointer; font-size: 13px; color: var(--text); border-left: 3px solid transparent; }
  .sidebar .query-item:hover { background: var(--surface2); border-left-color: var(--action-red); }
  .sidebar .query-item.active { background: var(--surface2); border-left-color: var(--action-red); color: var(--action-red); }
  .sidebar .query-item .badge { font-size: 10px; padding: 1px 6px; border-radius: 8px; margin-left: 6px; font-weight: 600; }
  .sidebar .query-item .badge.q { background: #1a3040; color: var(--blue); }
  .sidebar .query-item .badge.m { background: #3a1a30; color: var(--purple); }

  /* Editor area */
  .editor-area { flex: 1; display: flex; flex-direction: column; min-width: 0; }
  .editor-toolbar { background: var(--surface); padding: 8px 16px; display: flex; gap: 10px; align-items: center; border-bottom: 1px solid var(--border); flex-shrink: 0; }
  .editor-toolbar .op-name { color: var(--yellow); font-family: 'Cascadia Code', 'Fira Code', monospace; font-size: 14px; }
  .btn-run { background: var(--green); color: var(--action-dark); border: none; padding: 6px 20px; border-radius: 6px; cursor: pointer; font-size: 13px; font-weight: 700; display: flex; align-items: center; gap: 6px; }
  .btn-run:hover { filter: brightness(1.15); }
  .btn-run:disabled { opacity: 0.5; cursor: not-allowed; }

  .panes { display: flex; flex: 1; min-height: 0; }
  .pane { flex: 1; display: flex; flex-direction: column; min-width: 0; }
  .pane-header { padding: 6px 16px; font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: var(--text-dim); background: var(--surface); border-bottom: 1px solid var(--border); flex-shrink: 0; }
  .pane + .pane { border-left: 1px solid var(--border); }

  textarea, .result-area {
    flex: 1; width: 100%; background: var(--bg); color: var(--text); border: none;
    font-family: 'Cascadia Code', 'Fira Code', 'Consolas', monospace; font-size: 13px;
    padding: 16px; resize: none; line-height: 1.6; tab-size: 2;
  }
  textarea:focus { outline: none; }
  .result-area { overflow: auto; white-space: pre-wrap; word-break: break-word; }
  .result-area.error { color: #ff6666; }
  .result-area.success { color: var(--green); }

  /* Variables pane */
  .vars-section { border-top: 1px solid var(--border); flex-shrink: 0; }
  .vars-section textarea { height: 100px; min-height: 60px; }

  /* Schema viewer */
  .schema-tree { padding: 12px; font-size: 13px; font-family: monospace; }
  .schema-tree details { margin-left: 16px; }
  .schema-tree summary { cursor: pointer; padding: 2px 0; color: var(--blue); }
  .schema-tree .field { padding: 2px 0 2px 16px; color: var(--text); }
  .schema-tree .type { color: var(--yellow); }
  .schema-tree .arg { color: var(--orange); }

  .timing { color: var(--text-dim); font-size: 12px; margin-left: auto; }

  @media (max-width: 900px) {
    .sidebar { display: none; }
    .panes { flex-direction: column; }
  }
</style>
</head>
<body>

<div class="header">
  <h1>⚡ Action API Explorer</h1>
  <span class="subtitle">GraphQL Playground</span>
  <span id="status" class="status err">Not connected</span>
</div>

<div class="login-bar">
  <input type="email" id="email" placeholder="Email" />
  <input type="password" id="password" placeholder="Password" />
  <button onclick="doLogin()">🔑 Login</button>
  <span id="tokenInfo" class="token-info"></span>
</div>

<div class="main">
  <div class="sidebar" id="sidebar"></div>

  <div class="editor-area">
    <div class="editor-toolbar">
      <span class="op-name" id="opName">Select a query →</span>
      <button class="btn-run" id="btnRun" onclick="executeQuery()" disabled>▶ Run</button>
      <span class="timing" id="timing"></span>
    </div>
    <div class="panes">
      <div class="pane">
        <div class="pane-header">Query</div>
        <textarea id="queryEditor" placeholder="Write your GraphQL query here..." spellcheck="false"></textarea>
        <div class="vars-section">
          <div class="pane-header">Variables (JSON)</div>
          <textarea id="varsEditor" placeholder="{}" spellcheck="false">{}</textarea>
        </div>
      </div>
      <div class="pane">
        <div class="pane-header">Result</div>
        <div class="result-area" id="result">Login and run a query to see results here.</div>
      </div>
    </div>
  </div>
</div>

<script>
const QUERIES = {
  "Auth": {
    "Login": { type: "m", query: `mutation Login($input: LoginInput!) {\n  login(input: $input) {\n    result { accessToken refreshToken }\n    error { type }\n  }\n}`, vars: { input: { email: "", password: "" } } },
    "RefreshToken": { type: "m", query: `mutation RefreshToken($input: RefreshTokenInput!) {\n  refreshToken(input: $input) {\n    accessToken refreshToken\n  }\n}`, vars: { input: { refreshToken: "" } } },
    "ForgotPassword": { type: "m", query: `mutation ForgotPassword($email: String!) {\n  forgotPassword(email: $email)\n}`, vars: { email: "" } },
    "ChangePassword": { type: "m", query: `mutation ChangePassword($currentPassword: String!, $newPassword: String!) {\n  changePasswordV2(currentPassword: $currentPassword, newPassword: $newPassword) {\n    success error { message type }\n  }\n}`, vars: { currentPassword: "", newPassword: "" } },
  },
  "Account": {
    "GetCurrentUser": { type: "q", query: `query GetCurrentUser {\n  currentUser {\n    id firstName lastName dateOfBirth email\n    loyaltyCard { matrixCode }\n    personalisationConsent crmId\n  }\n}`, vars: {} },
    "UpdateUserData": { type: "m", query: `mutation UpdateUserData($firstName: String!, $lastName: String!, $dob: String!) {\n  updateUserData(firstName: $firstName, lastName: $lastName, dob: $dob) {\n    success\n  }\n}`, vars: { firstName: "", lastName: "", dob: "" } },
    "GetPreferences": { type: "q", query: `query FullAccountPreferences {\n  fullAccountPreferences {\n    promoNewsletterOptIn\n    inspirationNewsLetterOptIn\n    reviewOptIn\n  }\n}`, vars: {} },
    "GetCustomerInterests": { type: "q", query: `query GetCustomerInterests {\n  customerInterests {\n    interests { key enabled label }\n    living { key enabled label options { key enabled label } }\n  }\n}`, vars: {} },
  },
  "Receipts": {
    "GetReceipts": { type: "q", query: `query GetReceipts($offset: String) {\n  receiptList(offset: $offset) {\n    receipts {\n      id dateTime\n      store { name id }\n      price { currency total }\n    }\n    offset\n  }\n}`, vars: {} },
    "GetSingleReceipt": { type: "q", query: `query GetSingleReceipt($receiptId: String!) {\n  receipt(id: $receiptId) {\n    receiptNumber dateTime\n    store { address }\n    price {\n      currency total subTotal\n      employeeDiscount otherDiscounts\n      vat {\n        total { vatAmount totalIncludingVat totalExcludingVat }\n        perPercentage {\n          percentage\n          specification { vatAmount totalIncludingVat totalExcludingVat }\n        }\n      }\n    }\n    totalQuantity barcode qrCode\n    products {\n      code description totalPrice\n      price { adjustedSalesPrice regularSalesPrice }\n      quantity\n    }\n    paymentMethods membershipId warrantyYears\n  }\n}`, vars: { receiptId: "" } },
  },
  "Products": {
    "ProductSearch": { type: "q", query: `query ProductSearch($input: SearchProductsInput!) {\n  searchProducts(input: $input) {\n    productResults {\n      searchProducts {\n        product {\n          code category description href\n          image isDeal isNew\n          price {\n            currencyCode\n            current { amount formatted }\n          }\n        }\n      }\n      pagination { numberOfPages numberOfResults }\n    }\n  }\n}`, vars: { input: { searchTerm: "*", sortBy: "PRICE_DESC" } } },
    "GetProductByCode": { type: "q", query: `query GetProductDetailsByCode($code: String!) {\n  product(code: $code) {\n    __typename\n    ... on Product {\n      code category description href\n      image isDeal isNew aisleName assets\n      brandInfo { name url brandId }\n      price {\n        currencyCode\n        current { amount formatted }\n      }\n    }\n  }\n}`, vars: { code: "" } },
    "GetProductByEAN": { type: "q", query: `query GetProductCodeFromEan($ean: String!) {\n  productByEan(ean: $ean) {\n    __typename\n    ... on Product { code }\n  }\n}`, vars: { ean: "" } },
    "GetProductsByCodes": { type: "q", query: `query GetProductsByCodes($codes: [String!]!) {\n  products(codes: $codes) {\n    code description href image\n    price { currencyCode current { amount formatted } }\n  }\n}`, vars: { codes: [] } },
  },
  "Favorites": {
    "GetFavoriteLists": { type: "q", query: `query GetFavoriteLists {\n  favoritesGetListsV2 {\n    maxProductsPerList\n    lists {\n      id name isDefault\n      lastModifiedDateTime createdAtDateTime\n    }\n  }\n}`, vars: {} },
    "GetFavoriteListItems": { type: "q", query: `query GetItemsOnFavoriteList($listId: String!) {\n  favoritesGetList(id: $listId) {\n    items {\n      amount isStruckThrough\n      product {\n        code description href image\n        price { currencyCode current { amount formatted } }\n      }\n    }\n  }\n}`, vars: { listId: "" } },
    "DeleteFavoriteList": { type: "m", query: `mutation DeleteFavoriteList($listId: String!) {\n  favoritesDeleteList(id: $listId) { success }\n}`, vars: { listId: "" } },
    "ShareFavoriteList": { type: "m", query: `mutation ShareFavoriteList($listId: String!) {\n  shareFavoriteList(listId: $listId) { sharedFavoriteListId }\n}`, vars: { listId: "" } },
  },
  "Stores": {
    "GetStores": { type: "q", query: `query GetStores($input: SearchInput) {\n  storeSearchV2(input: $input) {\n    id name\n    address {\n      street houseNumber houseNumberExtra\n      postalCode city\n    }\n  }\n}`, vars: { input: { query: "Assen" } } },
    "GetStoreDetails": { type: "q", query: `query GetStoreDetails($id: ID!) {\n  storeDetails(id: $id) {\n    id name\n    address {\n      street houseNumber houseNumberExtra\n      postalCode city\n    }\n  }\n}`, vars: { id: "" } },
    "GetPlaceSuggestions": { type: "q", query: `query GetPlaceSuggestions($query: String!) {\n  getPlaceSuggestions(query: $query) {\n    displayLines\n    geoLocation { lat long }\n  }\n}`, vars: { query: "" } },
  },
  "Content": {
    "GetWeekdeals": { type: "q", query: `query GetWeekdeals($weekOffset: Int) {\n  weekdeals(weekOffset: $weekOffset) {\n    promotion { label startDate endDate }\n    nextPromotion { label }\n  }\n}`, vars: { weekOffset: 0 } },
    "GetLeafletUrls": { type: "q", query: `query GetCmsLeafletUrls {\n  cmsLeafletUrls {\n    nextWeekdeals presents weekdeals\n  }\n}`, vars: {} },
    "GetCategoryMenu": { type: "q", query: `query GetCategoryMenu {\n  categoryMenu {\n    featuredLinks { title imageUrl href }\n    categories {\n      id name path level imageUrl\n      subCategories {\n        id name path level imageUrl\n        subCategories { id name path level imageUrl }\n      }\n    }\n  }\n}`, vars: {} },
  },
  "Loyalty": {
    "GetTickets": { type: "q", query: `query GetTickets($gameType: LoyaltyGamesGameType!) {\n  loyaltyGamesTickets(gameType: $gameType) {\n    tickets { __typename }\n  }\n}`, vars: { gameType: "" } },
    "GetParticipateQuestion": { type: "q", query: `query GetLoyaltyGamesParticipateQuestion($gameType: LoyaltyGamesGameType!) {\n  loyaltyGamesParticipateQuestion(gameType: $gameType) {\n    id questionText\n    answers { id text }\n  }\n}`, vars: { gameType: "" } },
  },
};

// Build sidebar
const sidebar = document.getElementById("sidebar");
for (const [group, queries] of Object.entries(QUERIES)) {
  const h3 = document.createElement("h3");
  h3.textContent = group;
  sidebar.appendChild(h3);
  for (const [name, cfg] of Object.entries(queries)) {
    const div = document.createElement("div");
    div.className = "query-item";
    div.innerHTML = `${name} <span class="badge ${cfg.type}">${cfg.type === "q" ? "Q" : "M"}</span>`;
    div.onclick = () => selectQuery(name, cfg, div);
    sidebar.appendChild(div);
  }
}

let activeItem = null;
function selectQuery(name, cfg, el) {
  if (activeItem) activeItem.classList.remove("active");
  el.classList.add("active");
  activeItem = el;
  document.getElementById("queryEditor").value = cfg.query;
  document.getElementById("varsEditor").value = JSON.stringify(cfg.vars, null, 2);
  document.getElementById("opName").textContent = name;
  document.getElementById("result").textContent = "Press ▶ Run to execute this query.";
  document.getElementById("result").className = "result-area";
  document.getElementById("timing").textContent = "";
}

async function doLogin() {
  const email = document.getElementById("email").value;
  const password = document.getElementById("password").value;
  if (!email || !password) return;

  try {
    const resp = await fetch("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    const data = await resp.json();
    if (data.ok) {
      document.getElementById("status").textContent = "● Connected";
      document.getElementById("status").className = "status ok";
      document.getElementById("tokenInfo").textContent = "Logged in as " + email;
      document.getElementById("btnRun").disabled = false;
    } else {
      document.getElementById("status").textContent = "● Login failed";
      document.getElementById("status").className = "status err";
      document.getElementById("tokenInfo").textContent = data.error || "Unknown error";
    }
  } catch (e) {
    document.getElementById("status").textContent = "● Error";
    document.getElementById("status").className = "status err";
    document.getElementById("tokenInfo").textContent = e.message;
  }
}

async function executeQuery() {
  const query = document.getElementById("queryEditor").value;
  let vars = {};
  try { vars = JSON.parse(document.getElementById("varsEditor").value || "{}"); } catch(e) {
    document.getElementById("result").textContent = "Invalid JSON in variables:\n" + e.message;
    document.getElementById("result").className = "result-area error";
    return;
  }

  document.getElementById("result").textContent = "Loading...";
  document.getElementById("result").className = "result-area";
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

    document.getElementById("timing").textContent = elapsed + " ms";
    if (data.errors) {
      document.getElementById("result").textContent = JSON.stringify(data, null, 2);
      document.getElementById("result").className = "result-area error";
    } else {
      document.getElementById("result").textContent = JSON.stringify(data, null, 2);
      document.getElementById("result").className = "result-area success";
    }
  } catch (e) {
    document.getElementById("result").textContent = "Request failed:\n" + e.message;
    document.getElementById("result").className = "result-area error";
  }
}

// Ctrl+Enter to run
document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    e.preventDefault();
    if (!document.getElementById("btnRun").disabled) executeQuery();
  }
});

// Tab key in editors
for (const id of ["queryEditor", "varsEditor"]) {
  document.getElementById(id).addEventListener("keydown", (e) => {
    if (e.key === "Tab") {
      e.preventDefault();
      const el = e.target;
      const start = el.selectionStart;
      el.value = el.value.substring(0, start) + "  " + el.value.substring(el.selectionEnd);
      el.selectionStart = el.selectionEnd = start + 2;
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
    from flask import session
    data = request.get_json()
    try:
        c = ActionClient()
        c.login(data["email"], data["password"])
        sid = os.urandom(16).hex()
        session["sid"] = sid
        _clients[sid] = c
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})


@app.route("/api/query", methods=["POST"])
def api_query():
    c = _get_client()
    if not c:
        return jsonify({"errors": [{"message": "Not logged in"}]}), 401
    data = request.get_json()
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

    print(f"\n  Action API GraphQL Explorer")
    print(f"  -> http://{args.host}:{args.port}\n")
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
