# Focus ou palpite ingênuo, ano a ano

## O que fazer
Acrescentar ao relatório (`render`, em `src/focus_factory/report.py`) uma seção
`## Focus ou palpite ingênuo`, **antes de `## Para que lado`**, que conte em quantos anos o Focus
errou menos que o palpite ingênuo. Compare os erros absolutos: `erro_abs` e `erro_abs_ingenuo`.

## Critérios de aceite
- A seção é uma tabela com as colunas `Indicador`, `Horizonte`, `Focus melhor`, `Ingênuo melhor`,
  `Empate` e `Anos`, com uma linha para cada combinação de indicador e horizonte que tenha ao menos
  um ano comparável.
- `Focus melhor` conta os anos em que `erro_abs` é menor que `erro_abs_ingenuo`, `Ingênuo melhor`
  os anos em que é maior e `Empate` os anos em que é igual.
- `Anos` é a soma das três contagens.
- Só entram anos que têm os dois erros; uma combinação sem nenhum não aparece.
- A seção vem antes de `## Para que lado`, e as seções `## Para que lado` e `## Maior erro` não
  mudam.

## Arquivos que o código pode tocar
- `src/focus_factory/report.py`

## Arquivos de teste
- `tests/test_relatorio_focus_ou_ingenuo.py`
