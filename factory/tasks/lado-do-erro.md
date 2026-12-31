# Para que lado o mercado erra

## O que fazer
Acrescentar ao relatório (`render`, em `src/focus_factory/report.py`) uma seção
`## Para que lado`, **antes de `## Maior erro`**, que conte em quantos anos o realizado ficou
acima ou abaixo da previsão. Erro = realizado − previsão.

## Critérios de aceite
- A seção é uma tabela com as colunas `Indicador`, `Horizonte`, `Acima`, `Abaixo`, `Igual` e
  `Anos`, com uma linha para cada combinação de indicador e horizonte que tenha ao menos um erro.
- `Acima` conta os anos com erro positivo, `Abaixo` os de erro negativo e `Igual` os de erro zero.
- `Anos` é a soma das três contagens.
- Anos sem previsão (erro vazio) são ignorados; uma combinação sem nenhum erro não aparece.
- A seção vem antes de `## Maior erro`, e a seção `## Maior erro` não muda.

## Arquivos que o código pode tocar
- `src/focus_factory/report.py`

## Arquivos de teste
- `tests/test_relatorio_lado_do_erro.py`
