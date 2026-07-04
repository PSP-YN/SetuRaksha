"""
Authentication Tests
====================
Tests for user registration, login, and token management.
"""

import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_register_user():
    """Test user registration endpoint."""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "password": "TestPass123",
            "name": "Test User",
            "phone": "+919876543210"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "test@example.com"

def test_register_duplicate_user():
    """Test registration with duplicate email."""
    # First registration
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "duplicate@example.com",
            "password": "TestPass123",
            "name": "Test User",
            "phone": "+919876543210"
        }
    )
    
    # Duplicate registration
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "duplicate@example.com",
            "password": "TestPass123",
            "name": "Test User",
            "phone": "+919876543210"
        }
    )
    assert response.status_code == 400

def test_register_weak_password():
    """Test registration with weak password."""
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "weak@example.com",
            "password": "weak",
            "name": "Test User",
            "phone": "+919876543210"
        }
    )
    assert response.status_code == 422

def test_login_success():
    """Test successful login."""
    # Register user first
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "login@example.com",
            "password": "LoginPass123",
            "name": "Login User",
            "phone": "+919876543210"
        }
    )
    
    # Login
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "login@example.com",
            "password": "LoginPass123"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data

def test_login_invalid_credentials():
    """Test login with invalid credentials."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "nonexistent@example.com",
            "password": "WrongPass123"
        }
    )
    assert response.status_code == 401

def test_verify_token():
    """Test token verification."""
    # Register and get token
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "verify@example.com",
            "password": "VerifyPass123",
            "name": "Verify User",
            "phone": "+919876543210"
        }
    )
    token = register_response.json()["access_token"]
    
    # Verify token
    response = client.post(
        "/api/v1/auth/verify",
        json={"token": token}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is True
