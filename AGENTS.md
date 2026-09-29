# AGENTS.md — Nexo Jurídico

## Regra principal
Trabalhe repository-first. Antes de editar, leia README.md, ARCHITECTURE.md, docs/PROJECT_STATE.md e documentos relevantes em docs/legacy e docs/legal.

## Objetivo
Construir o Nexo Jurídico como motor pessoal de dados e pesquisa jurídica, preferencialmente headless, com serviços reutilizáveis. Os Projetos jurídicos do ChatGPT são a camada pretendida de IA e análise; consulte `docs/PRODUCT_SCOPE.md`.

## Restrições
- Corpus jurisprudencial persistente é permitido para fontes oficiais ou licenciadas, com proveniência, licença, limites e atualização rastreáveis; não persistir dados processuais indiscriminadamente.
- `ZERO_EXTRA_COST`: nenhuma função essencial ou operação normal pode depender de API, provedor, infraestrutura ou serviço pago além da assinatura ChatGPT existente. Validar gratuidade, licença e limites por fonte; não presumir acesso incluído à OpenAI API.
- Não inventar precedentes, números, relatores, datas ou teses.
- DataJud não é jurisprudência.
- Não contornar CAPTCHA, Turnstile, reCAPTCHA ou mecanismos anti-automação.
- Não versionar secrets.
- Não publicar serviço ou fazer deploy de produção sem autorização explícita.
- Não ampliar IAM nem criar/rotacionar credenciais sem autorização.
- Não reescrever arquitetura por preferência tecnológica.

## Arquitetura
Separar UI, aplicação/use cases, domínio e infraestrutura.
Web, REST API e eventual superfície oficial de integração com ChatGPT devem reutilizar os mesmos serviços de aplicação, sem acoplar o domínio a um transporte.
Providers externos devem ficar atrás de interfaces explícitas.

## Stack inicial preferida
- Backend: Python 3.12+ / FastAPI / Pydantic.
- Frontend: React + TypeScript + Vite, salvo razão técnica documentada.
- HTTP/parsing: httpx/requests, BeautifulSoup, lxml.
- Browser automation: Playwright apenas quando necessário e permitido.
- Persistência operacional: SQLite inicialmente; o índice jurisprudencial futuro deve ficar separado dos dados de casos e seguir `docs/HYBRID_JURISPRUDENCE.md`.
- IA interna: `AIProvider`/`OpenAIProvider` são código legado opcional, fora do núcleo e do roadmap ativo sob `ZERO_EXTRA_COST`.
- Git: fonte canônica.

## Testes
Priorizar:
1. lint/typecheck;
2. unitários de domínio/normalização;
3. integração de adapters;
4. API;
5. build frontend;
6. smoke/E2E do fluxo crítico.

Não declarar sucesso sem evidência.

## Watchdog
Continue automaticamente entre etapas autorizadas.
Falhas determinísticas corrigíveis não são hard stop.
Faça até 2 ciclos de autocorreção para a mesma causa raiz.

## Hard stops
- destruição de dados reais;
- migration irreversível;
- ampliação relevante de IAM;
- criação/rotação de credenciais;
- exposição pública;
- custo material não autorizado;
- deploy de produção não autorizado;
- contorno de proteção anti-automação;
- mudança arquitetural fora do escopo;
- conflito impeditivo de requisitos.

## Relatório final
Sempre informar arquivos alterados, testes, builds, falhas/correções, branch/commit, riscos, pendências e ação humana necessária.
