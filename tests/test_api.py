from fastapi.testclient import TestClient
from api.server import app
from tests.helpers import needs_models, sample_policy


@needs_models
def test_health():
    with TestClient(app) as c:
        r = c.get("/health")
        assert r.status_code == 200 and len(r.json()["categories"]) == 10


@needs_models
def test_analyse():
    with TestClient(app) as c:
        r = c.post("/analyse", json={"text": sample_policy()})
        assert r.status_code == 200 and r.json()["n_segments"] == 8


@needs_models
def test_bad_requests():
    with TestClient(app) as c:
        assert c.post("/analyse", json={"text": "  "}).status_code == 400
        assert c.post("/analyse", json={"text": "a" * 400001}).status_code == 413
        assert c.post("/dark-patterns", json={"texts": ["x"], "threshold": 2}).status_code == 400


@needs_models
def test_dark_patterns():
    with TestClient(app) as c:
        r = c.post("/dark-patterns", json={"texts": ["Only 2 left!", "Add to cart"]})
        assert r.status_code == 200 and r.json()["n_checked"] == 2


@needs_models
def test_cors_allows_extensions_only():
    with TestClient(app) as c:
        h = {"Origin": "chrome-extension://abc", "Access-Control-Request-Method": "POST"}
        assert c.options("/analyse", headers=h).headers.get("access-control-allow-origin") == "chrome-extension://abc"
        h["Origin"] = "https://evil.example.com"
        assert "access-control-allow-origin" not in c.options("/analyse", headers=h).headers
