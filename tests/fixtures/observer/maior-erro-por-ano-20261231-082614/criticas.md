# Críticas do revisor

1. `tests/test_relatorio_pior_ano.py:74-80`: o teste de empate passaria com o código errado. Ele entrega 2016 antes de 2014, então uma implementação que só troca quando `abs(s.erro) > abs(worst[key].erro)`, ficando com o primeiro visto, também devolve 2016. Com a entrada em ordem crescente de ano (Selic 1m: 2014 com erro +2 e depois 2016 com erro -2), essa implementação mostraria 2014, contra o critério "vale o ano mais recente". O teste precisa verificar também essa ordem. O código atual, em `src/focus_factory/report.py` (bloco `worst`), trata o empate corretamente nas duas ordens.

Limite da revisão: a pasta só tem `tarefa.md` e `diff.patch`. Não rodei os testes nem conferi `table`, `br`, `score` ou os valores dos anos gravados. Por isso, também não sei se o teste com dados gravados (linhas 114-129) cobre algum empate que pegaria esse erro.

# Resposta do implementador

**Crítica 1 (empate com a ordem dos anos):** corrigi com um teste, sem mexer no código.

- Adicionei `tests/test_maior_erro_por_ano_revisao.py`, com um teste parametrizado para as duas ordens de entrada: 2014 (+2) e 2016 (−2), e 2016 (−2) e 2014 (+2). Nas duas, a saída esperada é `| Selic | 1m | 2016 | -2,00 |`.
- Uma implementação que fique com o primeiro ano visto falha na ordem 2014 → 2016, porque devolveria 2014. O teste cobre esse caso.
- O `report.py` não foi alterado. O bloco `worst` já usa `(abs(s.erro), s.ano)` como chave, então o empate vai para o ano mais recente nas duas ordens.

**Limites:** não rodei os testes nem o lint, porque não tenho terminal. Não consegui verificar a segunda parte da crítica: se o teste com dados gravados (linhas 114–129 do teste original) cobre algum empate que pegaria esse erro. Isso depende dos valores gravados, que não li. Se o script de testes acusar falha ali, é o primeiro lugar a olhar.

Observação: a seção `## Maior erro` já existe em `report.py` (linhas 139–152), antes de `## Limites`, com as colunas e a formatação pedidas. Não encontrei o que mudar nela.
