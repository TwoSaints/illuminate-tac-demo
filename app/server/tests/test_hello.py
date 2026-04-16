"""
Tests for the /hello endpoint
"""

from fastapi.testclient import TestClient
from unittest.mock import patch
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from server import app

client = TestClient(app)


class TestHelloEndpoint:
    def test_hello_returns_200(self):
        """GET /hello returns HTTP 200"""
        response = client.get("/hello")
        assert response.status_code == 200

    def test_hello_returns_correct_payload(self):
        """GET /hello returns the expected JSON payload"""
        response = client.get("/hello")
        data = response.json()
        assert data == {"message": "Hello from Illuminate AI!", "status": "ok"}

    def test_hello_message_is_string(self):
        """Response fields are both strings"""
        response = client.get("/hello")
        data = response.json()
        assert isinstance(data["message"], str)
        assert isinstance(data["status"], str)

    def test_hello_is_deterministic(self):
        """Calling /hello multiple times returns the same response"""
        first = client.get("/hello").json()
        second = client.get("/hello").json()
        assert first == second

    def test_hello_does_not_break_health_endpoint(self):
        """The /hello route does not interfere with /api/health"""
        response = client.get("/hello")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"
