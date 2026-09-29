# Arquitetura — Nexo Jurídico

## Implementação atual

O diagrama abaixo retrata o código existente, inclusive o Assessor Cível legado. Ele não representa o roadmap ativo.

```text
React/Vite (frontend/src)
    ↓ HTTP local
FastAPI (backend/nexo/api.py)       futuro MCP (backend/nexo/mcp.py)
    └───────────────┬───────────────────────────────┘
                    ↓
Application Services (backend/nexo/application.py)
    ├─ CaseService → CaseRepository → SQLiteStore
    ├─ AdvisorService → AIProvider → OpenAIProvider
    ├─ SearchOrchestrator → CourtAdapter → STJAdapter / TRF4Adapter / TJSPAdapter
    ├─ CaseProcessRefreshService → ProcessSourceRouter → ProcessQueryService
    ├─ ProcessQueryService → ProcessQueryAdapter → TJMGUnifiedProcessAdapter
    └─ DecisionPdfExporter → EphemeralDecisionStore → PDF renderer (ReportLab)
                    ↑
Domain (backend/nexo/domain.py)
```

`bootstrap.py` é a composição compartilhada. `mcp.py` contém uma fachada de ferramentas sobre os mesmos serviços; nenhum servidor MCP remoto ou porta MCP existe nesta fase.

## Direção headless-first e custo

O Nexo será o motor de aquisição, pesquisa federada, índice jurisprudencial, proveniência, consulta processual e recuperação de documentos. Serviços de aplicação formam uma fronteira estável compartilhada por REST, Web e eventual integração oficial com Projetos ChatGPT. A UI permanece útil para operação e diagnóstico, sem conter regras de negócio exclusivas. Os Projetos ChatGPT são a camada pretendida de interpretação, estratégia e redação. A disponibilidade de um transporte em determinado plano e a conexão segura com uma instância local ainda precisam de validação; nenhum app/plugin/MCP/conector está prometido ou implementado.

`ZERO_EXTRA_COST` impede que o caminho essencial dependa de OpenAI API, outros modelos pagos, provedores jurídicos pagos ou infraestrutura contratada. `AdvisorService`/`OpenAIProvider` são implementação legada preservada, fora do roadmap obrigatório. O contrato conceitual `search_precedents`, cobertura atual/alvo e restrições estão em [docs/PRODUCT_SCOPE.md](docs/PRODUCT_SCOPE.md).

## Contratos

- `Case`: id, título, área, cliente e processo opcionais, datas de criação e atualização.
- `Conversation` e `ConversationMessage`: histórico operacional vinculado a caso e assessor.
- `LegalAdvisor`: id, área e caminhos dos arquivos de instruções.
- `CourtSearchQuery`: texto, fontes solicitadas e filtros opcionais específicos do STJ. Clientes antigos podem omitir os filtros; TRF4 e TJSP os ignoram.
- `CourtDecision`: campos opcionais para identificador oficial, processo, classe, tribunal, órgão, relator, datas, tipo, resumo, URLs e token efêmero de exportação, além de fonte, caráter oficial, momento e consulta.
- `SearchResult`: decisões transitórias e status individuais por fonte. O status do STJ pode incluir `SearchCoverage` com órgãos, meses, recursos, exclusões, bytes e tempo.
- `CourtAdapter` e `AIProvider`: interfaces da aplicação; domínio sem FastAPI, SDK OpenAI ou tribunal específico.
- `ProcessQueryResult`, `PublicProcess`, `ProcessSubject`, `ProcessMovement` e `ProcessCoverage`: contrato processual distinto de `CourtDecision`; cada assunto contém descrição e indicador de principal (`true`, `false` ou desconhecido). `ProcessQueryAdapter` fica atrás do serviço de aplicação.

## Persistência e pesquisa

**Estado atual:** SQLite guarda casos e mensagens; o índice jurisprudencial ainda não foi implementado e `/v1/capabilities` informa `persistent_jurisprudence=false`. A busca live limita a concorrência a duas fontes e usa consultas de 2 a 300 caracteres. O STJ consulta o catálogo CKAN oficial; `STJResourceCatalog` valida metadados e `STJResourcePlanner` escolhe arquivos. O adapter lê recursos em memória, com limites de 6 recursos, 8 MB por recurso, 20 MB agregados, 30 resultados e 45 segundos; a resposta informa a cobertura. TRF4 e TJSP pesquisam os formulários públicos do eproc, até 3 páginas e 30 resultados por fonte. Falhas são isoladas. Respostas externas são dados não confiáveis; os adapters validam origem e formato e não contornam verificações.

**Direção aprovada:** a pesquisa jurisprudencial será híbrida: fontes live, dados abertos oficiais, índice local de origem oficial e provedores gratuitos autorizados. Ingestão, normalização, deduplicação, versionamento e ranking serão serviços de aplicação reutilizados por diferentes transportes. O índice será separado da consulta processual e dos dados operacionais de casos. O desenho de contratos, confiança, opções de indexação e primeira slice está em [docs/HYBRID_JURISPRUDENCE.md](docs/HYBRID_JURISPRUDENCE.md). Esta decisão não ativa ingestão ou armazenamento na versão atual.

## Segurança e execução

A consulta processual TJMG valida CNJ antes do HTTP, usa o JSON público do portal unificado, preserva múltiplos registros por número e informa cobertura parcial. Cada chamada lê até 5 registros e até 20 movimentações por registro, sem persistir resultados. O Case Workspace solicita a atualização manual por `POST /v1/cases/{case_id}/refresh-process-data`; `CaseProcessRefreshService` lê o número salvo no caso e `ProcessSourceRouter` usa o segmento CNJ `8.13` para delegar ao mesmo `ProcessQueryService` da consulta avulsa. Número inválido ou de outro tribunal não chama o adapter TJMG. O resultado fica somente no estado da página; não há polling, snapshot ou migration. REST e futuros transportes reutilizam os serviços de aplicação; `SearchOrchestrator` continua exclusivo da jurisprudência. Detalhes da fonte e das limitações estão em `docs/PROCESS_SOURCES.md`.

Na pesquisa STJ, o adapter extrai campos complementares apenas dos registros oficiais que passaram pelos filtros e registra um snapshot validado em `EphemeralDecisionStore`. O `CourtDecision` expõe somente um token opaco, sem anexar os campos específicos do STJ ao domínio geral. O serviço `DecisionPdfExporter` resolve esse token e chama o renderer ReportLab; `GET /v1/decisions/{export_id}/pdf` não aceita texto, URL, caminho nem nome de arquivo do cliente. O registro é local ao processo, limitado a 100 decisões, 100 mil caracteres por decisão e 2 milhões no total, com TTL de 20 minutos. Reiniciar o backend invalida os tokens; processos múltiplos não compartilham o registro. O PDF atual é criado em memória; seu cache efêmero é distinto do índice jurisprudencial planejado.

O backend e o Vite escutam por padrão em `127.0.0.1`. CORS só permite as origens locais de desenvolvimento. Dados de entrada são validados no servidor e erros de integrações não expõem detalhes internos. Segredos vêm do ambiente. O serviço não oferece proxy HTTP genérico.

Não há autenticação para acesso multiusuário ou exposição em rede. Nenhum deploy público foi autorizado.
