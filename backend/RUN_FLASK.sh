#!/bin/bash
# Script para rodar o Flask com configuração correta

# Ativar venv
source ../.venv/bin/activate

# Rodar Flask
export FLASK_APP=solmaior_backend
export FLASK_ENV=development
export FLASK_DEBUG=1

echo "🚀 Iniciando SolMaior Backend..."
echo "📍 URL: http://0.0.0.0:5000 (accessible from network)"
echo ""

flask run --host=0.0.0.0 --port=5000
