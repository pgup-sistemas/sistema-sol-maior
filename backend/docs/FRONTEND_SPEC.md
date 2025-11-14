# 🎨 FRONTEND - Sistema SolMaior

## 📋 RESUMO EXECUTIVO

O frontend do Sistema SolMaior **NÃO ESTÁ IMPLEMENTADO** ainda. Atualmente temos apenas o **backend completo** com 79 endpoints REST prontos para consumo.

---

## 🎯 O QUE ESTÁ DEFINIDO NA SPEC

### **Tech Stack Frontend** (Conforme SPEC v4.2):

```yaml
frontend:
  calendar: FullCalendar.js >= 6.0
  calendar_alternatives:
    - TOAST UI Calendar (MIT license, 100% free)
    - Tui Calendar (modern fork of TOAST)
  calendar_features:
    - views: [month, week, day, agenda, list]
    - drag_and_drop: true
    - resource_view: true (for rooms)
    - recurring_events: true
    - event_constraints: true
    - timezone_support: true
  styling: Tailwind CSS >= 3.3
  tailwind_optimization:
    - purge_css: true
    - minification: true
    - jit_mode: true
    - critical_css: inline
  charts: Chart.js
  forms: Bootstrap >= 5.3
  optional_spa: React >= 18
```

---

## 🏗️ ARQUITETURA PROPOSTA

### **Opção 1: React SPA (Recomendada)** ⭐

```
Frontend (React 18+)
    ↓ HTTP/JSON
Backend REST API (Flask)
    ↓
Services + Database
```

**Stack Sugerida**:
- ✅ **React 18+** - Framework principal
- ✅ **TypeScript** - Type safety
- ✅ **Vite** - Build tool rápido
- ✅ **React Router v6** - Navegação
- ✅ **TanStack Query** (React Query) - Data fetching
- ✅ **Zustand** ou **Redux Toolkit** - State management
- ✅ **Axios** - HTTP client
- ✅ **Tailwind CSS 3.3+** - Styling
- ✅ **shadcn/ui** - Componentes UI modernos
- ✅ **FullCalendar** - Calendário de aulas
- ✅ **Chart.js + react-chartjs-2** - Gráficos
- ✅ **React Hook Form** - Formulários
- ✅ **Zod** - Validação de schemas
- ✅ **date-fns** - Manipulação de datas
- ✅ **Lucide React** - Ícones

---

### **Opção 2: Next.js (Server-Side Rendering)**

```
Frontend (Next.js 14+)
    ↓ API Routes + HTTP
Backend REST API (Flask)
    ↓
Services + Database
```

**Vantagens**:
- SEO otimizado
- Server-side rendering
- Image optimization
- API routes integradas

---

## 📦 ESTRUTURA DE PASTAS PROPOSTA

```
solmaior-frontend/
├── public/
│   ├── favicon.ico
│   └── assets/
├── src/
│   ├── api/                    # API clients
│   │   ├── subscriptions.ts
│   │   ├── invoices.ts
│   │   ├── waitlist.ts
│   │   └── ...
│   ├── components/             # Componentes reutilizáveis
│   │   ├── ui/                 # shadcn/ui components
│   │   ├── forms/
│   │   ├── tables/
│   │   └── calendar/
│   ├── features/               # Features por módulo
│   │   ├── subscriptions/
│   │   │   ├── components/
│   │   │   ├── hooks/
│   │   │   └── pages/
│   │   ├── invoices/
│   │   ├── students/
│   │   ├── lessons/
│   │   └── ...
│   ├── hooks/                  # Custom hooks
│   │   ├── useAuth.ts
│   │   ├── useTenant.ts
│   │   └── usePermissions.ts
│   ├── layouts/                # Layouts
│   │   ├── DashboardLayout.tsx
│   │   └── AuthLayout.tsx
│   ├── lib/                    # Utilities
│   │   ├── axios.ts
│   │   ├── queryClient.ts
│   │   └── utils.ts
│   ├── pages/                  # Pages/Routes
│   │   ├── Dashboard.tsx
│   │   ├── Login.tsx
│   │   └── ...
│   ├── stores/                 # State management
│   │   ├── authStore.ts
│   │   └── tenantStore.ts
│   ├── styles/
│   │   └── globals.css
│   ├── types/                  # TypeScript types
│   │   ├── api.ts
│   │   └── models.ts
│   ├── App.tsx
│   └── main.tsx
├── .env.example
├── .gitignore
├── index.html
├── package.json
├── tailwind.config.js
├── tsconfig.json
└── vite.config.ts
```

---

## 🎨 TELAS PRINCIPAIS A IMPLEMENTAR

### **1. Autenticação**
- ✅ Login (email + senha)
- ✅ Recuperação de senha
- ✅ Multi-tenant selection (se múltiplas escolas)

### **2. Dashboard**
- ✅ Overview de métricas
- ✅ Gráficos (Chart.js)
- ✅ Quick actions
- ✅ Notifications

### **3. Módulo Financeiro** (Fase 1)
- ✅ **Subscriptions**
  - Lista de assinaturas
  - Criar/editar assinatura
  - Ações: ativar, suspender, cancelar
  - Visualizar histórico de pagamentos
- ✅ **Invoices**
  - Lista de faturas
  - Criar fatura (multi-item)
  - Visualizar/imprimir PDF
  - Marcar como paga/enviada
  - Estatísticas
- ✅ **Waitlist**
  - Lista de espera
  - Adicionar aluno
  - Converter para matrícula (modal de confirmação)
  - Buscar vagas disponíveis
- ✅ **Renewals**
  - Lista de renovações
  - Criar em lote
  - Acompanhar confirmações
  - Projeções financeiras (gráficos)

### **4. Módulo de Aulas** (Existente)
- ✅ Calendário (FullCalendar)
- ✅ Agendar aula
- ✅ Reagendar
- ✅ Marcar presença
- ✅ Lista de aulas

### **5. Módulo de Alunos**
- ✅ Lista de alunos
- ✅ Cadastro/edição
- ✅ Ficha do aluno
- ✅ Histórico de pagamentos
- ✅ Documentos

### **6. Módulo Pedagógico** (Fase 3)
- ✅ **Recitals**
  - Lista de recitais
  - Criar/editar
  - Gerenciar participantes
- ✅ **Certificates**
  - Emitir certificado
  - Validar certificado (público)
  - Download PDF
- ✅ **Materials**
  - Biblioteca de materiais
  - Upload/download
  - Comprar material (se pago)

### **7. Relatórios**
- ✅ Relatórios financeiros
- ✅ Relatórios de frequência
- ✅ Relatórios pedagógicos
- ✅ Export CSV/PDF

---

## 🔗 INTEGRAÇÃO COM BACKEND

### **API Client Base**:

```typescript
// src/lib/axios.ts
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000';

export const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Interceptor para adicionar token
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  const schoolId = localStorage.getItem('school_id');
  
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  
  if (schoolId) {
    config.headers['X-School-Id'] = schoolId;
  }
  
  return config;
});

// Interceptor para refresh token
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      // Tentar refresh token
      // Se falhar, redirecionar para login
    }
    return Promise.reject(error);
  }
);
```

### **Exemplo de API Service**:

```typescript
// src/api/subscriptions.ts
import { apiClient } from '@/lib/axios';

export const subscriptionsApi = {
  // List subscriptions
  list: (params?: { page?: number; per_page?: number; status?: string }) => 
    apiClient.get('/subscriptions/', { params }),
  
  // Get subscription
  get: (id: string) => 
    apiClient.get(`/subscriptions/${id}`),
  
  // Create subscription
  create: (data: CreateSubscriptionDto) => 
    apiClient.post('/subscriptions/', data),
  
  // Activate
  activate: (id: string) => 
    apiClient.post(`/subscriptions/${id}/activate`),
  
  // Suspend
  suspend: (id: string, reason: string) => 
    apiClient.post(`/subscriptions/${id}/suspend`, { reason }),
  
  // Cancel
  cancel: (id: string, reason: string, immediate: boolean) => 
    apiClient.post(`/subscriptions/${id}/cancel`, { reason, immediate }),
};
```

### **Exemplo com React Query**:

```typescript
// src/features/subscriptions/hooks/useSubscriptions.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { subscriptionsApi } from '@/api/subscriptions';

export const useSubscriptions = () => {
  const queryClient = useQueryClient();
  
  // List
  const { data, isLoading } = useQuery({
    queryKey: ['subscriptions'],
    queryFn: () => subscriptionsApi.list(),
  });
  
  // Activate
  const activateMutation = useMutation({
    mutationFn: (id: string) => subscriptionsApi.activate(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subscriptions'] });
    },
  });
  
  return {
    subscriptions: data?.data,
    isLoading,
    activate: activateMutation.mutate,
  };
};
```

---

## 🎨 EXEMPLOS DE COMPONENTES

### **Lista de Subscriptions**:

```tsx
// src/features/subscriptions/components/SubscriptionList.tsx
import { useSubscriptions } from '../hooks/useSubscriptions';

export const SubscriptionList = () => {
  const { subscriptions, isLoading, activate } = useSubscriptions();
  
  if (isLoading) return <Spinner />;
  
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Student</TableHead>
          <TableHead>Amount</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {subscriptions?.items.map((sub) => (
          <TableRow key={sub.id}>
            <TableCell>{sub.student_name}</TableCell>
            <TableCell>R$ {sub.amount}</TableCell>
            <TableCell>
              <Badge variant={sub.status === 'active' ? 'success' : 'default'}>
                {sub.status}
              </Badge>
            </TableCell>
            <TableCell>
              {sub.status === 'pending' && (
                <Button onClick={() => activate(sub.id)}>
                  Activate
                </Button>
              )}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
};
```

---

## 🚀 SETUP INICIAL PROPOSTO

### **1. Criar projeto**:
```bash
npm create vite@latest solmaior-frontend -- --template react-ts
cd solmaior-frontend
```

### **2. Instalar dependências**:
```bash
npm install \
  react-router-dom \
  @tanstack/react-query \
  axios \
  zustand \
  react-hook-form \
  zod \
  @hookform/resolvers \
  date-fns \
  lucide-react \
  @fullcalendar/react \
  @fullcalendar/daygrid \
  @fullcalendar/timegrid \
  chart.js \
  react-chartjs-2

npm install -D \
  tailwindcss \
  postcss \
  autoprefixer \
  @types/node
```

### **3. Configurar Tailwind**:
```bash
npx tailwindcss init -p
```

### **4. Instalar shadcn/ui**:
```bash
npx shadcn-ui@latest init
npx shadcn-ui@latest add button
npx shadcn-ui@latest add table
npx shadcn-ui@latest add form
# etc...
```

---

## 📊 FEATURES POR PRIORIDADE

### **P0 - Críticas** (MVP):
1. ✅ Autenticação e autorização
2. ✅ Dashboard básico
3. ✅ Gestão de alunos
4. ✅ Calendário de aulas (já existe)
5. ✅ Lista de subscriptions
6. ✅ Lista de invoices

### **P1 - Importantes** (Fase 1):
7. ✅ CRUD completo de subscriptions
8. ✅ CRUD completo de invoices
9. ✅ Gestão de waitlist
10. ✅ Gestão de renewals
11. ✅ Relatórios financeiros

### **P2 - Desejáveis** (Fase 2 & 3):
12. ✅ Gestão de recitals
13. ✅ Sistema de reagendamentos
14. ✅ Emissão de certificados
15. ✅ Biblioteca de materiais
16. ✅ Portal público

---

## 🎯 ROADMAP SUGERIDO

### **Sprint 1 (2 semanas)** - Setup e Autenticação:
- ✅ Setup projeto (Vite + React + TypeScript)
- ✅ Configurar Tailwind CSS
- ✅ Instalar shadcn/ui
- ✅ API client base (Axios)
- ✅ Autenticação (Login/Logout)
- ✅ Layout principal
- ✅ Roteamento básico

### **Sprint 2 (2 semanas)** - Dashboard e Alunos:
- ✅ Dashboard com métricas
- ✅ Gráficos (Chart.js)
- ✅ CRUD de alunos
- ✅ Integração com backend

### **Sprint 3 (2 semanas)** - Subscriptions:
- ✅ Lista de subscriptions
- ✅ Criar subscription
- ✅ Ações (activate, suspend, cancel)
- ✅ Histórico de pagamentos

### **Sprint 4 (2 semanas)** - Invoices:
- ✅ Lista de invoices
- ✅ Criar invoice (multi-item)
- ✅ Visualizar/imprimir PDF
- ✅ Ações (send, mark paid, cancel)
- ✅ Estatísticas

### **Sprint 5 (2 semanas)** - Waitlist & Renewals:
- ✅ Gestão de waitlist
- ✅ Converter para matrícula
- ✅ Gestão de renewals
- ✅ Projeções financeiras

---

## 🔒 SEGURANÇA NO FRONTEND

### **1. Autenticação**:
```typescript
// Armazenar tokens de forma segura
localStorage.setItem('access_token', token);
localStorage.setItem('refresh_token', refreshToken);

// Limpar ao logout
const logout = () => {
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  localStorage.removeItem('school_id');
};
```

### **2. Validação de Inputs**:
```typescript
import { z } from 'zod';

const subscriptionSchema = z.object({
  student_id: z.string().uuid(),
  amount: z.number().positive(),
  billing_cycle: z.enum(['monthly', 'quarterly', 'semiannual', 'annual']),
});
```

### **3. Sanitização**:
```typescript
import DOMPurify from 'dompurify';

const sanitizedContent = DOMPurify.sanitize(userInput);
```

---

## 📱 RESPONSIVIDADE

### **Breakpoints (Tailwind)**:
```javascript
// tailwind.config.js
module.exports = {
  theme: {
    screens: {
      'sm': '640px',
      'md': '768px',
      'lg': '1024px',
      'xl': '1280px',
      '2xl': '1536px',
    },
  },
};
```

### **Mobile-First**:
```tsx
<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
  {/* Cards */}
</div>
```

---

## 🎯 STATUS ATUAL

### **✅ Backend Completo**:
- 79 endpoints REST funcionais
- 8 services implementados
- Autenticação JWT
- Multi-tenancy
- Testes automatizados

### **❌ Frontend Não Implementado**:
- Nenhum código frontend ainda
- Apenas especificação definida
- Backend pronto para ser consumido

---

## 💡 RECOMENDAÇÃO

**Iniciar com React + Vite + TypeScript + Tailwind + shadcn/ui**

**Vantagens**:
- ✅ Stack moderna e performática
- ✅ Type safety com TypeScript
- ✅ Componentes prontos (shadcn/ui)
- ✅ Build rápido (Vite)
- ✅ Fácil integração com backend
- ✅ Grande comunidade

**Próximo passo**: Criar projeto inicial e implementar autenticação + dashboard!

---

**Quer que eu crie o setup inicial do frontend agora?** 🚀
