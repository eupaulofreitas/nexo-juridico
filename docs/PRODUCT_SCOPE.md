# Escopo vigente — motor de pesquisa jurídica

Decisão do proprietário em 28/09/2026. Este documento define a direção do produto; funcionalidades futuras aqui descritas **não estão implementadas**. O Nexo é um motor de dados e pesquisa jurídica, preferencialmente headless. Os Projetos jurídicos do ChatGPT são a camada pretendida de interpretação, raciocínio, estratégia e redação. O Nexo deverá reunir aquisição, busca, normalização, deduplicação, proveniência, consulta processual e recuperação de documentos oficiais; não precisa recriar um chat jurídico generalista.

## ZERO_EXTRA_COST

O núcleo e sua operação normal devem funcionar **sem custo adicional além da assinatura ChatGPT já existente**. `ZERO_EXTRA_COST` impede dependência obrigatória de API paga (inclusive OpenAI, Anthropic e Gemini quando cobrada), provedor jurídico pago, banco/cloud/storage/servidor contratado, embeddings ou reranking pagos, serviço de resolução de CAPTCHA, proxy pago e trial ou serviço que exija cartão/crédito ou possa converter-se automaticamente em cobrança. Uma integração paga eventual só pode ser opcional, desligada por padrão e fora do caminho essencial; a política atual não autoriza ativá-la.

São candidatos compatíveis software livre, execução e armazenamento locais, SQLite/FTS5, PostgreSQL local se necessário, bibliotecas locais, dados públicos gratuitos, endpoints oficiais públicos gratuitos, HTML público permitido e recursos comprovadamente incluídos na assinatura existente. Gratuidade, licença, limites e disponibilidade precisam ser verificados para cada fonte e cada superfície de integração. O uso da assinatura ChatGPT não concede crédito de OpenAI API. Nenhuma operação normal pode exigir chave de API paga, credencial nova, infraestrutura pública ou gasto variável.

## Núcleo reutilizável e interfaces

Os serviços de aplicação concentram as regras e ficam independentes da interface. O núcleo planejado reúne `ProcessQueryService`, pesquisa jurisprudencial federada, corpus/índice, adapters de fonte, proveniência e recuperação. REST, futura superfície oficial de app/plugin/MCP/conector e Web UI são transportes; todos deverão invocar os mesmos serviços. A UI existente pode permanecer para administração, consulta manual, diagnóstico, desenvolvimento, Case Workspace e inspeção. Consulta processual e corpus jurisprudencial são capacidades distintas.

Os Projetos jurídicos do ChatGPT deverão poder solicitar pesquisas ao Nexo sem intervenção humana entre fontes no fluxo normal. A forma de conexão, sua disponibilidade no plano do usuário, permissões, alcance de um serviço local e eventuais confirmações exigidas pela plataforma **ainda precisam ser validados**; nenhum transporte foi escolhido ou implementado nesta decisão. O domínio não dependerá de uma integração específica com ChatGPT nem de OpenAI API. Controles de autenticação, CAPTCHA, WAF, limites ou segurança podem impedir a consulta automática a uma fonte; o resultado deve registrar a limitação, sem contorno.

## Operação conceitual `search_precedents`

Entrada proposta: `query` (questão/termos), `legalIssues` (questões jurídicas), `courts`, `courtLevels`, `dateRange`, `favorableAndContrary` (solicitar posições favoráveis e contrárias), `resultLimit`, `includeFullText` e `verificationPreference`. Os campos e seus nomes são desenho, não contrato de API existente. `includeFullText` só solicita texto adquirido legitimamente; `favorableAndContrary` não permite inventar tese ou classificar posição sem evidência.

Saída proposta: decisões identificadas com tribunal, órgão, relator, processo, datas, ementa, trecho relevante quando disponível, link oficial, tipo de fonte, cadeia de proveniência, aquisição, última verificação e status de verificação; também status, cobertura parcial, filtros aplicados e falhas por fonte. Campos ausentes são nulos/omitidos. Resultado vazio não demonstra inexistência de precedente. Os contratos de versão e proveniência estão em [HYBRID_JURISPRUDENCE.md](HYBRID_JURISPRUDENCE.md).

Uma chamada futura poderá planejar consultas, selecionar fontes, executar buscas paralelas limitadas, buscar no índice local, normalizar, deduplicar de modo conservador, ordenar e devolver dados estruturados. O fluxo normal não exige confirmação humana entre tribunais. Autenticação exigida, desafios de proteção, indisponibilidade e hard stops são exceções relatadas, não etapas a automatizar mediante bypass.

## Cobertura: atual e alvo

**CURRENT_COVERAGE (código atual):** jurisprudência STJ via dados abertos oficiais, limitada pelos conjuntos, meses e budgets selecionados; TRF4 e TJSP via eproc público com limite de páginas/resultados e cobertura parcial. Não há índice local: `persistent_jurisprudence=false`. Consulta processual pública TJMG, inclusive Case Workspace, é separada. SCON/STF/jurisprudência TJMG/Falcão não têm adapters live funcionais nesta versão; consulte [ADAPTERS.md](ADAPTERS.md).

**TARGET_COVERAGE (objetivo, não promessa de disponibilidade):** expansão nacional progressiva para fontes relevantes de STF, STJ, TST, TSE, STM, TRF1–TRF6, TJs, TRTs, TREs e outros órgãos com jurisprudência pesquisável. Cada fonte só entra após validação de origem, licença, gratuidade, contrato, limites, atualização e proveniência. Ordem de investigação: API oficial pública; dados abertos oficiais; dataset/exportação oficial; endpoint estruturado legitimamente usado pelo portal; HTML público permitido; índice local de origem oficial; fonte externa gratuita e autorizada quando necessária. Browser automation somente quando necessária e permitida. A arquitetura híbrida aprovada continua em [HYBRID_JURISPRUDENCE.md](HYBRID_JURISPRUDENCE.md).

## Legado preservado e próximo passo

`AdvisorService`, `AIProvider`, `OpenAIProvider`, a UI Assessor Cível, conversa de casos e os perfis em `docs/legal/` continuam como artefatos implementados. Assessores internos cível, trabalhista, tributário, previdenciário e empresarial, assim como um chat jurídico genérico interno, **saíram do roadmap ativo**. Não remover código funcional nesta decisão. O caminho obrigatório do Nexo não usa OpenAI API; o serviço pago legado fica fora da configuração normal sob `ZERO_EXTRA_COST`.

A primeira implementação candidata continua sendo **um recurso JSON mensal limitado dos espelhos oficiais do STJ → normalização → banco local separado → SQLite FTS5 sobre ementa → consulta local com proveniência → comparação com a busca live**. O desenho usa recursos locais e públicos sem dependência paga e, portanto, atende `ZERO_EXTRA_COST` como arquitetura. Antes de executar, confirmar licença/termos e gratuidade do recurso escolhido, disponibilidade pública, limites de tráfego e capacidade de disco/rede local; se qualquer etapa exigir cobrança, o slice deve ser ajustado. Esta missão não ingere dados nem muda a capability.
