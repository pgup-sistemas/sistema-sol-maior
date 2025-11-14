# 📚 Documentação SolMaior - MkDocs

## 🚀 Como Usar Esta Documentação

### **Acesso Online**
A documentação está disponível online em: **https://docs.solmaior.com**

### **Desenvolvimento Local**

#### **Pré-requisitos**
- Python 3.11+
- Ambiente virtual (recomendado)

#### **Instalação**
```bash
# Criar ambiente virtual
python3 -m venv docs_venv
source docs_venv/bin/activate  # Linux/Mac
# ou docs_venv\Scripts\activate  # Windows

# Instalar dependências
pip install mkdocs mkdocs-material mkdocs-minify-plugin mkdocs-git-revision-date-localized-plugin mkdocs-git-committers-plugin-2
```

#### **Executar Localmente**
```bash
# Ativar ambiente virtual
source docs_venv/bin/activate

# Servir documentação localmente
mkdocs serve

# Acessar em: http://localhost:8000
```

#### **Build para Produção**
```bash
# Gerar arquivos estáticos
mkdocs build

# Arquivos gerados em: ./site/
```

---

## 📁 Estrutura da Documentação

```
docs/
├── index.md                    # Página inicial
├── getting-started/           # Primeiros passos
│   ├── overview.md            # Visão geral
│   ├── installation.md        # Instalação
│   ├── quick-start.md         # Início rápido
│   └── migration.md           # Migração de dados
├── user-guides/               # Guias do usuário
│   ├── admin/                 # Administradores
│   ├── teacher/               # Professores
│   └── student/               # Alunos/Responsáveis
├── technical/                 # Documentação técnica
│   ├── api/                   # API Reference
│   ├── database/              # Schema do banco
│   ├── frontend/              # Frontend
│   ├── security/              # Segurança
│   └── deploy/                # Deploy
├── troubleshooting/           # Solução de problemas
└── about/                     # Sobre o projeto
```

---

## ✍️ Como Contribuir

### **Adicionar Novo Conteúdo**
1. Criar arquivo `.md` na pasta apropriada
2. Seguir o padrão de nomenclatura
3. Adicionar ao `mkdocs.yml` se necessário
4. Testar localmente com `mkdocs serve`

### **Padrões de Escrita**
- Usar Markdown padrão
- Incluir exemplos práticos
- Adicionar screenshots quando relevante
- Manter linguagem clara e objetiva

### **Estrutura de Página**
```markdown
# Título da Página

## Introdução

Conteúdo principal...

## Seção 1

### Subseção

## Próximos Passos

Links para próximas leituras...
```

---

## 🔧 Configuração Técnica

### **Tema Material**
- **Paleta**: Azul (primária/accent)
- **Modo**: Claro/Escuro automático
- **Fonte**: Roboto (texto) + Roboto Mono (código)

### **Plugins Ativos**
- **Search**: Busca inteligente
- **Minify**: Otimização de HTML/CSS/JS
- **Git Revision**: Datas de modificação
- **Git Committers**: Contribuidores (CI only)

### **Features**
- ✅ Navegação responsiva
- ✅ Busca em tempo real
- ✅ Modo escuro/claro
- ✅ Código syntax highlight
- ✅ Mermaid diagrams
- ✅ Footnotes e tooltips

---

## 📊 Status da Documentação

| Seção | Status | Progresso |
|-------|--------|-----------|
| **Visão Geral** | ✅ Completo | 100% |
| **Instalação** | 🔄 Em desenvolvimento | 60% |
| **Guias Admin** | ❌ Pendente | 0% |
| **Guias Professor** | ❌ Pendente | 0% |
| **Guias Aluno** | ❌ Pendente | 0% |
| **API Reference** | ✅ Completo | 100% |
| **Banco de Dados** | 🔄 Em desenvolvimento | 40% |
| **Frontend** | ✅ Completo | 100% |
| **Segurança** | ❌ Pendente | 0% |
| **Deploy** | ❌ Pendente | 0% |
| **Troubleshooting** | ❌ Pendente | 0% |

---

## 🎯 Roadmap da Documentação

### **Fase 1: MVP (Esta semana)**
- ✅ Estrutura MkDocs implementada
- ✅ Página inicial completa
- ✅ Visão geral do sistema
- 🔄 Guias de instalação
- 🔄 API Reference migrado

### **Fase 2: Guias do Usuário (Próxima semana)**
- 📋 Guias para administradores
- 👨‍🏫 Guias para professores
- 👨‍🎓 Guias para alunos/responsáveis
- 🎼 Casos de uso específicos

### **Fase 3: Documentação Técnica (Próximas semanas)**
- 🗄️ Schema completo do banco
- 🔒 Guias de segurança
- 🚀 Guias de deploy
- 🔧 Troubleshooting avançado

---

## 📞 Suporte

### **Para Usuários**
- 📧 **Email**: suporte@solmaior.com
- 💬 **Chat**: [Link do chat online]
- 📚 **FAQ**: [Link da FAQ]

### **Para Desenvolvedores**
- 📖 **Documentação Técnica**: [Link API docs]
- 🐛 **Issues**: [GitHub Issues]
- 💬 **Discord**: [Link Discord/Slack]

### **Para Contribuições**
- 📝 **Guia de Contribuição**: [Link]
- 🎯 **Roadmap**: [Link]
- 🤝 **Código de Conduta**: [Link]

---

*Última atualização: {{ git_revision_date_localized }}*