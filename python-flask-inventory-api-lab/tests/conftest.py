import pytest
from app import create_app
from app.extensions import db

@pytest.fixture
def app():
    app = create_app("config.TestConfig")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def make_item(client):
    """Factory fixture: create an item through the API and return its JSON."""
    def _make(name="Widget", quantity=10, **extra):
        payload = {"name": name, "quantity": quantity, **extra}
        resp = client.post("/api/items", json=payload)
        assert resp.status_code == 201, resp.get_json()
        return resp.get_json()
    return _make
