# Spec 004: observador da fábrica

**Situação:** proposta, aguardando aprovação (vale quando o Pull Request for aceito).

## 1. Pergunta

O que cada agente fez, em quanto tempo, a que custo, e quanto isso custou **por entrega aceita**?

## 2. O que já sabemos

A primeira execução real (tarefa `maior-erro-por-ano`, 31/12/2026) terminou com o gate aprovado:

| Etapa | Modelo | Duração | Custo estimado |
|---|---|---|---|
| testa | `claude-haiku-5-5` | 57,6 s | US$ 0,0126 |
| implementa | `claude-haiku-5-5` | 15,1 s | US$ 0,0030 |
| revisa | `claude-sonnet-5-6` | 17,5 s | US$ 0,0450 |
| corrige | `claude-haiku-5-5` | 15,2 s | US$ 0,0033 |

Total: 105 s de agente e US$ 0,064. O revisor respondeu por 70% do custo. É uma execução só:
não prova nada sobre a média.

## 3. Decisões propostas

Estas são escolhas, não fatos. Mude o que quiser antes de aprovar.

| Tema | Proposta | Alternativa descartada |
|---|---|---|
| Formato | uma página HTML gerada em Python, sem biblioteca | servidor web ou ferramenta de painel: mais peças para manter |
| Onde abrir | `factory/runs/index.html`, direto no navegador | publicar na internet |
| Ao vivo | a fábrica gera a página de novo a cada passo; ela se recarrega sozinha enquanto há execução em andamento | servidor local empurrando atualizações |
| Fontes | o registro `<execução>.jsonl`, o `state.json`, as críticas e o recibo | mudar o que a fábrica grava |
| Entrega aceita | o commit do recibo está na `main` | gate aprovado: ainda não passou por uma pessoa |
| Onde fica o código | pasta `observer/`, separada da fábrica | dentro de `factory/`: misturaria quem faz com quem mede |

## 4. O que a página mostra

**No topo, somando todas as execuções:** quantas rodaram, quantas passaram no gate, quantas
foram aceitas, custo total e custo por entrega aceita.

**Para cada execução:**

- situação: em andamento, aprovada, falhou (com o motivo) ou aceita;
- o caminho `testa → implementa → revisa → corrige → gate`, com a etapa atual marcada;
- cada chamada: modelo, duração, tokens (entrada, saída e cache), custo, tentativa e resultado;
- **retrabalho:** custo das chamadas que falharam e da correção;
- as críticas do revisor e a resposta.

**Custo por entrega aceita** = custo de todas as execuções, inclusive as que falharam, dividido
pelo número de entregas aceitas. Sem nenhuma aceita, a página diz isso em vez de mostrar zero.

## 5. Regras

- O observador **só lê**. Ele não decide nada na fábrica, e uma falha dele não para uma execução.
- Roda em Docker, sem rede e sem o token.
- Todo texto escrito por agente é escapado. A página não tem JavaScript nem recurso externo.
- Dado que falta aparece como "sem dado", nunca como zero.
- `factory/runs/` continua fora do git.

## 6. Critérios de aceite

Os testes usam registros gravados, sem chamar modelo nenhum.

| Id | Critério |
|---|---|
| CA-27 | A página traz uma linha para cada linha do registro, inclusive as que falharam |
| CA-28 | Os totais de duração, tokens e custo batem com a soma do registro |
| CA-29 | Execução em andamento mostra a etapa atual, e só então a página se recarrega sozinha |
| CA-30 | Entrega só conta como aceita se o commit do recibo está na `main` |
| CA-31 | Custo por entrega aceita inclui o das execuções que falharam |
| CA-32 | Marcação HTML escrita por um agente aparece como texto |
| CA-33 | Registro incompleto ou corrompido é sinalizado na página, sem derrubar as outras execuções |
| CA-34 | Falha do observador não muda o resultado da fábrica |
| CA-35 | A página da primeira execução real mostra os números da seção 2 |

## 7. Fora desta parte

- **Tempo esperando uma pessoa.** A fábrica não registra quando você olhou o resultado.
- **Custo do supervisor.** Quem coordena é um script sem IA, então não há o que medir.
- **Comparar modelos.** Precisa de várias execuções da mesma tarefa.

## 8. Limites

- O custo é uma estimativa do Claude Code, não a sua fatura.
- "Aceita" depende de o commit chegar à `main` sem ser reescrito. Um merge do tipo *squash* ou
  *rebase* troca o commit, e a entrega deixa de ser reconhecida.
- A duração é a da chamada do agente. Testes, lint, gate e construção de imagens não entram.
- Os registros ficam só na sua máquina. Quem clonar o repositório não vê as suas execuções.

## 9. Ajuste: a execução como grafo

Proposto depois de duas execuções reais: a tabela responde "quanto", mas não deixa ver de relance
quem fez o quê e em que ordem.

| Tema | Proposta | Alternativa descartada |
|---|---|---|
| Desenho | um grafo por execução: o coordenador em cima, um cartão por chamada embaixo | biblioteca de grafos em JavaScript |
| Como desenhar | HTML, CSS e SVG gerados em Python | imagem gerada à parte |
| O que vira cartão | só o que existe no registro, mais as etapas que ainda faltam | agentes decorativos, para parecer maior |
| Ordem | cartões numerados: a fábrica roda **um agente por vez** | colocar lado a lado sem número, o que sugere paralelismo |
| Tema | escuro | seguir o tema do sistema |
| Tabela | continua abaixo do grafo, com os mesmos números | trocar a tabela pelo desenho |

**Cartão do coordenador:** o nome da tarefa, "script, sem IA" e a situação. Ele não tem custo.

**Cartão de chamada:** número da ordem, etapa, modelo, situação (ícone, texto e cor), duração e
custo. Uma nova tentativa é um novo cartão. O gate é o último cartão e não usa modelo.

**Setas:** linha cheia do coordenador para o cartão ("delegou") e tracejada de volta ("retorno"),
que só aparece quando a chamada terminou.

**Cabeçalho da execução:** início, tempo dos agentes, tokens e custo. A fábrica não grava quando
o gate terminou, então não há horário de fim.

As regras da seção 5 continuam: sem JavaScript, nada externo, texto de agente escapado.

| Id | Critério |
|---|---|
| CA-40 | Há um cartão por linha do registro, numerado na ordem do registro |
| CA-41 | Chamada em andamento tem cartão próprio, com seta de ida e sem seta de retorno |
| CA-42 | Etapa que ainda não rodou ou foi dispensada aparece assim, sem setas nem números inventados |
| CA-43 | O cartão diz a situação em texto, não só pela cor, e mostra "sem dado" no que faltar |
| CA-44 | O cartão do coordenador diz que é um script sem IA e não mostra custo |
| CA-45 | Os critérios CA-27 a CA-35 continuam valendo com o grafo |

## 10. Ajuste: explicar as falhas

Um cartão vermelho com "lint" não diz nada a quem não conhece o projeto. Para cada chamada que
falhou, a página passa a dizer, em palavras comuns, **o que significa**, **qual foi a mensagem** e
**o que aconteceu depois**. A fábrica passa a gravar o motivo da falha no registro (campo
`motivo`, no máximo 1500 caracteres, sem o token).

Execuções anteriores não têm o motivo: a página diz isso, sem deduzir nada.

| Id | Critério |
|---|---|
| CA-46 | Cada chamada que falhou tem uma explicação em palavras, com o número do cartão |
| CA-47 | O motivo gravado aparece escapado; sem motivo, a página diz que não foi gravado |
| CA-48 | A explicação diz se a tentativa seguinte passou, falhou ou se a fábrica parou |
| CA-49 | A fábrica grava o motivo só nas falhas, e nunca com o token |

## 11. Ajuste: mostrar quem está trabalhando

| Id | Critério |
|---|---|
| CA-50 | A seta do coordenador até quem está trabalhando (agente ou gate) se move; só com CSS, e fica parada para quem pede menos movimento |

