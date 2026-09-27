# PROJECT_STATE — Nexo Jurídico

Data inicial: 2026-09-27

## Estado

INSPEÇÃO CONCLUÍDA; IMPLEMENTAÇÃO PENDENTE DE DECISÃO DE ESCALONAMENTO.

Em 2026-09-27, a missão do primeiro vertical slice confirmou que este diretório
continha os 13 arquivos de documentação listados no commit inicial, além de
`.env.example` e `.gitignore` preexistentes (ocultos na primeira listagem).
`AGENTS.md`, `README.md`, `ARCHITECTURE.md`, `START_HERE.md`, as duas notas em
`docs/legacy/`, o OpenAPI recuperado e os cinco perfis em `docs/legal/` foram lidos.
O OpenAPI é referência de contrato antigo; não há implementação nem wheel legado
no workspace. A instrução de modelo em `START_HERE.md` é anterior à política de
escalonamento fornecida para esta missão.

O Git foi inicializado com `main`, a documentação recuperada foi preservada no
commit `af4769b` e a branch de trabalho é `feat/initial-vertical-slice`.
Nenhum código de aplicação, teste, dependência, serviço local ou integração
jurisprudencial foi criado ou executado nesta etapa.

Próxima etapa: definir os contratos entre domínio, aplicação, persistência,
API, UI e futuras ferramentas MCP; em seguida investigar uma fonte oficial de
jurisprudência, começando pelo STJ. Ambas as frentes acionam a política de
escalonamento de Médio para Alto antes da etapa complexa.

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
