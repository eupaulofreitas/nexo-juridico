# Decisão arquitetural — pesquisa jurisprudencial híbrida

Estado: **aprovada como direção; ingestão e índice ainda não implementados**. Decisão do proprietário em 28/09/2026. Este registro substitui a antiga proibição de corpus persistente; não altera o comportamento da versão atual. Não há diretório de ADRs no projeto, por isso a decisão fica neste documento.

O escopo posterior definiu o Nexo como motor headless-first sujeito a `ZERO_EXTRA_COST`; consulte [PRODUCT_SCOPE.md](PRODUCT_SCOPE.md). A IA e a análise jurídica cabem aos Projetos ChatGPT, não a um assessor interno obrigatório.

## Contexto e decisão

Busca live em portais heterogêneos não fornece, sozinha, cobertura nacional previsível: há fontes com CAPTCHA ou WAF, formatos variáveis, limites de paginação e indisponibilidade momentânea. O Nexo continuará consultando STJ, TRF4 e TJSP pelas integrações já verificadas e poderá combinar:

1. **LIVE_OFFICIAL** — consulta efetuada no portal oficial no momento da pesquisa.
2. **OPEN_DATA_OFFICIAL** — decisão entregue por dataset, API, exportação ou dump oficial; o horário de publicação do recurso não é o horário da consulta.
3. **NEXO_INDEX_OFFICIAL_ORIGIN** — cópia normalizada/indexada localmente de documento de origem oficial conhecida; nunca rotular como consulta live.
4. **AUTHORIZED_PROVIDER** — resultado de provedor externo **gratuito** com licença e uso autorizados, identificado como tal, sem presumir que foi verificado no tribunal.

Fluxo pretendido: **REST / Web / futura integração oficial → serviço único de pesquisa → fontes live + índice Nexo + provedores gratuitos autorizados → normalização → reconciliação conservadora → ranking → resultados com proveniência**. Os Projetos ChatGPT poderão interpretar os resultados quando existir uma superfície de integração validada. Adapters continuam atrás de interfaces de aplicação. A ingestão é serviço separado da busca e da consulta processual. `SearchOrchestrator` hoje apenas agrega adapters live; nenhuma interface, rota ou job de índice está ativado nesta decisão.

Os ganhos esperados são cobertura incremental, resiliência, latência previsível em consultas locais e ranking federado. Os encargos operacionais são armazenamento local, ingestão, atualização, deduplicação e governança de licença/fonte; infraestrutura paga não pode ser dependência do núcleo. Dados processuais do Case Workspace e do TJMG Process Query não entram automaticamente no corpus jurisprudencial.

## Contratos para a próxima slice

`CourtDecision` atual é uma projeção transitória de busca e tem `source`, `official` e `retrieved_at`; esses campos não distinguem todas as classes, aquisições e versões. Mantê-lo compatível nesta missão. Na implementação futura, adicionar campos à projeção sem remover os atuais e criar registros internos separados para documento, versão e ocorrência de fonte. Campos ausentes permanecem `null`; não inferir relator, órgão, data, tese ou inteiro teor.

| Registro proposto | Campos mínimos e semântica |
| --- | --- |
| Documento | ID opaco do Nexo; tribunal; processo, classe, órgão, relator, julgamento, publicação, tipo e ementa quando disponíveis; referência ao inteiro teor, distinguindo URL de conteúdo efetivamente adquirido. |
| Versão imutável | ID do documento; número de versão; hash SHA-256 do conteúdo normalizado relevante; `acquiredAt`; `sourceVersion` quando fornecida; valores e campos ausentes da versão. |
| Ocorrência/proveniência | Categoria acima; nome da fonte; origem oficial quando comprovada; ID oficial; URL oficial da decisão ou do arquivo; URL/ID do recurso adquirido; licença e URL dos termos verificados; horário de aquisição; vínculo à versão. Um documento pode ter várias ocorrências. |
| Verificação | Versão e ocorrência verificadas; `lastVerifiedAt` como horário do evento mais recente; status da verificação e evidência. Novas verificações não alteram a versão imutável. |
| Resultado de busca | Documento e versão apresentados; categoria do caminho que entregou o resultado; origem oficial e cadeia de aquisição; horário da consulta, aquisição e última verificação em campos distintos; cobertura/status por fonte. |

Categorias de resultado e origem não são equivalentes: um espelho do STJ pode ser adquirido como `OPEN_DATA_OFFICIAL` e aparecer mais tarde via `NEXO_INDEX_OFFICIAL_ORIGIN`. `AUTHORIZED_PROVIDER` só recebe origem oficial/verificação oficial se houver evidência separada. Estados de verificação: `VERIFIED_AT_OFFICIAL_SOURCE`, `OFFICIAL_SOURCE_AVAILABLE`, `NOT_VERIFIED` e `SOURCE_UNAVAILABLE`; disponibilidade de URL não equivale a validação de conteúdo. A UI deverá traduzir esses estados e não sugerir frescor live para o índice. `persistent_jurisprudence` permanece `false` na API até haver armazenamento e busca local funcionais.

## Identidade, deduplicação e mudanças

- Preferir chave `(tribunal, tipo de decisão, ID oficial)` quando o ID for estável e pertencer ao mesmo espaço de nomes. Para o STJ, o portal informa que um acórdão pode reaparecer em arquivos mensais e que o ID permite remover duplicatas.
- Sem ID confiável, um fingerprint só pode propor correspondência quando tribunal, número de processo, tipo, órgão, data jurídica e hash do texto relevante concordarem. Campos faltantes ou conflitantes mantêm candidatos separados para revisão; número de processo ou similaridade textual isolados nunca fundem decisões.
- Preservar todas as ocorrências e URLs de aquisição, mesmo quando duas fontes apontarem ao mesmo documento. A fusão não apaga proveniência. Ranking e deduplicação são operações distintas: ranking não muda a identidade.
- Reaquisição do mesmo recurso com hash igual registra novo evento de verificação; hash diferente cria nova versão imutável e atualiza o ponteiro corrente de forma transacional, com histórico recuperável. `acquiredAt`, `lastVerifiedAt`, hash e `sourceVersion` não devem ser reduzidos a um único timestamp.
- Planejar checkpoints por recurso oficial e atualização incremental; recurso reapresentado ou corrigido deve ser revalidado. A janela temporal do arquivo serve à ingestão, não substitui data de julgamento/publicação. Falha de fonte preserva a última versão com aviso de verificação pendente.

## Busca e implantação

Busca local começa lexical sobre ementa, com filtros por tribunal, órgão, relator, período, classe, processo e tipo. Tema exige campo oficial ou taxonomia validada; inteiro teor só será pesquisável quando adquirido legitimamente e marcado como tal. Ranking federado deve preservar filtros/cobertura, reduzir duplicatas conservadoramente e explicar a fonte; resultado vazio não prova ausência de precedente. Combinação semântica é opção posterior, sujeita a ganho mensurável e governança de dados.

| Opção | Benefício | Custo/limite | Decisão nesta missão |
| --- | --- | --- | --- |
| SQLite FTS5 | Reusa runtime local e facilita protótipo pequeno; FTS5 foi confirmado no Python do workspace. | Concorrência de escrita e escala de corpus/filtros complexos limitadas; exige migração aditiva e manutenção do índice. | Candidato para a primeira slice local, sem compromisso de engine definitiva. |
| PostgreSQL full-text | Transações, índices relacionais e filtros robustos em serviço maior. | Operação de servidor e migração da persistência inicial. | Reavaliar quando escala ou concorrência justificar. |
| OpenSearch/Elasticsearch | Busca distribuída, análise textual e facetas em volume. | Infraestrutura e operação maiores; serviço gerenciado pago viola `ZERO_EXTRA_COST`. | Não introduzir agora. |
| Vetor complementar | Recuperação semântica potencial para consultas difíceis. | Embeddings locais consomem recursos; serviços pagos são incompatíveis com o núcleo. Há revisão de qualidade e risco de correspondência jurídica falsa. | Não introduzir sem benchmark jurídico contra lexical e prova de operação local gratuita. |

O índice e seus arquivos devem ficar fora do Git e separados do SQLite operacional de casos; nenhum dado será copiado da consulta processual por padrão. Aquisição requer fonte, licença, termos, limites, formato e política de atualização documentados por dataset. Respostas externas são dados não confiáveis: validar origem, tamanho e formato, não executar conteúdo. A autorização de persistência não autoriza CAPTCHA/WAF bypass, evasão de rate limit, credenciais novas, scraping bloqueado, exposição pública ou espelhamento indiscriminado de dados pessoais.

## Primeira vertical slice recomendada

Usar **um único recurso JSON mensal dos espelhos da Quarta Turma do STJ**, descoberto pelo catálogo oficial já usado no `STJAdapter`. O [dataset oficial](https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-quarta-turma) declara licença Creative Commons Atribuição, atualização mensal, arquivo histórico inicial e arquivos posteriores incrementais; avisa que IDs podem repetir em arquivos distintos. Em 28/09/2026, `package_show` respondeu HTTP 200, `license_id=cc-by`, 52 recursos JSON e recurso `20260831.json` de 4.493.197 bytes. Isso é evidência pontual, não garantia futura de tamanho, estabilidade ou permissão de qualquer outro dataset.

Na próxima missão: confirmar licença/termos do recurso selecionado; limitar bytes, documentos e uma janela de aquisição; reutilizar validação de URL e normalização do STJ sem modificar a busca live; registrar recurso e hash; persistir versões com migração **aditiva** em banco local separado; indexar apenas ementa via protótipo FTS5; expor consulta local opt-in com proveniência; comparar ID, campos e resultados de uma consulta live STJ; verificar reexecução idempotente e atualização de versão com fixture alterada. Fixtures pequenas e recurso real limitado, sem baixar histórico completo. Ativar `persistent_jurisprudence=true` somente após API, testes e UI representarem corretamente a nova capacidade.

Outras fontes precisam de avaliação individual de gratuidade, licença e contrato. STF e jurisprudência TJMG continuam bloqueados para consulta automatizada direta pelas proteções já registradas em `docs/ADAPTERS.md`; Falcão continua sem contrato de backend validado. A arquitetura híbrida permite outra fonte legítima, mas não presume sua existência. Provedores externos dependem de gratuidade e licença/autorização específica antes de integrar. A primeira slice STJ com recurso oficial limitado, Python/SQLite/FTS5 locais e sem API paga atende `ZERO_EXTRA_COST` no desenho; confirmar termos, disponibilidade e capacidade local antes de executar.
