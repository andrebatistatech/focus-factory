# Spec 005: planejador de ingestão

**Situação:** proposta, aguardando aprovação (vale quando o Pull Request for aceito).

## 1. Pergunta

Dada uma API pública que o projeto não conhece, a fábrica consegue analisar os dados e propor um
passo a passo de ingestão que uma pessoa aprove e a própria fábrica implemente?

## 2. O que muda em relação à spec 003

A spec 003 descartou um agente planejador, porque o erro dele contamina os passos seguintes. O risco
continua. Aqui o planejador existe com uma trava: **nada é implementado antes de uma pessoa aprovar
o plano em um Pull Request**.

## 3. Ordem de construção

| Etapa | Fonte | Quando |
|---|---|---|
| 1 | API pública (HTTP, sem chave) | agora |
| 2 | arquivo CSV ou JSON | depois da etapa 1 pronta |
| 3 | banco de dados | depois da etapa 2, com spec própria para credenciais |

## 4. Fluxo

1. **Perfil (script, sem IA).** Recebe um nome e uma URL, baixa uma amostra e grava:
   `amostra` (o dado como veio, limitado) e `perfil.json` (formato, número de registros e, para cada
   campo, tipo, vazios, valores distintos, exemplos curtos; candidatos a chave; sinais de paginação).
2. **Planeja (um agente).** Lê só o objetivo escrito pela pessoa e o `perfil.json`. Não tem
   ferramenta, internet nem acesso ao repositório. Devolve o plano e as tarefas.
3. **Confere (script).** Recusa o plano se alguma tarefa não passar nas regras da spec 003.
4. **Aprova (pessoa).** Lê o plano, as tarefas e a amostra em um Pull Request e faz o merge.
5. **Implementa (fábrica).** Uma tarefa por vez, na ordem. Cada uma vira um Pull Request e precisa
   estar na `main` antes da próxima.

## 5. O plano

Em `planos/<nome>/plano.md`:

- o que os dados parecem ser, separando o que o perfil **mostra** do que o agente **supõe**;
- perguntas em aberto para a pessoa;
- riscos (paginação, tipos inconsistentes, campo sem descrição, dado pessoal);
- de 1 a 5 passos, cada um com uma tarefa no formato da spec 003.

As tarefas ficam em `factory/tasks/<nome>-<n>-<passo>.md`. O código gerado usa só a biblioteca
padrão do Python e fica em `src/focus_factory/fontes/<nome>/`. Os testes usam a amostra gravada, sem
rede.

## 6. Segurança

- Só `http` e `https`, só leitura (`GET`), sem usuário ou senha na URL.
- Endereços locais ou de rede privada são recusados, inclusive depois de redirecionamento.
- Limite de 5 MB e 30 segundos por resposta.
- **O conteúdo da API é dado, não instrução.** O planejador não tem ferramenta para obedecer a um
  texto malicioso; a conferência e a sua leitura barram o que ele escrever.
- A amostra vai para um repositório público. Antes do merge, confira que não há dado pessoal.
- Para o modelo vai o perfil, não a amostra inteira.

## 7. Modelo e custo

`claude-sonnet-5-6`, uma chamada, teto de US$ 1. A chamada entra no registro e no observador.

## 8. Prova

Uma API do IBGE (`servicodados.ibge.gov.br`, sem chave), escolhida na primeira execução. É outra
fonte, para o resultado não depender do que já sabemos do Banco Central.

## 9. Critérios de aceite

Testes com servidor de mentira e `claude` de mentira: sem rede e sem custo.

| Id | Critério |
|---|---|
| CA-51 | O perfil informa tipo, vazios e distintos de cada campo de um JSON gravado |
| CA-52 | URL que não é `http`/`https`, com credencial ou para endereço privado é recusada |
| CA-53 | Resposta acima do limite é recusada e nada é gravado |
| CA-54 | O planejador roda sem ferramentas e não recebe a amostra inteira |
| CA-55 | Tarefa que lista caminho protegido ou foge do formato reprova o plano |
| CA-56 | Plano com mais de 5 passos ou sem a seção de suposições é recusado |
| CA-57 | O planejador não escreve código, não faz commit em `main` nem push |
| CA-58 | A chamada do planejador aparece no observador com custo |
| CA-59 | De ponta a ponta: perfil, plano aprovado e o primeiro passo implementado com gate aprovado |

## 10. Limites

- O perfil vê uma amostra: o que ela não mostra, o plano não sabe.
- O plano pode estar errado e parecer convincente. A aprovação só protege se for lida.
- APIs com chave, login ou formato diferente de JSON e CSV ficam de fora.
- Não é um produto para terceiros: é uma demonstração de portfólio.
