# 🚀 Como Rodar o Sistema SolMaior

## ✅ SETUP COMPLETO

### **Opção 1: Usando Script (Mais Fácil)** ⭐

```bash
cd /home/oezios/Documents/Sistema\ Sol\ Maior/backend
./RUN_FLASK.sh
```

---

### **Opção 2: Manual (Passo a Passo)**

#### **Terminal 1 - CSS Watch** (opcional):
```bash
cd /home/oezios/Documents/Sistema\ Sol\ Maior/backend
npm run watch:css
```

#### **Terminal 2 - Flask Backend**:
```bash
cd /home/oezios/Documents/Sistema\ Sol\ Maior/backend
source ../.venv/bin/activate
export FLASK_APP=solmaior_backend
flask run
```

---

## 🌐 **Acessar**

### **Backend API**:
```
http://localhost:5000
```

### **Endpoints API**:
```
http://localhost:5000/api/subscriptions/
http://localhost:5000/api/invoices/
http://localhost:5000/api/waitlist/
```

### **Frontend (quando as views estiverem criadas)**:
```
http://localhost:5000/subscriptions
http://localhost:5000/invoices
http://localhost:5000/dashboard
```

---

## ⚙️ **Variáveis de Ambiente**

Certifique-se de ter `.env` configurado:
```bash
cp .env.example .env
# Edite .env com suas configurações
```

---

## 🧪 **Rodar Testes**

```bash
cd backend
source ../.venv/bin/activate
pytest tests/ -v
```

---

## 🎨 **Build CSS (Produção)**

```bash
cd backend
npm run build:css
```

---

## 📝 **Comandos Úteis**

```bash
# Instalar dependências Python
pip install -e .

# Instalar dependências Node
npm install

# Criar migração
flask db migrate -m "descricao"

# Aplicar migração
flask db upgrade

# Ver rotas
flask routes

# Shell interativo
flask shell
```

---

## ❌ **Troubleshooting**

### **Erro: "Could not locate Flask application"**
```bash
export FLASK_APP=solmaior_backend
flask run
```

### **Erro: "Module not found"**
```bash
source ../.venv/bin/activate
pip install -e .
```

### **CSS não está carregando**
```bash
npm run build:css
```

---

**Pronto! Sistema rodando!** 🎉
