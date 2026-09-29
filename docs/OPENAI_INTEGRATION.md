# Integração OpenAI

> **Estado:** implementação legada do Assessor Cível, preservada sem alteração. O roadmap vigente prioriza o motor headless de pesquisa e `ZERO_EXTRA_COST`; OpenAI API paga não integra o caminho essencial nem a configuração normal planejada. Consulte [PRODUCT_SCOPE.md](PRODUCT_SCOPE.md). A presença de uma chave no ambiente ainda pode habilitar o código legado; esta missão não modifica esse comportamento.

`AIProvider` é um contrato da aplicação. `OpenAIProvider` usa o SDK oficial Python e a [Responses API](https://platform.openai.com/docs/quickstart/make-your-first-api-request). O modelo padrão é `gpt-5-mini`, listado na [documentação oficial de modelos](https://platform.openai.com/docs/models). Pode ser alterado por `OPENAI_MODEL`.

Somente para operar o assessor legado, seria necessário configurar `OPENAI_API_KEY` no ambiente do processo backend, fora do Git. A política `ZERO_EXTRA_COST` não inclui essa operação. `.env.example` é apenas um modelo, não é carregado automaticamente. Sem chave, `/v1/capabilities` informa `CONFIGURATION_REQUIRED`, o endpoint de mensagem retorna 503 e os demais recursos permanecem ativos. Não é necessário fornecer chave para instalar, testar ou usar casos e pesquisa.

As instruções do Assessor Cível são lidas de `docs/legal/00_REGRAS_COMUNS.md` e `docs/legal/01_Paulo_Freitas_Advocacia_Civel.md` em cada envio. A resposta de IA é armazenada no histórico operacional do caso; isso não cria corpus jurisprudencial. A requisição usa `store=False`, timeout de 30 segundos, sem retries automáticos. Nenhuma chamada real à OpenAI foi executada nesta missão por ausência de chave.

O assessor não recebe jurisprudência inventada nem resultados simulados. A integração automática de pesquisa como ferramenta do assessor não foi implementada e deixou de ser item do roadmap ativo; a interface existente mostra “Ferramentas utilizadas: Nenhuma”.
