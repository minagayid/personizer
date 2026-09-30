from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_is_local_and_deterministic() -> None:
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "mode": "skill-sandbox"}


def test_workflow_exports_trace_and_rejects_privilege_escalation():
    with TestClient(app) as client:
        payload = {"fixture_id": "fixture-001", "session_id": "demo-001"}
        response = client.post("/workflows/protocol-review", json=payload)
        assert response.status_code == 200
        result = response.json()
        assert result["state"] == "completed"
        assert [e["tool"] for e in result["trace"]] == [
            "retrieve_protocol",
            "request_review",
        ]
        assert result["external_actions"] == []
        assert (
            client.post(
                "/workflows/protocol-review", json={**payload, "role": "operator"}
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/workflows/protocol-review",
                json={**payload, "fixture_id": "patient-1"},
            ).status_code
            == 422
        )
