# PROJECT_STATE — Nexo Jurídico

Data inicial: 2026-09-27

## Estado

BOOTSTRAP.

O usuário criou o workspace local esperado:

`C:\Users\Paulo Freitas\Documents\GitHub\nexo-juridico`

O código-fonte completo do antigo Nexo Live não foi encontrado no Windows nem como pacote recuperável.
Foram recuperadas especificações e documentação funcional do MVP anterior.

## Artefatos recuperados

- `docs/legacy/NEXO_INTEGRATION.md`
- `docs/legacy/README_NEXO_LIVE_MCP.md`
- `docs/legacy/openapi.nexo-live.json`
- regras e perfis em `docs/legal/`

## MVP legado documentado

O Nexo Live anterior descrevia:
- FastAPI;
- `/health`;
- `/v1/capabilities`;
- `/v1/jurisprudencia/buscar`;
- `/v1/sentencas/buscar`;
- `/v1/datajud/processos`;
- `/v1/datajud/contar`;
- MCP Streamable HTTP;
- juscraper;
- ausência de persistência de jurisprudência.

Esses documentos são referência funcional, não prova de que o código-fonte antigo está presente.

## Próxima missão

Reconstrução controlada do primeiro vertical slice:
- Git/repositório;
- backend;
- frontend;
- Case Workspace;
- Assessor Cível;
- Search Orchestrator;
- adapters prioritários;
- OpenAI provider;
- MCP;
- testes.

## Deploy

Nenhum deploy autorizado nesta fase.

## Secrets

Nenhum secret deve ser adicionado ao repositório.
