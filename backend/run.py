#!/usr/bin/env python3
"""
Development server runner for SolMaior backend.

A aplicação estará disponível em todas as interfaces de rede.
"""

import os
import socket
import sys
from datetime import datetime

# Desabilitar logs do Celery
os.environ['CELERYD_HIJACK_ROOT_LOGGER'] = 'False'
os.environ['CELERYD_LOG_LEVEL'] = 'ERROR'
os.environ['CELERY_WORKER_REDIRECT_STDOUTS'] = 'False'

# Desabilitar tarefas em segundo plano que estão causando erros
os.environ['DISABLE_BACKGROUND_TASKS'] = '1'

from solmaior_backend import create_app

def get_local_ip():
    """Obtém o endereço IP local da máquina."""
    try:
        # Conecta a um servidor externo para descobrir o IP local
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"  # Fallback para localhost

def print_startup_message(host, port):
    """Exibe uma mensagem formatada com os endereços de acesso."""
    local_url = f"http://127.0.0.1:{port}"
    network_url = f"http://{get_local_ip()}:{port}"
    
    print("\n" + "=" * 70)
    print(f"{'SERVIDOR DE DESENVOLVIMENTO SOLMAIOR':^70}")
    print("=" * 70)
    print(f"{'Data/Hora:':<20} {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print(f"{'Ambiente:':<20} {'Desenvolvimento'}")
    print("-" * 70)
    print(f"{'Acesso local:':<20} {local_url}")
    print(f"{'Acesso na rede:':<20} {network_url}")
    print("=" * 70 + "\n")

if __name__ == "__main__":
    # Configurações do servidor
    HOST = "0.0.0.0"  # Aceita conexões de qualquer interface de rede
    PORT = 5000
    
    # Cria a aplicação
    app = create_app()
    app.config['WTF_CSRF_ENABLED'] = False  # Desabilitar CSRF para desenvolvimento

    # Cria as tabelas do banco de dados e popula com dados demo
    with app.app_context():
        from solmaior_backend.extensions import db
        from solmaior_backend.db.seed_data import seed_all_data

        # Drop all tables to ensure clean state
        db.drop_all()
        db.create_all()
        seed_all_data(db.session)

    # Exibe informações de inicialização
    print_startup_message(HOST, PORT)

    # Inicia o servidor
    app.run(host=HOST, port=PORT, debug=True, use_reloader=True)