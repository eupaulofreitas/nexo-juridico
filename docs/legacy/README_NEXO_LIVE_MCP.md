# Nexo Live Jurídico — MCP para Projetos do ChatGPT

> Documento histórico recuperado. A restrição do antigo MVP a pesquisa sem corpus foi revogada para a arquitetura futura; veja `docs/HYBRID_JURISPRUDENCE.md`. Os trechos abaixo descrevem somente aquele MVP, não a política vigente.

MVP de pesquisa judicial ao vivo, sem corpus jurisprudencial próprio.

## Ferramentas MCP

- `consultar_capacidades_fontes`
- `buscar_jurisprudencia_ao_vivo`
- `buscar_sentencas_ao_vivo`
- `listar_processos_datajud`
- `contar_processos_datajud`

O endpoint MCP padrão é `/mcp` via **Streamable HTTP**.

## Instalação local

```bash
python -m pip install -r requirements.txt
python -m pip install ./vendor/juscraper-0.3.0-py3-none-any.whl
PYTHONPATH=src python run_mcp.py
```

Servidor local: `http://127.0.0.1:8766/mcp`.

> O ChatGPT não conecta diretamente a um MCP local. Para teste no ChatGPT Business, use um endpoint MCP remoto ou o Secure MCP Tunnel. Não publique este servidor sem uma camada apropriada de autenticação/isolamento.

## ChatGPT Business

1. Como administrador/proprietário, ative o Modo de desenvolvedor.
2. Em **Configurações do workspace → Apps → Criar**, informe o endpoint remoto `/mcp`.
3. Use **Verificar ferramentas** e confirme as cinco ferramentas acima.
4. Mantenha o app como rascunho durante os testes. No Business, mudanças após publicação podem exigir recriar/republicar o app.
5. Em cada Projeto, acrescente o arquivo de instruções correspondente às instruções existentes; não substitua regras úteis já configuradas.
6. Nas conversas do Projeto, selecione/mencione o app **Nexo Live Jurídico** quando a pesquisa ao vivo for necessária.

## Cobertura e interpretação

- `cjsg`: jurisprudência de 2º grau dos TJs suportados pelo build atual.
- `cjpg`: sentenças de 1º grau com cobertura limitada.
- DataJud: processos/metadados/movimentações em vários ramos. **Não é banco de jurisprudência**.
- Não há persistência, embeddings ou gravação em corpus.

## Perfis de Projeto

Os complementos estão em `projects/`:

- Paulo Freitas - Advocacia Cível
- Paulo Freitas - Advocacia Previdenciária
- Start Jurídico - Processos Cíveis
- Start Jurídico - Processos Trabalhistas

`00_REGRAS_COMUNS.md` deve ser aplicado a todos.
