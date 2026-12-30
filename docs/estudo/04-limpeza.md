# Parte 4: limpeza e testes de qualidade

## A ideia

A camada bruta guarda o que a API respondeu. A camada limpa (chamada de *silver*) guarda o que o
projeto **considera verdade**: tipos certos, uma linha por chave e regras conferidas. São duas
tabelas em `data/clean/`:

- `forecasts.csv`: uma previsão por indicador, ano e horizonte (165 linhas);
- `actuals.csv`: o que aconteceu em cada indicador e ano (55 linhas).

Ela pode ser apagada e refeita a qualquer momento a partir da bruta, sem rede.

## Regras, e onde estão no código (`clean.py`)

| Critério | Regra | Como |
|---|---|---|
| CA-04 | Uma previsão por chave | linhas repetidas viram uma; linhas que se contradizem são erro |
| CA-05 | Nada depois da data de corte | filtro na leitura; ano não encerrado não tem realizado |
| CA-06 | IPCA das duas séries bate | compõe 12 meses da 433 e compara com a 13522 |
| CA-07 | Ausente não é zero | `None` no código, campo vazio no CSV |

## Três escolhas

**`Decimal`, não `float`.** Com `float`, `0.1 + 0.2` dá `0.30000000000000004`. Numa comparação com
tolerância de 0,01 e num gabarito com quatro casas, queremos o número exatamente como publicado.

**CSV e biblioteca padrão.** São 220 linhas. Um banco ou o pandas seriam mais uma dependência sem
problema para resolver. Se a parte 5 pedir consultas, a decisão muda.

**A conferência roda sempre, não só no teste.** O teste prova a regra em respostas gravadas. A
mesma regra roda em cada `clean`, no dado que acabou de chegar, e **nada é gravado** se falhar.
Os arquivos de uma execução anterior continuam lá.

## O que o dado mostrou

- CA-06 passa nos 25 anos; a maior diferença é de 0,0052 ponto (2022), pelo arredondamento da
  série mensal.
- Faltam 6 previsões: Selic no horizonte `1m` em 2006, 2011, 2012, 2013, 2015 e 2016.
- As 45 previsões e os 15 realizados do gabarito (2021 a 2025) batem com a saída real. O teste
  automático dessa conferência é o CA-08, da parte 5.

## Perguntas para você

1. Por que preencher a Selic que falta com a previsão de novembro seria um problema?
2. Se o teste já passa, por que conferir o IPCA de novo em cada execução?
3. O que mudaria se `2026` entrasse no projeto antes de o ano terminar?
