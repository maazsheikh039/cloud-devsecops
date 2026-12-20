import copy
from functools import wraps
from flask import (
    Flask, request, redirect, url_for, session, flash,
    jsonify, render_template_string
)

app = Flask(__name__)
app.secret_key = "opsinventory-lab-key"

USERS = {"admin": "s3cret"}
PREFIX = {"Hardware": "HW", "Software": "SW", "Network": "NW"}
SEED = [
    {"sku": "HW-001", "name": "Rack Server R740", "category": "Hardware", "qty": 4, "critical": True},
    {"sku": "HW-002", "name": "Core Switch 48p", "category": "Network", "qty": 2, "critical": True},
    {"sku": "SW-001", "name": "Backup Agent", "category": "Software", "qty": 25, "critical": False},
    {"sku": "NW-001", "name": "Edge Firewall", "category": "Network", "qty": 1, "critical": True},
    {"sku": "HW-003", "name": "UPS 3kVA", "category": "Hardware", "qty": 6, "critical": False},
]
STATE = {"items": copy.deepcopy(SEED), "counter": 100}

LAYOUT = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{{ title }} - OpsInventory</title>
<style>
body { font-family: sans-serif; margin: 2em; }
nav a { margin-right: 1em; }
.flash { padding: .5em; margin: 1em 0; border: 1px solid #888; }
.flash.error { background: #fdd; } .flash.success { background: #dfd; }
table { border-collapse: collapse; } td, th { border: 1px solid #ccc; padding: .3em .6em; }
tr.critical td.crit { color: #b00; font-weight: bold; }
label { display: block; margin-top: .6em; }
</style>
</head>
<body>
<nav id="main-nav">
{% if session.get('user') %}
<a href="/inventory">Inventory</a>
<a href="/add">Add item</a>
<a href="/reports">Reports</a>
<a href="/logout" id="logout-link">Logout</a>
<span id="current-user">{{ session['user'] }}</span>
{% endif %}
</nav>
{% with msgs = get_flashed_messages(with_categories=true) %}
{% for cat, m in msgs %}<div class="flash {{ cat }}" id="flash">{{ m }}</div>{% endfor %}
{% endwith %}
<main>{{ body|safe }}</main>
</body>
</html>"""

LOGIN_BODY = """<h1>Sign in</h1>
<form id="login-form" method="post" action="/login">
<label for="username">Username</label><input id="username" name="username" type="text">
<label for="password">Password</label><input id="password" name="password" type="password">
<button id="login-btn" type="submit">Sign in</button>
</form>"""

INVENTORY_BODY = """<h1>Inventory</h1>
<p id="item-count">{{ items | length }} items</p>
<table id="inventory-table">
<thead><tr><th>SKU</th><th>Name</th><th>Category</th><th>Qty</th><th>Critical</th><th>Action</th></tr></thead>
<tbody>
{% for it in items %}
<tr data-sku="{{ it.sku }}" class="{{ 'critical' if it.critical else '' }}">
<td class="sku">{{ it.sku }}</td><td class="name">{{ it.name }}</td>
<td class="category">{{ it.category }}</td><td class="qty">{{ it.qty }}</td>
<td class="crit">{{ 'yes' if it.critical else 'no' }}</td>
<td><form method="post" action="/delete/{{ it.sku }}" onsubmit="return confirm('Delete {{ it.sku }}?');">
<button type="submit" class="delete-btn">Delete</button></form></td>
</tr>
{% endfor %}
</tbody>
</table>"""

ADD_BODY = """<h1>Add item</h1>
<form id="add-form" method="post" action="/add">
<label for="name">Name</label><input id="name" name="name" type="text">
<label for="category">Category</label>
<select id="category" name="category">
<option value="">-- choose --</option>
<option value="Hardware">Hardware</option>
<option value="Software">Software</option>
<option value="Network">Network</option>
</select>
<label for="qty">Quantity</label><input id="qty" name="qty" type="number" value="1" min="0">
<label><input id="critical" name="critical" type="checkbox"> Critical asset</label>
<button id="save-btn" type="submit">Save</button>
</form>"""

REPORTS_BODY = """<h1>Reports</h1>
<div id="report-status">Loading report...</div>
<ul id="report-list"></ul>
<div id="export-area"></div>
<p><a id="popout-link" href="/widget" target="_blank">Open status in new window</a></p>
<iframe id="status-frame" name="status-frame" src="/widget" width="400" height="80"></iframe>
<script>
setTimeout(function () {
  fetch('/api/report').then(function (r) { return r.json(); }).then(function (d) {
    document.getElementById('report-status').textContent = 'Report ready';
    var ul = document.getElementById('report-list');
    d.categories.forEach(function (c) {
      var li = document.createElement('li');
      li.className = 'report-row';
      li.textContent = c.name + ': ' + c.qty;
      ul.appendChild(li);
    });
    var b = document.createElement('button');
    b.id = 'export-btn';
    b.textContent = 'Export CSV';
    b.onclick = function () { alert('Export queued: ' + d.total + ' units'); };
    document.getElementById('export-area').appendChild(b);
  });
}, 3000);
</script>"""

WIDGET = """<!doctype html><html><head><meta charset="utf-8"><title>Status Widget</title></head>
<body><p id="widget-status">All systems nominal</p></body></html>"""

def page(title, body_tpl, **ctx):
    body = render_template_string(body_tpl, **ctx)
    return render_template_string(LAYOUT, title=title, body=body)

def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper

@app.route("/")
def index():
    return redirect(url_for("inventory") if "user" in session else url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form.get("username", "")
        p = request.form.get("password", "")
        if u and USERS.get(u) == p:
            session["user"] = u
            flash(f"Welcome, {u}", "success")
            return redirect(url_for("inventory"))
        flash("Invalid username or password", "error")
        return redirect(url_for("login"))
    return page("Sign in", LOGIN_BODY)

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out", "info")
    return redirect(url_for("login"))

@app.route("/inventory")
@login_required
def inventory():
    return page("Inventory", INVENTORY_BODY, items=STATE["items"])

@app.route("/add", methods=["GET", "POST"])
@login_required
def add():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "")
        if not name or category not in PREFIX:
            flash("Name and category are required", "error")
            return redirect(url_for("add"))
        try:
            qty = int(request.form.get("qty") or 0)
        except ValueError:
            qty = 0
        STATE["counter"] += 1
        sku = f"{PREFIX[category]}-{STATE['counter']}"
        STATE["items"].append({
            "sku": sku,
            "name": name,
            "category": category,
            "qty": qty,
            "critical": "critical" in request.form,
        })
        flash(f"Item '{name}' added as {sku}", "success")
        return redirect(url_for("inventory"))
    return page("Add item", ADD_BODY)

@app.route("/delete/<sku>", methods=["POST"])
@login_required
def delete(sku):
    STATE["items"] = [i for i in STATE["items"] if i["sku"] != sku]
    flash(f"Item {sku} deleted", "success")
    return redirect(url_for("inventory"))

@app.route("/reports")
@login_required
def reports():
    return page("Reports", REPORTS_BODY)

@app.route("/widget")
def widget():
    return WIDGET

@app.route("/api/report")
def api_report():
    totals = {}
    for it in STATE["items"]:
        totals[it["category"]] = totals.get(it["category"], 0) + it["qty"]
    cats = [{"name": k, "qty": v} for k, v in sorted(totals.items())]
    return jsonify(categories=cats, total=sum(totals.values()))

@app.route("/api/items")
def api_items():
    return jsonify(STATE["items"])

@app.route("/api/reset", methods=["POST"])
def api_reset():
    STATE["items"] = copy.deepcopy(SEED)
    STATE["counter"] = 100
    return jsonify(status="reset", count=len(STATE["items"]))

@app.route("/health")
def health():
    return "ok"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
