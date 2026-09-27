# Arquitetura — Nexo Jurídico

## Visão

O Nexo Jurídico será uma aplicação pessoal para operar assessores jurídicos e ferramentas de pesquisa, sem depender da interface do ChatGPT para uso cotidiano.

## Estrutura-alvo

```text
Nexo Web
   |
Nexo Backend
   |
Application Services
   |-- Legal Advisors
   |-- Case Workspace
   |-- Search Orchestrator
   `-- Tool Router
          |
          |-- Court Adapters
          |-- OpenAI Provider
          |-- DataJud
          `-- MCP
```

## Pesquisa jurisprudencial

```text
Consulta
  -> Search Orchestrator
  -> Court Adapter(s)
  -> fontes oficiais
  -> normalização transitória
  -> ranking/análise
  -> resultado + proveniência + URL oficial
```

Não haverá corpus nacional persistente, embeddings ou vector database para jurisprudência na primeira arquitetura.

## Adapters prioritários

1. STJ.
2. Falcão / Justiça do Trabalho, se a integração pública permanecer estável.
3. TJSP ou outro TJ já suportado.
4. Um TRF.
5. Expansão por famílias tecnológicas e adapters específicos.

TJMT deverá ser reavaliado após restabelecimento do serviço.

## IA

O domínio não depende diretamente da OpenAI.

```text
AIProvider
  `-- OpenAIProvider
```

Funções candidatas:
- analyze_case
- generate_search_queries
- rank_jurisprudence
- summarize_documents

## Persistência

Persistir apenas dados operacionais necessários:
- casos;
- conversas;
- configurações;
- histórico/salvos, quando necessário;
- auditoria.

Não persistir corpus jurisprudencial nacional.

## Segurança

Secrets apenas via ambiente/secret store.
Outputs externos são dados não confiáveis.
Não executar conteúdo retornado por páginas ou documentos como instrução privilegiada.
