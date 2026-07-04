"""
API Tests
=========
Tests for identity and alerts endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

# Get auth token for protected endpoints
def get_auth_token():
    """Helper to get auth token."""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "apitest@example.com",
            "password": "ApiTest123",
            "name": "API Test User",
            "phone": "+919876543210"
        }
    )
    return response.json()["access_token"]

def test_health_check():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"

def test_root_endpoint():
    """Test root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "SetuRaksha API"

def test_identity_profile_unauthorized():
    """Test identity profile without auth."""
    response = client.get("/api/v1/identity/profile")
    assert response.status_code == 401

def test_identity_profile_authorized():
    """Test identity profile with auth."""
    token = get_auth_token()
    response = client.get(
        "/api/v1/identity/profile",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "email" in data

def test_identity_assets_authorized():
    """Test identity assets with auth."""
    token = get_auth_token()
    response = client.get(
        "/api/v1/identity/assets",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)

def test_identity_score_authorized():
    """Test identity score with auth."""
    token = get_auth_token()
    response = client.get(
        "/api/v1/identity/score",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "score" in data
    assert "risk_level" in data

def test_alerts_unauthorized():
    """Test alerts without auth."""
    response = client.get("/api/v1/alerts/")
    assert response.status_code == 401

def test_alerts_authorized():
    """Test alerts with auth."""
    token = get_auth_token()
    response = client.get(
        "/api/v1/alerts/",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)

def test_alerts_with_filter():
    """Test alerts with risk level filter."""
    token = get_auth_token()
    response = client.get(
        "/api/v1/alerts/?risk_level=HIGH",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200

def test_rate_limiting():
    """Test rate limiting middleware."""
    # Make multiple requests to trigger rate limit
    for _ in range(101):
        response = client.get("/health")
        if response.status_code == 429:
            assert "Rate limit exceeded" in response.json()["detail"]
            return
    pytest.fail("Rate limit not triggered")

def test_security_headers():
    """Test security headers middleware."""
    response = client.get("/health")
    assert response.status_code == 200
    assert "X-Content-Type-Options" in response.headers
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "X-Frame-Options" in response.headers
    assert response.headers["X-Frame-Options"] == "DENY"
