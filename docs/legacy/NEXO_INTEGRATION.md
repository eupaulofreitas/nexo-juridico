# Nexo Jurídico — MVP de pesquisa judicial ao vivo

> Documento histórico recuperado. A restrição do antigo MVP a pesquisa sem banco próprio foi revogada para a arquitetura futura; veja `docs/HYBRID_JURISPRUDENCE.md`. Os trechos abaixo descrevem somente aquele MVP, não a política vigente.

Este módulo foi adicionado **somente para validação da estratégia sem banco próprio de jurisprudência**.

## Objetivo

Fluxo do MVP:

```
Nexo / Projeto ChatGPT
        ↓
Nexo Live Jurisprudence Bridge
        ↓
juscraper
        ↓
Tribunal / DataJud
        ↓
JSON estruturado
```

Não há PostgreSQL, SQLite, cache persistente, embeddings ou gravação dos resultados.

## Endpoints

- `GET /health`
- `GET /v1/capabilities`
- `POST /v1/jurisprudencia/buscar` — `cjsg`
- `POST /v1/sentencas/buscar` — `cjpg`
- `POST /v1/datajud/processos`
- `POST /v1/datajud/contar`

Documentação OpenAPI local: `/docs`.

## Execução local

Use Python 3.12+ e instale as dependências do projeto. O wheel exato usado pelo app está em `web/public/wheels/`.

```bash
python -m pip install fastapi uvicorn pandas pydantic requests beautifulsoup4 lxml tqdm Unidecode openpyxl
python -m pip install web/public/wheels/juscraper-0.3.0-py3-none-any.whl
PYTHONPATH=src python -m nexo_bridge
```

Abra:

- `http://127.0.0.1:8765/health`
- `http://127.0.0.1:8765/docs`

## Primeiro teste recomendado: TJMT

```bash
curl -X POST http://127.0.0.1:8765/v1/jurisprudencia/buscar \
  -H 'Content-Type: application/json' \
  -d '{
    "tribunal": "TJMT",
    "pesquisa": "negativação indevida",
    "paginas": 1,
    "filtros": {
      "tipo_consulta": "Acordao",
      "data_julgamento_inicio": "2025-01-01",
      "data_julgamento_fim": "2026-09-14"
    }
  }'
```

O TJMT usa atualmente o endpoint de jurisprudência Hellsgate encapsulado pelo `juscraper`, portanto não depende do proxy CORS do `juscraper-app` quando a consulta parte deste backend Python.

## DataJud

Exemplo de contagem:

```bash
curl -X POST http://127.0.0.1:8765/v1/datajud/contar \
  -H 'Content-Type: application/json' \
  -d '{
    "tribunal": "TJMT",
    "filtros": {
      "classe": "49",
      "data_ajuizamento_inicio": "2025-01-01",
      "data_ajuizamento_fim": "2025-12-31"
    }
  }'
```

## Segurança do teste

Para exigir credencial:

```bash
export NEXO_BRIDGE_API_KEY='troque-esta-chave'
```

Depois envie um dos cabeçalhos:

```
Authorization: Bearer troque-esta-chave
```

ou

```
X-API-Key: troque-esta-chave
```

A API não funciona como proxy HTTP genérico. Ela só expõe operações jurídicas previamente definidas.

## Limites deliberados do MVP

Por padrão:

- máximo de 5 páginas por busca;
- máximo de 2 buscas concorrentes;
- timeout de 120 segundos;
- DataJud limitado a 1.000 itens por página nesta camada;
- nenhum resultado é persistido.

Variáveis:

- `NEXO_BRIDGE_MAX_PAGES`
- `NEXO_BRIDGE_MAX_CONCURRENT`
- `NEXO_BRIDGE_REQUEST_TIMEOUT`
- `NEXO_BRIDGE_API_KEY`

## Integração com o Nexo

O Nexo deve chamar esta API **do backend**, não diretamente do navegador. Um método de integração pode mapear os comandos internos:

- `buscar_jurisprudencia_ao_vivo` → `/v1/jurisprudencia/buscar`
- `buscar_sentencas_ao_vivo` → `/v1/sentencas/buscar`
- `listar_processos_datajud` → `/v1/datajud/processos`
- `contar_processos_datajud` → `/v1/datajud/contar`

A camada MCP para Projetos deve chamar as mesmas funções do Nexo. Assim, o ChatGPT não recebe acesso direto ao scraper nem a um proxy arbitrário.
