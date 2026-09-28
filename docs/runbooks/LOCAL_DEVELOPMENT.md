# Desenvolvimento local

Execute na raiz do repositório, com Python 3.12+ e Node 20+.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e 'backend[dev]'
npm --prefix frontend install
```

Terminal 1:

```powershell
.\.venv\Scripts\python.exe -m uvicorn nexo.api:app --app-dir backend --host 127.0.0.1 --port 8765
```

Terminal 2:

```powershell
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

Abra `http://127.0.0.1:5173/`. O Vite encaminha `/health` e `/v1` para o FastAPI. O arquivo operacional padrão é `data/nexo.sqlite3`, ignorado pelo Git. Para outro arquivo, defina `NEXO_DB_PATH` com caminho absoluto antes de iniciar o backend. Não use o diretório de dados como corpus jurisprudencial.

```powershell
.\.venv\Scripts\ruff.exe check backend tests
.\.venv\Scripts\python.exe -m pytest tests -q
npm --prefix frontend run typecheck
npm --prefix frontend run test:presentation
npm --prefix frontend run build
```

Smoke por HTTP: `GET /health`, `GET /v1/capabilities` e `POST /v1/search`. Para testar o STJ sem filtros, envie `{"query":"responsabilidade civil dano moral","sources":["STJ"]}`: o planner seleciona arquivos do mês de publicação mais recente dentro dos tetos e informa os órgãos realmente consultados. `GET /v1/stj/court-bodies` devolve os órgãos presentes no catálogo oficial atual. Para período e órgãos explícitos, envie `{"query":"responsabilidade civil dano moral","sources":["STJ"],"stj":{"date_from":"2026-08-01","date_to":"2026-08-31","court_bodies":["Quarta Turma","Terceira Turma"]}}`. A UI explica a falta de `OPENAI_API_KEY` no Assessor Cível.

Para o TRF4, envie `{"query":"responsabilidade civil dano moral","sources":["TRF4"]}`. A busca cobre até três páginas e 30 acórdãos do TRF4 na pesquisa pública de ementas. Use `"sources":["STJ","TRF4"]` para uma consulta federada; filtros no objeto `stj` não alteram o TRF4. A falha de uma fonte não elimina a resposta da outra. Teste real opcional no PowerShell:

```powershell
$env:NEXO_TRF4_LIVE_TEST='1'
.\.venv\Scripts\python.exe -m pytest tests/test_trf4.py::test_trf4_live_official_jurisprudence -q
Remove-Item Env:NEXO_TRF4_LIVE_TEST
```

Para o TJSP, envie `{"query":"responsabilidade civil dano moral","sources":["TJSP"]}`. A pesquisa pública do eproc cobre até três páginas e 30 acórdãos de 2º grau por consulta; não inclui todo o acervo do e-SAJ. Combine as fontes em `sources`, por exemplo `{"query":"responsabilidade civil dano moral","sources":["STJ","TRF4","TJSP"]}`. Filtros `stj` não alteram o TJSP. Teste real opcional:

```powershell
$env:NEXO_TJSP_LIVE_TEST='1'
.\.venv\Scripts\python.exe -m pytest tests/test_tjsp.py::test_tjsp_live_official_jurisprudence -q
Remove-Item Env:NEXO_TJSP_LIVE_TEST
```

O comando de instalação do backend também instala ReportLab para gerar PDFs STJ em memória; `pypdf` é dependência apenas de desenvolvimento para verificar texto e páginas nos testes. Após uma pesquisa STJ com resultados, cada decisão exportável traz `export_id`. `GET /v1/decisions/{export_id}/pdf` baixa um PDF derivado do Nexo; o token expira em 20 minutos ou ao reiniciar o backend. O JSON oficial permanece no link de proveniência. Não há DOCX nem armazenamento de decisões ou PDFs. Teste real opcional: defina `$env:NEXO_STJ_PDF_LIVE_TEST='1'`, execute `.\.venv\Scripts\python.exe -m pytest tests/test_pdf_export.py::test_live_official_stj_result_exports_pdf -q` e remova a variável de ambiente.

Consulta processual TJMG: `POST /v1/processes/query` com `{"process_number":"5006259-17.2015.8.13.0145"}`. O endpoint valida CNJ `8.13` antes de consultar o portal, não grava resultados e retorna status/cobertura. A tela **Consulta Processual** fica separada da jurisprudência. Teste real limitado e opt-in:

No **Case Workspace**, abra um caso com esse número e use **Atualizar dados oficiais**. O backend lê o número salvo e consulta `POST /v1/cases/{case_id}/refresh-process-data` com o mesmo serviço; nada é gravado no caso. Esperam-se três registros públicos na amostra atual (dois SIAP e um PJe), cada um com movimentos e link próprio, além do aviso de cobertura parcial. Confirme no portal antes de tomar decisões: registros e disponibilidade podem mudar. Caso sem número não oferece a ação; CNJ inválido ou de outro tribunal não é enviado ao TJMG.

```powershell
$env:NEXO_TJMG_PROCESS_LIVE_TEST='1'
.\.venv\Scripts\python.exe -m pytest tests/test_tjmg_process.py::test_live_official_public_process -q
Remove-Item Env:NEXO_TJMG_PROCESS_LIVE_TEST
```

Portas locais: 8765 para backend, 5173 para frontend. Não mude `--host` para endereço público sem autorização e desenho de autenticação.
