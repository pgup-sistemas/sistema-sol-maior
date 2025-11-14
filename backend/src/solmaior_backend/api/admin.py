"""Admin interface for payment reconciliation."""

from __future__ import annotations

from flask import Blueprint, render_template_string, request, jsonify

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

# Simple HTML template for reconciliation admin interface
RECONCILIATION_ADMIN_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Admin - Conciliação de Pagamentos</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
            background: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
            margin-bottom: 30px;
        }
        .form-group {
            margin-bottom: 20px;
        }
        label {
            display: block;
            margin-bottom: 5px;
            font-weight: 600;
            color: #555;
        }
        input[type="checkbox"] {
            margin-right: 8px;
        }
        button {
            background-color: #007bff;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
            margin-right: 10px;
        }
        button:hover {
            background-color: #0056b3;
        }
        button:disabled {
            background-color: #6c757d;
            cursor: not-allowed;
        }
        .results {
            margin-top: 30px;
            padding: 20px;
            background-color: #f8f9fa;
            border-radius: 4px;
            border-left: 4px solid #007bff;
        }
        .error {
            border-left-color: #dc3545;
            background-color: #f8d7da;
        }
        .success {
            border-left-color: #28a745;
            background-color: #d4edda;
        }
        .loading {
            display: none;
            color: #007bff;
            font-style: italic;
        }
        pre {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 4px;
            overflow-x: auto;
            font-size: 12px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Admin - Conciliação de Pagamentos</h1>
        
        <form id="reconcileForm">
            <div class="form-group">
                <label>
                    <input type="checkbox" id="dryRun" name="dry_run" checked>
                    Modo de teste (dry-run) - apenas simula a conciliação
                </label>
            </div>
            
            <div class="form-group">
                <label>
                    Filtros de gateway (opcional):
                </label>
                <label>
                    <input type="checkbox" name="gateway_filter" value="asaas">
                    Asaas
                </label>
                <label>
                    <input type="checkbox" name="gateway_filter" value="stripe">
                    Stripe
                </label>
                <label>
                    <input type="checkbox" name="gateway_filter" value="mercadopago">
                    Mercado Pago
                </label>
            </div>
            
            <button type="submit" id="submitBtn">Executar Conciliação</button>
            <button type="button" id="clearBtn">Limpar Resultados</button>
        </form>
        
        <div class="loading" id="loading">Executando conciliação...</div>
        
        <div id="results" style="display: none;"></div>
    </div>

    <script>
        document.getElementById('reconcileForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const submitBtn = document.getElementById('submitBtn');
            const loading = document.getElementById('loading');
            const results = document.getElementById('results');
            
            // Collect form data
            const formData = new FormData(this);
            const payload = {
                dry_run: formData.has('dry_run'),
                gateway_filter: formData.getAll('gateway_filter')
            };
            
            // If no gateways selected, remove the filter
            if (payload.gateway_filter.length === 0) {
                delete payload.gateway_filter;
            }
            
            // Show loading state
            submitBtn.disabled = true;
            loading.style.display = 'block';
            results.style.display = 'none';
            
            try {
                const response = await fetch('/api/payments/reconcile', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(payload)
                });
                
                const data = await response.json();
                
                // Display results
                let resultClass = response.ok ? 'success' : 'error';
                let resultHtml = `
                    <div class="results ${resultClass}">
                        <h3>${response.ok ? '✓ Conciliação Concluída' : '✗ Erro na Conciliação'}</h3>
                        <pre>${JSON.stringify(data, null, 2)}</pre>
                    </div>
                `;
                
                results.innerHTML = resultHtml;
                results.style.display = 'block';
                
            } catch (error) {
                results.innerHTML = `
                    <div class="results error">
                        <h3>✗ Erro de Conexão</h3>
                        <p>${error.message}</p>
                    </div>
                `;
                results.style.display = 'block';
            } finally {
                submitBtn.disabled = false;
                loading.style.display = 'none';
            }
        });
        
        document.getElementById('clearBtn').addEventListener('click', function() {
            document.getElementById('results').style.display = 'none';
        });
    </script>
</body>
</html>
"""


@admin_bp.route("/reconciliation")
def reconciliation_admin():
    """Admin interface for payment reconciliation."""
    return render_template_string(RECONCILIATION_ADMIN_TEMPLATE)


@admin_bp.route("/api/stats")
def reconciliation_stats():
    """API endpoint to get reconciliation statistics."""
    try:
        from solmaior_backend.services.payment_reconciliation import PaymentsReconciliationService
        
        service = PaymentsReconciliationService()
        
        # Get basic stats (this is a simple implementation)
        candidates = list(service._load_candidates())
        
        stats = {
            "pending_candidates": len(candidates),
            "supported_gateways": service.SUPPORTED_GATEWAYS,
            "reconcilable_statuses": service.RECONCILABLE_STATUSES,
        }
        
        return jsonify(stats)
        
    except Exception as error:
        return jsonify({"error": str(error)}), 500


# Schools management template
SCHOOLS_ADMIN_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Admin - Gerenciar Escolas</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1000px;
            margin: 0 auto;
            background: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
            margin-bottom: 30px;
        }
        .form-section {
            margin-bottom: 40px;
            padding: 20px;
            border: 1px solid #ddd;
            border-radius: 8px;
        }
        .form-group {
            margin-bottom: 15px;
        }
        label {
            display: block;
            margin-bottom: 5px;
            font-weight: 600;
            color: #555;
        }
        input, select {
            width: 100%;
            padding: 8px 12px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 14px;
        }
        button {
            background-color: #007bff;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
            margin-right: 10px;
        }
        button:hover {
            background-color: #0056b3;
        }
        button:disabled {
            background-color: #6c757d;
            cursor: not-allowed;
        }
        .schools-list {
            margin-top: 30px;
        }
        .school-item {
            padding: 15px;
            border: 1px solid #ddd;
            border-radius: 4px;
            margin-bottom: 10px;
            background: #f9f9f9;
        }
        .school-name {
            font-weight: bold;
            color: #333;
        }
        .school-details {
            color: #666;
            font-size: 14px;
        }
        .results {
            margin-top: 20px;
            padding: 15px;
            border-radius: 4px;
        }
        .success {
            background-color: #d4edda;
            border: 1px solid #c3e6cb;
            color: #155724;
        }
        .error {
            background-color: #f8d7da;
            border: 1px solid #f5c6cb;
            color: #721c24;
        }
        .loading {
            display: none;
            color: #007bff;
            font-style: italic;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Admin - Gerenciar Escolas</h1>

        <div class="form-section">
            <h2>Criar Nova Escola</h2>
            <form id="createSchoolForm">
                <div class="form-group">
                    <label for="name">Nome da Escola *</label>
                    <input type="text" id="name" name="name" required>
                </div>

                <div class="form-group">
                    <label for="tenant_code">Código do Tenant *</label>
                    <input type="text" id="tenant_code" name="tenant_code" required
                           placeholder="ex: escola-centro">
                </div>

                <div class="form-group">
                    <label for="slug">Slug</label>
                    <input type="text" id="slug" name="slug" placeholder="deixe vazio para gerar automaticamente">
                </div>

                <div class="form-group">
                    <label for="address">Endereço</label>
                    <input type="text" id="address" name="address">
                </div>

                <div class="form-group">
                    <label for="city">Cidade</label>
                    <input type="text" id="city" name="city">
                </div>

                <div class="form-group">
                    <label for="state">Estado</label>
                    <input type="text" id="state" name="state">
                </div>

                <div class="form-group">
                    <label for="zip_code">CEP</label>
                    <input type="text" id="zip_code" name="zip_code">
                </div>

                <div class="form-group">
                    <label for="country">País</label>
                    <input type="text" id="country" name="country" value="BRA">
                </div>

                <div class="form-group">
                    <label for="contact_email">Email de Contato *</label>
                    <input type="email" id="contact_email" name="contact_email" required>
                </div>

                <div class="form-group">
                    <label for="contact_phone">Telefone de Contato</label>
                    <input type="text" id="contact_phone" name="contact_phone">
                </div>

                <div class="form-group">
                    <label for="timezone">Fuso Horário</label>
                    <input type="text" id="timezone" name="timezone" value="America/Sao_Paulo">
                </div>

                <div class="form-group">
                    <label for="currency">Moeda</label>
                    <input type="text" id="currency" name="currency" value="BRL">
                </div>

                <div class="form-group">
                    <label for="locale">Localidade</label>
                    <input type="text" id="locale" name="locale" value="pt_BR">
                </div>

                <div class="form-group">
                    <label for="plan">Plano</label>
                    <select id="plan" name="plan">
                        <option value="free">Free</option>
                        <option value="basic">Basic</option>
                        <option value="pro" selected>Pro</option>
                        <option value="enterprise">Enterprise</option>
                    </select>
                </div>

                <div class="form-group">
                    <label for="max_students">Máximo de Alunos</label>
                    <input type="number" id="max_students" name="max_students" value="100">
                </div>

                <button type="submit" id="createBtn">Criar Escola</button>
            </form>
        </div>

        <div class="loading" id="loading">Criando escola...</div>

        <div id="createResult"></div>

        <div class="schools-list">
            <h2>Escolas Existentes</h2>
            <div id="schoolsContainer">
                <p>Carregando escolas...</p>
            </div>
        </div>
    </div>

    <script>
        // Load existing schools
        async function loadSchools() {
            try {
                const response = await fetch('/api/v1/core/schools', {
                    headers: {
                        'Authorization': `Bearer ${localStorage.getItem('token') || ''}`
                    }
                });

                if (response.ok) {
                    const data = await response.json();
                    displaySchools(data.items || []);
                } else {
                    document.getElementById('schoolsContainer').innerHTML =
                        '<p>Erro ao carregar escolas</p>';
                }
            } catch (error) {
                document.getElementById('schoolsContainer').innerHTML =
                    '<p>Erro de conexão</p>';
            }
        }

        function displaySchools(schools) {
            const container = document.getElementById('schoolsContainer');

            if (schools.length === 0) {
                container.innerHTML = '<p>Nenhuma escola encontrada</p>';
                return;
            }

            const html = schools.map(school => `
                <div class="school-item">
                    <div class="school-name">${school.name}</div>
                    <div class="school-details">
                        Tenant: ${school.tenant_code} |
                        Email: ${school.contact_email} |
                        Status: ${school.is_active ? 'Ativa' : 'Inativa'}
                    </div>
                </div>
            `).join('');

            container.innerHTML = html;
        }

        // Handle form submission
        document.getElementById('createSchoolForm').addEventListener('submit', async function(e) {
            e.preventDefault();

            const formData = new FormData(this);
            const schoolData = {};

            for (let [key, value] of formData.entries()) {
                if (value.trim() !== '') {
                    schoolData[key] = key === 'max_students' ? parseInt(value) : value;
                }
            }

            const createBtn = document.getElementById('createBtn');
            const loading = document.getElementById('loading');
            const result = document.getElementById('createResult');

            createBtn.disabled = true;
            loading.style.display = 'block';
            result.innerHTML = '';

            try {
                const response = await fetch('/api/v1/core/schools', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': `Bearer ${localStorage.getItem('token') || ''}`
                    },
                    body: JSON.stringify(schoolData)
                });

                const data = await response.json();

                let resultClass = response.ok ? 'success' : 'error';
                let message = response.ok ?
                    `✓ Escola "${data.name}" criada com sucesso!` :
                    `✗ Erro: ${data.error || 'Erro desconhecido'}`;

                result.innerHTML = `<div class="results ${resultClass}">${message}</div>`;

                if (response.ok) {
                    this.reset();
                    loadSchools(); // Reload schools list
                }

            } catch (error) {
                result.innerHTML = `<div class="results error">✗ Erro de conexão: ${error.message}</div>`;
            } finally {
                createBtn.disabled = false;
                loading.style.display = 'none';
            }
        });

        // Load schools on page load
        loadSchools();
    </script>
</body>
</html>
"""

@admin_bp.route("/schools")
def schools_admin():
    """Admin interface for managing schools."""
    return render_template_string(SCHOOLS_ADMIN_TEMPLATE)

__all__ = ["admin_bp"]
