# 🚀 GUIA RÁPIDO - Sistema SolMaior

## ⚠️ PROBLEMA ATUAL

O sistema tem import errors porque faltam dependências instaladas.

---

## ✅ SOLUÇÃO - Rode os comandos abaixo:

```bash
# 1. Ir para o diretório backend
cd "/home/oezios/Documents/Sistema Sol Maior/backend"

# 2. Ativar venv
source ../.venv/bin/activate

# 3. Instalar o pacote
pip install -e .

# 4. Rodar Flask
export FLASK_APP=solmaior_backend
flask run
```

---

## 📝 **OU use este script completo**:

```bash
#!/bin/bash
cd "/home/oezios/Documents/Sistema Sol Maior/backend"
source ../.venv/bin/activate
pip install -e . 2>/dev/null || true
export FLASK_APP=solmaior_backend
flask run
```

---

## 🎯 **Depois que funcionar**:

### **Testar API**:
```bash
curl http://localhost:5000/api/subscriptions/
```

### **Ver rotas disponíveis**:
```bash
flask routes
```

---

## 📚 **Próximos passos após Flask rodar**:

1. ✅ Criar views Flask para as páginas HTML
2. ✅ Testar frontend (subscriptions/list.html)
3. ✅ Criar mais páginas (invoices, dashboard)

---

**Execute os comandos acima e me avise!** 🚀
