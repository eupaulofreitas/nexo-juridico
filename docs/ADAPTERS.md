# Fontes jurisprudenciais — verificação em 2026-09-27

Os resultados abaixo descrevem verificações pontuais em portais oficiais. Nenhum mecanismo de proteção foi contornado. A pesquisa funcional lê decisões sob demanda, sem gravar jurisprudência.

| Fonte | Evidência observada | Estado nesta versão |
| --- | --- | --- |
| STJ | O SCON respondeu HTTP 403 com `Cf-Mitigated: challenge`. O [Portal de Dados Abertos do STJ](https://dadosabertos.web.stj.jus.br/) oferece acesso automatizado pela API CKAN e publica [espelhos de acórdãos da Quarta Turma](https://dadosabertos.web.stj.jus.br/dataset/espelhos-de-acordaos-quarta-turma). | `STJAdapter` consulta apenas o arquivo JSON mensal mais recente desse conjunto, em memória. A cobertura é parcial e explícita. |
| Falcão / Justiça do Trabalho | O [TRT9](https://www.trt9.jus.br/portal/pagina.xhtml?pagina=FALCAO&secao=168) descreve o sistema. A página `https://jurisprudencia.jt.jus.br/` respondeu HTTP 403 via CloudFront na tentativa local. | Sem adapter: contrato público de pesquisa não foi validado. |
| TJSP | A [consulta oficial e-SAJ](https://esaj.tjsp.jus.br/cjsg/consultaCompleta.do) respondeu HTTP 200, mas o formulário inclui reCAPTCHA e token de controle. | Sem adapter; não enviar formulário sem verificação exigida pelo portal. |
| TRF1 / CJF | O [TRF1](https://www.trf1.jus.br/trf1/carta-servicos/jurisprudencia) aponta para o portal CJF. A página respondeu HTTP 200 e carrega reCAPTCHA. | Sem adapter nesta etapa. |

O STJ também respondeu com redirecionamento ao início do SCON quando se usou uma URL antiga em `processo.stj.jus.br`; por isso a integração usa o host atualmente apontado pelo próprio portal. A classificação de fontes pode variar conforme rede, sessão e política do tribunal. A UI permite abrir o portal oficial para pesquisa manual, sem transferir dados do caso.

Status do contrato: `SUCCESS_WITH_RESULTS`, `SUCCESS_EMPTY`, `UPSTREAM_UNAVAILABLE`, `UPSTREAM_CHANGED`, `RATE_LIMITED`, `ANTI_AUTOMATION_CHALLENGE`, `INVALID_QUERY`. `SUCCESS_EMPTY` só deve ser emitido depois de uma resposta válida de busca; não significa inexistência de precedentes.

Próxima ampliação possível: avaliar outros conjuntos oficiais e uma consulta mais seletiva, sem transformar arquivos mensais em corpus persistente. TJMT não foi usado como validação nesta missão.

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
O adapter usa dois GETs públicos sem autenticação, sem cookies fornecidos pelo
cliente e sem sessão prévia:

1. `https://dadosabertos.web.stj.jus.br/api/3/action/package_show?id=espelhos-de-acordaos-quarta-turma` para obter metadados e escolher o JSON mensal mais recente;
2. a URL HTTPS oficial desse recurso, fornecida pelo catálogo, para ler os registros em memória.

O arquivo `20260831.json` tinha 4.493.197 bytes e 1.303 registros no teste de
2026-09-27. O adapter impõe limite de 8 MB por recurso, não segue redirects,
aceita somente URL do host oficial e mostra até 20 resultados por consulta. A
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
`pytest tests/test_stj.py::test_stj_live_official_open_data -q`. O Falcão não foi
reinvestigado nesta continuação porque a fonte oficial STJ já ficou funcional.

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
