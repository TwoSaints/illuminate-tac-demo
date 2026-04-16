import logging
import pytest
from fastapi.testclient import TestClient
from server import app

client = TestClient(app)


def test_middleware_does_not_alter_health_response():
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert "status" in body


def test_middleware_logs_method_and_path(caplog):
    with caplog.at_level(logging.INFO):
        client.get("/api/health")
    log_text = " ".join(caplog.messages)
    assert "GET" in log_text
    assert "/api/health" in log_text


def test_middleware_logs_timestamp(caplog):
    import re
    with caplog.at_level(logging.INFO):
        client.get("/api/health")
    log_text = " ".join(caplog.messages)
    assert re.search(r"\d{4}-\d{2}-\d{2}T", log_text), (
        f"ISO 8601 timestamp not found in logs: {log_text}"
    )


def test_middleware_logs_response_time_ms(caplog):
    import re
    with caplog.at_level(logging.INFO):
        client.get("/api/health")
    log_text = " ".join(caplog.messages)
    assert re.search(r"\d+\.\d+ms", log_text), (
        f"Response time in ms not found in logs: {log_text}"
    )


def test_middleware_logs_post_request(caplog):
    payload = {"query": "show all tables", "llm_provider": "openai"}
    with caplog.at_level(logging.INFO):
        client.post("/api/query", json=payload)
    log_text = " ".join(caplog.messages)
    assert "POST" in log_text
    assert "/api/query" in log_text
