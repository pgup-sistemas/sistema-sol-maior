# 🚀 SETUP RÁPIDO - SolMaior Backend

## ✅ Passo 1: Configurar Ambiente

O arquivo `.env` já foi criado com valores padrão de desenvolvimento!

### **🔐 Gerar Chaves Secretas** (Recomendado para produção)

```bash
# Gerar JWT_SECRET_KEY
python3 -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_urlsafe(32))"

# Gerar JWT_REFRESH_SECRET_KEY
python3 -c "import secrets; print('JWT_REFRESH_SECRET_KEY=' + secrets.token_urlsafe(32))"

# Gerar FLASK_SECRET_KEY
python3 -c "import secrets; print('FLASK_SECRET_KEY=' + secrets.token_urlsafe(32))"
```

**Copie e cole** as chaves geradas no arquivo `.env`

---

## ✅ Passo 2: Configurar PostgreSQL

### **Opção A: PostgreSQL Local**

```bash
# Instalar PostgreSQL (Ubuntu/Debian)
sudo apt install postgresql postgresql-contrib

# Criar database
sudo -u postgres psql -c "CREATE DATABASE solmaior_dev;"
sudo -u postgres psql -c "CREATE USER postgres WITH PASSWORD 'postgres';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE solmaior_dev TO postgres;"
```

### **Opção B: Docker** (Mais Rápido) ⭐

```bash
# Subir PostgreSQL + Redis
docker-compose up -d postgres redis
```

**Criar**: `docker-compose.yml`
```yaml
version: '3.8'
services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: solmaior_dev
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  postgres_data:
```

---

## ✅ Passo 3: Rodar Migrations

```bash
cd /home/oezios/Documents/Sistema\ Sol\ Maior/backend
source ../.venv/bin/activate

# Criar tabelas no banco
flask db upgrade
```

---

## ✅ Passo 4: Criar Primeiro Usuário Admin

```bash
# Abrir shell Python
flask shell

# Executar:
from solmaior_backend.db.models.core import School, User
from solmaior_backend.extensions import db
from passlib.hash import bcrypt
import uuid

# Criar escola
school = School(
    id=uuid.uuid4(),
    name="Escola Sol Maior",
    slug="solmaior",
    email="contato@solmaior.com",
    status="active"
)
db.session.add(school)
db.session.commit()

# Criar usuário admin
admin = User(
    id=uuid.uuid4(),
    school_id=school.id,
    email="admin@solmaior.com",
    username="admin",
    password_hash=bcrypt.hash("admin123"),
    first_name="Admin",
    last_name="Sistema",
    role="admin",
    is_active=True,
    email_verified=True
)
db.session.add(admin)
db.session.commit()

print(f"✓ Escola criada: {school.id}")
print(f"✓ Admin criado: {admin.id}")
print(f"✓ Login: admin@solmaior.com / admin123")
exit()
```

---

## ✅ Passo 5: Rodar Flask

```bash
export FLASK_APP=solmaior_backend
flask run --host=0.0.0.0
```

**Acesse**: http://localhost:5000

---

## 🧪 Passo 6: Testar API

### **Login**:
```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@solmaior.com",
    "password": "admin123"
  }'
```

### **Listar Subscriptions**:
```bash
# Copie o access_token do login acima
curl http://localhost:5000/api/subscriptions/ \
  -H "Authorization: Bearer SEU_TOKEN_AQUI" \
  -H "X-School-ID: ID_DA_ESCOLA"
```

---

## 📊 Endpoints Disponíveis

### **Fase 1 - Financeiro** (45 endpoints):
- `/api/subscriptions/` - Payment plans e subscriptions
- `/api/invoices/` - Invoices e line items
- `/api/waitlist/` - Lista de espera
- `/api/renewals/` - Renovações de contratos

### **Fase 2 - Eventos** (18 endpoints):
- `/api/recitals/` - Recitais e participantes
- `/api/reschedules/` - Reagendamentos de aulas

### **Fase 3 - Pedagógico** (16 endpoints):
- `/api/certificates/` - Certificados
- `/api/materials/` - Material educacional

### **Core** (módulos base):
- `/api/auth/` - Autenticação e registro
- `/api/students/` - Alunos
- `/api/guardians/` - Responsáveis
- `/api/lessons/` - Aulas
- `/api/contracts/` - Contratos

**Total**: **79 novos endpoints** + módulos core

---

## 🎨 Frontend

### **Compilar CSS**:
```bash
npm run build:css
# ou watch mode:
npm run watch:css
```

### **Acessar**:
```
http://localhost:5000/subscriptions/
```

---

## 🧪 Rodar Testes

```bash
# Todos os testes
pytest

# Com coverage
pytest --cov=solmaior_backend --cov-report=html

# Testes específicos
pytest tests/test_subscriptions_api.py -v
```

---

## 🐛 Debug

### **Ver logs SQL**:
Edite `.env`:
```
SQL_ECHO=true
```

### **Shell interativo**:
```bash
flask shell
```

### **Verificar rotas**:
```bash
flask routes
```

---

## 📚 Documentação

- `ALL_ENDPOINTS_COMPLETE.md` - Todos os 79 endpoints
- `FRONTEND_IMPLEMENTATION.md` - Setup do frontend
- `COMO_RODAR.md` - Guia completo de execução
- `TESTS_IMPLEMENTATION.md` - Testes criados

---

## ✅ Checklist Completo

- [ ] `.env` configurado
- [ ] PostgreSQL rodando
- [ ] Redis rodando (opcional)
- [ ] Migrations aplicadas (`flask db upgrade`)
- [ ] Primeiro admin criado
- [ ] Flask rodando
- [ ] Login testado
- [ ] API respondendo
- [ ] CSS compilado
- [ ] Frontend acessível

---

🎉 **Sistema pronto para desenvolvimento!**
