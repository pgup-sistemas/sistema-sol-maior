# 🚀 SolMaior Backend - Quick Start

## 📋 Pré-requisitos

- **Python 3.11+** instalado
- **Git** (opcional, para clonar o repositório)

## 🎯 Inicialização Rápida (Recomendado)

### Método 1: Script Automático (Mais Fácil)

```bash
cd backend
./install_and_run.sh
```

Este script faz tudo automaticamente:
- ✅ Cria ambiente virtual
- ✅ Instala todas as dependências
- ✅ Configura banco de dados
- ✅ Cria usuário admin
- ✅ Inicia o servidor

### Método 2: Passo a Passo

```bash
# 1. Entrar no diretório backend
cd backend

# 2. Criar ambiente virtual
python3 -m venv .venv

# 3. Ativar ambiente virtual
source .venv/bin/activate  # Linux/Mac
# ou
.venv\Scripts\activate     # Windows

# 4. Instalar dependências
pip install -e .[dev]

# 5. Instalar pacotes adicionais (workaround temporário)
pip install flask-login pyotp qrcode[pil] email-validator

# 6. Configurar banco de dados
python setup_db.py

# 7. Iniciar servidor
flask run --host=0.0.0.0 --port=5000 --debug
```

## 🌐 Acesso ao Sistema

Após iniciar o servidor:

- **URL:** `http://localhost:5000/auth/login`
- **Usuário:** `admin@solmaior.com`
- **Senha:** `admin123`
- **Escola:** `Escola Sol Maior` (já selecionada)

## 📁 Estrutura de Diretórios

```
backend/
├── install_and_run.sh    # Script de instalação automática
├── run.py               # Script de inicialização simples
├── setup_db.py          # Configuração do banco de dados
├── .env                 # Configurações (copiado de .env.example)
├── instance/            # Banco SQLite (criado automaticamente)
└── src/solmaior_backend/ # Código fonte
```

## 🛠️ Comandos Úteis para Desenvolvimento

```bash
# Ativar ambiente virtual
cd backend && source .venv/bin/activate

# Executar testes
pytest

# Formatar código
black .

# Verificar linting
flake8

# Build CSS (se necessário)
npm run build:css
```

## 🔧 Solução de Problemas

### Erro: "ModuleNotFoundError: No module named 'flask_login'"
```bash
pip install flask-login pyotp qrcode[pil] email-validator
```

### Erro: "Connection refused" (Redis)
O sistema funciona sem Redis usando cache em memória.

### Erro: "Database not found"
```bash
python setup_db.py
```

### Erro: "Port 5000 already in use"
```bash
# Mudar porta
flask run --port=5001
```

## 📚 Documentação

- [FRONTEND_DELIVERY_GUIDE.md](../docs/FRONTEND_DELIVERY_GUIDE.md) - Guia de implementação frontend
- [FRONTEND_IMPLEMENTATION.md](../docs/FRONTEND_IMPLEMENTATION.md) - Status da implementação
- [FRONTEND_SPEC.md](../docs/FRONTEND_SPEC.md) - Especificações completas

## 🎉 Pronto!

O sistema SolMaior está funcionando! 🎵