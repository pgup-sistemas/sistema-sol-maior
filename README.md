# SolMaior - Escola de Música

Sistema completo de gestão para escolas de música, implementado conforme o SPEC `solmaior_spec_v4.2_unificado_20251109_1201.txt`.

## Site Estático

O site estático da SolMaior é construído com MkDocs e o tema Material, fornecendo uma documentação rica e um portal de cursos interativo.

### Pré-requisitos

- Python 3.8 ou superior
- Node.js 14+ (para gerenciamento de dependências opcionais)
- pip (gerenciador de pacotes do Python)

### Instalação

1. Clone o repositório:
   ```bash
   git clone https://github.com/solmaior/solmaior.git
   cd solmaior
   ```

2. Crie e ative um ambiente virtual (recomendado):
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # No Windows: .venv\Scripts\activate
   ```

3. Instale as dependências do Python:
   ```bash
   pip install -r requirements-docs.txt
   ```

4. (Opcional) Instale as dependências do Node.js para desenvolvimento:
   ```bash
   npm install
   ```

### Executando o site localmente

Para iniciar o servidor de desenvolvimento local:

```bash
mkdocs serve
```

O site estará disponível em [http://localhost:8000](http://localhost:8000).

### Construindo para produção

Para gerar os arquivos estáticos para produção:

```bash
mkdocs build
```

Os arquivos serão gerados no diretório `site/`.

### Estrutura de diretórios

- `docs/`: Contém os arquivos de conteúdo do site em Markdown
  - `css/`: Estilos personalizados
  - `js/`: Scripts JavaScript personalizados
  - `img/`: Imagens e recursos visuais
  - `cursos.md`: Página de cursos interativa
  - `contato.md`: Formulário de contato
  - `index.md`: Página inicial
- `mkdocs.yml`: Configuração principal do MkDocs
- `requirements-docs.txt`: Dependências do Python para documentação
- `package.json`: Dependências do Node.js para desenvolvimento

### Personalização

- **Estilos**: Edite os arquivos em `docs/css/` para personalizar a aparência
- **JavaScript**: Adicione scripts personalizados em `docs/js/`
- **Conteúdo**: Atualize os arquivos Markdown em `docs/`
- **Configuração**: Ajuste as configurações em `mkdocs.yml`

### Implantação

O site pode ser implantado no GitHub Pages, Netlify, Vercel ou qualquer serviço de hospedagem estática.

## Fase 1 — Infraestrutura Base

- Backend Flask 2.3+ com SQLAlchemy 2.0 e multi-tenant via RLS.
- Configuração de autenticação JWT, RBAC e segurança alinhadas ao SPEC.
- Celery + Redis para tarefas assíncronas.
- Observabilidade inicial: logging estruturado, hooks para Prometheus e Sentry.

## Frontend

- Aplicação planeja utilizar Tailwind CSS 3.3+, Bootstrap 5.3 para formulários e FullCalendar 6+ para agenda, conforme especificado.
- Documentação técnica do frontend será expandida assim que iniciarmos a Fase 3, garantindo detalhamento de build pipeline (purge/minify, JIT) e componentes base.

## Configuração

1. Crie um arquivo `.env` baseado em `.env.example` com as credenciais reais.
2. Ative o ambiente virtual e instale dependências:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -e backend[dev]
   ```
3. Execute migrações e inicializações (detalhes serão acrescentados conforme implementação avançar).

---

Para informações completas, consulte o SPEC anexado.
