# Ideias para as próximas partes

Anotações para decidir depois. Nada aqui é requisito: o que for adotado entra na spec da parte correspondente.

Origem, lida em 30/12/2026:

- comentários de [um post no LinkedIn sobre orquestração de agentes](https://lnkd.in/p/dD7rYJRm);
- [um post no LinkedIn sobre "recibo" de entrega](https://lnkd.in/p/dgZjF_kY) e seus comentários;
- relatos de uso em uma comunidade de estudo.

São opiniões e relatos de outras pessoas, não resultados medidos por nós.

## Parte 6: gates

- Testes e outras checagens sem IA barram primeiro; um agente revisor opina depois. Definir quem tem poder de veto.
- Validar a entrega contra a spec **e** contra os testes. Um executor bom não corrige um plano mal especificado.
- Quem escreve o código não aprova o próprio código. O revisor trabalha com contexto limpo, de preferência com outro modelo.

### Recibo de entrega

Um registro da evidência, que vale somente para a versão verificada.

- Gerado por script, nunca escrito pelo agente.
- Amarrado ao commit e ao *tree hash*: um rebase muda o hash do commit mesmo sem mudar o código.
- Registra o comando executado, o resultado, o ambiente (digest da imagem Docker) e a versão da spec seguida. Se a spec mudar, a aprovação cai.
- Lista as críticas do revisor que foram descartadas, cada uma com a prova. É a primeira coisa a ler antes do merge.
- Rigor proporcional ao risco: recibo completo nas regras de cálculo (erro da previsão, data de corte); no resto, o teste automático basta.
- Como o repositório é público, dá para exigir a checagem antes do merge com GitHub Actions e proteção de branch.

## Parte 7: fábrica de agentes

- Para cada agente, escrever o que ele decide sozinho, o que exige aprovação humana e qual é o critério de aceite.
- Versionar no git os perfis e as referências dos agentes, para que uma mudança de prompt apareça na revisão.
- Agentes em paralelo que mexem no mesmo arquivo geram conflito. Declarar os arquivos de cada tarefa ou isolar em worktrees.
- Abrir uma sessão nova por tarefa, para um contexto não contaminar o outro. O orquestrador só delega.
- O executor registra o resultado na spec em vez de devolver texto longo.
- Começar pelo modelo mais barato e subir somente após erros repetidos. O erro resolvido vira skill.

## Parte 8: observer

- Medir o custo **por entrega aceita**, contando o retrabalho, e não apenas por token.
- Separar o custo do supervisor do custo dos executores: há relatos de que o supervisor é a parte mais cara.
- Medir quanto tempo um agente fica parado esperando uma pessoa.

## O que decidimos não copiar

- **Começar com dezenas de especialistas.** Começar com três (implementar, testar, revisar) e criar outro só quando um erro real pedir.
- **Dispensar a revisão humana.** O gate humano no PR continua.
- **Construir um terminal próprio.** O Orca já cobre essa necessidade.
- **Escolher modelo por benchmark citado em post.** A escolha sai de medição no próprio projeto.

## Alerta

Um comentário perguntou o que, no fim do dia, tudo aquilo resolve. Este projeto tem uma pergunta concreta (quanto o Focus erra), então as partes 4 e 5 vêm antes da fábrica de agentes.
