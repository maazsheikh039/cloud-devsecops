def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json()["database"] == "ok"

def test_list_empty(client):
    resp = client.get("/api/items")
    assert resp.status_code == 200
    assert resp.get_json() == {"count": 0, "items": []}

def test_create_item_returns_201_and_location(client):
    resp = client.post("/api/items", json={"name": "Laptop", "quantity": 4})
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["category"] == "general"
    assert resp.headers["Location"] == f"/api/items/{body['id']}"

def test_create_validation_errors(client):
    resp = client.post("/api/items", json={"name": "", "quantity": True})
    assert resp.status_code == 422
    details = resp.get_json()["details"]
    assert set(details) == {"name", "quantity"}

def test_create_rejects_non_json(client):
    resp = client.post("/api/items", data="hello", content_type="text/plain")
    assert resp.status_code == 400
    assert resp.get_json()["status"] == 400

def test_duplicate_name_conflict(client, make_item):
    make_item(name="Switch")
    resp = client.post("/api/items", json={"name": "Switch", "quantity": 1})
    assert resp.status_code == 409

def test_get_missing_item_404(client):
    resp = client.get("/api/items/12345")
    assert resp.status_code == 404
    assert resp.is_json

def test_filter_by_category(client, make_item):
    make_item(name="A", category="network")
    make_item(name="B", category="laptops")
    resp = client.get("/api/items?category=network")
    assert [i["name"] for i in resp.get_json()["items"]] == ["A"]

def test_report_escapes_html(client, make_item):
    make_item(name="<b>bold</b>", quantity=1)
    html = client.get("/report").get_data(as_text=True)
    assert "&lt;b&gt;bold&lt;/b&gt;" in html
    assert 'class="low-stock"' in html

def test_update_item(client, make_item):
    item = make_item(name="Old", quantity=1, category="x")
    resp = client.put(f"/api/items/{item['id']}", json={"name": "New", "quantity": 9})
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["name"] == "New"
    assert body["quantity"] == 9
    assert body["category"] == "x"
    assert client.put("/api/items/9999", json={"name": "Z", "quantity": 1}).status_code == 404

def test_delete_item(client, make_item):
    item = make_item(name="Temp")
    resp = client.delete(f"/api/items/{item['id']}")
    assert resp.status_code == 204
    assert resp.data == b""
    assert client.get(f"/api/items/{item['id']}").status_code == 404
