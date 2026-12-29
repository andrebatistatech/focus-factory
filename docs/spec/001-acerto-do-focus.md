# Spec 001: o mercado acerta?

**Situação:** proposta, aguardando aprovação (vale quando o Pull Request for aceito).
Dados conferidos nas APIs do Banco Central em 29/12/2026.

## 1. Pergunta

Quanto o Relatório Focus erra ao prever **IPCA**, **Selic** e **câmbio** de fim de ano,
e o erro diminui conforme o ano avança?

## 2. O que entra

| Indicador | Anos | Unidade |
|---|---|---|
| IPCA acumulado no ano | 2001 a 2025 | % |
| Meta Selic no fim do ano | 2001 a 2025 | % ao ano |
| Câmbio (R$ por US$) | 2021 a 2025 | R$ |

Só anos encerrados. O câmbio começa em 2021 porque a referência mudou nesse ano, do último dia
útil para a média de dezembro ([Agência Brasil](https://agenciabrasil.ebc.com.br/economia/noticia/2021-01/banco-central-anuncia-mudancas-no-boletim-focus)).
Juntar os dois critérios compararia coisas diferentes.

**Fora do escopo:** projeções mensais, PIB e outros indicadores, ranking de instituições,
previsão própria, painel web.

## 3. Fontes

**Previsões:** API Olinda, recurso `ExpectativasMercadoAnuais`.
Campos usados: `Indicador`, `DataReferencia` (ano previsto), `Data` (dia da pesquisa), `Mediana`,
`numeroRespondentes`, `baseCalculo`.

**Realizado:** API SGS (`api.bcb.gov.br/dados/serie/bcdata.sgs.{código}/dados`).

| Uso | Série | Valor lido |
|---|---|---|
| IPCA do ano | 13522 (acumulado em 12 meses) | dezembro |
| IPCA mensal, para conferência | 433 | 12 meses |
| Meta Selic | 432 | 31/12 |
| Câmbio | 3698 (venda, média mensal) | dezembro |
| Câmbio diário, para o palpite ingênuo | 1 (venda) | dia útil anterior |

## 4. Definições

- **Previsão:** `Mediana` com `baseCalculo = 0`.
- **Horizonte:** a primeira pesquisa a partir de 1º de janeiro (`12m`), de julho (`6m`) e de
  dezembro (`1m`) do próprio ano previsto.
- **Erro:** `realizado - previsão`. Positivo quer dizer que o mercado previu **menos** do que aconteceu.
  Para o câmbio, também em percentual: `erro / previsão`.
- **Palpite ingênuo:** o que alguém chutaria dizendo "fica como está", com o que já era conhecido
  no dia da pesquisa. IPCA: acumulado em 12 meses até dois meses antes. Selic: meta vigente.
  Câmbio: cotação do dia útil anterior.
- **Acertou (proposta):** erro absoluto até **0,5 ponto** no IPCA e na Selic, e até **5%** no câmbio.
  A tolerância é uma escolha nossa, não uma regra do Banco Central.

## 5. Armadilhas já vistas nos dados

| O que acontece | Regra |
|---|---|
| Há duas linhas por data: `baseCalculo` 0 e 1, com amostras diferentes | Usar só 0 (janela de 30 dias, segundo o [autor do pacote rbcb](https://www.wilsonfreitas.net/posts/2022-06-03-expectativas-focus-com-rbcb/expectativas-focus-com-rbcb); falta achar a confirmação na documentação do BC) |
| Série diária recusa janela maior que 10 anos (HTTP 406) | Baixar em fatias |
| A série 432 traz datas futuras (até 27/01/2027) | Filtrar pela data de corte; data futura nunca é "realizado" |
| A pesquisa sobre um ano continua em janeiro do ano seguinte | Os horizontes ficam sempre dentro do ano previsto |
| `numeroRespondentes` vem vazio até 2013 no IPCA e até 2017 na Selic (há linhas vazias nesses anos) | A mediana vale; `respondentes` fica ausente |
| A pesquisa da Selic para na última reunião do Copom do ano. Em 2006, 2011, 2012, 2013, 2015 e 2016 ela foi em novembro | Nesses anos a Selic não tem previsão `1m`: fica ausente |

## 6. Saída

Uma tabela, uma linha por indicador, ano e horizonte:

`indicador, ano, horizonte, data_pesquisa, respondentes, previsao, ingenuo, realizado, erro, erro_abs, acertou, erro_abs_ingenuo`

E um relatório em texto com o erro médio, o erro absoluto médio e a taxa de acerto por indicador e
horizonte, comparados com o palpite ingênuo, sempre com o número de anos ao lado.

## 7. Critérios de aceite

A entrega só está pronta quando todos passam com `docker compose run --rm test`,
**sem internet**, sobre respostas da API gravadas no repositório.

| Id | Critério | Parte |
|---|---|---|
| CA-01 | A ingestão grava a resposta da API sem alterar, com URL e horário da coleta | 3 |
| CA-02 | Rodar a ingestão de novo não duplica registro | 3 |
| CA-03 | Falha da API (erro ou tempo esgotado) interrompe com mensagem clara e não deixa arquivo pela metade | 3 |
| CA-04 | Existe no máximo uma previsão por indicador, ano e horizonte | 4 |
| CA-05 | Nenhum valor realizado ou previsão usa dado posterior à data de corte | 4 |
| CA-06 | IPCA composto da série 433 difere da 13522 em no máximo 0,01 ponto | 4 |
| CA-07 | Previsão ou realizado ausente aparece como ausente, nunca como zero | 4 |
| CA-08 | A tabela reproduz o gabarito da seção 8 | 5 |
| CA-09 | O palpite ingênuo usa só dado publicado até o dia da pesquisa | 5 |
| CA-10 | O relatório mostra quantos anos sustentam cada média | 5 |

## 8. Gabarito

Valores lidos das APIs em 29/12/2026. Formato: previsão (erro).

**IPCA (%)**

| Ano | Realizado | 12m | 6m | 1m |
|---|---|---|---|---|
| 2021 | 10,06 | 3,32 (+6,74) | 6,0052 (+4,0548) | 10,17 (-0,11) |
| 2022 | 5,79 | 5,0296 (+0,7604) | 7,9622 (-2,1722) | 5,9116 (-0,1216) |
| 2023 | 4,62 | 5,3005 (-0,6805) | 4,9755 (-0,3555) | 4,5379 (+0,0821) |
| 2024 | 4,83 | 3,90 (+0,93) | 4,0094 (+0,8206) | 4,7275 (+0,1025) |
| 2025 | 4,26 | 4,9944 (-0,7344) | 5,1945 (-0,9345) | 4,4306 (-0,1706) |

**Meta Selic (% ao ano)**

| Ano | Realizado | 12m | 6m | 1m |
|---|---|---|---|---|
| 2021 | 9,25 | 3,25 (+6,00) | 6,50 (+2,75) | 9,25 (0,00) |
| 2022 | 13,75 | 11,50 (+2,25) | 13,75 (0,00) | 13,75 (0,00) |
| 2023 | 11,75 | 12,25 (-0,50) | 12,00 (-0,25) | 11,75 (0,00) |
| 2024 | 12,25 | 9,00 (+3,25) | 10,50 (+1,75) | 11,75 (+0,50) |
| 2025 | 15,00 | 15,00 (0,00) | 15,00 (0,00) | 15,00 (0,00) |

**Câmbio (R$ por US$)**

| Ano | Realizado | 12m | 6m | 1m |
|---|---|---|---|---|
| 2021 | 5,6514 | 5,00 (+0,6514) | 5,08 (+0,5714) | 5,50 (+0,1514) |
| 2022 | 5,2424 | 5,60 (-0,3576) | 5,0925 (+0,1499) | 5,2721 (-0,0297) |
| 2023 | 4,8972 | 5,275 (-0,3778) | 5,00 (-0,1028) | 4,99 (-0,0928) |
| 2024 | 6,0970 | 5,00 (+1,0970) | 5,20 (+0,8970) | 5,705 (+0,3920) |
| 2025 | 5,4531 | 5,9997 (-0,5466) | 5,70 (-0,2469) | 5,40 (+0,0531) |

## 9. Limites do que se pode concluir

- O câmbio tem só 5 anos: serve para descrever, não para concluir.
- Anos de choque (como 2021) puxam a média; o relatório mostra também o ano a ano.
- Errar não significa que o mercado é incompetente: compare com o palpite ingênuo.
