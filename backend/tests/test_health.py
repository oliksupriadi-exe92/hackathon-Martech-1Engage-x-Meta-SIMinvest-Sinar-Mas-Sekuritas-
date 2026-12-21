from fastapi.testclient import TestClient

from app import main as main_module

client = TestClient(main_module.app)


def test_health_returns_ok_when_db_connected(monkeypatch):
    monkeypatch.setattr(main_module, "check_db_connection", lambda: (True, None))
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert data["is_simulation"] is True


def test_health_returns_degraded_when_db_disconnected(monkeypatch):
    monkeypatch.setattr(
        main_module, "check_db_connection", lambda: (False, "connection refused")
    )
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "degraded"
    assert data["database"] == "disconnected"
    assert data["is_simulation"] is True
