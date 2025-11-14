# Sol Maior Frontend Delivery Guide (Jinja + Alpine + Tailwind)

## 1. Objetivo
Estabelecer o plano mestre para construir o frontend server-rendered do Sol Maior usando Flask + Jinja, Tailwind CSS, Alpine.js e HTMX. Esta documentação deve permanecer a referência viva até a conclusão de todas as telas previstas na SPEC.

---
## 2. Stack & Convenções
- **Templating**: Jinja2 com macros reutilizáveis.
- **Estilos**: Tailwind CSS 3.x + classes utilitárias próprias em `static/css/input.css`.
- **Interatividade**: Alpine.js para estado local (ex.: modais, steps, validação). `x-data`, `x-show`, `x-transition`, `x-for`, `x-model` são os pilares.
- **Assíncrono**: HTMX para trocas parciais (listas, filtros, modais). Usar `hx-get`, `hx-post`, `hx-target`, `hx-swap`. Endpoints retornam fragmentos renderizados a partir de partials.
- **Assets opcionais**: Chart.js (gráficos) e FullCalendar (agenda) já previstos em `base.html` via flags `{% if use_charts %}` / `{% if use_calendar %}`.
- **Estrutura**: todo frontend fica em `src/solmaior_backend/templates` e `src/solmaior_backend/static`.
- **Naming**: usar nomes kebab-case para arquivos de template (`subscriptions/list.html`) e snake_case para partials (`components/_table.html`).

---
## 3. Layouts & Partials
1. **Layouts principais**
   - `base.html`: já existente; diferencia layout autenticado vs. não autenticado.
   - Criar `auth.html` (herda de `base.html` e preenche `{% block auth_content %}`) para telas de login/reset.
   - Criar `dashboard.html` (herda de `base.html`) com slots para breadcrumbs e filtros.
2. **Componentes obrigatórios**
   - Navbar e Sidebar já criados (`components/navbar.html`, `components/sidebar.html`). Revisar navegação dinâmica.
   - Criar partials reutilizáveis: `components/card.html`, `components/badge.html`, `components/table.html`, `components/form_field.html`, `components/modal.html`, `components/toast.html`.
   - Definir macros em `templates/macros/forms.html` para inputs, selects, toggles com classes Tailwind padronizadas.
3. **Modais & Offcanvas**
   - Todos controlados por Alpine (`x-data="{ open: false }"`). Para HTMX, usar `hx-target="#modal-body"` e `hx-trigger="click"`.

---
## 4. Padrões de Formulário & Validação
- Formular padrões em `forms.html` macro: `form_text(name, label, value='', errors=[])` etc.
- Validação server-side: reutilizar `flash` + macro que exibe erros abaixo do campo.
- Para feedback instantâneo, utilizar Alpine (`x-model` + watchers) opcional.

---
## 5. Integração com Backend
- Todos os POST/PUT/DELETE usam endpoints já disponíveis (`/api/...`). A camada Flask deve expor views HTML específicas que consomem os services.
- As views HTML devem seguir o padrão `@blueprint.route('/sub rota')` retornando `render_template` ou `render_template('partials/...')` para HTMX.
- Adicionar serviços auxiliares (no backend) para consolidar dados (ex.: dashboard metrics).
- Manter CSRF ativo (já configurado via `extensions.csrf`). Formularios devem incluir `{{ csrf_token() }}`.

---
## 6. Roadmap de Telas
### Sprint 0 – Fundamentos
- Criar macros/partials listados.
- Ajustar navbar/sidebar pra destacar rota ativa.
- Implementar toasts (flash) e mensagens. 

### Sprint 1 – Autenticação
- `auth/login.html`: formulário de login, seleção de escola quando necessário.
- `auth/forgot_password.html`, `auth/reset_password.html`.
- Página de onboarding (primeiro login) se houver.

### Sprint 2 – Dashboard
- Página principal com cards de métricas e gráficos.
- Widgets: próximas aulas, faturas em atraso, ações rápidas.

### Sprint 3 – Subscriptions
- Listagem com filtros (status, plano).
- Modais HTMX para criar/editar; ações inline (ativar/suspender/cancelar).
- Página de detalhes com timeline de pagamentos.

### Sprint 4 – Invoices
- Tabela com busca e filtros por status/período.
- Formulário multi-itens (Alpine `x-for`).
- Botões para gerar PDF/download.

### Sprint 5 – Waitlist & Renewals
- Waitlist: listagem, adicionar aluno, converter para matrícula.
- Renewals: lotes, status de confirmação, projeções (cards).

### Sprint 6 – Aulas & Calendário
- FullCalendar integrado (view mensal/semana/dia).
- Modais para reagendar aula, registrar presença.
- Listagem complementar (tabela) para aulas passadas/futuras.

### Sprint 7 – Pedagógico & Portal
- Recitals: CRUD, participantes (modais).
- Certificates: emissão, validação pública (rota sem login).
- Materials: biblioteca com filtros, upload/download.
- Portal público: landing, formulário de contato/inscrição.

### Sprint 8 – Relatórios & Exportações
- Tela unificada para relatórios com filtros + download.
- Solicitação de export (usar `ExportRequest` models).
- Indicadores visuais (Chart.js).

---
## 7. Definição de Done por Módulo
- Layout responsivo (mobile/desktop) revisado.
- Estados de loading/erro tratados (spinners, toasts).
- Ações principais via HTMX com fallback full page.
- Teste manual cobrindo fluxo principal.
- Documentação curta no final do arquivo (ex.: instruções no topo do template).

---
## 8. Fluxo de Trabalho
1. Criar branch por feature: `feature/frontend-<modulo>`.
2. Implementar templates + views + rotas.
3. Atualizar documentação em `docs/FRONTEND_DELIVERY_GUIDE.md` (este arquivo) ao concluir cada sprint.
4. Rodar `npm run build:css` e `flask run` para QA local.
5. Abrir Pull Request com checklist:
   - [ ] Responsividade validada
   - [ ] HTMX funcionando para ações básicas
   - [ ] Documentação/rota mencionada em CHANGELOG ou seção do guia

---
## 9. Próximos Passos Imediatos
1. Configurar macros/partials iniciais (Sprint 0).
2. Criar templates de autenticação (Sprint 1).
3. Conectar login aos endpoints REST (usar `AuthService`).
4. Preparar scripts npm para facilitar `npm run dev:css` + `flask run` simultâneo (opcional).

---
## 10. Manutenção da Documentação
- Atualize esta página ao iniciar e concluir cada sprint (datas, responsáveis, decisões). 
- Adicione links para templates conforme forem criados.
- Registre dependências externas novas (ex.: libs JS) e como integrá-las.

> Última atualização: {{ timestamp }}
