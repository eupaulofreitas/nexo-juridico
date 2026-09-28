# PROJECT_STATE — Nexo Jurídico

Data inicial: 2026-09-27

## Estado

PRIMEIRO VERTICAL SLICE LOCAL IMPLEMENTADO; STJ FUNCIONAL COM COBERTURA PARCIAL VIA DADOS ABERTOS.

## Adapter federal de 2026-09-27

Na branch `feat/federal-court-adapter`, o TRF4 foi a primeira fonte federal
investigada. O formulário público do eproc respondeu e um POST de consulta de
ementa retornou acórdãos reais. `TRF4Adapter` foi integrado ao
`SearchOrchestrator`, à API e à Pesquisa Jurídica, permitindo STJ, TRF4 ou
ambos. A cobertura é limitada à primeira página de acórdãos do TRF4. O link
oficial é para a consulta processual, sem URL de inteiro teor validada. Não
há corpus persistente nem contorno de proteção. O endurecimento posterior
identificou no próprio resultado um link oficial de inteiro teor com ID de
jurisprudência, validado no processo de exemplo, e separou a URL processual.
A paginação observada no JavaScript oficial permite até 3 páginas e 30
resultados, com deduplicação e timeout global. Contrato, resultado conferido,
limitações e teste real opcional estão em `docs/ADAPTERS.md`. Os demais TRFs
não foram investigados após a validação do TRF4.

## Investigação Falcão de 2026-09-27

Na branch `feat/falcao-adapter`, a pesquisa pública pelo navegador no Falcão
retornou acórdão real do TRT16 para `horas extras intervalo intrajornada`, com
processo, relatora, órgão julgador, data e ementa. Também foram observados
exemplos de sentenças, decisões monocráticas, admissibilidade de recurso de
revista e precedentes do TST e de TRTs. A verificação é pontual, sem afirmação
de completude nacional. O acesso HTTP direto a home, JavaScript estático e
link oficial do processo respondeu 403 via CloudFront nesta máquina; não foi
encontrada documentação oficial de API pública do Falcão. Os requests internos
do navegador não puderam ser inspecionados com as ferramentas disponíveis.
Resultado: **FAILURE TÉCNICA DA INTEGRAÇÃO**; sem `FalcaoAdapter` e sem
contornar proteção. Evidências em `docs/ADAPTERS.md`. Próxima investigação
recomendada: pesquisa pública de jurisprudência do TRF4, com validação prévia
do contrato de consumo automatizado.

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
Após autorização para GPT-6 Sol + Alto, foram implementados backend FastAPI,
domínio, serviços de aplicação, SQLite operacional, UI React/Vite, Assessor Cível
com `AIProvider`/`OpenAIProvider`, `SearchOrchestrator`, `STJAdapter` e fachada
MCP sem servidor remoto. A pesquisa não persiste jurisprudência.

O STJ respondeu HTTP 403 com `Cf-Mitigated: challenge` em consulta real.
Falcão respondeu HTTP 403 (CloudFront). Os formulários oficiais de TJSP e
TRF1/CJF incluem reCAPTCHA. Nenhum desafio foi contornado e nenhum adapter
retornou decisões verificadas nesta missão. Detalhes em `docs/ADAPTERS.md`.

Na missão seguinte, o portal oficial de dados abertos do STJ confirmou acesso
automatizado pela API CKAN. O `STJAdapter` passou a consultar, em memória, o
arquivo JSON mensal mais recente dos espelhos da Quarta Turma. Uma consulta real
por `responsabilidade civil dano moral` retornou 12 resultados via API local.
O ID `1457069` e os campos principais do primeiro foram conferidos no arquivo
oficial. A UI mostra o identificador e abre o arquivo de origem. A cobertura é
parcial e o SCON permanece protegido por desafio. Nenhum corpus foi persistido.

Validação de 2026-09-27: Ruff passou; 10 testes pytest passaram (um aviso de
depreciação em dependência); typecheck e build frontend passaram. Backend e
frontend iniciaram em `127.0.0.1:8765` e `127.0.0.1:5173`; `/health` e a UI
responderam. E2E pelo navegador local criou e abriu um caso sintético e exibiu
`ANTI_AUTOMATION_CHALLENGE` na Pesquisa Jurídica. Sem `OPENAI_API_KEY`, o assessor
mostrou configuração necessária e o restante permaneceu funcional. A chamada
real à OpenAI não foi testada.

Um smoke adicional revelou conexão SQLite aberta após transações, impedindo a
remoção de banco temporário no Windows. A conexão passou a ser fechada
explicitamente; os 10 testes e o smoke de criação/limpeza foram repetidos com
sucesso. O caso sintético criado no E2E foi removido do banco operacional ao
fim do teste; restam zero casos no arquivo local.

Próxima missão recomendada: integrar uma fonte oficial de decisões com contrato
público estável, validando registros e proveniência antes de exibir resultados.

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

## Pendências

- Na branch `feat/stj-search-planner`, filtros opcionais de órgão e intervalo jurídico e um planner puro passaram a selecionar até três meses de arquivos oficiais do STJ dentro dos tetos existentes. A API expõe cobertura detalhada e mantém clientes antigos; a UI recebeu campos de período e órgãos lidos do CKAN. Cinco cenários reais foram medidos (1 a 6 recursos planejados, 2,6–6,0 s nesta rodada); busca federada real respondeu com 21 decisões STJ e 30 TRF4, ambas `SUCCESS_WITH_RESULTS`. O E2E visual ficou pendente porque Browser Use bloqueou a guia local por sua política de URL. Detalhes e limites em `docs/ADAPTERS.md`.
- Branch `feat/stj-coverage-expansion` ampliou o STJAdapter para catálogo CKAN e até seis arquivos mensais recentes por consulta, sem persistência. O teste real opt-in passou com decisões da Quarta e Terceira Turmas. A API local retornou 21 decisões, seis arquivos consultados, 9.834.292 bytes e 27,2 s; `/v1/capabilities` respondeu HTTP 200. Consulte `docs/ADAPTERS.md` para limites, amostras e proveniência.
- Avaliar filtros públicos de órgão/período e uma segunda janela mensal apenas após medir custo e latência. O teste real depende da disponibilidade pontual do CKAN oficial.
- Testar OpenAI em ambiente com chave autorizada; nenhum custo externo foi gerado nesta missão.
- Conectar pesquisa ao assessor como ferramenta, com proveniência e controle de contexto.
- Implementar transporte MCP local somente quando houver necessidade concreta; a fachada já reutiliza os serviços.
- Avaliar autenticação antes de qualquer uso em rede ou exposição pública.

## Deploy

Nenhum deploy autorizado nesta fase.

## Secrets

Nenhum secret deve ser adicionado ao repositório.
