"""
Unit tests for the system version endpoint.
"""

from fastapi.testclient import TestClient
from fastapi import status


def test_version_endpoint(client: TestClient) -> None:
    """
    Test that the /version endpoint returns a successful status code
    and reports the canonical application name and version.
    """
    response = client.get("/api/v1/version")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["app"] == "Maharashtra Public Health Observatory"
    assert data["version"] == "0.1.0"
