# Plano de Implementação - Módulos Faltantes SolMaior

## 📊 Status da Análise

Baseado na especificação `solmaior_spec_v4.2_unificado_20251109_1201.txt`, foram identificados os seguintes módulos que precisam ser implementados:

---

## 🚨 Módulos Completamente Faltantes

### 1. **Recitals (Apresentações/Recitais)**

#### Models Necessários:
- `Recital` - Evento de apresentação
- `RecitalParticipant` - Participantes do recital

#### Endpoints API (`/api/v1/recitals`):
```
GET    /recitals                          - Listar recitais
POST   /recitals                          - Criar recital
GET    /recitals/{id}                     - Detalhes do recital
PUT    /recitals/{id}                     - Atualizar recital
DELETE /recitals/{id}                     - Cancelar recital
GET    /recitals/{id}/participants        - Listar participantes
POST   /recitals/{id}/register            - Registrar aluno
PUT    /recitals/{id}/participants/{pid}  - Atualizar participação
DELETE /recitals/{id}/participants/{pid}  - Remover participante
```

#### Services:
- `RecitalService` - Gestão de recitais e apresentações

---

### 2. **Waitlist (Lista de Espera Assistida)**

#### Models Necessários:
- `WaitlistEntry` - Entrada na lista de espera

#### Endpoints API (`/api/v1/waitlist`):
```
GET    /waitlist                    - Listar entradas
POST   /waitlist                    - Adicionar à waitlist
GET    /waitlist/{id}               - Detalhes da entrada
PUT    /waitlist/{id}               - Atualizar entrada
PUT    /waitlist/{id}/mark-available - Marcar como disponível
POST   /waitlist/{id}/convert       - Converter para matrícula
DELETE /waitlist/{id}               - Cancelar entrada
GET    /waitlist/available-slots    - Encontrar vagas disponíveis
```

#### Services:
- `WaitlistService` - Gestão da lista de espera

---

### 3. **Renewals (Renovações de Matrícula)**

#### Models Necessários:
- `EnrollmentRenewal` - Convite de renovação

#### Endpoints API (`/api/v1/renewals`):
```
GET    /renewals                 - Listar renovações
POST   /renewals/generate        - Gerar convites em lote
GET    /renewals/{id}            - Detalhes da renovação
POST   /renewals/{id}/confirm    - Confirmar renovação (responsável)
POST   /renewals/{id}/decline    - Recusar renovação
POST   /renewals/{id}/remind     - Enviar lembrete
```

#### Services:
- `RenewalService` - Gestão de renovações anuais

---

### 4. **Reschedules (Remarcações de Aula)**

#### Models Necessários:
- `LessonReschedule` - Solicitação de remarcação

#### Endpoints API (`/api/v1/reschedules`):
```
GET    /reschedules              - Listar solicitações
POST   /reschedules              - Solicitar remarcação
GET    /reschedules/{id}         - Detalhes da solicitação
PUT    /reschedules/{id}/approve - Aprovar solicitação
PUT    /reschedules/{id}/decline - Recusar solicitação
```

#### Services:
- `RescheduleService` - Gestão de remarcações

---

### 5. **Certificates (Certificados)**

#### Models Necessários:
- `Certificate` - Certificado de conclusão

#### Endpoints API (`/api/v1/certificates`):
```
GET    /certificates                - Listar certificados
POST   /certificates                - Gerar certificado
GET    /certificates/{id}           - Detalhes do certificado
GET    /certificates/{id}/pdf       - Download PDF
GET    /certificates/validate/{code} - Validar certificado
```

#### Services:
- `CertificateService` - Gestão de certificados

---

### 6. **Subscriptions & Invoices (Assinaturas e Faturas)**

#### Models Necessários:
- `PaymentPlan` - Plano de pagamento
- `Subscription` - Assinatura recorrente
- `Invoice` - Fatura
- `InvoiceItem` - Item da fatura

#### Endpoints API:
```
# Subscriptions (/api/v1/subscriptions)
GET    /subscriptions             - Listar assinaturas
POST   /subscriptions             - Criar assinatura
GET    /subscriptions/{id}        - Detalhes da assinatura
PUT    /subscriptions/{id}        - Atualizar assinatura
POST   /subscriptions/{id}/cancel - Cancelar assinatura
POST   /subscriptions/{id}/suspend - Suspender assinatura
POST   /subscriptions/{id}/resume  - Reativar assinatura

# Invoices (/api/v1/invoices)
GET    /invoices              - Listar faturas
POST   /invoices              - Criar fatura
GET    /invoices/{id}         - Detalhes da fatura
PUT    /invoices/{id}         - Atualizar fatura
GET    /invoices/{id}/pdf     - Download PDF
POST   /invoices/{id}/send    - Enviar para aluno/responsável
```

#### Services:
- `SubscriptionService` - Gestão de assinaturas recorrentes
- `InvoiceService` - Gestão de faturas

---

### 7. **Educational Materials (Materiais Educacionais)**

#### Models Necessários:
- `EducationalMaterial` - Material educacional
- `MaterialPurchase` - Compra de material
- `PublicResource` - Recurso público

#### Endpoints API (`/api/v1/materials`):
```
GET    /materials                - Listar materiais
POST   /materials                - Upload material
GET    /materials/{id}           - Detalhes do material
PUT    /materials/{id}           - Atualizar material
DELETE /materials/{id}           - Deletar material
POST   /materials/{id}/purchase  - Comprar material pago
GET    /materials/{id}/download  - Download material
```

#### Services:
- `EducationalMaterialService` - Gestão de materiais educacionais

---

## ⚠️ Endpoints Incompletos em Módulos Existentes

### Lessons Module

#### Faltam:
```
POST   /lessons/{id}/attendance    - Marcar presença
GET    /lessons/{id}/media         - Listar mídias da aula
POST   /lessons/{id}/media         - Upload mídia
POST   /lessons/bulk-create        - Criar aulas em lote (recorrentes)
```

### Attendance Module (COMPLETAMENTE FALTANTE)

#### Endpoints necessários:
```
GET    /attendance              - Listar registros de presença
POST   /attendance              - Marcar presença
PUT    /attendance/{id}         - Atualizar presença
GET    /attendance/report       - Relatório de presença
```

---

## 📋 Ordem de Implementação Sugerida

### **Fase 1: Modelos Críticos de Negócio** (Prioridade ALTA)

1. **PaymentPlan, Subscription, Invoice, InvoiceItem**
   - Essencial para faturamento recorrente
   - Base para todo o sistema financeiro

2. **WaitlistEntry**
   - Fundamental para gestão de vagas
   - Impacta diretamente no processo de matrícula

3. **EnrollmentRenewal**
   - Crítico para renovações anuais
   - Impacta na retenção de alunos

### **Fase 2: Eventos e Comunicação** (Prioridade MÉDIA)

4. **Recital, RecitalParticipant**
   - Importante para gestão de eventos
   - Necessário para engajamento dos alunos

5. **LessonReschedule**
   - Importante para flexibilidade operacional
   - Integrado com CommunicationTicket

### **Fase 3: Pedagógico e Certificação** (Prioridade MÉDIA)

6. **Certificate**
   - Importante para conclusão de cursos
   - Agrega valor ao serviço

7. **EducationalMaterial, MaterialPurchase, PublicResource**
   - Funcionalidade de valor agregado
   - Pode gerar receita adicional

### **Fase 4: Completar Módulos Existentes** (Prioridade BAIXA)

8. **Attendance endpoints**
   - Completar funcionalidade já iniciada

9. **Lessons endpoints faltantes**
   - Bulk create, media, etc.

---

## 🔧 Checklist de Implementação para Cada Módulo

### Para cada módulo:

- [ ] **1. Database Models** (`/db/models/`)
  - Criar enums necessários
  - Criar model classes com todos os campos da SPEC
  - Adicionar índices e constraints
  - Adicionar relationships se necessário

- [ ] **2. Migration** (`/migrations/versions/`)
  - Gerar migração Alembic
  - Testar upgrade/downgrade
  - Verificar constraints e índices

- [ ] **3. Pydantic Schemas** (`/api/schemas/`)
  - Create schemas (input)
  - Update schemas (input)
  - Response schemas (output)
  - List/pagination schemas

- [ ] **4. Services** (`/services/`)
  - Implementar lógica de negócio
  - Validações da SPEC
  - Integração com outros services
  - Tratamento de erros

- [ ] **5. API Endpoints** (`/api/`)
  - Implementar todas as rotas da SPEC
  - Adicionar decorators de autenticação
  - Validação de permissões RBAC
  - Tratamento de exceções

- [ ] **6. Tests**
  - Unit tests para services
  - Integration tests para endpoints
  - Test fixtures

---

## 📝 Regras de Negócio Importantes

### Recitals:
- Capacidade limite enforced no DB
- Registration deadline deve ser respeitado
- Additional fees billed separadamente via Payment

### Waitlist:
- **ASSISTIDA, não automática**
- Sistema flaggia entries como 'available'
- Secretária/admin faz conversão manual
- Auditoria obrigatória na conversão
- Expira após 90 dias se não convertida

### Renewals:
- Invitations em batch end-of-year
- Confirmação reserva slot anterior (se disponível)
- Se slot indisponível → cria waitlist entry automaticamente
- Early bird discount para confirmação em 30 dias
- Expiração em 60 dias → student para inactive

### Subscriptions:
- Geram Payment records automaticamente por billing_cycle
- Status tracking (active, suspended, cancelled, pending)
- Auto-renewal por padrão

### Reschedules:
- Todas vão via CommunicationTicket
- Justification obrigatória
- Approval workflow (secretary/admin)
- Auditoria completa

---

## 🎯 Próximos Passos Imediatos

1. **Começar pela Fase 1** - Modelos financeiros críticos
2. **Criar estrutura de diretórios** para novos módulos
3. **Implementar um módulo completo de cada vez** (model → migration → schema → service → endpoint → tests)
4. **Testar cada módulo** antes de passar para o próximo
5. **Documentar** à medida que implementa

---

## 📚 Referências

- Especificação completa: `solmaior_spec_v4.2_unificado_20251109_1201.txt`
- Modelos existentes: `/backend/src/solmaior_backend/db/models/`
- Services existentes: `/backend/src/solmaior_backend/services/`
- API endpoints existentes: `/backend/src/solmaior_backend/api/`
