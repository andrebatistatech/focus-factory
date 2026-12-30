# Parte 5: o modelo que responde à pergunta

## A ideia

A camada analítica (chamada de *gold*) junta, em uma linha, a previsão, o que aconteceu e o
palpite ingênuo. Ela lê **só as tabelas limpas**: não sabe o que é Olinda nem SGS. Saem dois
arquivos em `data/gold/`: `acertos.csv` e `relatorio.md`.

## Por que um palpite ingênuo

"O Focus errou 1,6 ponto no IPCA" não diz se isso é muito. Comparado com "fica como está", que
erra 2,14, passa a dizer: a pesquisa acrescenta informação. No câmbio acontece o contrário em
julho e dezembro.

## O cuidado com o vazamento do futuro (CA-09)

O palpite só pode usar o que já se sabia no dia da pesquisa. Usar um dado que saiu depois faria o
ingênuo parecer melhor do que é.

| Indicador | O que o ingênuo usa | Motivo |
|---|---|---|
| IPCA | 12 meses até dois meses antes | o índice de um mês só sai no mês seguinte |
| Selic | meta vigente no dia | já é pública |
| Câmbio | cotação do dia útil anterior | a do dia ainda não fechou |

## Comparar os mesmos anos

A Selic de dezembro tem 19 anos e a de julho tem 25. Comparar as duas médias misturaria anos
diferentes. Por isso a seção "o erro diminui?" usa só os anos que têm os três horizontes.

## O gabarito

Os valores de 2021 a 2025 foram escritos na spec **antes** de o código existir. Agora um teste
(CA-08) confere que o programa chega neles sozinho.

## Perguntas para você

1. O Focus "errou" o IPCA de 2021 em 6,74 pontos. O que esse número não conta?
2. Por que o câmbio não permite concluir que o ingênuo é melhor?
3. Se a tolerância de acerto mudasse de 0,5 para 1 ponto, o que mudaria nas conclusões?
