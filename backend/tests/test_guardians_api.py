"""Integration tests for guardian API endpoints."""

from __future__ import annotations

import pytest


def test_list_guardians_requires_tenant_headers(client):
    response = client.get("/api/guardians/")

    assert response.status_code == 400


@pytest.fixture
def guardian_payload():
    return {
        "name": "Maria Silva",
        "relationship": "mother",
        "cpf": "12345678901",
        "email": "maria@example.com",
        "phone": "11999999999",
    }


def test_create_guardian_success(client, guardian_payload, tenant_headers):
    response = client.post("/api/guardians/", json=guardian_payload, headers=tenant_headers())

    assert response.status_code == 201
    data = response.get_json()
    assert data["name"] == guardian_payload["name"]
    assert data["relationship"] == guardian_payload["relationship"]
    assert "id" in data

    list_response = client.get("/api/guardians/", headers=tenant_headers())
    assert list_response.status_code == 200
    list_data = list_response.get_json()
    assert list_data["total"] == 1
    assert list_data["items"][0]["cpf"] == guardian_payload["cpf"]


def test_create_guardian_duplicate_cpf_returns_400(client, guardian_payload, tenant_headers):
    client.post("/api/guardians/", json=guardian_payload, headers=tenant_headers())

    response = client.post("/api/guardians/", json=guardian_payload, headers=tenant_headers())

    assert response.status_code == 400
    assert "CPF" in response.get_json()["detail"]
