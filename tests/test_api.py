import os

from fastapi.testclient import TestClient

os.environ["MOCK_INFERENCE"] = "true"
os.environ["RATE_LIMIT_REQUESTS"] = "2"
os.environ["RATE_LIMIT_WINDOW_SECONDS"] = "60"

from app.main import app
from app.services.request_queue import LONG_PREFIX


def test_health() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_metrics_shape() -> None:
    with TestClient(app) as client:
        response = client.get("/metrics")

    assert response.status_code == 200
    assert "llm_queue_depth" in response.text


def test_metrics_json_shape() -> None:
    with TestClient(app) as client:
        response = client.get("/metrics/json")

    assert response.status_code == 200
    assert "queue_size" in response.json()


def test_chat_uses_queue_and_worker() -> None:
    with TestClient(app) as client:
        response = client.post("/chat", json={"prompt": "hello", "max_tokens": 16})

    body = response.json()
    assert response.status_code == 200
    assert body["text"] == f"mock response: {LONG_PREFIX}\n\nhello"[:215]
    assert body["worker_id"].startswith("worker-")


def test_chat_rate_limit() -> None:
    with TestClient(app) as client:
        first = client.post("/chat", json={"prompt": "one", "max_tokens": 16})
        second = client.post("/chat", json={"prompt": "two", "max_tokens": 16})
        third = client.post("/chat", json={"prompt": "three", "max_tokens": 16})

    assert first.status_code == 200
    assert second.status_code == 200
    assert third.status_code == 429
    assert third.json()["detail"] == "rate limit exceeded"
