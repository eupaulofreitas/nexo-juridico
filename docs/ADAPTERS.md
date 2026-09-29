# Fontes jurisprudenciais — verificações em 2026-09-27 e 2026-09-28

> **Política atual:** a persistência de jurisprudência de fontes oficiais ou autorizadas está aprovada como evolução futura. As descrições abaixo de arquivos lidos em memória e de ausência de corpus retratam o comportamento dos adapters existentes e as investigações históricas. Consulte [a arquitetura híbrida](HYBRID_JURISPRUDENCE.md); nenhum índice local está ativo nesta versão.

`CURRENT_COVERAGE` é parcial e limitada a STJ, TRF4 e TJSP para jurisprudência; a cobertura nacional é `TARGET_COVERAGE`, conforme [o escopo vigente](PRODUCT_SCOPE.md). Novas fontes devem ser públicas/gratuitas e licenciadas para o uso pretendido. Fontes protegidas não são convertidas em integração mediante contorno.

A consulta processual pública do TJMG é uma capability separada dos adapters de jurisprudência. Seu contrato, evidência e cobertura estão em [PROCESS_SOURCES.md](PROCESS_SOURCES.md). A classificação **D — BLOQUEADO_POR_PROTEÇÃO** da jurisprudência TJMG abaixo permanece inalterada.

## TJMG — investigação da fonte oficial atual

**Classificação: D — BLOQUEADO_POR_PROTEÇÃO. Estado: FAILURE TÉCNICA DA INTEGRAÇÃO.** Em 2026-09-28, o [formulário oficial de acórdãos](https://www5.tjmg.jus.br/jurisprudencia/formEspelhoAcordao.do) respondeu `GET 200` (`text/html`) e apresentou pesquisa livre por palavras em ementa ou inteiro teor. O próprio formulário declara `GET /jurisprudencia/pesquisaPalavrasEspelhoAcordao.do`, com campos `palavras`, `pesquisarPor`, `orderByData`, `linhasPorPagina`, `numeroRegistro` e `totalLinhas`. Esses campos **não** constituem um contrato de busca consumível: o código [JavaScript oficial do formulário](https://www5.tjmg.jus.br/jurisprudencia/js/ea_util.js) chama `exibirCaptcha()` antes de submeter `pesquisarPalavras()` e abre `captcha.do` quando a validação não consta da sessão. A [página de validação](https://www5.tjmg.jus.br/jurisprudencia/captcha.do) respondeu `GET 200` (`text/html`), pede cinco dígitos de uma imagem `captcha.svl` e usa `ValidacaoCaptchaAction.isCaptchaValid` via DWR. Nenhum CAPTCHA foi resolvido, automatizado ou evitado mediante acesso direto ao endpoint de resultados. Não houve reutilização de cookies humanos, imitação de headers nem teste de paginação após o desafio.

| Candidato oficial | Evidência pontual | Conclusão |
| --- | --- | --- |
| [Pesquisa de acórdãos](https://www5.tjmg.jus.br/jurisprudencia/formEspelhoAcordao.do) | HTML público e formulário GET; o JavaScript oficial condiciona o envio à verificação por imagem quando esta é exigida na sessão. Há sessão pública indicada pelo formulário, mas não foi estabelecida sessão validada para o backend. | Sem contrato de resposta, paginação, limites, resultados vazios ou estabilidade validados para consumo automatizado. Não classificar como `OFICIAL_HTML`. |
| [Ajuda da jurisprudência](https://www5.tjmg.jus.br/jurisprudencia/ajuda.do) | Documenta busca por palavras na ementa/inteiro teor e espelho com processo, classe, órgão, relator, datas, ementa e íntegra. | Descreve a interface humana; não documenta API de consulta. |
| [Inteiro teor individual de exemplo](https://www5.tjmg.jus.br/jurisprudencia/relatorioEspelhoAcordao.do?ano=24&codigoOrigem=0000&inteiroTeor=true&numero=536094&sequencial=001&sequencialAcordao=0&ttriCodigo=1) | URL oficial já publicada e indexada; `GET 200`, `application/pdf` na verificação local. | Confirma acesso pontual a documento conhecido, sem fornecer busca textual, descoberta de IDs ou paginação. Não foi usado como `processUrl`. |
| [Ementário Trimestral](https://bd.tjmg.jus.br/browse/title?scope=dd3639d7-02a2-4740-9172-bc2516ebcae5) | Biblioteca Digital oficial com seleção editorial de ementas e links a acórdãos. | Recorte selecionado, sem contrato validado para pesquisar o acervo de acórdãos do TJMG nesta missão. |
| [Planejamento Estratégico 2026](https://www8.tjmg.jus.br/institucional/at/pdf/pc18012026.pdf) | Meta TJMG 168: concluir até dezembro de 2026 as etapas necessárias à disponibilização de acórdãos como dados abertos; meta TJMG 169 trata do Plano de Dados Abertos. | Meta futura não comprova dataset, API ou licença já disponíveis para esta integração. Reavaliar quando houver publicação efetiva. |

As referências locais `research/reference-repos/extracted/juscraper-main/src/juscraper/courts/tjmg/` (Python, MIT) e `research/reference-repos/extracted/juscraper-app-main/` (Python/React; licença própria não identificada nos arquivos consultados) foram lidas apenas como pistas. A primeira implementa OCR de CAPTCHA, grava validação na sessão e depois usa o endpoint de pesquisa; esse fluxo não pode ser incorporado ao Nexo. A segunda marca TJMG como indisponível por CAPTCHA. Nenhum código externo foi executado ou copiado. Os ZIPs e extrações continuam fora do Git.

A consulta curta `responsabilidade civil dano moral` foi preenchida no formulário oficial em navegador, mas não produziu uma página de resultados verificável sem prosseguir pela validação protegida. A consulta de controle `gratuidade da justiça pessoa jurídica` e a paginação não foram prosseguidas pela mesma causa. Portanto, nenhum número de processo, classe, órgão, relator, data, ementa, identificador ou URL individual foi atribuído a **resultado de busca desta missão**. A íntegra pontual acima não supre essa lacuna. Não há `TJMGAdapter`, opção TJMG na API/frontend ou alteração no `SearchOrchestrator`; STJ, TRF4 e TJSP permanecem como fontes funcionais. Retomar somente diante de uma interface pública de busca documentada, dados abertos adequados à consulta ou acesso institucional autorizado. Consulta processual TJMG continua uma capability distinta e não foi investigada como substituto de jurisprudência.

## STF — investigação da fonte oficial atual

**Classificação: D — BLOQUEADO_POR_PROTEÇÃO.** A [pesquisa oficial de jurisprudência](https://jurisprudencia.stf.jus.br/pages/search) funciona na interface do navegador, mas uma requisição HTTP direta, sem sessão ou cookies, recebeu `202 Accepted`, corpo vazio e `x-amzn-waf-action: challenge`. A mesma resposta ocorreu para a URL de consulta real abaixo. Nenhum desafio foi resolvido, nenhum cookie do navegador foi reaproveitado e não foi implementado `STFAdapter`.

| Candidato oficial | Contrato e observação pontual | Uso pelo Nexo |
| --- | --- | --- |
| [Pesquisa de jurisprudência](https://jurisprudencia.stf.jus.br/pages/search) | Navegador: `GET /pages/search` com `base=acordaos`, `queryString`, `page`, `pageSize`, `sort`, `sortBy` e opções de pesquisa na URL; interface JavaScript com resultados, filtros e links individuais. Consulta `responsabilidade civil dano moral`: 1.255 resultados indicados, 10 por página, 126 páginas; a página 2 alterou `page=1` para `page=2`. HTTP direto para a mesma URL: `202`, `Content-Type: text/html; charset=UTF-8`, zero bytes e `x-amzn-waf-action: challenge`. | Busca pública manual no navegador; acesso automatizado direto bloqueado nesta rede. O sucesso visual não autoriza transferir a sessão ao backend. |
| `/api/search/search` em `jurisprudencia.stf.jus.br` | `stf-master/R/stf_download_cjsg.R`, referência histórica MIT, usa `POST` JSON com corpo de busca e cookies. Não foi encontrada documentação oficial atual para consumo externo, nem foi validado o contrato de resposta, paginação ou limites atuais. O host atual protege a entrada com AWS WAF. | Pista histórica apenas; nenhum header, token ou cookie foi adotado. |
| [Inteiro teor por número](https://portal.stf.jus.br/jurisprudencia/pesquisarInteiroTeor.asp) | Formulário oficial de pesquisa pelo número do processo, sem busca textual por ementa. Requisição HTTP direta desta máquina respondeu `403` para `/jurisprudencia/` e para uma consulta limitada por número. | Não atende ao contrato de busca textual desta missão. |
| [Corte Aberta](https://noticias.stf.jus.br/postsnoticias/corte-aberta-reune-dados-do-stf-em-paineis-interativos-e-bases-para-download/) | A notícia oficial descreve painéis e downloads CSV/XLSX de **bases estatísticas**. Não documenta um serviço de busca de espelhos de acórdãos com ementa e URL individual. | Dados estatísticos não foram tratados como jurisprudência. |

Exemplo real **visível somente no portal**: a consulta acima exibiu `ARE 1456068 AgR`, link oficial [`sjur492293`](https://jurisprudencia.stf.jus.br/pages/search/sjur492293/false), Tribunal Pleno, relator Min. Luís Roberto Barroso (Presidente), julgamento em 21/11/2023, publicação em 04/12/2023 e ementa iniciada por “Direito Administrativo. Agravo Interno em Recurso Extraordinário com agravo. Responsabilidade Civil. Danos Morais.” Esse resultado não foi retornado por um backend automatizado do Nexo. A ordem e os totais são observações pontuais, não garantia de cobertura.

Não foi possível validar, para o backend, método e formato atuais do serviço estruturado, headers obrigatórios, contrato de JSON, paginação interna, limites, estabilidade ou acesso sem sessão. A [orientação oficial de pesquisa](https://portal.stf.jus.br/textos/verTexto.asp?pagina=Dicas_de_pesquisa&servico=jurisprudenciaPesquisaGeralNovoPortal) descreve a interface e exportação CSV, mas não fornece uma API pública de consulta. A ausência de contrato direto e a proteção observada impedem classificar o caminho como `OFICIAL_ESTRUTURADO` ou `OFICIAL_HTML` para integração. O estado desta missão é **FAILURE TÉCNICA DA INTEGRAÇÃO**, sem adapter heurístico, corpus local ou alteração das buscas STJ/TRF4. Reavaliar somente se o STF disponibilizar interface pública documentada ou acesso institucional autorizado para esta finalidade.

Os resultados abaixo descrevem verificações pontuais em portais oficiais. Nenhum mecanismo de proteção foi contornado. A pesquisa funcional lê decisões sob demanda, sem gravar jurisprudência.

| Fonte | Evidência observada | Estado nesta versão |
| --- | --- | --- |
| STJ | O SCON respondeu HTTP 403 com `Cf-Mitigated: challenge`. O [Portal de Dados Abertos do STJ](https://dadosabertos.web.stj.jus.br/) oferece API CKAN e conjuntos mensais para Corte Especial, Seções e Turmas. | `STJAdapter` seleciona até seis arquivos JSON mensais recentes, em memória. A cobertura efetiva consta de cada resposta. |
| Falcão / Justiça do Trabalho | O [TRT9](https://www.trt9.jus.br/portal/pagina.xhtml?pagina=FALCAO&secao=168) descreve o sistema. A página `https://jurisprudencia.jt.jus.br/` respondeu HTTP 403 via CloudFront na tentativa local. | Sem adapter: contrato público de pesquisa não foi validado. |
| TJSP | A [consulta oficial e-SAJ](https://esaj.tjsp.jus.br/cjsg/consultaCompleta.do) respondeu HTTP 200, mas o formulário inclui reCAPTCHA e token de controle. | Sem adapter; não enviar formulário sem verificação exigida pelo portal. |
| TRF1 / CJF | O [TRF1](https://www.trf1.jus.br/trf1/carta-servicos/jurisprudencia) aponta para o portal CJF. A página respondeu HTTP 200 e carrega reCAPTCHA. | Sem adapter nesta etapa. |

O STJ também respondeu com redirecionamento ao início do SCON quando se usou uma URL antiga em `processo.stj.jus.br`; por isso a integração usa o host atualmente apontado pelo próprio portal. A classificação de fontes pode variar conforme rede, sessão e política do tribunal. A UI permite abrir o portal oficial para pesquisa manual, sem transferir dados do caso.

Status do contrato: `SUCCESS_WITH_RESULTS`, `SUCCESS_EMPTY`, `UPSTREAM_UNAVAILABLE`, `UPSTREAM_CHANGED`, `RATE_LIMITED`, `ANTI_AUTOMATION_CHALLENGE`, `INVALID_QUERY`. `SUCCESS_EMPTY` só deve ser emitido depois de uma resposta válida de busca; não significa inexistência de precedentes.

Naquela etapa, a ampliação prevista eram filtros de órgão e período, sujeitos a limites. Essa restrição antiga à persistência foi substituída pela decisão de arquitetura híbrida; TJMT não foi usado como validação naquela missão.

## Investigação direta do SCON — nova missão

Em 2026-09-27, foram feitas cinco requisições GET pequenas, sem parâmetros,
diretamente em `https://scon.stj.jus.br`: `/SCON/`,
`/SCON/jurisprudencia/`, `/SCON/jurisprudencia/totalizaSucessivos.jsp`,
`/SCON/acordaos/` e `/SCON/GetInteiroTeorDoAcordao`. Todas responderam HTTP
403 com o cabeçalho `Cf-Mitigated: challenge`. Nenhuma expôs formulário,
endpoint estruturado ou conteúdo de decisão à requisição HTTP desta máquina.
Os sete testes relevantes de domínio, orquestração e STJ permaneceram passando.

A investigação de protocolo e comportamento do WAF motivou o escalonamento
autorizado de Médio para Alto. Não houve tentativa de resolver ou contornar o
desafio. O SCON permanece temporariamente indisponível para integração
automatizada nesta rede; o caminho funcional do STJ é o portal de dados abertos.

## Integração oficial funcional: dados abertos do STJ

O próprio [portal oficial](https://dadosabertos.web.stj.jus.br/) declara acesso
automatizado pela API CKAN. O [conjunto da Quarta Turma](https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-quarta-turma)
descreve publicações mensais em JSON, sob licença Creative Commons Atribuição.
Na versão inicial, o adapter usava dois GETs públicos sem autenticação, sem cookies fornecidos pelo
cliente e sem sessão prévia:

1. `https://dadosabertos.web.stj.jus.br/api/3/action/package_show?id=espelhos-de-acordaos-quarta-turma` para obter metadados e escolher o JSON mensal mais recente;
2. a URL HTTPS oficial desse recurso, fornecida pelo catálogo, para ler os registros em memória.

O arquivo `20260831.json` tinha 4.493.197 bytes e 1.303 registros no teste de
2026-09-27. A versão inicial impunha limite de 8 MB por recurso, não seguia redirects,
aceitava somente URL do host oficial e mostrava até 20 resultados por consulta. A
busca combina todos os termos normalizados **somente na ementa desse arquivo**.
Não há paginação nem consulta textual do acervo completo por essa API: um
`SUCCESS_EMPTY` significa ausência no arquivo pesquisado, não no STJ inteiro.
O arquivo não é gravado no banco nem mantido como corpus local. Requisições
repetidas baixam novamente o arquivo; mudanças de tamanho ou formato podem
deixar a fonte temporariamente indisponível.

Exemplo real: `responsabilidade civil dano moral` retornou 12 registros pela
API local. O primeiro, ID oficial `1457069`, processo `2991819`, classe
`AGRAVO INTERNO NO AGRAVO EM RECURSO ESPECIAL`, relator `JOÃO OTÁVIO DE NORONHA`,
Quarta Turma, julgamento `2026-08-12`, publicação `2026-08-17`, teve processo,
relator, data e início da ementa conferidos diretamente no
[JSON oficial de origem](https://dadosabertos.web.stj.jus.br/dataset/bab65848-f287-4146-8273-e58faee39ad2/resource/a88156c3-ff2d-4775-9d46-12585465f4e3/download/20260831.json).
O link do resultado abre o **arquivo mensal**, identificado junto com o ID do
registro; não se apresenta como página individual nem como URL da íntegra.
Campos ausentes continuam `null`.

O teste real é separado da suíte normal: defina `NEXO_STJ_LIVE_TEST=1` e execute
`pytest tests/test_stj.py::test_stj_live_official_open_data_two_organs -q`. O Falcão não foi
reinvestigado nesta continuação porque a fonte oficial STJ já ficou funcional.

## Ampliação do STJ por catálogo oficial CKAN

Em 2026-09-27, `package_search?q=espelhos de acórdãos&rows=10` no
[CKAN oficial](https://dadosabertos.web.stj.jus.br/api/3/action/package_search)
respondeu HTTP 200 e listou dez conjuntos `espelhos-de-acordaos-*`: [Corte Especial](https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-corte-especial),
[Primeira](https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-primeira-secao),
[Segunda](https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-segunda-secao)
e [Terceira Seção](https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-terceira-secao),
e [Primeira](https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-primeira-turma),
[Segunda](https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-segunda-turma),
[Terceira](https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-terceira-turma),
[Quarta](https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-quarta-turma),
[Quinta](https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-quinta-turma)
e [Sexta Turma](https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-sexta-turma).
O catálogo também retornou um conjunto de íntegras do Diário da Justiça, **não
selecionado** nesta integração. A presença de um nome no catálogo não prova
cobertura integral da jurisprudência, nem de decisões monocráticas.

Todos os dez conjuntos tinham arquivo JSON `20260831.json` como recurso
mensal mais recente; o catálogo indicava atualização em 08/09/2026 e licença
`cc-by`. Tamanhos declarados: Corte Especial 672.031 bytes; 1ª, 2ª e 3ª
Seções 408.045, 612.995 e 414.979; 1ª a 6ª Turmas 1.753.945, 3.496.275,
2.816.001, 4.493.197, **10.460.958** e 6.545.745 bytes. O arquivo da
Quinta Turma excede o teto padrão de 8 MB e é ignorado com diagnóstico.

`STJResourceCatalog` valida nome do conjunto, HTTPS, host e caminho do
resource oficial, escolhe **somente o JSON mensal mais recente por órgão** e
ordena Quarta Turma, Terceira Turma, Corte Especial, três Seções e demais
Turmas. A ordem coloca primeiro as duas Turmas com resultado civil já
verificado. `STJAdapter` consulta por padrão no máximo **6 recursos**, **8 MB
por recurso**, **20 MB agregados de recursos**, **30 decisões** e **45 s
globais**; o próprio catálogo fica limitado a 1 MB. Os parâmetros são
configuráveis na construção do adapter, inclusive `organs` para selecionar
órgãos. O catálogo solicita apenas as dez primeiras entradas ordenadas pelo
CKAN; se a ordenação oficial mudar, algum conjunto pode não aparecer nesta
execução. A janela temporal padrão é **somente a publicação mensal mais recente**
de cada conjunto selecionado; não há busca em meses históricos nem filtro
temporal público. A seleção depende dos tamanhos declarados e os bytes
efetivos são rechecados no streaming. O corpo é pesquisado em memória por
todos os termos normalizados da ementa e descartado depois da resposta.

ID oficial do registro é a chave primária de deduplicação. Sem ID, a chave
conservadora combina processo, órgão, data da decisão e ementa. Arquivos
ilegíveis, acima do teto ou indisponíveis não derrubam recursos válidos: a
mensagem de cobertura lista órgãos e meses efetivamente processados,
quantidade de recursos, bytes, tempo e exclusões. `SUCCESS_EMPTY` só ocorre
após pelo menos um arquivo válido. A URL de cada decisão é a do **arquivo
mensal oficial**, junto ao ID do registro; `full_text_url` permanece nulo,
pois o espelho não forneceu permalink individual ou íntegra verificada.

Verificação real pontual: o [JSON da Terceira Turma de agosto de 2026](https://dadosabertos.web.stj.jus.br/dataset/74a99dea-a197-4d73-a169-d8c8f8f0b175/resource/fef2eb32-c4b6-4c6c-951d-cdc4ed84e01d/download/20260831.json)
respondeu HTTP 200, 2.816.001 bytes, 967 registros; nove ementas continham
todos os termos `responsabilidade civil dano moral`. Uma delas é ID
`1460095`, processo `2230535`, classe `RECURSO ESPECIAL`, relator
`MOURA RIBEIRO`, órgão `TERCEIRA TURMA`, julgamento `20260812`,
publicação `17/08/2026`. A amostra correspondente da Quarta Turma, ID
`1457069`, está documentada acima. Ambos são verificáveis pelos arquivos
oficiais, mas essa medição direta **não** comprova que a execução federada
com seis recursos conclua em todas as redes. Os arquivos atuais apresentaram
caracteres de substituição em parte do texto da fonte; o adapter não os
"corrige" por adivinhação.

A primeira execução opt-in da nova versão encontrou `ReadTimeout` no
catálogo após 20 s; duas consultas pontuais de `package_show` também
terminaram em 30 s. A análise da resposta inicial identificou um 11º
conjunto não usado, com milhares de metadados de recursos. Reduzir `rows`
de 100 para 10 fez o CKAN retornar os dez conjuntos de espelhos em **417.044
bytes e 5,5 s**, frente aos 2.218.366 bytes da consulta anterior.
A medição direta do JSON da Terceira Turma levou aproximadamente 10 s.
Depois desse ajuste, o teste real opt-in de dois órgãos passou em **31,7 s**.
O smoke da API local `POST /v1/search` com a configuração padrão respondeu
HTTP 200, `SUCCESS_WITH_RESULTS`, **21 decisões** de duas Turmas,
**6/6 arquivos selecionados consultados**, **9.834.292 bytes** transferidos
(catálogo incluído) e **27,2 s**. Os seis arquivos eram os de agosto/2026 da
Quarta e Terceira Turmas, Corte Especial e três Seções. Os outros quatro
conjuntos ficaram fora da execução por teto de seis recursos ou pelo limite
de tamanho da Quinta Turma. O resultado da API incluiu as duas amostras
oficiais acima. `/v1/capabilities` respondeu HTTP 200 e expôs a cobertura
limitada; o frontend mostra órgão, ID, proveniência e mensagem parcial.
Essas medições são pontuais, não garantia de latência ou completude futura.

As referências recuperadas `stj-master` e `stfstj-master` continham
rotas históricas do SCON, POST, sessão e paginação; `juscraper-main` não
trouxe um cliente atual de jurisprudência do STJ. Os ZIPs com sufixos
`(1)`/`(2)` citados na missão não estavam presentes; foram usadas apenas
as cópias já extraídas dos ZIPs equivalentes, sem executar código externo.
As pistas de SCON não foram incorporadas porque o acesso atual exige desafio
Cloudflare. Nenhum código de terceiro foi copiado.

## STJ — filtros jurídicos e Resource Planner

Na branch `feat/stj-search-planner`, `STJResourcePlanner` passou a receber
somente filtros, metadados oficiais e limites. Ele não faz HTTP, parsing de
ementa nem persistência. `STJResourceCatalog` preserva os JSONs mensais
elegíveis do catálogo CKAN; o planner devolve a ordem, os recursos selecionados
e os motivos de exclusão. O catálogo oficial observado continua listando dez
conjuntos de espelhos, mas os órgãos oferecidos pela UI vêm de
`GET /v1/stj/court-bodies`, consultado no catálogo atual, e não de uma
afirmação fixa de disponibilidade. Um órgão selecionado pode não ter arquivo
elegível no período ou dentro dos tetos; nesse caso a cobertura registra
`NO_ELIGIBLE_RESOURCE`.

`POST /v1/search` mantém `query` e `sources` e aceita o objeto opcional
`stj` com `date_from`, `date_to`, `court_bodies`,
`max_resources`, `max_total_bytes` e `global_timeout`. Nomes seguem
a convenção `snake_case` existente. Omissão de `stj` preserva o
comportamento anterior: **somente o mês de arquivo mais recente**.
`max_resources`, bytes e timeout solicitados não podem aumentar os
tetos do servidor. O teto por arquivo continua 8 MB; `max_months=3`;
o total padrão permanece 20 MB, 30 resultados e 45 s globais. Datas
impossíveis, ordem invertida e nomes de órgãos não reconhecidos produzem
`INVALID_QUERY` no status do STJ antes de qualquer acesso externo. O
TRF4 ignora os filtros específicos do STJ.

O intervalo é aplicado em dois níveis distintos. Para planejar downloads,
o nome `AAAAMMDD.json` identifica o **mês da publicação do arquivo**, sem
ser tratado como data de julgamento. Em pesquisa com período explícito, o
planner considera os meses solicitados e, se houver, o **mês seguinte**
como candidato limitado para publicação tardia. Seleciona até três meses de
recursos, distribui inicialmente vagas entre meses e depois preenche vagas
com recursos mais recentes dos órgãos selecionados, respeitando bytes e
quantidade. Na leitura dos registros, o filtro final usa
`dataDecisao` quando válida; se ausente ou inválida, usa
`dataPublicacao`. Registros textualmente coincidentes sem nenhuma
dessas datas válidas são omitidos de consultas datadas e contados em
`undated_matches`. Sem período, nenhuma data jurídica é usada para
excluir registros. A diferença entre publicação do arquivo e julgamento
impede afirmar cobertura histórica completa, mesmo com um mês posterior.

O status da fonte inclui `coverage` com órgãos solicitados, presentes no
catálogo e consultados, intervalo e meses efetivos, recursos planejados e
processados, motivos e contagens de exclusão, bytes e segundos. A UI mostra
uma mensagem compacta de **pesquisa parcial** com órgãos e meses
efetivamente consultados; não afirma pesquisa completa do STJ. Quando não
há arquivo elegível, o status é `NO_COVERAGE`, distinto de
`SUCCESS_EMPTY` após leitura válida.

O catálogo de setembro/2026 confirmou lacunas e tamanhos desiguais:
`20260630.json` da Quarta e Terceira Turmas excedia 8 MB, e a
Segunda Turma não listava arquivo de junho. Nenhum desses arquivos foi
baixado para vencer o limite. O teste real limitado com
`responsabilidade civil dano moral` observou:

| Cenário | Planejados/processados | Bytes transferidos¹ | Tempo | Resultados | Meses efetivos |
| --- | ---: | ---: | ---: | ---: | --- |
| A · Quarta Turma, agosto | 1/1 | 4.910.241 | 5,98 s | 12 | 202608 |
| B · Terceira + Quarta, agosto | 2/2 | 7.726.242 | 2,61 s | 21 | 202608 |
| C · todos, agosto | 6/6 | 9.834.292 | 4,53 s | 21 | 202608 |
| D · Quarta, junho a agosto | 2/2 | 8.912.396 | 3,86 s | 30 | 202608, 202607 |
| E · todos, junho a agosto | 6/3 | 11.728.397 | 3,68 s | 30 | 202608, 202607 |

¹ Inclui metadados do catálogo. No cenário E, `max_results=30`
interrompeu a leitura após três recursos; junho foi planejado, mas não
processado. Descartes de metadados históricos fora do período não
correspondem a downloads. Os tempos desta rodada ficaram abaixo da meta
preferencial de 15 s, mas a execução anterior de seis arquivos levou
**27,2 s**; rede, cache e disponibilidade do CKAN variam. A meta não é
garantia.

O teste opt-in `NEXO_STJ_PLANNER_LIVE_TEST=1` cobriu os cinco cenários
e também a Terceira Turma isolada, confirmando o ID `1460095` no
[JSON oficial](https://dadosabertos.web.stj.jus.br/dataset/74a99dea-a197-4d73-a169-d8c8f8f0b175/resource/fef2eb32-c4b6-4c6c-951d-cdc4ed84e01d/download/20260831.json).
Uma requisição real federada de `POST /v1/search` retornou HTTP 200,
`SUCCESS_WITH_RESULTS` para STJ e TRF4, com 21 e 30 decisões
respectivamente. Os filtros STJ não alteraram o TRF4. Typecheck e build
confirmaram o frontend; a validação visual/E2E por Browser Use foi
bloqueada pela política de URL da ferramenta ao retomar a guia local.
Não foi tentada outra superfície de navegador para contornar o bloqueio.

## Falcão — investigação inicial da nova missão

Em 2026-09-27, a branch `feat/falcao-adapter` foi criada a partir do commit
`2d81898`, com working tree inicialmente limpa. Ruff e a suíte relevante
passaram: 14 testes, 1 teste real opt-in ignorado.

A [Resolução 401/CSJT](https://juslaboris.tst.jus.br/handle/20.500.12178/242856)
define o Falcão como repositório oficial da jurisprudência de primeiro e
segundo graus. O [TRT9](https://www.trt9.jus.br/portal/pagina.xhtml?pagina=FALCAO&secao=168)
indica `https://jurisprudencia.jt.jus.br/` como acesso oficial e descreve
sentenças, acórdãos, decisões de admissibilidade de recurso de revista,
decisões monocráticas e precedentes como tipos exibidos no portal. O
[CNJ](https://www.cnj.jus.br/conheca-o-falcao-o-repositorio-oficial-de-jurisprudencia-da-justica-do-trabalho/)
também relata documentos do TST no sistema, mas essa cobertura e suas coleções
ainda não foram confirmadas empiricamente nesta missão.

Uma requisição GET direta e pequena a
`https://jurisprudencia.jt.jus.br/jurisprudencia-nacional/home` retornou HTTP
403, `Server: CloudFront`, `X-Cache: Error from cloudfront`, com corpo de erro
genérico de 919 bytes. A mesma rota retornou 403 no leitor web. A pesquisa de
documentação oficial encontrou o manual de uso do portal, mas não confirmou
uma API pública documentada para busca automatizada. Não houve tentativa de
reproduzir desafio, alterar identidade, obter cookies por intervenção humana
ou repetir chamadas 403. Contrato de busca, coleções e resultados reais seguem
não validados; nenhum `FalcaoAdapter` foi criado nesta etapa.

## Falcão — conclusão da investigação de integração

Em 2026-09-27, o navegador comum abriu o [portal oficial](https://jurisprudencia.jt.jus.br/jurisprudencia-nacional/home), versão 2.15.3, sem login. A pesquisa `horas extras intervalo intrajornada` exibiu resultados reais. Na coleção **Acórdãos**, o primeiro card mostrou TRT16, classe ROT, processo `0016621-73.2019.5.16.0022`, relatoria de Marcia Andrea Farias da Silva, 1ª Turma, juntado em 11/06/2021. A ementa aborda horas extras e intervalo intrajornada. O link de pesquisa por número gerado pelo próprio portal abriu o mesmo processo em uma nova aba: [processo no Falcão](https://jurisprudencia.jt.jus.br/jurisprudencia-nacional/pesquisa/numero/0016621-73.2019.5.16.0022?abaSelecionada=acordaos). Esse acesso comprova a consulta **humana pelo navegador**, não um contrato HTTP consumível pelo backend.

| Coleção do portal | Validação visual pontual | Estado de integração automatizada |
| --- | --- | --- |
| `acordaos` | Card e ementa reais do TRT16 acima. | Indisponível nesta rede. |
| `sentencas` | Sentença ATOrd `0001131-94.2019.5.22.0005`, TRT22, 5ª Vara do Trabalho de Teresina. | Indisponível nesta rede. |
| `decisoesmonocraticas` | Decisão AP `0000862-91.2015.5.22.0103`, TRT22. | Indisponível nesta rede. |
| `recursorevista` | Decisão de admissibilidade ROT `0000795-35.2015.5.22.0004`, TRT22. | Indisponível nesta rede. |
| `precedentes` | IRR 85 do TST, com link oficial ao Pangea BNP; a lista também exibiu precedentes do TRT15 e TRT18. | Indisponível nesta rede. |

Assim, os cinco tipos ficaram **parcialmente validados** no navegador. A amostra identifica TRT16, TRT22, TRT15, TRT18 e TST em tipos distintos; não demonstra completude nacional, atualização uniforme, todos os TRTs nem que acórdãos do TST estejam cobertos. A [Resolução 401/CSJT](https://juslaboris.tst.jus.br/handle/20.500.12178/242856) define o repositório oficial para primeiro e segundo graus; a presença visual de precedentes do TST não amplia, por si, o alcance normativo dessa resolução.

As requisições HTTP diretas feitas nesta máquina foram pontuais e distintas: GET da rota `/jurisprudencia-nacional/home`, GET com intervalo de bytes do arquivo estático `/jurisprudencia-nacional/main.54baa52c3b68d209.js` observado no console do navegador e GET da URL de processo gerada pelo portal acima. Todas responderam **HTTP 403**, `Server: CloudFront`, `X-Cache: Error from cloudfront`, com página genérica de erro de 919 bytes. A rota inicial não foi repetida cegamente. O bloqueio também impediu ler o JavaScript estático pelo cliente HTTP. A interface de inspeção disponível no navegador permitiu observar a página e o console, mas não expôs os requests de rede de pesquisa; portanto método, payload, parâmetros, paginação, endpoint JSON, `sessionId`, cookies e headers funcionais **não foram confirmados**. Não se presumiu que um endpoint interno, caso exista, seja uma API pública autorizada.

As páginas oficiais consultadas do CSJT, TST e [TRT9](https://www.trt9.jus.br/portal/pagina.xhtml?pagina=FALCAO&secao=168) descrevem o repositório e o uso interativo; a investigação **não encontrou documentação oficial de API pública de pesquisa do Falcão**. Esta é uma ausência de evidência na pesquisa realizada, não uma afirmação de inexistência absoluta. Referências de terceiros a uma possível API do banco de jurisprudência não oferecem contrato oficial verificável para o Falcão nacional.

**FAILURE TÉCNICA DA INTEGRAÇÃO:** a pesquisa visual é funcional, mas não foi validado um fluxo HTTP público, legítimo e executável pelo backend para recuperar resultados. Nenhum desafio ou proteção foi contornado, nenhum cookie de bypass foi reutilizado e nenhum `FalcaoAdapter` foi implementado. A próxima fonte prioritária para **investigação**, sem implementação nesta missão, é o TRF4: o [tribunal informa](https://www.trf4.jus.br/trf4/controlador.php?acao=noticia_visualizar&id_noticia=28787) acesso público à pesquisa de jurisprudência pelo eproc. É preciso verificar separadamente se há contrato de consumo automatizado permitido; a notícia não o comprova.

## TRF4 — pesquisa pública de jurisprudência do eproc

Em 2026-09-27, a [página oficial do TRF4](https://www.trf4.jus.br/trf4/controlador.php?acao=pagina_visualizar&id_pagina=3938) apontou para a [pesquisa pública no eproc](https://eproc-jur.trf4.jus.br/eproc2trf4/externo_controlador.php?acao=jurisprudencia@jurisprudencia/pesquisar). O formulário público respondeu HTTP 200, sem CAPTCHA, e declarou `method="post"` e a ação `externo_controlador.php?acao=jurisprudencia@jurisprudencia/listar_resultados`. Uma sessão pública recebeu o cookie normal `PHPSESSID`. O adapter faz GET do formulário e, na mesma sessão, POST `application/x-www-form-urlencoded` com `txtPesquisa` (texto do usuário), `selOrigem[]=1` (TRF4), `selTipoDocumento[]=1` (acórdão), `rdoCampo=E` (ementa) e `chkAgruparResultados=on`. Não usa credencial, token privado, bypass ou headers de mascaramento.

O POST respondeu HTTP 200 com HTML estruturado em `.resultadoItem`, 10 cards na primeira página. A consulta `responsabilidade civil dano moral` retornou milhares de resultados indicados pelo portal; o adapter lê **somente a primeira página** e entrega no máximo 10. Não há paginação adicional implementada. O HTML do portal é o contrato observado, sujeito a mudanças; não foi encontrada API oficial documentada para esta busca. O link de cada card aponta para uma consulta processual oficial, não diretamente para o inteiro teor da decisão. `full_text_url` e `official_identifier` permanecem `null` quando não fornecidos. O número do processo, a ementa e os demais campos vêm do próprio card, sem inferências. O adapter rejeita links que não pertençam ao caminho esperado do host oficial e não persiste resultados.

Exemplo real conferido na resposta oficial: acórdão do processo `5003500-54.2022.4.04.7118/TRF4`, classe `AC - Apelação Cível`, 4ª Turma, relator Sérgio Renato Tejada Garcia, julgamento e publicação em 23/09/2026. A ementa começa com matéria de direito civil e do consumidor, sistema financeiro de habitação e atraso na entrega de imóvel. O [link processual fornecido pelo card](http://www.trf4.jus.br/trf4/processos/acompanhamento/resultado_pesquisa.php?selForma=NU&selOrigem=TRF&txtValor=50035005420224047118) redirecionou para HTTPS em domínio oficial do TRF4, mas a página final não exibiu o processo ao cliente HTTP; a verificação de conteúdo se baseia no card da pesquisa de jurisprudência, não no redirecionamento processual. Em outra execução, a ordem dos cards mudou; não há promessa de estabilidade da posição do resultado.

Uma consulta observada fez 2 requests, transferindo aproximadamente 73 KB do formulário e 467 KB de resultados, em cerca de 3–4 segundos nesta rede. Timeout de 20 segundos por request e limite de 1 MB por resposta. HTTP 4xx não recebe retry; 429, desafio, indisponibilidade e formato inesperado produzem status explícito. O teste real é opt-in: em PowerShell, defina `$env:NEXO_TRF4_LIVE_TEST='1'` e execute `.\.venv\Scripts\python.exe -m pytest tests/test_trf4.py::test_trf4_live_official_jurisprudence -q`. A amostra confirma somente acórdãos do TRF4, não TRU4, turmas recursais, primeiro grau ou cobertura completa. A investigação parou no primeiro TRF funcional; TRF3, TRF1, TRF5, TRF2 e TRF6 não foram testados nesta missão.

## Repositórios de referência recebidos

Em 2026-09-27, oito ZIPs de `research/reference-repos/` foram inventariados e extraídos **somente** em `research/reference-repos/extracted/`. Todos os caminhos internos foram verificados contra travessia e caminhos absolutos; um link simbólico (`juscraper-main/AGENTS.md`) foi ignorado. Nenhum script ou dependência externa foi executado. O material é pesquisa técnica local, fora do Git, e não constitui contrato oficial.

| ZIP (pasta extraída) | Linguagem, estrutura e finalidade | Licença identificada |
| --- | --- | --- |
| `abjutils-master.zip` (`abjutils-master`) | R; `R/`, `man/`, `tests/`; utilidades de jurimetria. | MIT (`DESCRIPTION`, `LICENSE`). |
| `juscraper-app-main.zip` (`juscraper-app-main`) | Python, React/TypeScript e Cloudflare Worker; `src/`, `web/`, `proxy/`, `tests/`; interface de consulta que usa juscraper e DataJud. | Não encontrada; reutilização de código não autorizada. |
| `juscraper-main.zip` (`juscraper-main`) | Python; `src/juscraper/courts/`, `aggregators/`, `tests/`; consultas judiciais e DataJud. | MIT (`LICENSE`). |
| `Pesquisa-de-Jurisprudencia-master.zip` (`Pesquisa-de-Jurisprudencia-master`) | JavaScript; extensão Chrome com scraper TJSP e exportação CSV. | GPL-3.0; nenhum código copiado. |
| `stf-master.zip` (`stf-master`) | R; `R/`, `man/`, testes; coleta de decisões e dados do STF. | MIT (`DESCRIPTION`, `LICENSE`). |
| `stfstj-master.zip` (`stfstj-master`) | R; `R/`, `man/`; coleta antiga de STF e STJ. | `DESCRIPTION` declara MIT, mas `LICENSE.md` conserva atribuição modelo não preenchida; titularidade incerta. |
| `stj-master.zip` (`stj-master`) | R; `R/`, `man/`; coleta de julgados e metadados do STJ. | MIT (`DESCRIPTION`, `LICENSE`). |
| `trf1-master.zip` (`trf1-master`) | R; `R/`, `man/`, `data-raw/`; coleta de decisões do TRF1/CJF. | MIT (`DESCRIPTION`, `LICENSE`). |

### Pistas da leitura estática

- **TRF1:** `trf1-master/R/baixar_cjsg_trf1.R` descreve GET do antigo portal `www2.cjf.jus.br/jurisprudencia/trf1/`, POST JSF em `index.xhtml`, `javax.faces.ViewState`, filtro `TRF1` e paginação por `formulario:tabelaDocumentos_first` em lotes de 50. Registro histórico de terceiro, **não** contrato atual validado. A verificação oficial acima encontrou reCAPTCHA no portal CJF; não foi tentado enviar a pesquisa nem contornar a proteção.
- **TRF1, TRF3, TRF5, TRF6:** `juscraper-main/src/juscraper/courts/trf*/` contém clientes de **consulta processual de primeiro grau**, não pesquisa de jurisprudência. Não foi localizado cliente TRF2 ou TRF4. O TRF3 menciona ajuste de headers para Akamai; o TRF6 resolve CAPTCHA automaticamente. Essas técnicas não são utilizáveis no Nexo. A alegação do cliente TRF5 de que o reCAPTCHA não é aplicado também não foi validada oficialmente e não autoriza ignorá-lo.
- **TRF4:** os pacotes não acrescentam contrato de jurisprudência. O formulário e a resposta reais do eproc, observados diretamente no domínio oficial e descritos acima, continuam sendo a evidência prioritária. A sessão `PHPSESSID` é fornecida normalmente pelo portal; o adapter lê só a primeira página e não usa código dos pacotes.
- **STJ:** `stj-master/R/stj_baixar_cjsg.R` e `stfstj-master/R/stj_opinion_metadata.R` descrevem sessões, `Referer`, POST em `SCON/pesquisar.jsp` e paginação antiga. Os GETs oficiais atuais do SCON responderam com desafio Cloudflare; esses exemplos não justificam repetição nem contorno. Os dados abertos oficiais seguem como integração funcional e parcial.
- **STF:** `stf-master/R/stf_download_cjsg.R` referencia `jurisprudencia.stf.jus.br/api/search/search` com headers e cookies; `stfstj-master` referencia páginas ASP antigas. O pacote Python contém tratamento de token AWS WAF. Nenhum contrato foi validado como API pública oficial nesta análise; não se adotam tokens, cookies ou métodos para vencer o WAF.
- **TJSP:** a extensão GPL referencia POST `esaj.tjsp.jus.br/cjsg/resultadoCompleta.do`, `dados.buscaInteiroTeor`, `tipoDecisaoSelecionados=A`, sessão do navegador e GET `trocaDePagina.do`; `juscraper-main` traz variantes de payload e `conversationId`. São pistas de terceiros. O formulário oficial observado nesta missão contém reCAPTCHA e token de controle; nenhuma dessas rotas foi implementada.
- **DataJud:** `juscraper-main/src/juscraper/aggregators/datajud/` referencia a API Pública do CNJ com POST `/{alias}/_search`, header `Authorization: APIKey` e paginação `search_after`. São pistas para consultas **processuais**, não para ementas ou precedentes. Nenhuma chave do pacote foi incorporada.

**Decisão da missão federal:** manter o `TRF4Adapter` como primeiro CourtAdapter funcional da Justiça Federal. Ele já retornou acórdão real, normalizado e ligado a domínio oficial, com testes de adapter, orquestração, API e frontend nesta branch. O material recebido não trouxe fonte federal de jurisprudência mais forte que essa validação direta. Nenhum segundo adapter foi criado a partir de código externo. Qualquer uso futuro dos endpoints acima exige nova verificação no serviço oficial atual, inclusive método, parâmetros, sessão, paginação e política de acesso.

## TRF4 — link de inteiro teor e paginação limitada

Na revisão de 2026-09-27, o HTML oficial de cada card mostrou um `id` de resultado e uma ação `a.inteiroTeor[data-link]`. O JavaScript servido pelo próprio eproc (`modulos/jurisprudencia/js/jurisprudencia.js?9.23.0-3.0.8`) abre essa URL em nova aba. O link contém `acao=jurisprudencia@jurisprudencia/download_inteiro_teor` e `id_jurisprudencia` igual ao ID do card; o adapter usa apenas o link fornecido, sem construí-lo por tentativa. O campo `official_identifier` recebe o ID do card. `official_url` e `full_text_url` apontam para o mesmo inteiro teor quando o link está presente e pertence ao domínio/caminho oficiais; sem o link, ambos são `null`. `process_url` contém separadamente a consulta processual do card, rotulada na UI como “Consultar processo”.

Para o processo `5003500-54.2022.4.04.7118`, o card forneceu o ID `41790193957439244465465416968`. O [inteiro teor oficial](https://eproc-jur.trf4.jus.br/eproc2trf4/externo_controlador.php?acao=jurisprudencia@jurisprudencia/download_inteiro_teor&id_jurisprudencia=41790193957439244465465416968&termosPesquisados=Y2l2aWx8cmVzcG9uc2FiaWxpZGFkZXxkYW5vfG1vcmFs) respondeu HTTP 200 em cliente sem sessão prévia (HTML, cerca de 174 KB). O conteúdo identifica o processo, Sérgio Renato Tejada Garcia, a 4ª Turma, 23/09/2026 e a ementa do card. Há outros relatores mencionados no histórico do processo dentro do inteiro teor; a correspondência foi verificada na parte da decisão, não por ocorrência isolada de nome. A URL processual continua sendo a do card, sem promessa de abrir decisão específica.

A paginação foi confirmada no mesmo JavaScript oficial: o botão “próxima página” incrementa `hdnPaginaAtual`, serializa `#frmJurisprudenciaResultado` e faz POST para o valor de `hdnUrlPaginar`, `externo_controlador.php?acao=jurisprudencia@jurisprudencia/ajax_paginar_resultado`, na sessão pública. Um POST para a página 2 respondeu HTTP 200 com 10 cards e `hdnPaginaAtual=2`. O adapter aceita apenas essa rota observada, atualiza o estado devolvido pelo portal e para ao atingir o número de páginas/resultados configurado, não haver próxima página, repetir IDs, ocorrer erro do upstream ou exceder o timeout global. O padrão é **3 páginas e 30 resultados**, com teto rígido igual ao padrão; timeout de 20 s por request, 45 s global e 1 MB por resposta. IDs do card deduplicam resultados; se faltarem, usa-se a composição conservadora processo, órgão, data de julgamento e ementa. Não se faz paginação visual nem se afirma cobertura completa do TRF4.

Medição pontual nesta rede para `responsabilidade civil dano moral`: 1 página, 2 requests, 10 resultados únicos, cerca de **1,28 s**; 3 páginas, 4 requests, 30 resultados únicos, cerca de **1,94 s**. A API local `/v1/search` retornou HTTP 200, `SUCCESS_WITH_RESULTS`, 30 resultados, ID, `full_text_url` e `process_url` distintos. O teste real opt-in também confirmou segunda página, IDs sem duplicação e resposta HTTP 200 do inteiro teor do primeiro resultado. Tempos e ordem de resultados são observações desta rede e podem variar. O HTML e o endpoint AJAX não são API documentada com garantia de estabilidade; alteração de estrutura válida em HTTP 200 resulta em `UPSTREAM_CHANGED`, não em falso resultado vazio.

## STJ — PDF derivado de informações da decisão

O JSON mensal dos Dados Abertos do STJ continua sendo a fonte de proveniência, acessível na ação secundária **Ver fonte oficial ↗**. A ação principal **Baixar PDF com informações da decisão** produz, sob demanda, um documento do Nexo, não emitido pelo STJ, sem pretensão de cópia oficial ou inteiro teor. O PDF contém o aviso explícito exigido, ID, dados de identificação e julgamento, ementa, decisão e campos complementares somente quando fornecidos pelo registro. Não há DOCX.

O adapter conserva campos adicionais apenas para os resultados que passaram pelos filtros, em um registro efêmero do processo do backend. O token opaco da resposta de busca permite `GET /v1/decisions/{export_id}/pdf`; o endpoint não recebe texto, URL, caminho ou nome de arquivo. TTL: 20 minutos; limites: 100 snapshots, 100 mil caracteres por item e 2 milhões de caracteres agregados. Resultados que excedam o teto não recebem exportação. O PDF é produzido em memória com ReportLab (licença BSD), sem gravar jurisprudência ou PDF no banco, sem cache em disco. Reinício do processo e execução com múltiplos workers podem invalidar um token; nova pesquisa o renova. O nome segue `STJ_{classe}_{processo}_{id}.pdf`, com caracteres sanitizados. A fonte oficial pode fazer o navegador baixar o JSON; esse é o comportamento esperado para a ação de proveniência.

O teste real opt-in pesquisou a Terceira Turma em agosto de 2026 e exportou o ID oficial `1460095`, processo `2230535`, classe `REsp`, relator Moura Ribeiro. O arquivo oficial usado foi [20260831.json](https://dadosabertos.web.stj.jus.br/dataset/74a99dea-a197-4d73-a169-d8c8f8f0b175/resource/fef2eb32-c4b6-4c6c-951d-cdc4ed84e01d/download/20260831.json). O PDF extraído programaticamente continha identificadores, órgão, relator, aviso e URL; a versão renderizada localmente tinha duas páginas A4 legíveis. Esse teste valida uma amostra, não amplia a cobertura parcial da busca STJ.

## TJSP — acórdãos de segundo grau no eproc

Em 2026-09-27, a [página oficial de jurisprudência do TJSP](https://www.tjsp.jus.br/jurisprudencia) apontava para e-SAJ e para a [pesquisa de jurisprudência do eproc](https://eproc1g.tjsp.jus.br/eproc/externo_controlador.php?acao=jurisprudencia@jurisprudencia/pesquisar). O e-SAJ continuava com reCAPTCHA e controle de sessão; não foi usado. A pesquisa pública do eproc abriu sem login nem desafio. Classificação **B — OFICIAL_HTML**: o formulário e os resultados são HTML público, sem API documentada ou garantia de estabilidade encontrada nesta investigação. O uso do eproc cobre o acervo ali exposto, **não todo o histórico do TJSP no e-SAJ**. As referências históricas da extensão GPL-3.0 e dos pacotes Python serviram apenas de pista para o e-SAJ; nenhum código ou fluxo protegido foi copiado.

Contrato observado diretamente no domínio oficial: GET da URL do formulário acima respondeu HTTP 200, `text/html; charset=iso-8859-1`, com `frmJurisprudenciaPesquisa` e `txtPesquisa`. O portal criou um `PHPSESSID` público normal. O POST `application/x-www-form-urlencoded` na mesma sessão vai para `externo_controlador.php?acao=jurisprudencia@jurisprudencia/listar_resultados`, com `txtPesquisa`, `selOrigem[]=5` (Segundo Grau), `selTipoDocumento[]=1` (Acórdão), `rdoCampo=E` (Ementa) e `chkAgruparResultados=on`. Nenhum header especial, credencial, token ou cookie de intervenção humana foi necessário. Um cliente HTTP comum obteve resultados **sem JavaScript**.

O retorno HTTP 200 é HTML com `#bodyResultados .resultadoItem`, campos `.resLabel`/`.resValue`, ID no card, link `a.inteiroTeor[data-link]` e link processual `a.numero-processo`. A consulta `responsabilidade civil dano moral` retornou 10 cards na primeira página; o portal indicou 2.343 documentos. A consulta de controle `prescrição contrato bancário` também retornou 10 cards, de universo indicado de 177, com processo diferente. Esses totais são observações pontuais do portal, não dados coletados integralmente. O primeiro resultado da consulta de controle foi o processo `4003564-36.2025.8.26.0100/TJSP`, classe ApCiv, 1ª Turma do Núcleo 4.0 em Segundo Grau, relatora Valeria Longobardi, ID `611790249660460758142535571840`. O [inteiro teor fornecido pelo card](https://eproc1g.tjsp.jus.br/eproc/externo_controlador.php?acao=jurisprudencia@jurisprudencia/download_inteiro_teor&id_jurisprudencia=611790249660460758142535571840&termosPesquisados=cHJlc2NyaWNhb3xjb250cmF0b3xiYW5jYXJpbw==) respondeu HTTP 200 em sessão nova e incluiu o número do processo. Trata-se de **HTML de inteiro teor**, não PDF. O link `eproc2g-consulta.tjsp.jus.br` é de **consulta processual** e ocupa `processUrl`, não `fullTextUrl`. As datas são reproduzidas do card sem inferência; a ordem e os registros podem mudar.

O formulário de resultados contém `hdnUrlPaginar=externo_controlador.php?acao=jurisprudencia@jurisprudencia/ajax_paginar_resultado`, `hdnPaginaAtual`, `hdnTotalPaginas` e `hdnTotalResultado`. O POST do formulário serializado com `hdnPaginaAtual=2` respondeu HTTP 200, 10 novos cards e confirmação de página 2. O adapter só aceita a rota observada, mantém a sessão pública, valida a origem dos links e deduplica pelo ID. Limites rígidos: até **3 páginas, 30 resultados**, 20 s por request, 45 s globais, 1 MB por resposta, no máximo duas fontes simultâneas pelo orquestrador. Sem retry em 429 ou desafio. `SUCCESS_EMPTY` exige indicação explícita de zero documentos; HTML 200 sem estrutura esperada produz `UPSTREAM_CHANGED`. HTTP 429 produz `RATE_LIMITED`; desafio identificado produz `ANTI_AUTOMATION_CHALLENGE`. O teste real opt-in usa `NEXO_TJSP_LIVE_TEST=1` e não depende de resultado temporal específico.

`TJSPAdapter` normaliza número, classe, órgão, relator, datas de julgamento/publicação, ementa, tipo Acórdão, ID e URLs oficiais do card em `CourtDecision`, com `source=TJSP` e `official=true`. Campos ausentes permanecem nulos. A API admite TJSP isolado ou em federação com STJ e TRF4; falha de uma fonte é isolada. A UI mostra cobertura parcial, status por fonte, ementa, metadados separados, inteiro teor oficial quando presente e consulta processual em ação distinta. Não há exportação PDF derivada para TJSP, persistência de resultados, scraping massivo ou promessa de cobertura integral. Mudanças no HTML ou na política de acesso do tribunal podem interromper a integração; o status deve sinalizar a interrupção, sem tentar contornar proteção.

Na amostra de 2026-09-28, alguns cards oficiais exibiram datas de julgamento posteriores ao dia da consulta (30/09 a 02/10/2026), embora a data de publicação fosse anterior. O adapter preserva esses campos como vieram do portal, sem corrigi-los ou inferir cronologia. Para uso jurídico, confira a data no inteiro teor e na fonte oficial antes de citá-la.
