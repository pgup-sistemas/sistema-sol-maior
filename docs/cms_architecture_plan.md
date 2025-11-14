# Plano de Implementação do CMS Seguro para o Portal Público

## 1. Objetivo
Permitir que usuários administrativos gerenciem o conteúdo público (banner, seções de cursos, depoimentos, recitais, biblioteca, notícias) sem editar templates manualmente, mantendo segurança, rastreabilidade e confiabilidade.

## 2. Escopo Inicial
- Banner principal (título, subtítulo, CTA, imagem opcional)
- Blocos de cursos em destaque
- Depoimentos
- Eventos/recitais
- Biblioteca de materiais públicos
- Seção de notícias/comunicados
- Leads de contato e aula experimental (já existentes)

## 3. Requisitos Funcionais
1. CRUD para cada tipo de conteúdo listado no escopo.
2. Pré-visualização antes da publicação.
3. Versionamento com histórico e rollback.
4. Workflow opcional de aprovação (estado `draft` → `published`).
5. Upload seguro de imagens/arquivos com validação de tipo e tamanho.
6. Cache automático invalidado após publicação.

## 4. Requisitos Não Funcionais
- Disponibilidade: o site público deve continuar servindo cache estático mesmo durante edições.
- Performance: resposta das páginas públicas < 300ms (com cache).
- Escalabilidade: permitir expansão para novos tipos de conteúdo.
- Observabilidade: logs estruturados + métricas para auditoria.

## 5. Segurança
- Autenticação com MFA opcional (integrar com fluxo existente).
- Autorização baseada em papéis (`admin`, `editor`, `viewer`).
- CSRF nos formulários web / JWT nos endpoints API.
- Validação e sanitização server-side (markdown permitido? sanitizar HTML).
- Rate limiting para endpoints administrativos.
- Auditoria completa (quem alterou, quando, diff).

## 6. Arquitetura
### 6.1 Stack
- Flask + SQLAlchemy (backend)
- Painel administrativo: Flask + HTMX/Alpine ou SPA (React/Vue) conforme preferência.
- Banco: Postgres (tabelas novas para conteúdo e histórico).
- Armazenamento de mídia: S3/MinIO (ou diretório local com rota limitada) + assinaturas temporárias.
- Cache: Flask-Caching (Redis) para páginas ou blocos.

### 6.2 Camadas
1. **Modelos**: `PublicBanner`, `PublicCourseHighlight`, `PublicTestimonial`, `PublicRecital`, `PublicNews`, `PublicAsset`, `ContentVersion`.
2. **Serviços**: `PublicContentService` para CRUD e versionamento.
3. **API**: endpoints REST/JSON sob `/api/public-content/*` com autenticação e autorização.
4. **Admin UI**: rotas `/admin/cms/...` com forms, listagens, preview.
5. **Site público**: templates consumindo dados via `PublicContentService` (render server-side) + cache.

### 6.3 Versionamento
- Tabela `content_versions` com: tipo de conteúdo, id do registro, payload JSON, autor, hash diff, status, timestamps.
- Possibilidade de rollback via restauração do payload anterior.

### 6.4 Fluxo de Publicação
1. Editor cria/edita conteúdo → salva como `draft`.
2. Editor/Administrador revisa → publica (`published_at`).
3. Serviço limpa cache relacionado.

### 6.5 Modelo de Dados Detalhado

| Entidade | Descrição | Campos Principais |
|----------|-----------|-------------------|
| `public_banners` | Hero/Banner principal | `id (UUID PK)`, `school_id (FK opcional)`, `title`, `subtitle`, `cta_text`, `cta_url`, `background_image_id (FK file_uploads)`, `status (draft/published/archived)`, `published_at`, `created_at`, `updated_at` |
| `public_course_highlights` | Cursos em destaque exibidos na home | `id`, `course_id (FK)`, `headline`, `description`, `display_order`, `status`, `published_at`, `created_at`, `updated_at` |
| `public_testimonials` | Depoimentos exibidos publicamente (separado do atual multi-tenant) | `id`, `source_type (student/guardian/custom)`, `source_name`, `source_role`, `quote`, `rating`, `avatar_id (FK file_uploads)`, `is_featured`, `status`, `published_at`, `created_at`, `updated_at` |
| `public_news` | Notícias/comunicados | `id`, `slug`, `title`, `summary`, `body (Markdown)`, `cover_image_id`, `tags (JSONB)`, `reading_time`, `status`, `published_at`, `created_by`, `created_at`, `updated_at` |
| `public_events` | Recitais/eventos públicos (integra com Recital existente via FK opcional) | `id`, `recital_id (FK opcional)`, `title`, `slug`, `description`, `start_at`, `end_at`, `location`, `registration_url`, `ticket_price`, `status`, `published_at`, `created_at`, `updated_at` |
| `public_library_items` | Materiais gratuitos/vitrine | `id`, `material_id (FK optional)`, `title`, `description`, `category`, `download_url`, `preview_image_id`, `status`, `published_at`, `created_at`, `updated_at` |
| `public_content_versions` | Versionamento genérico | `id`, `content_type`, `content_id`, `payload (JSONB)`, `changed_by`, `change_type (create/update/delete)`, `status (draft/published/rollback)`, `created_at` |

Observações:
- Status enum padrão: `draft`, `pending_review`, `published`, `archived`.
- Campos `published_at` preenchidos automaticamente quando status passa para `published`.
- Todas as tabelas possuem `tenant_id/school_id` opcional para suportar multi-escola no futuro, porém inicialmente usar `NULL` (conteúdo global).
- Integrar `file_uploads` para imagens/arquivos; utilizar storage existente.
- Índices: `ix_public_*_status_order`, `ix_public_news_slug`, `ix_public_events_start_at_status`.

### 6.6 Estratégia de Versionamento
- `public_content_versions.payload` armazena snapshot JSON serializado do conteúdo.
- Trigger via service antes de `commit` cria versão quando `status` ou campos relevantes mudam.
- Rollback executa substituição do registro atual pelas informações do snapshot.
- Manter no máximo N versões configurável (ex.: 20) com job de retenção.

### 6.7 Estratégia de Migração
- Nova migration Alembic `2025XXXX_cms_public_content.py` para criar tabelas acima com defaults seguros.
- Adicionar enums (`status_enum`) reutilizáveis via `sa.Enum`.
- Garantir `op.f('fk_...')` e `op.f('ix_...')` conforme convenção do projeto.
- Migration reversível com `downgrade()` removendo tabelas na ordem inversa.

## 7. Plano de Implementação
### Fase 1 — Fundamentos
- [ ] Definir migrations para novas tabelas.
- [ ] Criar `PublicContentService` com operações CRUD e versionamento.
- [ ] Implementar endpoints REST protegidos.
- [ ] Adicionar testes unitários/integração (Pytest).

### Fase 2 — Painel Administrativo
- [ ] Criar blueprint `admin_cms` com autenticação e autorização.
- [ ] Construir listagens com filtros e paginação.
- [ ] Desenvolver formulários com preview.
- [ ] Implementar upload seguro de mídia.
- [ ] Adicionar gráfico básico de publicação / estatísticas.

### Fase 3 — Integração com Site Público
- [ ] Ajustar `public_views` para consumir dados dinâmicos.
- [ ] Implementar cache e invalidar em publicações.
- [ ] Garantir fallback seguro (defaults) se não houver conteúdo publicado.
- [ ] Atualizar testes de sistema (e2e) cobrindo páginas públicas.

### Fase 4 — Observabilidade e Governança
- [ ] Instrumentar logs estruturados para operações CMS.
- [ ] Configurar métricas (ex.: contagem de publicações, tempo médio).
- [ ] Documentar processos de backup e recuperação.
- [ ] Criar playbook de incidentes (rollback, restauração).

## 8. Considerações Finais
- Inicialmente restringir acesso ao CMS apenas para `admin` até completar fluxos de aprovação.
- Avaliar integração com editor rich-text seguro (Ex.: TipTap com sanitização) para notícias.
- Manter documentação viva em `docs/cms_architecture_plan.md` e atualizar a cada release.
