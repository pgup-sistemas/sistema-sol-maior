"""Tests for admin interface."""

from __future__ import annotations


def test_admin_reconciliation_page(client, tenant_headers):
    """Test that admin reconciliation page loads correctly."""
    resp = client.get("/admin/reconciliation", headers=tenant_headers())
    
    assert resp.status_code == 200
    html = resp.data.decode()
    assert "Admin - Conciliação de Pagamentos" in html
    assert "Modo de teste (dry-run)" in html
    assert "Executar Conciliação" in html


def test_admin_stats_api(client, tenant_headers):
    """Test admin stats API endpoint."""
    resp = client.get("/admin/api/stats", headers=tenant_headers())
    
    assert resp.status_code == 200
    data = resp.get_json()
    assert "pending_candidates" in data
    assert "supported_gateways" in data
    assert "reconcilable_statuses" in data
    assert isinstance(data["pending_candidates"], int)
    assert isinstance(data["supported_gateways"], list)
    assert isinstance(data["reconcilable_statuses"], list)
