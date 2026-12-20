import pytest
import requests
from opstool.api import build_session, check_endpoint

BASE = "http://127.0.0.1:8080"

def _httpbin_up() -> bool:
    try:
        return requests.get(BASE + "/get", timeout=1).ok
    except requests.RequestException:
        return False

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not _httpbin_up(), reason="httpbin container not running"),
]

def test_get_ok():
    r = check_endpoint(build_session(1, 0.1), BASE, "/get", 2)
    assert r["ok"] and r["status"] == 200 and r["error"] is None

def test_503_is_classified_after_retries():
    r = check_endpoint(build_session(2, 0.1), BASE, "/status/503", 2)
    assert not r["ok"] and r["status"] == 503 and r["error"] == "HTTP 503"

def test_post_echoes_json():
    resp = build_session(0, 0).post(BASE + "/post", json={"a": 1}, timeout=2)
    assert resp.json()["json"] == {"a": 1}
