# Portal CMS – Diretrizes de UX

Autor: Equipe de Frontend  
Data: 2025‑11‑13

## Visão Geral
O objetivo é disponibilizar para administradores um conjunto de telas consistentes para gerenciar o conteúdo exibido na landing page pública (hero/banner, destaques de cursos, depoimentos, biblioteca e notícias). As telas seguirão a linguagem visual do painel atual (cards, tabelas com zebra, botões médios com cantos de 8px) e priorizarão fluxos simples: listar → criar/editar → publicar.

## Padrões Comuns

- **Layout**: utilizar `base.html` com breadcrumb “Marketing → Portal Público → [Seção]`.
- **Listagem**: tabela vazada (`div` com `grid` responsivo) + ícones contextualizados.
- **Ações principais**: botão primário “Novo …” no topo direito; ações linha a linha via menu kebab.
- **Modal vs página**: criação/edição em modal quando formulário ≤ 6 campos; caso contrário, página dedicada com preview lateral.
- **Status**: chips (`bg-emerald-100` para “Publicado”, `bg-amber-100` para “Rascunho”) e toggle “Publicar” no formulário.
- **Uploads**: componente dropzone já existente em `admin/materials` (reaproveitar).

## Seções

### 1. Banners (Hero)
- Campos: título, subtítulo (textarea), texto CTA, link CTA, imagem (16:9).
- UX: cards empilhados com miniatura; modal de edição com preview em tempo real.
- Restrições: máximo 3 banners por escola; um marcado como “Principal”.

### 2. Destaques de Curso
- Lista em tabela com colunas: ordem, curso vinculado, headline, status.
- Formulário (modal): selecionar curso (`select` com busca), headline, descrição curta, upload imagem opcional, checkbox “Destacar no topo”.
- Reordenar via drag & drop na listagem.

### 3. Depoimentos
- Layout semelhante ao existente, porém:
  - Colunas: nome, papel, nota, publicado?, data.
  - Modal com campos estruturados + opção de foto (avatar).
  - Botão “Pré-visualizar” mostra card como aparecerá na landing.

### 4. Biblioteca / Notícias (backlog)
- Tabela com filtros por categoria/status.
- Formulário completo em página (precisa de editor rich text + upload múltiplo).

## Fluxo de Publicação
1. Administrador cria ou edita conteúdo e salva como rascunho.
2. Botão “Publicar agora” ou “Enviar para revisão” (se workflow aprovado posteriormente).
3. Ao publicar, invalidar cache (`public_landing_page`) e mostrar toast de sucesso com link “Ver no site”.

## Próximos Passos
- Implementar as rotas `/portal/content/banners`, `/portal/content/highlights`, `/portal/content/testimonials`.
- Criar componentes Vue/Alpine compartilhados para modal + preview.
- Validar com design as cores/ícones finais antes do desenvolvimento.

