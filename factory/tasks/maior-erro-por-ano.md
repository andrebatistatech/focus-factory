# Maior erro por indicador e horizonte

## O que fazer
Acrescentar ao relatório (`render`, em `src/focus_factory/report.py`) uma seção
`## Maior erro`, antes de `## Limites`, que diga em que ano o mercado mais errou.

## Critérios de aceite
- A seção é uma tabela com as colunas `Indicador`, `Horizonte`, `Ano` e `Erro`, com uma linha
  para cada combinação de indicador e horizonte que tenha ao menos um erro.
- O ano escolhido é o de maior erro em **valor absoluto**; a coluna `Erro` mostra o erro com
  sinal, com vírgula decimal.
- Em caso de empate, vale o ano mais recente.
- Anos sem previsão (erro vazio) são ignorados; uma combinação sem nenhum erro não aparece.
- O câmbio usa 4 casas decimais; IPCA e Selic usam 2, como no "Ano a ano".

## Arquivos que o código pode tocar
- `src/focus_factory/report.py`

## Arquivos de teste
- `tests/test_relatorio_pior_ano.py`
