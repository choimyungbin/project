import os

from fastapi.testclient import TestClient

os.environ["MOCK_INFERENCE"] = "true"

from app.main import app


def test_health() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_metrics_shape() -> None:
    with TestClient(app) as client:
        response = client.get("/metrics")

    assert response.status_code == 200
    assert "queue_size" in response.json()


def test_chat_uses_queue_and_worker() -> None:
    with TestClient(app) as client:
        response = client.post("/chat", json={"prompt": "hello", "max_tokens": 16})

    body = response.json()
    assert response.status_code == 200
    assert body["text"] == "mock response: hello"
    assert body["worker_id"].startswith("worker-")
