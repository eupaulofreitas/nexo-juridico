# PROJECT_STATE — Nexo Jurídico

Data inicial: 2026-09-27

## Refatoração Cromática Institucional Completa — Nexo Jurídico

Em 28/09/2026, foi concluída a migração da identidade visual de todo o Nexo Jurídico para o novo Design System Canônico Institucional, harmonizando todas as telas da aplicação e o módulo `/transcritor`.

### 1. Paleta Canônica Centralizada em Tokens
A identidade visual foi centralizada em variáveis semânticas em `:root` (`frontend/src/styles.css`), adotando o fluxo estrito `componente -> token semântico -> valor cromático`:
- **Identidade Institucional**:
  - `--color-primary: #1B514D` (verde-petróleo profundo)
  - `--color-primary-hover: #153F3B`
  - `--color-primary-light: #EFF5F3`
  - `--color-accent: #2D7069`
  - `--color-gold: #B59B69` (ouro institucional)
- **Superfícies e Backgrounds**:
  - `--color-bg: #F5F5F1` (fundo geral quente e sóbrio)
  - `--color-surface: #FFFFFF` (cards e painéis)
  - `--color-surface-elevated: #FAFBF9`
- **Bordas e Divisores**:
  - `--color-border: #DCE2DB`
  - `--color-border-divider: #EDF0EC`
- **Tipografia**:
  - `--color-text: #1A292C` (texto de alto contraste)
  - `--color-text-muted: #667673` (texto secundário)
  - `--color-text-inverse: #FFFFFF`
- **Semântica e Alertas**:
  - `--color-success: #3C7350`
  - `--color-warning: #8B7248`
  - `--color-warning-light: #FAF7ED`
  - `--color-danger: #875442`
  - `--color-danger-light: #FFF6F2`
  - `--color-focus: #1B514D`
- **Sidebar Institucional**:
  - `--color-sidebar-bg: #14252B` (harmonizada em verde-petróleo escuro)
  - `--color-sidebar-surface: #1E373B`
  - `--color-sidebar-hover: #1E373B`
  - `--color-sidebar-active: #223F3E`
  - `--color-sidebar-border: #2C4648`
  - `--color-sidebar-text: #E7EEEB`
  - `--color-sidebar-text-muted: #8EAAA5`
  - `--color-sidebar-accent: #B59B69`

### 2. Páginas e Componentes Migrados
1. **01 Início (`/`)**: métricas, títulos em Libre Baskerville, cards de acesso rápido e cabeçalho editorial.
2. **02 Casos (`/casos`)**: layout mestre-detalhe, badges, botões de ação e painel de criação (+ Novo caso).
3. **03 Assessores (`/assessores`)**: lista de assistentes com estados de seleção, callouts informativos e badges semânticos.
4. **04 Pesquisa Jurídica (`/pesquisa`)**: filtros STJ/TRF4/TJSP, checkboxes e cards de resultados.
5. **05 Consulta Processual (`/processos`)**: formulário de busca CNJ TJMG, inputs e cards de movimentações.
6. **06 Transcritor Judicial (`/transcritor`)**: hero panel, especificações de capacidades, botões de ação externa e notas de isolamento privativo.

### 3. Eliminação de Resíduos Legados e Auditoria
- Todos os resíduos de tons tecnológicos de roxo, índigo, azul neon e cinzas frios foram eliminados dos estilos ativos.
- Auditoria de Computed Styles via Playwright confirmou zero ocorrências de cores legadas (`matches found: 0`).
- Total eliminação de texto claro sobre fundo claro (contraste aprovado).
- Ausência de overflow horizontal em viewports móveis (390x844), intermediárias e notebook (1024x768).

### 4. Preservação Funcional Estrita
- A integração funcional do Transcritor Judicial (commit `de40be7`), seção FERRAMENTAS, item 06, rota `/transcritor`, URL externa (`https://transcritor-adv-paulo.web.app`) e segurança (`noopener noreferrer`) foram integralmente preservadas.
- Nenhuma alteração de regras de negócio, APIs, backend ou autenticação.

### 5. Evidências Visuais e Screenshots
Screenshots gerados em `docs/screenshots/`:
- `01_inicio.png`: Visão geral do workspace e cartões de acesso.
- `02_casos.png`: Painel de casos e detalhes.
- `03_casos_novo_form.png`: Formulário de criação de caso em modal/painel.
- `04_assessores.png`: Painel do assessor cível e avisos de status.
- `05_pesquisa_juridica.png`: Pesquisa multi-tribunal e filtros por órgão.
- `06_consulta_processual.png`: Consulta CNJ TJMG unificada.
- `07_transcritor_judicial.png`: Módulo institucional do Transcritor Judicial.
- `08_sidebar_active.png`: Estado active da sidebar com acento ouro e fundo petróleo.
- `09_responsive_mobile.png`: Validação responsiva em 390x844 sem overflow.
- `10_responsive_notebook.png`: Validação em notebook 1024x768.

### 6. Validação Técnica
- `npm run typecheck`: Aprovado (0 erros)
- `npm run test:presentation`: 11 testes aprovados
- `npm run build`: Build de produção Vite concluído com sucesso
- `ruff check .`: 0 erros
- `pytest tests -q`: 78 testes aprovados, 7 skipped

### 7. Política de Deploy
- Nenhum deploy realizado nesta fase. Aplicação pronta para homologação visual do usuário.


## Integração Transcritor Judicial — Módulo de Ferramentas Externas

Em 28/09/2026, foi integrada ao Nexo Jurídico a ferramenta externa **Transcritor Judicial** como módulo independente no workspace:

- **Arquitetura de Navegação:**
  - Mantida integralmente a seção existente `ESPAÇO DE TRABALHO` (01 Início, 02 Casos, 03 Assessores, 04 Pesquisa Jurídica, 05 Consulta Processual).
  - Criada a nova seção visual `FERRAMENTAS` no menu lateral com o item `06 Transcritor Judicial`, acompanhado de ícone técnico de gravação/microfone.
  - Sincronização de rota interna `/transcritor` via State e History API (`pushState` e `popstate`), abrindo o módulo diretamente por URL ou pelo clique no menu.
  - Tratamento visual idêntico entre os itens de navegação (estados hover, active com border-left dourado `#bc9f6c`, fundo `#22373b` e numeração `small`).

- **Página do Módulo (`/transcritor`):**
  - Implementada em `frontend/src/TranscritorPanel.tsx` respeitando 100% o design system do Nexo (paleta Petróleo/Teal/Ouro, tipografia Libre Baskerville + DM Sans, cards brancos e superfícies sóbrias).
  - Eyebrow canônico `06 — FERRAMENTAS`, título `Transcritor Judicial.` e subtítulo institucional.
  - Três capacidades objetivas apresentadas em grid de cards:
    1. `01 — TRANSCRIÇÃO`: Transcrição de áudio e vídeo com identificação e organização dos falantes.
    2. `02 — ANÁLISE VISUAL`: Descrição visual da gravação para registrar compartilhamentos de tela, documentos exibidos e mudanças relevantes de cena.
    3. `03 — RELATÓRIOS`: Geração de relatórios estruturados em DOCX e PDF para conferência e uso profissional.
  - Informação de privacidade: `Ambiente privado e isolado por usuário.` com badge `ISOLAMENTO`.
  - Botão de ação principal `Abrir Transcritor Judicial ↗` direcionando para a URL oficial homologada: `https://transcritor-adv-paulo.web.app` em nova aba (`target="_blank"`, `rel="noopener noreferrer"`), acompanhado da indicação discreta `Abre em uma nova aba.`.

- **Decisões Arquiteturais e Isolamento:**
  - **Independência Total:** Nenhum código do Transcritor foi incorporado ao Nexo;
  - **Zero iframe:** Aplicação aberta estritamente em aba externa;
  - **Zero SSO / Autenticação Isolada:** Nenhum token, cookie, UID, e-mail ou parâmetro de autenticação é transmitido via URL ou query string;
  - **Preservação de Infraestrutura:** Nenhuma alteração na infraestrutura do Transcritor ou do Nexo.

- **Validação:**
  - `npm run typecheck`: 0 erros.
  - `npm run test:presentation`: 11 testes aprovados (incluindo 4 novos testes unitários em `frontend/tests/transcritorTool.test.mjs`).
  - `npm run build`: Build do Vite concluído com sucesso sem warnings.
  - `pytest tests`: 78 testes aprovados, 7 opt-in ignorados.
  - `ruff check .`: All checks passed.
  - Validação visual automatizada no navegador: screenshots capturados em `docs/nexo_transcritor.png` e `docs/nexo_home.png` comprovando aderência milimétrica ao design system, estado active e ausência de regressões.

- **Plano de Rollback:**
  Reverter os arquivos `frontend/src/App.tsx`, `frontend/src/styles.css`, e remover `frontend/src/TranscritorPanel.tsx` e `frontend/tests/transcritorTool.test.mjs` via git checkout.

## Case Workspace — atualização processual TJMG sob demanda

Na branch `feat/case-workspace-process-refresh`, o caso ganhou **Dados oficiais** e a ação manual **Atualizar dados oficiais**. `POST /v1/cases/{case_id}/refresh-process-data` lê o número salvo, valida o CNJ, roteia apenas `8.13` para o `ProcessQueryService` existente e reutiliza o `TJMGUnifiedProcessAdapter`. CNJ inválido, caso sem número ou tribunal sem fonte disponível não consulta TJMG. A tela mostra os registros SIAP/PJe separadamente, movimentos, fonte, instante da consulta, links oficiais e cobertura parcial. O resultado não é gravado; não há polling, snapshot nem migration. A Consulta Processual avulsa continua disponível.

Validação de 28/09/2026: Ruff passou; pytest completo teve **77 aprovados e 7 opt-in ignorados**; seis testes de apresentação, typecheck, build, teste real TJMG opt-in e smoke do endpoint orientado ao caso com SQLite temporário passaram. O smoke real retornou três registros (dois SIAP e um PJE), cobertura parcial e `Cache-Control: no-store`. `GET /health`, `/v1/capabilities`, OpenAPI com a nova rota e frontend HTTP responderam no ambiente local. A inspeção visual automatizada do localhost permanece bloqueada pela política da ferramenta. O usuário concluiu a inspeção visual humana no Case Workspace: no caso `Teste TJMG — Consulta Processual`, o botão manual retornou três registros (dois SIAP e um PJe), sistemas, campos processuais, movimentos e datas em pt-BR, links oficiais e aviso de cobertura parcial. A separação dos dados oficiais e a ausência de armazenamento também ficaram claras na interface. A classificação da feature passa de `SUCCESS_WITH_MANUAL_VISUAL_CHECK_PENDING` para **SUCCESS**.

## TJMG — consulta processual pública em feature branch

Em `feat/tjmg-process-query`, a Consulta Processual Unificada oficial foi validada em navegador e HTTP direto, sem login, cookie prévio ou desafio, para CNJ público com três registros (dois SIAP e um PJE) e movimentações. O serviço JSON público usado pelo portal foi classificado **A — OFICIAL_ESTRUTURADO** para a consulta unificada; não foi encontrada API externa documentada com garantia de estabilidade. Eproc e PJe-TR anunciados pelo portal não tiveram amostras individuais validadas. A investigação de **jurisprudência** TJMG permanece **D — BLOQUEADO_POR_PROTEÇÃO**, sem CourtAdapter.

`ProcessQueryService`, `TJMGUnifiedProcessAdapter`, `POST /v1/processes/query` e a tela **Consulta Processual** foram adicionados fora do `SearchOrchestrator`. CNJ inválido não faz HTTP. A consulta preserva registros de sistemas diferentes, omite registros marcados como segredo, limita a 5 registros e 20 movimentações por registro e indica cobertura parcial. Resultados não são gravados no SQLite. A integração posterior ao Case Workspace está descrita acima. Evidências, protocolo e limites em `docs/PROCESS_SOURCES.md`.

Validação na feature em 28/09/2026: a inspeção visual humana foi concluída com sucesso. O usuário comparou no Nexo e no portal oficial os três registros (dois SIAP e um PJe), classes, órgãos, partes, movimentações, cobertura parcial e links. A ferramenta automatizada de navegador continuou sem acesso ao localhost; não houve contorno. Um ajuste posterior formatou datas e CNJ apenas na apresentação e passou a exibir distribuição e assuntos já presentes no contrato. O backend conserva os valores originais. Ruff, pytest completo, teste real, testes de apresentação, typecheck, build, smoke e `git diff --check` foram repetidos antes da consolidação. O aviso de depreciação do `fastapi.testclient`/Starlette permanece em dependência existente.

## TJMG — investigação concluída sem adapter

Na branch `feat/tjmg-adapter`, criada de `main` em `040f5276bda2209c2bc2c8926a9519e7c39a2354`, o formulário oficial atual de jurisprudência do TJMG respondeu HTTP 200 e expôs pesquisa por palavras. O JavaScript oficial consulta a necessidade de CAPTCHA antes do envio e, quando exigido, abre página com imagem numérica e validação DWR. A referência histórica local usa OCR para superar essa etapa; ela não foi executada nem incorporada. Não foi identificada API pública documentada nem outro contrato de busca de acórdãos legitimamente consumível. Uma URL oficial de inteiro teor conhecida respondeu como PDF, mas não oferece descoberta de resultados. O planejamento do TJMG fixa para dezembro de 2026 uma meta de disponibilização de acórdãos em dados abertos, sem comprovar que o serviço já existe.

Classificação **D — BLOQUEADO_POR_PROTEÇÃO** e **FAILURE TÉCNICA DA INTEGRAÇÃO**. Nenhum `TJMGAdapter` foi criado; API, frontend e fontes STJ/TRF4/TJSP não foram alterados. A consulta `responsabilidade civil dano moral` foi preenchida no portal, sem resultado verificável porque a validação protegida não foi prosseguida; não se repetiu a consulta de controle nem se testou paginação. Evidências, limites e condição de retomada estão em `docs/ADAPTERS.md`. Consulta processual TJMG, se futuramente desejada, exige investigação e capability separadas.

## TJSP — integração validada na feature branch

Na branch `feat/tjsp-adapter`, criada de `main` em `3342aa253f1acb943df38d4dcd7de049a31b42ae`, a pesquisa oficial atual do eproc TJSP foi classificada **B — OFICIAL_HTML**. Formulário, duas consultas reais distintas, segunda página e inteiro teor HTML individual responderam HTTP 200 sem autenticação ou desafio. O e-SAJ protegido não foi utilizado. `TJSPAdapter` consulta acórdãos de 2º grau na ementa, até 3 páginas e 30 resultados, preserva ID, metadados e URLs oficiais separadas para inteiro teor e processo, e indica cobertura parcial. API e frontend aceitam TJSP isolado ou federado com STJ/TRF4. Evidências e limites em `docs/ADAPTERS.md`.

Validação final em 2026-09-28: Ruff passou; pytest completo teve **61 aprovados, 6 opt-in ignorados** e um aviso de depreciação de Starlette; typecheck e build Vite passaram; `git diff --check` passou. O teste real opt-in do TJSP passou com 12 resultados em duas páginas e inteiro teor HTTP 200. A regressão real TRF4 passou. A regressão real STJ falhou inicialmente por `ReadTimeout` no catálogo remoto, sem mudança local; uma consulta federada da API confirmou STJ funcional e a repetição justificada do teste STJ passou. O teste real do PDF STJ também passou. `GET /health` e `/v1/capabilities` responderam HTTP 200; a API retornou resultados TJSP isolados e `SUCCESS_WITH_RESULTS` para TJSP, STJ e TRF4 na busca federada. No navegador local, TJSP exibiu ementa, cobertura parcial, inteiro teor oficial e processo; STJ exibiu PDF derivado e fonte; TRF4 exibiu inteiro teor e processo. O Vite antigo devolvia HTML para `/health` após o backend ser reiniciado; reiniciar somente o processo local do Vite pelo comando do runbook restabeleceu o proxy. Backend e frontend permaneceram ativos em `127.0.0.1:8765` e `127.0.0.1:5173` ao fim da validação.

## Estado após o checkpoint GitHub e investigação STF

O checkpoint `checkpoint-2026-09-27` aponta para `e60463ac59856924960eaf01a76e010d359713e9` em `main` e `origin/main`. As seis branches históricas foram confirmadas como ancestrais de `main` e removidas localmente e do `origin`; os parágrafos de consolidação abaixo registram o estado **anterior** à configuração do remoto. A investigação atual foi iniciada em `feat/stf-adapter`, criada a partir desse commit, sem alterar `main`.

A pesquisa oficial de jurisprudência do STF exibiu resultados reais no navegador para `responsabilidade civil dano moral`, incluindo `ARE 1456068 AgR` e URL individual oficial. A mesma URL de pesquisa acessada por HTTP direto, sem sessão ou cookies, respondeu `202` com `x-amzn-waf-action: challenge` e corpo vazio. A referência local de API usa cookies e não constitui contrato público atual; Corte Aberta oferece dados estatísticos, não um serviço validado de espelhos de acórdãos. Classificação **D — BLOQUEADO_POR_PROTEÇÃO** e **FAILURE TÉCNICA DA INTEGRAÇÃO**: nenhum `STFAdapter` foi implementado, e STJ/TRF4 continuam como fontes funcionais. Evidências e limites estão em `docs/ADAPTERS.md`.

## Checkpoint de consolidação local

Em 2026-09-27, `main` local foi avançada por fast-forward de `af4769b` até `ef7d323`, preservando a linhagem integral das seis branches de funcionalidade. A base canônica local agora contém STJ, TRF4, busca federada, filtros e planner do STJ e exportação PDF derivada do STJ. Ruff, 51 testes locais, typecheck, build e três testes reais opt-in (STJ, PDF STJ e TRF4) passaram antes da consolidação. As branches antigas foram mantidas. Não há remoto `origin`, upstream, push, deploy ou corpus jurisprudencial persistente. A próxima fase planejada é configurar com segurança o remoto GitHub e só depois expandir os adapters.

## Validação manual da pesquisa STJ anterior

O usuário concluiu o E2E manual na UI local: pesquisa STJ isolada por `responsabilidade civil dano moral`, período 01/08/2026–31/08/2026 e Terceira Turma retornou nove resultados, incluiu o ID oficial `1460095`, os metadados e a mensagem de cobertura parcial. A busca federada com os mesmos filtros retornou 38 resultados (nove STJ, 29 TRF4), fontes separadas e proveniência preservada; os filtros STJ não alteraram o TRF4. A missão anterior fica classificada como **SUCCESS**. A tradução futura de códigos técnicos de cobertura em mensagens amigáveis permanece fora do escopo da exportação PDF.

## Exportação PDF de decisões STJ

Na branch `feat/stj-pdf-export`, os cards STJ receberam ação principal de download de PDF derivado e ação secundária para o JSON oficial. `DecisionPdfExporter` usa snapshots oficiais efêmeros mantidos em memória pelo backend, com token opaco, TTL de 20 minutos, até 100 itens, 100 mil caracteres por item e 2 milhões no total. ReportLab gera o arquivo A4 sob demanda; `pypdf` é usado somente nos testes. O PDF contém aviso explícito de que não é cópia oficial do inteiro teor. Não há DOCX, banco de PDFs nem corpus local. A busca STJ, o planner e as ações de inteiro teor/consulta processual do TRF4 não foram modificados.

Um teste real opt-in retornou o registro oficial STJ `1460095` e gerou PDF pela API. O arquivo tinha duas páginas A4 na inspeção local, com aviso, processo, relator, ementa, decisão e proveniência legíveis. No navegador local, a busca STJ exibiu nove resultados, as duas ações esperadas no card e o botão iniciou `GET` do PDF com HTTP 200; no Chrome, o arquivo foi salvo com o nome previsto e extraído programaticamente com aviso e ID. O link oficial continua direcionando ao JSON mensal. Tokens deixam de funcionar após expiração, reinício ou troca de worker; nesses casos a pessoa deve refazer a pesquisa.

Validação final: Ruff passou; pytest teve 51 testes aprovados e cinco opt-in ignorados; teste real opt-in do PDF STJ e regressão real opt-in do TRF4 passaram; typecheck, build Vite e `git diff --check` passaram. Houve um ajuste no teste de extração de texto para tolerar quebras de linha legítimas do PDF. Permanece um aviso de depreciação emitido por `fastapi.testclient`/Starlette. O navegador de automação não anunciou o evento de download, mas o arquivo efetivamente apareceu em Downloads no Chrome e seu conteúdo foi verificado. Nenhuma mudança na lógica de busca ou no planner foi necessária.

## Estado

BASE LOCAL CONSOLIDADA EM `main`; STJ E TRF4 FUNCIONAIS, COM COBERTURA PARCIAL EXPLÍCITA, E PDF DERIVADO DO STJ SOB DEMANDA.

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
commit `af4769b` e a branch de trabalho naquela etapa era `feat/initial-vertical-slice`.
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
