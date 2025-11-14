# SolMaior Backend

Backend Flask multi-tenant seguindo o SPEC SolMaior v4.2.

## Desenvolvimento

1. Crie um ambiente virtual Python 3.11
2. Instale as dependências com `pip install -e .[dev]`
   - Caso não seja possível instalar pacotes globais (como em ambientes CI minimalistas), garanta a instalação manual das dependências opcionais utilizadas no bootstrap da aplicação (`sentry-sdk`, `pydantic-settings`, `flask-caching`, `flask-compress`, `flask-cors`, `flask-limiter`, `python-json-logger`).

### Execução da suíte em SQLite (tests)

Os testes automatizados são executados com SQLite em memória para reduzir dependências externas. Para isso, foram aplicados alguns ajustes no ORM:

- Colunas `JSONB` utilizam um helper que faz fallback para `JSON` quando o dialeto é SQLite.
- Alguns índices/constraints específicos do PostgreSQL são desabilitados no ambiente de teste (SQLite) para evitar incompatibilidades.
- Campos de data/hora usam `datetime.now(datetime.UTC)` para remover warnings de depreciação.

Certifique-se de exportar as variáveis mínimas antes de rodar o `pytest` (exemplo):

```
DATABASE_URL=sqlite+pysqlite:///:memory:
REDIS_URL=redis://localhost:6379/0
JWT_SECRET_KEY=test
JWT_REFRESH_SECRET_KEY=test
FLASK_SECRET_KEY=test
```

Após definir as variáveis, execute:

```
PYTHONPATH=src pytest
```
