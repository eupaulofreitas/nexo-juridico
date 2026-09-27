# Nexo Jurídico

Workspace inicial reconstruído a partir das especificações preservadas do Nexo Live Jurídico.

## Estado inicial

O código-fonte completo do MVP anterior não foi localizado no computador nem preservado como pacote baixável.
Os documentos de integração, OpenAPI, regras jurídicas e perfis de uso foram recuperados e estão em `docs/legacy/` e `docs/legal/`.

Portanto, este repositório deve ser tratado como **reconstrução controlada**, não como continuação presumida de código inexistente.

## Objetivo

Construir o Nexo Jurídico como ambiente operacional pessoal para advocacia, com:

- interface própria;
- assessores jurídicos especializados;
- workspace por caso/processo;
- pesquisa jurisprudencial federada em fontes oficiais;
- API e MCP;
- OpenAI como provider inicial de IA;
- nenhuma dependência obrigatória de Google ou Anthropic;
- nenhum corpus jurisprudencial persistente.

## Princípio de jurisprudência

O sistema consulta fontes oficiais sob demanda, normaliza resultados temporariamente e preserva proveniência e URL oficial.
Não deve espelhar bases nacionais de jurisprudência.

## Primeiro vertical slice

1. shell web local;
2. Assessor Cível;
3. Case Workspace;
4. Search Orchestrator;
5. STJ;
6. Falcão (TST + TRTs), se tecnicamente estável;
7. um TJ já suportado;
8. um TRF;
9. API/MCP compartilhando os mesmos serviços;
10. testes e documentação.

Veja `AGENTS.md`, `ARCHITECTURE.md` e `docs/PROJECT_STATE.md`.
