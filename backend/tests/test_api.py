from main import app
from tests.conftest import CRITICAL, STANDARD


def test_health_reports_model_loaded(client):
    assert client.get("/health").json() == {"status": "ok", "model_loaded": True}


def test_post_triage_returns_prediction(client):
    r = client.post("/api/triage", json=CRITICAL)
    assert r.status_code == 201
    body = r.json()
    assert body["prediction"]["predicted_priority"] == "Critical"
    assert 0 < body["prediction"]["confidence_score"] <= 1
    assert body["created_at"].endswith(("Z", "+00:00"))  # timezone-aware UTC


def test_invalid_payload_returns_422_with_field_error(client):
    r = client.post("/api/triage", json={**STANDARD, "heart_rate": 999})
    assert r.status_code == 422
    assert "heart_rate" in str(r.json()["detail"])


def test_missing_field_returns_422(client):
    bad = dict(STANDARD)
    del bad["age"]
    assert client.post("/api/triage", json=bad).status_code == 422


def test_queue_orders_critical_before_standard(client):
    client.post("/api/triage", json=STANDARD)
    client.post("/api/triage", json=CRITICAL)
    queue = client.get("/api/queue").json()
    ranks = [p["prediction"]["predicted_priority"] for p in queue]
    order = {"Critical": 0, "Urgent": 1, "Standard": 2}
    assert [order[r] for r in ranks] == sorted(order[r] for r in ranks)
    assert ranks[0] == "Critical"


def test_queue_same_priority_oldest_first(client):
    first = client.post("/api/triage", json={**CRITICAL, "patient_name": "First"}).json()
    client.post("/api/triage", json={**CRITICAL, "patient_name": "Second"})
    crit = [p for p in client.get("/api/queue").json() if p["prediction"]["predicted_priority"] == "Critical"]
    names = [p["patient_name"] for p in crit]
    assert names.index("First") < names.index("Second")
    assert first["id"] in [p["id"] for p in crit]


def test_queue_limit_validated(client):
    assert client.get("/api/queue?limit=0").status_code == 422
    assert client.get("/api/queue?limit=501").status_code == 422
    assert len(client.get("/api/queue?limit=1").json()) <= 1


def test_503_when_model_not_loaded(client):
    app.state.model_bundle = None
    r = client.post("/api/triage", json=STANDARD)
    assert r.status_code == 503
    assert client.get("/health").json()["model_loaded"] is False


def test_inference_failure_returns_500_and_saves_nothing(client, bundle):
    before = len(client.get("/api/queue?limit=500").json())

    class Broken:
        def predict_proba(self, _):
            raise RuntimeError("boom")

    app.state.model_bundle = {**bundle, "pipeline": Broken()}
    r = client.post("/api/triage", json=STANDARD)
    assert r.status_code == 500
    app.state.model_bundle = bundle
    assert len(client.get("/api/queue?limit=500").json()) == before


def test_lifespan_loads_model_from_file(tmp_path, monkeypatch, bundle):
    import joblib
    from fastapi.testclient import TestClient

    import main

    path = tmp_path / "m.pkl"
    joblib.dump(bundle, path)
    monkeypatch.setattr(main, "MODEL_PATH", path)
    with TestClient(main.app) as c:
        assert c.get("/health").json()["model_loaded"] is True
