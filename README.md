# Nexo Jurídico

Motor local de dados e pesquisa jurídica, com arquitetura headless-first e serviços reutilizáveis por REST, Web e uma futura integração com Projetos ChatGPT cuja superfície oficial ainda será validada. Os Projetos são a camada pretendida de análise e redação jurídica. O núcleo do Nexo deve operar sem custo adicional além da assinatura ChatGPT existente. Veja [escopo e política ZERO_EXTRA_COST](docs/PRODUCT_SCOPE.md). O código anterior do Nexo Live não foi recuperado; `docs/legacy/` foi preservado como especificação histórica.

## O que funciona

- UI em português para dashboard, casos, pesquisa jurídica e consulta processual. A tela Assessor Cível existe como artefato legado e está fora do roadmap ativo.
- Consulta processual pública do TJMG por CNJ, sob demanda, na tela própria e no Case Workspace pela ação manual **Atualizar dados oficiais**; até 5 registros e 20 movimentações por registro, com cobertura explícita. Resultados são exibidos sem armazenamento.
- Casos e histórico de conversa em SQLite local.
- O Assessor Cível legado usa OpenAI API se receber chave; sem ela, mostra `CONFIGURATION_REQUIRED`. Pesquisa, casos e consulta processual não dependem dessa API paga. A política atual não prevê seu uso normal.
- Pesquisa sob demanda por `SearchOrchestrator`, com isolamento de falhas e status por fonte.
- Adapter STJ sobre dados abertos oficiais: catálogo CKAN, filtros opcionais de órgão e intervalo de julgamento, e planejamento limitado de arquivos mensais. Sem período, consulta somente o mês de arquivo mais recente. A resposta informa a cobertura efetiva; o SCON continua protegido por desafio anti-automação.
- Resultados STJ permitem baixar, sob demanda, um PDF de informações produzido pelo Nexo e consultar separadamente o JSON oficial de origem. O PDF não é inteiro teor nem documento oficial do tribunal; a exportação expira em 20 minutos e não é persistida. Não há exportação DOCX.
- Adapter TRF4 funcional sobre a pesquisa pública de jurisprudência do eproc: até 3 páginas e 30 acórdãos do TRF4 pesquisados na ementa, com link oficial de inteiro teor quando fornecido pelo portal.
- Adapter TJSP sobre a pesquisa pública do eproc: acórdãos de 2º grau pesquisados na ementa, até 3 páginas e 30 resultados, com link oficial de inteiro teor e cobertura parcial explícita. Não cobre todo o acervo histórico do e-SAJ.
- REST API e fachada MCP local existente compartilham serviços de aplicação. Não há integração dos Projetos ChatGPT nem transporte MCP remoto implementados.

A arquitetura aprovada combina fontes oficiais live, dados abertos, índice local de origem oficial e provedores gratuitos autorizados. **Nesta versão**, a pesquisa ainda ocorre sob demanda, sem índice local, e `persistent_jurisprudence=false`; ingestão e índice são a próxima etapa, não uma capacidade já entregue. DataJud não é fonte jurisprudencial. Consulte [a decisão e os contratos da arquitetura híbrida](docs/HYBRID_JURISPRUDENCE.md).

## Início rápido — Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e 'backend[dev]'
npm --prefix frontend install
.\.venv\Scripts\python.exe -m uvicorn nexo.api:app --app-dir backend --host 127.0.0.1 --port 8765
```

Em outro terminal:

```powershell
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

Abra `http://127.0.0.1:5173/`. API: `http://127.0.0.1:8765/docs`.

Teste e build:

```powershell
.\.venv\Scripts\ruff.exe check backend tests
.\.venv\Scripts\python.exe -m pytest tests -q
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

Veja [desenvolvimento local](docs/runbooks/LOCAL_DEVELOPMENT.md) para operação, [adapters de jurisprudência](docs/ADAPTERS.md) e [consulta processual TJMG](docs/PROCESS_SOURCES.md) para fontes e limites.
