# Arquitetura — Nexo Jurídico

## Primeiro vertical slice

```text
React/Vite (frontend/src)
    ↓ HTTP local
FastAPI (backend/nexo/api.py)       futuro MCP (backend/nexo/mcp.py)
    └───────────────┬───────────────────────────────┘
                    ↓
Application Services (backend/nexo/application.py)
    ├─ CaseService → CaseRepository → SQLiteStore
    ├─ AdvisorService → AIProvider → OpenAIProvider
    └─ SearchOrchestrator → CourtAdapter → STJAdapter / TRF4Adapter
                    ↑
Domain (backend/nexo/domain.py)
```

`bootstrap.py` é a composição compartilhada. `mcp.py` contém uma fachada de ferramentas sobre os mesmos serviços; nenhum servidor MCP remoto ou porta MCP existe nesta fase.

## Contratos

- `Case`: id, título, área, cliente e processo opcionais, datas de criação e atualização.
- `Conversation` e `ConversationMessage`: histórico operacional vinculado a caso e assessor.
- `LegalAdvisor`: id, área e caminhos dos arquivos de instruções.
- `CourtSearchQuery`: texto e fontes solicitadas.
- `CourtDecision`: campos opcionais para identificador oficial, processo, classe, tribunal, órgão, relator, datas, tipo, resumo, URL da decisão, URL de inteiro teor e URL processual, além de fonte, caráter oficial, momento e consulta.
- `SearchResult`: decisões transitórias e status individuais por fonte.
- `CourtAdapter` e `AIProvider`: interfaces da aplicação; domínio sem FastAPI, SDK OpenAI ou tribunal específico.

## Persistência e pesquisa

SQLite guarda somente casos e mensagens. Não há tabela de decisões, cache persistente, embeddings nem corpus. Busca é limitada a duas fontes simultâneas por instância e consulta de 2 a 300 caracteres. O STJ usa dois GETs oficiais com timeout de 30 segundos e limite de 8 MB para o JSON mensal mais recente da Quarta Turma. O TRF4 usa sessão pública do eproc, um POST de pesquisa de ementas e até dois POSTs de paginação, com timeout de 20 segundos por request, 45 segundos globais, até 3 páginas e 30 resultados. Uma falha individual produz status sem derrubar outras fontes. Respostas externas são texto não confiável; os adapters validam origem e formato, não executam código retornado nem contornam verificação.

## Segurança e execução

O backend e o Vite escutam por padrão em `127.0.0.1`. CORS só permite as origens locais de desenvolvimento. Dados de entrada são validados no servidor e erros de integrações não expõem detalhes internos. Segredos vêm do ambiente. O serviço não oferece proxy HTTP genérico.

Não há autenticação para acesso multiusuário ou exposição em rede. Nenhum deploy público foi autorizado.
