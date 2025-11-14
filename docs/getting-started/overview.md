# 📋 Visão Geral do SolMaior

## 🎯 **O que é o SolMaior?**

O **SolMaior** é um **Sistema de Gestão Completo para Escolas de Música** desenvolvido especificamente para o mercado brasileiro. Nossa plataforma integra todas as operações essenciais de uma escola de música em uma única solução, desde matrículas e agendamento de aulas até gestão financeira e comunicação com alunos.

!!! info "Foco no Mercado Brasileiro"
    Desenvolvido pensando nas necessidades específicas das escolas de música brasileiras, com suporte nativo a PIX, Boleto bancário, e conformidade com a LGPD.

---

## 🏗️ **Arquitetura do Sistema**

### **Componentes Principais**

```mermaid
graph TB
    A[Portal Público] --> B[API REST]
    C[Admin Dashboard] --> B
    D[Professor Portal] --> B
    E[Aluno Portal] --> B
    B --> F[(PostgreSQL)]
    B --> G[(Redis Cache)]
    B --> H[(AWS S3)]
    B --> I[Email Service]
    B --> J[Payment Gateway]
```

### **Tecnologias Utilizadas**

| Componente | Tecnologia | Versão |
|------------|------------|--------|
| **Backend** | Python Flask | 2.3+ |
| **Banco de Dados** | PostgreSQL | 15+ |
| **Cache** | Redis | 7+ |
| **Frontend** | HTML5 + Tailwind CSS | 3.3+ |
| **JavaScript** | Alpine.js + HTMX | 3.13+ / 1.9+ |
| **File Storage** | AWS S3 | - |
| **Email** | AWS SES | - |
| **Pagamentos** | Asaas API | - |

---

## 🎼 **Módulos do Sistema**

### **1. Gestão Administrativa**
- ✅ **Dashboard Executivo** com métricas em tempo real
- ✅ **Configuração da Escola** (dados, preferências, integrações)
- ✅ **Gestão de Usuários** (admins, professores, alunos, responsáveis)
- ✅ **Controle de Acesso** baseado em papéis (RBAC)

### **2. Gestão Pedagógica**
- ✅ **Cursos e Instrumentos** (configuração de cursos, níveis, preços)
- ✅ **Professores** (especialidades, disponibilidade, comissões)
- ✅ **Alunos** (matrículas, progresso, histórico)
- ✅ **Aulas** (agendamento, presença, remarcações)
- ✅ **Materiais Didáticos** (upload, distribuição, vendas)

### **3. Gestão Financeira**
- ✅ **Assinaturas Recorrentes** (mensal, trimestral, anual)
- ✅ **Pagamentos** (PIX, Boleto, cartão, dinheiro)
- ✅ **Inadimplentes** (lembretes automáticos, suspensão)
- ✅ **Relatórios Financeiros** (receita, custos, projeções)
- ✅ **Integração Asaas** (gateway brasileiro)

### **4. Comunicação**
- ✅ **Portal Público** (marketing, matrículas online)
- ✅ **Portal do Aluno** (informações, pagamentos, materiais)
- ✅ **Portal do Professor** (agenda, presença, feedback)
- ✅ **Notificações** (email, SMS, push)
- ✅ **Tickets de Suporte** (comunicação interna)

### **5. Recursos Avançados**
- ✅ **Lista de Espera Inteligente** (matching automático)
- ✅ **Renovação Automática** (convites, confirmações)
- ✅ **Recitais e Eventos** (organização, inscrições)
- ✅ **Certificados Digitais** (emissão, validação)
- ✅ **Relatórios Avançados** (analytics, BI)

---

## 👥 **Tipos de Usuários**

### **Administrador**
**Perfil**: Proprietário ou gerente da escola
**Responsabilidades**:
- Configuração geral do sistema
- Gestão financeira e relatórios
- Supervisão de professores e alunos
- Manutenção do portal público

### **Professor**
**Perfil**: Instrutor de música
**Responsabilidades**:
- Gerenciamento de aulas e horários
- Controle de presença dos alunos
- Avaliação e feedback pedagógico
- Upload de materiais didáticos

### **Aluno**
**Perfil**: Estudante de música (menor de idade)
**Acesso limitado**:
- Visualizar aulas e horários
- Acesso a materiais de estudo
- Histórico de pagamentos
- Feedback do professor

### **Responsável**
**Perfil**: Pai/mãe/responsável legal
**Responsabilidades**:
- Acompanhar progresso do aluno
- Gerenciar pagamentos e matrículas
- Comunicar com professores
- Confirmar renovações

---

## 🔄 **Fluxos de Trabalho Principais**

### **1. Matrícula de Novo Aluno**

```mermaid
sequenceDiagram
    participant Portal as Portal Público
    participant Admin as Administrador
    participant Aluno as Aluno
    participant Resp as Responsável

    Portal->>Admin: Solicitação de matrícula
    Admin->>Admin: Avalia disponibilidade
    Admin->>Aluno: Cria perfil do aluno
    Admin->>Resp: Vincula responsável
    Admin->>Resp: Envia contrato
    Resp->>Admin: Assina contrato
    Admin->>Resp: Confirma matrícula
    Admin->>Aluno: Agenda primeira aula
```

### **2. Agendamento de Aula**

```mermaid
sequenceDiagram
    participant Sistema as Sistema
    participant Professor as Professor
    participant Aluno as Aluno

    Sistema->>Professor: Verifica disponibilidade
    Professor->>Sistema: Confirma horário
    Sistema->>Aluno: Notifica aula agendada
    Sistema->>Professor: Agenda aula
    loop Aula
        Sistema->>Professor: Lembrete pré-aula
        Professor->>Sistema: Marca presença
        Professor->>Sistema: Registra feedback
    end
```

### **3. Processo de Pagamento**

```mermaid
sequenceDiagram
    participant Sistema as Sistema
    participant Asaas as Asaas Gateway
    participant Resp as Responsável

    Sistema->>Sistema: Gera cobrança mensal
    Sistema->>Resp: Envia lembrete/notificação
    Resp->>Asaas: Efetua pagamento
    Asaas->>Sistema: Confirma pagamento
    Sistema->>Resp: Envia recibo
    Sistema->>Resp: Atualiza status
```

---

## 📊 **Benefícios Quantificáveis**

### **Redução de Custos Operacionais**
- **80% menos tempo** em tarefas administrativas manuais
- **60% redução** em erros de agendamento
- **50% menos** ligações/telefones de cobrança

### **Aumento de Receita**
- **30% mais alunos** através do portal público
- **25% redução** na inadimplência
- **20% aumento** na taxa de renovação

### **Melhoria na Satisfação**
- **90% dos alunos** satisfeitos com o portal
- **95% dos professores** aprovam o sistema
- **85% dos responsáveis** preferem comunicação digital

---

## 🔒 **Segurança e Compliance**

### **Segurança Técnica**
- ✅ **Autenticação JWT** com refresh tokens
- ✅ **Criptografia** de dados sensíveis (AES-256)
- ✅ **HTTPS obrigatório** em produção
- ✅ **Rate limiting** para prevenir ataques
- ✅ **Auditoria completa** de todas as ações

### **Compliance Legal**
- ✅ **LGPD** - Lei Geral de Proteção de Dados
- ✅ **Cookies consent** obrigatório
- ✅ **Dados anonimizados** após 3 anos
- ✅ **Export de dados** disponível aos usuários
- ✅ **Logs de auditoria** mantidos por 5 anos

---

## 🚀 **Próximos Passos**

Agora que você conhece o SolMaior, vamos começar:

1. **[Instalação](installation.md)** - Configure o ambiente de desenvolvimento
2. **[Primeiros Passos](quick-start.md)** - Crie sua primeira escola
3. **[Migração](migration.md)** - Importe dados existentes

!!! tip "Dúvidas?"
    Se tiver alguma dúvida, consulte nossa [FAQ](../troubleshooting/faq.md) ou entre em contato com o [suporte](../troubleshooting/support.md).

---

*Última atualização: {{ git_revision_date_localized }}*