# Fontes jurisprudenciais — verificação em 2026-09-27

Os resultados abaixo descrevem requisições pequenas feitas a portais oficiais. Nenhum mecanismo de proteção foi contornado. Não houve captura de decisões nem gravação de jurisprudência.

| Fonte | Evidência observada | Estado nesta versão |
| --- | --- | --- |
| STJ | O [portal oficial](https://www.stj.jus.br/sites/portalp/paginas/Sob-medida/Advogado/Jurisprudencia/Pesquisa-de-Jurisprudencia.aspx) aponta para o SCON. A consulta GET em `https://scon.stj.jus.br/SCON/pesquisar.jsp` respondeu HTTP 403 com `Cf-Mitigated: challenge`. | `STJAdapter` retorna `ANTI_AUTOMATION_CHALLENGE`; não interpreta página de desafio como resultado vazio. |
| Falcão / Justiça do Trabalho | O [TRT9](https://www.trt9.jus.br/portal/pagina.xhtml?pagina=FALCAO&secao=168) descreve o sistema. A página `https://jurisprudencia.jt.jus.br/` respondeu HTTP 403 via CloudFront na tentativa local. | Sem adapter: contrato público de pesquisa não foi validado. |
| TJSP | A [consulta oficial e-SAJ](https://esaj.tjsp.jus.br/cjsg/consultaCompleta.do) respondeu HTTP 200, mas o formulário inclui reCAPTCHA e token de controle. | Sem adapter; não enviar formulário sem verificação exigida pelo portal. |
| TRF1 / CJF | O [TRF1](https://www.trf1.jus.br/trf1/carta-servicos/jurisprudencia) aponta para o portal CJF. A página respondeu HTTP 200 e carrega reCAPTCHA. | Sem adapter nesta etapa. |

O STJ também respondeu com redirecionamento ao início do SCON quando se usou uma URL antiga em `processo.stj.jus.br`; por isso a integração usa o host atualmente apontado pelo próprio portal. A classificação de fontes pode variar conforme rede, sessão e política do tribunal. A UI permite abrir o portal oficial para pesquisa manual, sem transferir dados do caso.

Status do contrato: `SUCCESS_WITH_RESULTS`, `SUCCESS_EMPTY`, `UPSTREAM_UNAVAILABLE`, `UPSTREAM_CHANGED`, `RATE_LIMITED`, `ANTI_AUTOMATION_CHALLENGE`, `INVALID_QUERY`. `SUCCESS_EMPTY` só deve ser emitido depois de uma resposta válida de busca; não significa inexistência de precedentes.

Próxima investigação: buscar fonte oficial com API pública documentada ou contrato estável que forneça decisões com proveniência verificável. TJMT não foi usado como validação nesta missão.

## Investigação direta do SCON — nova missão

Em 2026-09-27, foram feitas cinco requisições GET pequenas, sem parâmetros,
diretamente em `https://scon.stj.jus.br`: `/SCON/`,
`/SCON/jurisprudencia/`, `/SCON/jurisprudencia/totalizaSucessivos.jsp`,
`/SCON/acordaos/` e `/SCON/GetInteiroTeorDoAcordao`. Todas responderam HTTP
403 com o cabeçalho `Cf-Mitigated: challenge`. Nenhuma expôs formulário,
endpoint estruturado ou conteúdo de decisão à requisição HTTP desta máquina.
Os sete testes relevantes de domínio, orquestração e STJ permaneceram passando.

A investigação de protocolo e comportamento do WAF requer a etapa de
escalonamento de Médio para Alto antes de avançar. Não houve tentativa de
resolver ou contornar o desafio. O Falcão continua como segunda fonte a
avaliar após encerrar legitimamente a investigação do SCON.
