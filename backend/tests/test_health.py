"""
Unit tests for the system health endpoint.
"""

from fastapi.testclient import TestClient
from fastapi import status


def test_health_endpoint(db_client: TestClient) -> None:
    """
    Test that the /health endpoint returns a successful status code
    and indicates that the app and database are healthy and connected.
    """
    response = db_client.get("/api/v1/health")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"
