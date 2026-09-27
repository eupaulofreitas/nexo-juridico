# Integração OpenAI

`AIProvider` é um contrato da aplicação. `OpenAIProvider` usa o SDK oficial Python e a [Responses API](https://platform.openai.com/docs/quickstart/make-your-first-api-request). O modelo padrão é `gpt-5-mini`, listado na [documentação oficial de modelos](https://platform.openai.com/docs/models). Pode ser alterado por `OPENAI_MODEL`.

Configure `OPENAI_API_KEY` no ambiente do processo backend, fora do Git. `.env.example` é apenas um modelo, não é carregado automaticamente. Sem chave, `/v1/capabilities` informa `CONFIGURATION_REQUIRED`, o endpoint de mensagem retorna 503 e os demais recursos permanecem ativos. Não é necessário fornecer chave para instalar, testar ou usar casos e pesquisa.

As instruções do Assessor Cível são lidas de `docs/legal/00_REGRAS_COMUNS.md` e `docs/legal/01_Paulo_Freitas_Advocacia_Civel.md` em cada envio. A resposta de IA é armazenada no histórico operacional do caso; isso não cria corpus jurisprudencial. A requisição usa `store=False`, timeout de 30 segundos, sem retries automáticos. Nenhuma chamada real à OpenAI foi executada nesta missão por ausência de chave.

O assessor não recebe jurisprudência inventada nem resultados simulados. A integração automática de pesquisa como ferramenta do assessor está pendente; a interface mostra “Ferramentas utilizadas: Nenhuma” enquanto essa conexão não existir.
